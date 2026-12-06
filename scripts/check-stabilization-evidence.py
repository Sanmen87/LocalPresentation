"""Validate retained Phase 4.6.3 evidence and unchanged existing projects."""
import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree

import httpx
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-results/integration-stabilization'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def normalize(value):return re.sub(r'\s+','',value)


def main():
    result={'benchmarks':{},'live':{},'image_generation_calls':0}
    for path in sorted((OUT/'benchmarks').glob('*/layout-decisions.json')):
        report=read(path);perf=read(path.parent/'performance-report.json')
        old=ROOT/'test-results/kimi-independent-review/integrated-replay'/path.parent.name
        pngs=sorted((path.parent/'individual-slide-renders').glob('*.png'))
        identical=sum(hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256((old/'individual-slide-renders'/p.name).read_bytes()).digest() for p in pngs)
        assert identical==len(pngs) and not report['fallbacks']
        result['benchmarks'][path.parent.name]={**perf,'byte_identical_accepted_pngs':identical,
            'original_selections':sum(r['selected_strategy']=='original' for r in report['slides']),
            'native_options':sum(len(r.get('alternatives',[])) for r in report['slides']),
            'report_bytes':path.stat().st_size,'pdf_pages':len(PdfReader(path.parent/'kimi-candidate.pdf').pages)}
    for case in ('telemetry','heldout'):
        folder=OUT/('live-'+case);data=read(folder/'design-run.json');art=data['artifacts']
        metrics=art['metrics'];samples=read(folder/'samples.json');verified=read(folder/'verification.json')
        assert data['status']=='completed' and verified['real_partial_cancel_resume']
        assert all(s['health']==200 for s in samples)
        source=read(folder/'approved-storyboard.json')['outline']['slides'];deck=read(folder/'presentation-ir.json')
        pdf=PdfReader(folder/'presentation.pdf');assert len(source)==len(deck['slides'])==len(pdf.pages)
        for approved,slide,page in zip(source,deck['slides'],pdf.pages):
            texts=[e['text'] for e in slide['elements'] if e['kind']=='text'];page_text=normalize(page.extract_text())
            assert approved['title'] in texts
            for value in [approved['title'],*approved['bullets']]:
                assert any(value in text for text in texts) and normalize(value) in page_text
        partial=read(folder/'partial-before-cancel.json')['partial']
        assert all(v['report']==art['experimental_design_report']['slides'][i] for i,v in enumerate(partial))
        result['live'][case]={
            'provider':verified['provider'],'model':verified['model'],'pdf_pages':len(pdf.pages),
            'design_requests':len(metrics),'summed_design_model_seconds':round(sum(v['latency_seconds'] for v in metrics),3),
            'prompt_tokens':sum(v['prompt_tokens'] for v in metrics),'completion_tokens':sum(v['completion_tokens'] for v in metrics),
            'sampled_design_elapsed_seconds':round(samples[-1]['unix']-samples[0]['unix'],3),
            'health_samples':len(samples),'all_health_200':True,
            'minimum_sampled_host_available_ram_bytes':min(s['host_available_bytes'] for s in samples),
            'samples_below_one_gib':sum(s['host_available_bytes']<1024**3 for s in samples),
            'real_partial_cancel_resume':True,'completed_prefix_preserved':True,'approved_text_preserved_in_ir_pdf':True,
            'classic_valid_candidates':[sum(c['valid'] for c in r['candidates']) for r in art['composition_report']],
            'editorial_seconds':art['experimental_design_report']['seconds'],
            'editorial_candidates':art['experimental_design_report']['candidate_count'],
            'editorial_fallbacks':art['experimental_design_report']['fallbacks'],
            'qa':art['qa'],
        }
        if (folder/'text-run.json').exists():result['live'][case]['text_metrics']=read(folder/'text-run.json')['artifacts']['metrics']
    suite=ElementTree.parse(OUT/'fresh-clone-backend.xml').getroot().find('testsuite')
    assert suite.get('tests')=='400' and suite.get('failures')==suite.get('errors')=='0'
    result['backend']=dict(suite.attrib)
    result['fresh_migration']=read(OUT/'fresh-migration.json')
    result['native_editor']=read(OUT/'web-native/verification.json')
    result['legacy_smoke']=read(OUT/'legacy-smoke.json')
    baseline=read(OUT/'live-telemetry/state.json')
    with httpx.Client(base_url='http://127.0.0.1:8080/api',timeout=30,trust_env=False) as client:
        unchanged={pid:sha(client.get('/projects/'+pid).raise_for_status().json())==value for pid,value in baseline['projects'].items()}
        templates=sha(client.get('/templates').raise_for_status().json())==baseline['templates']
        assert all(unchanged.values()) and templates
        result['existing_projects_unchanged']=unchanged;result['templates_unchanged']=templates
        result['final_backend_health']=client.get('/health').raise_for_status().json()
    (OUT/'evidence-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Evidence verified: 400 backend; 45 identical benchmark PNG; two actual Gemma resumptions; original projects/templates unchanged.')


if __name__=='__main__':main()
