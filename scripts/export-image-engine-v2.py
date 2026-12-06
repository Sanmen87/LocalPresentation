"""Offline export of owned QA checkpoints. No application server/model scheduler.

This can run while the web backend stays available. It reads only the separate
QA SQLite database and renders native IR through the normal Chromium exporter.
"""
import base64,hashlib,io,json,sys
from pathlib import Path
from PIL import Image,ImageDraw
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.db import Store,Run,ImageTask
from app.schemas import Presentation,ArtisticCompositionSpec
from app.assets import AssetStore
from app.fonts import FontStore
from app.design_system import DesignProfile
from app.asset_contracts import parse_plan
from app.asset_orchestration import apply_results
from app.art_engine import choose
from app.renderers.engine import export_pdf,export_png,render_html
from app.core import write_json

def main():
    out=ROOT/'test-results/image-engine-v2';state=json.loads((out/'state.json').read_text());pid=state['deck']['project_id'];rid=state['deck']['run_id']
    store=Store(ROOT/'.cache/image-engine-v2-qa/data')
    with store.session() as session:run=session.get(Run,rid);a=dict(run.artifacts);status=run.status;error=run.error
    assert a.get('qa') and a.get('render'),'Final measured QA and render checkpoints required; do not export an incomplete draft'
    deck=Presentation.model_validate(a['compose']);source=json.loads((out/'approved-storyboard.json').read_text())
    assert len(deck.slides)==len(source['slides'])==12
    loader=AssetStore(store).loader(pid);fonts=FontStore(store).loader(pid)
    for slide,approved in zip(deck.slides,source['slides']):
        text='\n'.join(e.text for e in slide.elements if e.kind=='text');assert approved['title'] in text and all(b in text for b in approved['bullets'])
    reports=a['composition_report'];assert all(r['candidate_count']<=6 and r['measurement_rounds']<=2 for r in reports)
    assert all(r['score']==max(c['score'] for c in r['candidates'] if c['valid']) for r in reports)
    for name,value in [('presentation-ir',deck.model_dump(mode='json')),('semantic-scenes',a['visual']),('asset-plan',a['asset_plan']),('composition-reports',reports),('performance-report',a['asset_performance']),('qa-report',a['qa']),('deck-visual-plan',a['deck_visual'])]:write_json(out/(name+'.json'),value)
    (out/'presentation.html').write_text(render_html(deck,loader,fonts),encoding='utf-8')
    pdf=export_pdf(deck,loader,fonts);(out/'presentation.pdf').write_bytes(pdf)
    pages=PdfReader(io.BytesIO(pdf)).pages;assert len(pages)==12
    for page,approved in zip(pages,source['slides']):
        text=''.join(page.extract_text().split());assert ''.join(approved['title'].split()) in text and all(''.join(b.split()) in text for b in approved['bullets'])
    sheet=Image.new('RGB',(1280,6*400),'#d9dce4');draw=ImageDraw.Draw(sheet)
    for i,slide in enumerate(deck.slides):
        raw=export_png(deck,i,loader,fonts);(out/f'slide-{i+1:02}.png').write_bytes(raw)
        with Image.open(io.BytesIO(raw)) as im:thumb=im.convert('RGB').resize((640,360))
        sheet.paste(thumb,(i%2*640,i//2*400+30));draw.text((i%2*640+12,i//2*400+8),str(i+1),fill='#111')
    sheet.save(out/'contact-sheet.png')
    assets=out/'assets';assets.mkdir(exist_ok=True);originals=out/'original-images';originals.mkdir(exist_ok=True);prompts=[]
    for slide in deck.slides:
        for e in slide.elements:
            if e.kind!='image' or not e.asset_id:continue
            data,asset=AssetStore(store).get(pid,str(e.asset_id));(assets/(str(e.asset_id)+'.png')).write_bytes(data);prompts.append(e.image_generation.model_dump(mode='json'))
            directory=store.project_dir(pid)/'image-tasks'/str(e.image_generation.job_id)
            for path in directory.glob('variant-*.original.*'):(originals/(str(e.image_generation.job_id)+'-'+path.name)).write_bytes(path.read_bytes())
            for path in directory.glob('variant-*.workflow.json'):(originals/(str(e.image_generation.job_id)+'-'+path.name)).write_bytes(path.read_bytes())
    write_json(out/'effective-prompts.json',prompts)
    # Same frozen Gemma scenes, physical fonts, pixels and canonical prompts.
    # Only the spatial treatment of alpha differs; no extra inference occurs.
    class Images:
        def get(self,jobid):
            with store.session() as session:return session.get(ImageTask,jobid)
    class Data:
        images=Images()
    data=Data();data.store=store
    draft=apply_results(data,Presentation.model_validate(a['preliminary_compose']),parse_plan(a['asset_plan']))
    position=next(i for i,s in enumerate(draft.slides) if any(e.image_media and e.image_media.kind=='isolated_object' for e in s.elements))
    baseline=draft.slides[position].model_copy(deep=True)
    for e in baseline.elements:
        if e.image_media and e.image_media.kind=='isolated_object':e.image_media.kind='rectangular'
    spec=ArtisticCompositionSpec.model_validate(a['composition'][position]);profile=DesignProfile.model_validate(a['design_profile'])
    rectangle,rectangle_report=choose(draft,baseline,spec,profile,loader,fonts)
    alpha,alpha_report=choose(draft,draft.slides[position],spec,profile,loader,fonts)
    pair=Image.new('RGB',(2560,760),'#d9dce4');d=ImageDraw.Draw(pair)
    for col,(label,s,r) in enumerate([('Rectangular occupancy',rectangle,rectangle_report),('Actual alpha occupancy',alpha,alpha_report)]):
        sample=draft.model_copy(update={'slides':[s]});raw=export_png(sample,0,loader,fonts);(out/('alpha-comparison-'+str(col)+'.png')).write_bytes(raw)
        pair.paste(Image.open(io.BytesIO(raw)).convert('RGB'),(col*1280,40));d.text((col*1280+12,12),label,fill='#111')
    pair.save(out/'alpha-comparison.png')
    from app.alpha_geometry import world_mask
    geometry=[]
    for label,s in [('rectangle',rectangle),('alpha',alpha)]:
        e=next(e for e in s.elements if e.kind=='image' and e.asset_id)
        mask=world_mask(e,loader);geometry.append(dict(mode=label,visible_pixels=mask.histogram()[255],visible_bbox=mask.getbbox(),frame=[e.x,e.y,e.width,e.height]))
    write_json(out/'alpha-comparison-report.json',dict(same_pixels_and_text=True,rectangle=rectangle_report,alpha=alpha_report,geometry=geometry,claim='Spatial/pixel evidence; no claim that a single sampled image perfectly obeys its prompt'))
    write_json(out/'export-verification.json',dict(source_run_status=status,source_run_error=error,publication_recovered=bool(a.get('publication_recovery')),original_publication_error=a.get('publication_recovery',{}).get('original_error'),exported_final_qa_render_checkpoint=True,source_text_verbatim=True,pdf_pages=12,selected_best_valid_candidates=True,images=len(prompts),alpha_images=sum(p.get('alpha',{}).get('transparent_pixels',0)>0 for p in prompts if p.get('alpha')),
        note='The source QA run reached final QA/render; its Windows mirror publication error and guarded recovery are retained separately. Export reads the authoritative final checkpoint without another backend/model.'))
    print('Exported 12 actual Gemma/Qwen slides, PDF, contact sheet and same-pixel alpha comparison; source run publication failure is reported explicitly.')

if __name__=='__main__':main()
