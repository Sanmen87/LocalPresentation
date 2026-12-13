"""Audit rendered evidence, including model selections and the saved PDF text."""
import argparse
import json
from pathlib import Path
from pypdf import PdfReader
from PIL import Image
from app.adaptive_director import Decision,options,rhythm
from app.composition_context import canonical,digest
from app.core import write_json
from app.schemas import Presentation
from adaptive_study import PAIR,fixture,OUT


def read(path):
    return json.loads(path.read_bytes())


def compact(text):
    return ''.join(text.split())


def verify_deck(folder,outline):
    deck=Presentation.model_validate_json((folder/'deck.json').read_bytes())
    pdf=PdfReader(folder/'deck.pdf')
    report=read(folder/'report.json')
    assert not report['overflow']
    assert read(folder/'approved.json')==outline.model_dump(mode='json')
    for i,(slide,src,page) in enumerate(zip(deck.slides,outline.slides,pdf.pages,strict=True),1):
        png=folder/f'{i}.png'
        with Image.open(png) as bitmap:
            assert bitmap.size==(deck.width,deck.height)
            bitmap.verify()
        text=compact(page.extract_text())
        lines=[line for e in slide.elements if e.kind=='text' for line in e.text.splitlines()]
        for line in [src.title,*src.bullets]:
            assert lines.count(line)==1 and compact(line) in text,(folder,i,line,text)
        assert slide.notes==src.notes
        if report['reports']:
            result=report['reports'][i-1]
            assert result['measurement_rounds']<=2 and not result['fallback']
            assert any(r['valid'] and not r['critical'] for r in result['candidates'])
            if result['actual']['role']=='process':
                assert len([e for e in slide.elements if e.kind=='connector'])==len(src.bullets)-1
    return dict(pages=len(pdf.pages),seconds=report['total_seconds'],compose_seconds=report['compose_seconds'],
                assets=[e.image_media.asset_sha256 for s in deck.slides for e in s.elements if e.kind=='image'],
                pdf_sha=digest((folder/'deck.pdf').read_bytes()))


def audit():
    results={}
    for name,i in PAIR.items():
        p,b,o=fixture(name,i)
        state=read(OUT/(name+'-plan.json'))
        assert state['signature']==digest(canonical([p.spec.model_dump(mode='json'),b.model_dump(mode='json'),o.model_dump(mode='json')]))
        # One genuine section per five-page fixture. Check order, raw wire answer and post-policy decisions.
        section,=state['sections']
        assert json.loads(state['raw'][-1])==section['response']
        ds=[]
        for j,(items,pick) in enumerate(zip(section['menus'],section['response']['picks'],strict=True)):
            menu=[Decision.model_validate(r) for r in items]
            assert menu==options(p.spec.professional,b,o,j)[:8]
            ds.append(rhythm(p.spec.professional,menu,pick,ds))
        assert [d.model_dump() for d in ds]==state['choices']
        c=OUT/(name+'-C')
        assert [r['actual'] for r in read(c/'report.json')['reports']]==state['choices']
        results[name]={k:verify_deck(OUT/(name+'-'+k),o) for k in 'ABCD'}
        assert results[name]['A']['assets']==results[name]['B']['assets']==results[name]['C']['assets']
        assert results[name]['C']==results[name]['D']
        reviews=read(OUT/(name+'-D')/'review.json')
        assert len(reviews)==len(o.slides)
        for j,item in enumerate(reviews,1):
            saved=read(OUT/'vision'/f'{name}-C-{j}.json')
            assert saved['image_sha']==digest((c/f'{j}.png').read_bytes())
            assert read(OUT/'vision'/saved['review'])==item and item.get('raw') and item.get('answer')
        results[name]['vision_seconds']=sum(r['seconds'] for r in reviews)
        results[name]['prompt_tokens']=sum(r['prompt_tokens'] for r in state['usage'])
    for folder in OUT.glob('atlas-*'):
        if folder.is_dir():
            results[folder.name]=verify_deck(folder,fixture('business',2)[2])
    for key,folder in [('qwen','technical-fresh'),('qwen-v2','technical-revised'),('qwen-v3','technical-count')]:
        if not (OUT/key/'4.png').exists():
            continue
        row=read(OUT/key/'4.json')
        measurements=row['measurements']
        res=verify_deck(OUT/folder,fixture('technical',0)[2])
        assert res['assets']==[row['sha']]==[digest((OUT/key/'4.png').read_bytes())]
        assert row['params']['prompt']==read(OUT/folder/'report.json')['plans'][3]['media']['prompt']
        assert read(OUT/key/'lease.json')[-1]['unload_verified']
        res.update(image_seconds=row['seconds'],min_free_ram=min(t['ram_free'] for t in measurements),
            max_reported_xpu_used=max(t['gpu']['vram_total']-t['gpu']['vram_free'] for t in measurements),
            max_torch_vram_total=max(t['gpu']['torch_vram_total'] for t in measurements))
        results[folder]=res
    write_json(OUT/'verified.json',results)
    print('Verified selections, approved text, PDFs, native structure, matching controls and Vision inputs')


def publish_sheets():
    from PIL import Image
    rows=[]
    for key in ('field-notes','phase','north','atelier','press'):
        for variant in ('default','inverse'):
            p=OUT/'accept'/key/variant
            data=read(p/'qa.json')
            assert data['duplicate_render'] and all(not row['fallback'] for row in data['reports'])
            assert len(PdfReader(p/'preview.pdf').pages)==9
            rows.append(Image.open(p/'atlas.png').convert('RGB'))
    rows[0].save(OUT/'components.pdf',save_all=True,append_images=rows[1:],quality=96)
    comparisons=[Image.open(OUT/(k+'.png')).convert('RGB') for k in (*PAIR,'media','atlas','mono')]
    comparisons[0].save(OUT/'comparison.pdf',save_all=True,append_images=comparisons[1:],quality=96)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--sheets',action='store_true')
    args=parser.parse_args()
    audit()
    if args.sheets:
        publish_sheets()
