"""Offline replay of the controlled experiment with optional live Vision review."""
import asyncio
import base64
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path
from uuid import UUID
from PIL import Image,ImageDraw
from app.adaptive import prepare,bind,page,finish
from app.adaptive_director import Decision,authored
from app.alpha_geometry import analyze
from app.catalog import catalog_rows
from app.core import write_json
from app.renderers.engine import export_pdf,rendered_page,render_html,inspect_layout
from app.schemas import TemplateSpec,AppliedTemplate,ImageMedia,Presentation
from app.templates import compose_template
from adaptive_study import OUT,PAIR,fixture

KEYS=['research_evidence','neural_spectrum','strategy_route','atelier_space','brand_accent']


def assign(deck,fresh=False):
    src=OUT/'qwen-v3/4.png' if fresh else OUT/'control.png'
    data=src.read_bytes()
    sha=hashlib.sha256(data).hexdigest()
    assert sha==json.loads(src.with_suffix('.json').read_bytes())['sha']
    image,=[e for s in deck.slides for e in s.elements if e.kind=='image']
    image.asset_id=UUID(sha[:32])
    image.image_media=ImageMedia(kind='rectangular',purpose='illustration',alpha=analyze(data),asset_sha256=sha)
    uri='data:image/png;base64,'+base64.b64encode(data).decode()
    return lambda key:uri


def render(name,index,group,folder):
    start=time.perf_counter()
    folder.mkdir(exist_ok=True,parents=True)
    package,b,o=fixture(name,index)
    images=fonts=None
    reports=[]
    plans=[]
    if group=='A':
        spec=TemplateSpec.model_validate(next(r['spec'] for r in catalog_rows() if r['builtin_key']==KEYS[index]))
        applied=AppliedTemplate(template_id=b.template_id,name=KEYS[index],spec=spec)
        deck=compose_template(str(b.template_id),b,o,'manual','baseline',applied)
        if b.include_images:
            images=assign(deck)
    else:
        ds=authored(package.spec,b,o) if group=='B' else [Decision.model_validate(r)
                for r in json.loads((OUT/(name+'-plan.json')).read_bytes())['choices']]
        deck,spec,plans=prepare(b.template_id,b,o,package.spec,ds)
        fonts=bind(deck,spec,b)
        if b.include_images:
            images=assign(deck,group=='fresh')
        slides=[]
        for i,d in enumerate(ds):
            s,r=page(deck,spec,b,o,i,d,images,fonts)
            reports.append(r)
            slides.append(s)
        deck=finish(deck,slides,reports)
    elapsed=time.perf_counter()-start
    raw=deck.model_dump_json()
    deck=Presentation.model_validate_json(raw)
    assert Presentation.model_validate_json(deck.model_dump_json())==deck
    for s,item in zip(deck.slides,o.slides,strict=True):
        lines=[line for e in s.elements if e.kind=='text' for line in e.text.splitlines()]
        assert all(t in lines for t in (item.title,*item.bullets)) and item.notes==s.notes
    (folder/'deck.json').write_text(deck.model_dump_json(),encoding='utf8')
    (folder/'approved.json').write_text(o.model_dump_json(),encoding='utf8')
    errors=inspect_layout(deck,images,fonts)
    (folder/'deck.pdf').write_bytes(export_pdf(deck,images,fonts))
    with rendered_page(render_html(deck,images,fonts)) as browser:
        for i in range(len(deck.slides)):
            browser.locator('.slide').nth(i).screenshot(path=str(folder/f'{i+1}.png'))
    write_json(folder/'report.json',dict(compose_seconds=elapsed,total_seconds=time.perf_counter()-start,
        plans=plans,reports=reports,overflow=errors))
    print(folder,round(elapsed,2),errors,[r['fallback'] for r in reports if r['fallback']],flush=True)


def sheet(files,path,width=410,gray=False):
    height=round(width*9/16)
    labels=list(files)
    sheet=Image.new('RGB',(len(labels)*(width+8)+8,5*(height+8)+30),'#d8d8db')
    draw=ImageDraw.Draw(sheet)
    for x,label in enumerate(labels):
        draw.text((8+x*(width+8),6),label,fill='black')
        for i in range(5):
            src=Image.open(files[label]/f'{i+1}.png').convert('RGB').resize((width,height),Image.Resampling.LANCZOS)
            sheet.paste(src,(8+x*(width+8),30+i*(height+8)))
    (sheet.convert('L') if gray else sheet).save(path)


def study():
    for name,i in PAIR.items():
        columns={}
        for g in 'ABC':
            folder=OUT/(name+'-'+g)
            if '--refresh' in sys.argv or not (folder/'report.json').exists():
                render(name,i,g,folder)
            columns[g+dict(A=' / Legacy',B=' / Professional',C=' / Gemma')[g]]=folder
        sheet(columns,OUT/(name+'.png'))
    atlas={}
    for i,k in enumerate(KEYS):
        folder=OUT/('business-B' if i==2 else 'atlas-'+k)
        if (i!=2 and '--refresh' in sys.argv) or not (folder/'report.json').exists():
            render('business',i,'B',folder)
        atlas[k]=folder
    sheet(atlas,OUT/'atlas.png',320)
    sheet(atlas,OUT/'mono.png',320,True)
    pages=[Image.open(OUT/(k+'.png')).convert('RGB') for k in (*PAIR,'atlas','mono')]
    pages[0].save(OUT/'comparison.pdf',save_all=True,append_images=pages[1:],quality=96)


def vision():
    import art_vision
    art_vision.ROOT=OUT
    asyncio.run(art_vision.run([name+'-C' for name in PAIR],5))
    for name in PAIR:
        source=OUT/(name+'-C')
        target=OUT/(name+'-D')
        shutil.copytree(source,target,dirs_exist_ok=True)
        reviews=[]
        for n in range(1,6):
            row=json.loads((OUT/'vision'/f'{name}-C-{n}.json').read_bytes())
            assert row['image_sha']==hashlib.sha256((source/f'{n}.png').read_bytes()).hexdigest()
            reviews.append(json.loads((OUT/'vision'/row['review']).read_bytes()))
        write_json(target/'review.json',reviews)


def qwen(runtime):
    from art_images import generate
    folder=OUT/'qwen-v3'
    folder.mkdir(exist_ok=True)
    p,b,o=fixture('technical',0)
    ds=[Decision.model_validate(r) for r in json.loads((OUT/'technical-plan.json').read_bytes())['choices']]
    media=prepare(b.template_id,b,o,p.spec,ds)[2][3]['media']
    write_json(folder/'plan.json',media)
    request=dict(provider_id='qwen-image21-turbo',prompt=media['prompt'],height=800,
                 width=round(800*media['aspect']/32)*32,seed=461306,research_acknowledged=True)
    asyncio.run(generate(runtime,folder,[(4,request)]))
    render('technical',0,'fresh',OUT/'technical-count')
    series={'Gemma / control':OUT/'technical-C','Qwen / first':OUT/'technical-fresh',
            'Qwen / revised':OUT/'technical-revised','Qwen / explicit count':OUT/'technical-count'}
    sheet({k:v for k,v in series.items() if (v/'report.json').exists()},OUT/'media.png')


if __name__=='__main__':
    if '--vision' in sys.argv:
        vision()
    elif '--qwen-research' in sys.argv:
        qwen(Path(sys.argv[-1]))
    else:
        study()
