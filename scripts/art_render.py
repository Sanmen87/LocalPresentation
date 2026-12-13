"""Build the two controlled native decks. Each run owns a new local asset store."""
import argparse
import json
import time
from collections import Counter
from uuid import NAMESPACE_URL, uuid4, uuid5

from sqlalchemy import update

from PIL import Image
from app.composition_context import build_context,digest
from app.core import write_json
from app.composition_qa import overlap
from app.creative_graphics import drawing
from app.declarative_compiler import compile_plan,binding_violations
from app.measured_composition import compose,CompositionFailure
from app.preservation import raster_violations,violations
from art_layout import Journal,layout
from art_plan import ROOT,study
from creative_atlas import (AssetStore,Brief,CanvasContext,ImageMedia,Presentation,Project,Registry,
                            Store,Theme,WIDE,export_pdf,export_png,loaders,page_policy,render_html)


# Descriptions of reviewed pixels, separate from prompts (which can miss counts or details).
ALT = {
    'reference': {
        1:'Красный серверный шкаф на фоне синих контейнеров.',
        2:'Архив с рукописями и переплетёнными тетрадями.',
        5:'Исследовательница работает с документами рядом с компьютером.',
        6:'Две исследовательницы проверяют переносное оборудование в поле.',
    },
    'images': {
        1:'Красная серверная стойка с витком кабеля у основания.',
        2:'Архивные листы перевязаны красным шнуром.',
        5:'Исследовательница подключает кабель к компьютеру рядом с ноутбуком.',
        6:'Два исследователя работают с ноутбуком на горной тропе.',
    },
    'revision': {2:'Синий переплёт с красным шнуром и латунным замком.'},
    'scenery': {6:'Два исследователя с переносным компьютером и красным кабелем в горах.'},
}


def plate(group,n,src,art,store,pid):
    new = group=='generated'
    origin = ('scenery' if art.pages[n-1].plate.scene_only else
              'revision' if n==2 and art.pages[n-1]!=study().pages[n-1] else 'images')
    path = ROOT/origin/f'{n}.png' if new else ROOT/'reference'/f'{n}.jpg'
    data = path.read_bytes()
    cutout = False
    if new:
        log = json.loads(path.with_suffix('.json').read_bytes())
        assert digest(data)==log['sha'] and all(log['params'][k]==v for k,v in art.request(n,WIDE).items())
        cutout = art.pages[n-1].plate.transparent and .03<log['clear']<.94
    else:
        assert digest(data)==src['asset_sha256']
    with store.session.begin() as s:
        info = AssetStore(store).create(s,pid,path.name,(data,'image/png' if new else 'image/jpeg',*Image.open(path).size))
    return dict(asset_id=info['id'],object_fit='contain' if cutout else 'cover',
                alt=ALT[origin if new else 'reference'][n],
                focal_x=87 if not new and art.pages[n-1].intent=='opener' else 50,
                image_prompt=log['params']['prompt'] if new else '',
                image_media=ImageMedia(kind='isolated_object' if cutout else 'rectangular',
                    purpose='transparent_cutout' if cutout else 'illustration',
                    alpha=info.get('alpha'),asset_sha256=info['sha256']))


def persist_fixture(store,deck):
    """Populate only the freshly seeded, private QA store. Never replace a saved deck."""
    pid = str(deck.project_id)
    if store.directory.parent not in {(ROOT/k).resolve() for k in ('matched','generated')}:
        raise ValueError('Not a study store')
    if pid!=str(uuid5(NAMESPACE_URL,'localpresentation/offline-field-notes')):
        raise ValueError('Not the study fixture')
    with store.session.begin() as s:
        row = s.get(Project,pid)
        if row.revision!=1 or row.presentation is not None:
            raise ValueError('Expected empty study fixture')
        result = s.execute(update(Project).where(Project.id==pid,Project.revision==1)
                           .values(presentation=deck.model_dump(mode='json'),revision=2))
        if result.rowcount!=1:
            raise ValueError('Study revision changed')
    store.mirror(pid)
    with store.session() as s:
        assert Presentation.model_validate(s.get(Project,pid).presentation)==deck
    assert Presentation.model_validate_json((store.project_dir(pid)/'presentation.json').read_bytes())==deck


