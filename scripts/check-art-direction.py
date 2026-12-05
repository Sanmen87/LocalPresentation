"""Frozen nineteen-slide typography baseline -> native artistic decks/grammar atlas."""
import argparse,base64,importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.schemas import Presentation,ArtisticCompositionSpec
from app.db import Store
from app.fonts import FontStore
from app.design_system import profile_from_deck
from app.art_direction import build,snapshot
from app.art_contracts import GrammarSpec
from app.art_engine import choose
from app.renderers.engine import export_pdf,render_html,rendered_page,inspect_layout
from app.core import write_json

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT/'test-results/art-direction-v1');args=ap.parse_args();root=args.output
    original=Presentation.model_validate_json((root/'baseline/presentation-ir.json').read_text(encoding='utf-8'))
    store=Store(ROOT/'test-results/typography-v2/store');fonts=FontStore(store).loader(str(original.project_id));image=ROOT/'test-results/design-tools-palette-image.jpg'
    loader=lambda _: 'data:image/jpeg;base64,'+base64.b64encode(image.read_bytes()).decode()
    profile=profile_from_deck(original);all_reports={};decks={};failures=[]
    helper=importlib.util.spec_from_file_location('composition_pilot',ROOT/'scripts/check-composition-pilot.py');h=importlib.util.module_from_spec(helper);helper.loader.exec_module(h)
    from app.typography_engine import choose as typography_choose
    from app.schemas import AdaptiveCompositionSpec
    baseline_deck=original.model_copy(deep=True);baseline_reports=[]
    with h.ResourceSample() as baseline_resources:
        for i,slide in enumerate(baseline_deck.slides):
            raw=slide.composition.model_dump(mode='json');raw.update(version='2.1');raw.pop('grammar',None)
            baseline_deck.slides[i],report=typography_choose(baseline_deck,slide,AdaptiveCompositionSpec.model_validate(raw),profile,loader,fonts);baseline_reports.append(report)
    write_json(root/'baseline-performance.json',dict(resources=baseline_resources.report,candidate_seconds=sum(r['seconds'] for r in baseline_reports),llm_calls=0))
    def run(style,indices=None,representations=None):
        deck=original.model_copy(deep=True);art=build(style,profile);snapshot(deck,art)
        if indices is not None:deck.slides=[deck.slides[i].model_copy(deep=True) for i in indices]
        reports=[]
        with h.ResourceSample() as resources:
            for i,s in enumerate(deck.slides):
                raw=s.composition.model_dump(mode='json');raw.update(version='2.2',grammar={'representation':representations[i] if representations else 'auto','icons':[],'icon_purpose':'none'})
                if style=='technical' and s.semantic_kind=='cards':
                    count=len({e.group_id for e in s.elements if e.group_id and e.kind=='text'})
                    raw['grammar'].update(icons=(['lightbulb','target'] if count==2 else ['target','document','check'])[:count],icon_purpose='category')
                spec=ArtisticCompositionSpec.model_validate(raw)
                try:deck.slides[i],r=choose(deck,s,spec,profile,loader,fonts)
                except ValueError as e:
                    write_json(root/f'failure-{style}-{i+1}.json',getattr(e,'report',{}));failures.append(dict(style=style,slide=i+1,error=str(e)));print(json.dumps(failures[-1]),flush=True);continue
                reports.append(r)
                assert {e.id for e in s.elements}<={e.id for e in deck.slides[i].elements}
                assert [e.text for e in s.elements if e.kind=='text']==[e.text for e in deck.slides[i].elements if e.kind=='text']
                print(json.dumps(dict(style=style,slide=i+1,grammar=r['grammar'],seconds=r['seconds'])),flush=True)
        key=style if indices is None else 'atlas-'+(representations[0] if representations else style)
        folder=root/key;folder.mkdir(exist_ok=True)
        write_json(folder/'presentation-ir.json',deck.model_dump(mode='json'));write_json(folder/'composition-report.json',reports)
        write_json(folder/'performance-report.json',dict(resources=resources.report,candidate_seconds=sum(r['seconds'] for r in reports),browser_sessions=sum(r['browser_sessions'] for r in reports),measurement_rounds=sum(r['measurement_rounds'] for r in reports),font_probes=sum(r['font_probes'] for r in reports),llm_calls=0))
        (folder/'presentation.pdf').write_bytes(export_pdf(deck,loader,fonts))
        with rendered_page(render_html(deck,loader,fonts)) as page:
            for i in range(len(deck.slides)):page.locator('.slide').nth(i).screenshot(path=str(folder/f'slide-{i+1:02d}.png'))
        if indices is None:decks[style]=deck
        all_reports[key]=reports
        return deck
    for style in ('corporate','editorial','technical'):run(style)
    assert not failures,failures
    # Same process, same comparison, same thesis; only trusted grammar/style changes.
    atlas=[]
    for grammar in ['connected_cards','numbered_steps','horizontal_timeline','vertical_timeline']:
        d=run('educational',[13],[grammar]);atlas.append(d.slides[0])
    for grammar in ['paired_cards','open_columns']:
        d=run('corporate',[11],[grammar]);atlas.append(d.slides[0])
    for style in ('corporate','editorial','technical','minimal'):
        d=run(style,[9]);atlas.append(d.slides[0])
    # IDs must stay unique in each individual deck; atlas reuses scenes intentionally.
    from uuid import uuid4
    for s in atlas:s.id=uuid4()
    atlas_deck=original.model_copy(update={'slides':atlas});(root/'visual-grammar-atlas.pdf').write_bytes(export_pdf(atlas_deck,loader,fonts))
    from pypdf import PdfReader,PdfWriter
    writer=PdfWriter()
    for style in ('corporate','editorial','technical'):
        for page in PdfReader(root/style/'presentation.pdf').pages:writer.add_page(page)
    with (root/'style-comparison.pdf').open('wb') as stream:writer.write(stream)
    chosen=decks['technical'];write_json(root/'presentation-ir.json',chosen.model_dump(mode='json'));write_json(root/'art-direction-profile.json',json.loads(chosen.generation['art_direction_profile']))
    (root/'art-direction.pdf').write_bytes(export_pdf(chosen,loader,fonts))
    write_json(root/'visual-grammar-decisions.json',all_reports)
    write_json(root/'performance-report.json',dict(baseline=json.loads((root/'baseline-performance.json').read_text()),**{k:json.loads((root/k/'performance-report.json').read_text()) for k in ('corporate','editorial','technical')}))
    write_json(root/'quality-report.json',dict(slides=19,text_identical=True,all_original_ids_preserved=True,overflows=inspect_layout(chosen,loader,fonts),failures=failures,individual_review='pending'))
    from PIL import Image,ImageDraw
    sheet=Image.new('RGB',(1280,48+19*386),'#d9dce4');draw=ImageDraw.Draw(sheet);draw.text((16,12),'Typography v2 / Art direction technical',fill='#111')
    for i in range(19):
        for c,folder in enumerate(('baseline','technical')):
            with Image.open(root/folder/f'slide-{i+1:02d}.png') as im:sheet.paste(im.convert('RGB').resize((640,360)),(640*c,48+i*386))
    sheet.save(root/'comparison-contact-sheet.png');print(json.dumps(dict(completed=True,slides=19,atlas=len(atlas))))

if __name__=='__main__':main()
