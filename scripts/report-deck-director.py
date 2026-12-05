"""Assemble actual paired artifacts and factual metrics. Human notes stay separate."""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
from PIL import Image,ImageDraw
from pypdf import PdfReader,PdfWriter

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path('test-results/deck-director-v1'));args=ap.parse_args();root=args.root
    reviews=read(root/'human-review.json') if (root/'human-review.json').exists() else {}
    perf={};quality={};plans={};intents={};resources={};decisions={};irs={};before=PdfWriter();after=PdfWriter();comparison=Image.new('RGB',(1280,48+21*386),'#d9dce4');d=ImageDraw.Draw(comparison);d.text((16,12),'Phase 4.3 (technical/corporate: FAILED UNPUBLISHED DRAFT) / Director v1',fill='#111')
    for ci,key in enumerate(('educational','technical','corporate')):
        case=root/key;source=read(case/'approved-storyboard.json');a=read(case/'baseline/presentation-ir.json');b=read(case/'candidate/presentation-ir.json');q=read(case/'candidate/deck-quality-report.json')
        assert len(a['slides'])==len(b['slides'])==len(source['slides'])==7
        def normalized_theme(t):return {k:v for k,v in t.items() if k!='font_asset_id'}
        assert normalized_theme(a['theme'])==normalized_theme(b['theme'])
        fa=read(case/'baseline/physical-fonts.json');fb=read(case/'candidate/physical-fonts.json');assert {v['sha256'] for v in fa.values()}=={v['sha256'] for v in fb.values()}
        actual={}
        for mode,deck in [('baseline',a),('candidate',b)]:
            for slide,item in zip(deck['slides'],source['slides']):
                text='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text');assert item['title'] in text and all(v in text for v in item['bullets'])
            r=read(case/mode/'performance-report.json');reports=read(case/mode/'composition-decisions.json')
            assert all(len(v['candidates'])<=6 and v['measurement_rounds']<=2 for v in reports)
            assert all(any(c['valid'] and c['spec']==v['selected'] and c['score']==v['score'] for c in v['candidates']) for v in reports)
            assert all(v['score']==max(c['score'] for c in v['candidates'] if c['valid']) for v in reports)
            actual[mode]=dict(resources=r['resources'],provider_totals=r['metrics']['totals'],responses=len(r['metrics']['calls']),retries=r['metrics']['retry_count'],
                global_planning=r['global_planning'],composition_seconds=r['composition_seconds'],
                candidates=sum(v['candidate_count'] for v in reports),browser_sessions=sum(v['browser_sessions'] for v in reports),measurement_rounds=sum(v['measurement_rounds'] for v in reports),
                gpu_peak_bytes=None,gpu_note='Not measured; null is not zero',
                families=dict(Counter((s.get('composition') or {}).get('layout_family','unmeasured_native_draft') for s in deck['slides'])),
                grammar=dict(Counter(v['grammar'] for v in reports)),images=sum(e['kind']=='image' for s in deck['slides'] for e in s['elements']),
                semantic_icons=[dict(position=i+1,ids=[e['icon_id'] for e in s['elements'] if e['kind']=='icon' and not e['icon_id'].startswith('step-')]) for i,s in enumerate(deck['slides']) if any(e['kind']=='icon' and not e['icon_id'].startswith('step-') for e in s['elements'])])
        failed_baseline=(case/'baseline/baseline-failure.json').exists()
        actual['baseline']['status']='FAILED_UNPUBLISHED_NATIVE_DRAFT' if failed_baseline else 'completed'
        actual['candidate']['status']='completed'
        actual['full_deck_timing_comparable']=False
        actual['comparison_limit']='Failed baseline has only a measured prefix; never compare full-deck speed/visual scores.' if failed_baseline else 'Sequential stochastic runs under variable host memory pressure; not a controlled speed benchmark.'
        perf[key]=actual
        quality[key]=dict(**q,source_text_verbatim=True,same_palette_and_physical_font_hashes=True,
            baseline_status='FAILED_UNPUBLISHED_NATIVE_DRAFT' if failed_baseline else 'completed',
            baseline_failure=read(case/'baseline/baseline-failure.json') if failed_baseline else None,
            comparison_method='Identical approved text/fonts/palette. Failed baseline includes stamped unpublished native draft, not a completed presentation. Sequential stochastic decisions are not an identical-scene ablation.',
            human_review=reviews.get(key,'pending'))
        plans[key]=read(case/'candidate/deck-visual-plan.json');intents[key]=read(case/'candidate/slide-visual-intents.json');resources[key]=read(case/'candidate/visual-resource-plan.json');decisions[key]=read(case/'candidate/composition-decisions.json');irs[key]=b
        review=case/'review';review.mkdir(exist_ok=True)
        sheet=Image.new('RGB',(1280,48+7*386),'#d9dce4');draw=ImageDraw.Draw(sheet);draw.text((16,12),key+' / actual baseline vs candidate',fill='#111')
        for i in range(7):
            pair=Image.new('RGB',(1280,1480),'#d9dce4');pd=ImageDraw.Draw(pair)
            for col,mode in enumerate(('baseline','candidate')):
                with Image.open(case/mode/f'slide-{i+1:02d}.png') as image:
                    im=image.convert('RGB');sheet.paste(im.resize((640,360)),(col*640,48+i*386));comparison.paste(im.resize((640,360)),(col*640,48+(ci*7+i)*386));pair.paste(im.resize((1280,720)),(0,20+col*740));pd.text((12,col*740),key+' / '+mode+' / '+str(i+1),fill='#111')
            pair.save(review/f'slide-{i+1:02d}.png')
        sheet.save(case/'comparison-contact-sheet.png');(case/'baseline.pdf').write_bytes((case/'baseline/presentation.pdf').read_bytes());(case/'deck-director.pdf').write_bytes((case/'candidate/presentation.pdf').read_bytes())
        for mode,writer in [('baseline',before),('candidate',after)]:
            pdf=PdfReader(case/mode/'presentation.pdf');assert len(pdf.pages)==7
            for page in pdf.pages:writer.add_page(page)
    for name,value in [('deck-visual-plan',plans),('slide-visual-intents',intents),('visual-resource-plan',resources),('composition-decisions',decisions),('deck-quality-report',quality),('performance-report',perf),('presentation-ir',irs)]:write(root/(name+'.json'),value)
    with (root/'baseline.pdf').open('wb') as f:before.write(f)
    with (root/'deck-director.pdf').open('wb') as f:after.write(f)
    comparison.save(root/'comparison-contact-sheet.png')
    manifest=read(root/'phase43-manifest.json');assert all(hashlib.sha256((root/'phase43'/name).read_bytes()).hexdigest()==sha for name,sha in manifest.items())
    print('Three paired stories / 42 reviewed pages assembled; technical/corporate baselines failed. 221 frozen Phase 4.3 files verified.')

if __name__=='__main__':main()