def run(group,revised=False,scenery=False):
    start = time.perf_counter()
    folder = ROOT/group
    folder.mkdir(exist_ok=True)
    owned = folder/('store-'+uuid4().hex[:8])
    store = Store(owned)
    store.migrate()
    pid = str(uuid5(NAMESPACE_URL,'localpresentation/offline-field-notes'))
    source = json.loads((ROOT/'source.json').read_bytes())['pages']
    art = study(revised and group=='generated',scenery and group=='generated')
    write_json(folder/'direction.json',art.model_dump(mode='json'))
    theme = Theme(name='custom',background=art.paper,foreground=art.ink,accent=art.accent,surface=art.wash)
    brief = Brief(name=source[0]['blocks'][0],topic='Reviewed scientific lecture',canvas=WIDE,
                  heading_font=art.fonts[0],body_font=art.fonts[1])
    with store.session.begin() as s:
        s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
    pages,plans = [],[]
    for n,(src,page) in enumerate(zip(source,art.pages,strict=True),1):
        media = plate(group,n,src,art,store,pid) if page.plate else None
        slide,plan = layout(page,src['blocks'],uuid5(NAMESPACE_URL,f'{pid}/page/{n}'),art,media,CanvasContext.resolve(WIDE))
        pages.append(slide)
        plans.append(plan)
    deck = Presentation.model_validate(dict(schema_version='1.20',canvas=WIDE,project_id=pid,
            title=brief.name,theme=theme,slides=pages,generation=dict(study=art.version,arm=group)))
    canvas = CanvasContext.from_presentation(deck)
    policy = page_policy(canvas)
    Registry(store,pid).bind(deck,policy,brief)
    images,fonts = loaders(store,deck)
    (folder/'input.json').write_text(deck.model_dump_json(),encoding='utf8')
    results = []
    failed = []
    for i,plan in enumerate(plans):
        old = deck.slides[i]
        try:
            draft = compile_plan(deck,old,plan)
            if art.pages[i].intent=='sequence':
                slots = {draft.runtime['element_nodes'].get(str(e.id)):e for e in draft.slide.elements}
                for j,(token,width,vector) in enumerate(drawing('fold',3)):
                    e = slots['fold-'+str(j)]
                    e.vector,e.fill,e.stroke_width = vector,getattr(theme,token),width
                    e.alt = 'Three stages / '+str(j+1)
            context = build_context(draft.deck,draft.slide,policy=policy,image_loader=images,font_loader=fonts,position=i)
            page,report = compose(context,Journal(draft,plan,art.pages[i]))
            ids = {e.id for e in old.elements}
            retained = page.model_copy(update={'elements':[e for e in page.elements if e.id in ids]})
            problems = violations(old,retained)+binding_violations(old,page)+raster_violations(page,images)
            for ink in (e for e in page.elements if e.vector):
                if any(overlap(ink,e)>0 for e in page.elements if e.kind in ('image','text','icon')):
                    problems.append('Graphic crosses reading space')
            if problems:
                raise ValueError(problems)
            assert Counter(e.text for e in page.elements if e.kind=='text')==Counter(source[i]['blocks'])
            deck.slides[i] = page
            write_json(folder/f'qa-{i+1}.json',report)
            results.append(dict(n=i+1,seconds=report['seconds'],score=report['score'],
                                sizes=[e.font_size for e in page.elements if e.kind=='text']))
            print(group,results[-1],flush=True)
        except (CompositionFailure,ValueError) as err:
            failed.append(i+1)
            if isinstance(err,CompositionFailure):
                write_json(folder/f'rejected-{i+1}.json',err.report)
                print(i+1,[(v['critical'],v['error']) for v in err.report['candidates']],flush=True)
            else:
                print(i+1,str(err)[:450],flush=True)
    if failed:
        raise ValueError(f'No export. Rejected pages {failed}')
    raw = deck.model_dump_json()
    assert Presentation.model_validate_json(raw)==deck
    persist_fixture(store,deck)
    (folder/'native.json').write_text(raw,encoding='utf8')
    (folder/'deck.html').write_text(render_html(deck,images,fonts),encoding='utf8')
    before = time.perf_counter()
    (folder/'deck.pdf').write_bytes(export_pdf(deck,images,fonts))
    for i in range(len(pages)):
        (folder/f'{i+1}.png').write_bytes(export_png(deck,i,images,fonts,dpi=96))
    write_json(folder/'results.json',dict(pages=results,owned=owned.name,seconds=time.perf_counter()-start,
                                          export_seconds=time.perf_counter()-before))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('groups',nargs='+',choices=['matched','generated'])
    parser.add_argument('--revised',action='store_true')
    parser.add_argument('--scenery',action='store_true')
    args = parser.parse_args()
    for group in args.groups:
        run(group,args.revised,args.scenery)
