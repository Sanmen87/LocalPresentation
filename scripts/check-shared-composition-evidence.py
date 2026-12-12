"""Verify native/pixel/decision parity and summarize measured Phase 4.7 evidence."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'test-results/shared-composition-core-v1'
CASES=('educational','technical','corporate','media','artistic','heldout')


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def size(value):return len(json.dumps(value,ensure_ascii=False,separators=(',',':')).encode('utf-8'))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',default='final');args=parser.parse_args()
    manifest=read(BASE/'baseline-manifest.json')
    for relative,expected in manifest['files'].items():
        raw=(BASE/'baseline'/relative).read_bytes()
        assert len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256'],relative
    rows=[];sensitivities={str(m):[] for m in (0,1.5,3)};before_totals={};after_totals={}
    for case in CASES:
        old=BASE/'baseline/benchmarks'/case;new=BASE/args.stage/case
        before,after=read(old/'layout-decisions.json'),read(new/'layout-decisions.json')
        source,native=read(new/'baseline-ir.json'),read(new/'candidate-ir.json')
        images=list((old/'individual-slide-renders').glob('*.png'))
        png=all(p.read_bytes()==(new/'individual-slide-renders'/p.name).read_bytes() for p in images)
        native_exact=read(old/'candidate-ir.json')==native
        assert png and native_exact,(case,'pixel/native regression')
        assert len(source['slides'])==len(native['slides'])
        for original,result in zip(source['slides'],native['slides']):
            assert {e['id']:e['text'] for e in original['elements'] if e['kind']=='text'}=={e['id']:e['text'] for e in result['elements'] if e['kind']=='text'}
        for prior,slide in zip(before['slides'],after['slides']):
            assert prior['selected_strategy']==slide['selected_strategy'] and prior['candidates']==slide['candidates']
            assert prior['alternatives']==slide['alternatives']
            options=[c for c in slide['candidates'] if c.get('valid')];best=max(options,key=lambda c:c['score'])
            original=next((c for c in options if c['strategy']=='original'),None)
            for margin in (0,1.5,3):
                selected=original if original and best['strategy']!='original' and best['score']<original['score']+margin else best
                sensitivities[str(margin)].append({'case':case,'slide':slide['slide_position'],'selected':selected['strategy'],
                    'original_score':original['score'] if original else None,'best_score':best['score']})
                if margin==1.5:assert selected['strategy']==slide['selected_strategy']
        for report,totals in ((before,before_totals),(after,after_totals)):
            for slide in report['slides']:
                for key in ('candidate_count','browser_sessions','measurement_rounds','font_probes','actual_font_probes',
                            'probe_cache_hits','probe_cache_misses','intrinsic_cache_hits','intrinsic_cache_misses'):
                    totals[key]=totals.get(key,0)+slide.get(key,0)
        oldperf,newperf=read(BASE/'before'/case/'performance-report.json'),read(new/'performance-report.json')
        rows.append(dict(case=case,slides=len(images),png_exact=png,native_exact=native_exact,decisions_alternatives_exact=True,
            before_engine_seconds=oldperf['candidate_engine_seconds'],after_engine_seconds=newperf['candidate_engine_seconds'],
            before_cpu_seconds=oldperf['candidate_engine_cpu_seconds'],after_cpu_seconds=newperf['candidate_engine_cpu_seconds'],
            before_report_compact_bytes=size(before),after_report_compact_bytes=size(after),
            before_report_disk_bytes=(old/'layout-decisions.json').stat().st_size,after_report_disk_bytes=(new/'layout-decisions.json').stat().st_size,
            before_ram_available_bytes=[oldperf['host_available_ram_before_bytes'],oldperf['host_available_ram_after_bytes']],
            after_ram_available_bytes=[newperf['host_available_ram_before_bytes'],newperf['host_available_ram_after_bytes']],
            cache_peak_serialized_bytes=max(s.get('cache_peak_bytes',0) for s in after['slides']),
            model_calls=after['model_calls'],gpu_calls=after['gpu_calls']))
    evidence=dict(baseline_files_preserved=len(manifest['files']),cases=rows,before_totals=before_totals,after_totals=after_totals,
        before_chromium=read(BASE/'before/chromium-counts.json')['actual_chromium_measurements'],
        after_chromium=read(BASE/args.stage/'chromium-counts.json')['actual_chromium_measurements'],
        sensitivity_summary={m:{'original_selected':sum(r['selected']=='original' for r in results),
            'changed_from_production':sum(a['selected']!=b['selected'] for a,b in zip(results,sensitivities['1.5']))} for m,results in sensitivities.items()},
        limitations=['Single ordered replay, including cold-start effects; no statistically demonstrated latency improvement.',
            'Cache bound describes serialized retained facts, not Python/Chromium RSS.',
            'RAM before/after is host available memory, not a long-duration leak test.',
            'Classic/Editorial scores remain independent; no global mixed-policy ranker or candidate-budget change.'])
    (BASE/(args.stage+'-evidence.json')).write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    (BASE/'original-margin-sensitivity.json').write_text(json.dumps(sensitivities,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(evidence,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
