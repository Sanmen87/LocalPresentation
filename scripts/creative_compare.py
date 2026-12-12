"""Paired source-bound A–F experiment. F is authored print CSS, never model output."""
import argparse
from pathlib import Path
import json
from app.canvas import CanvasContext
from app.creative_toolkit import render_intent
from app.declarative_compiler import binding_violations
from app.renderers.engine import rendered_page, render_html
from creative_atlas import Presentation, Store, base, bench, loaders, save, export, collect, intents

PAIRS = dict(choice=1, metric=0, lesson=0, offer=0, media=3)


def oracle(deck,images,fonts,key,path):
    """Free art direction over the real renderer DOM with the very same embedded faces."""
    path.mkdir()
    doc = render_html(deck,images,fonts)
    theme = deck.theme
    fg,accent,surface = theme.foreground,theme.accent,theme.surface
    slide = deck.slides[0]
    rules = ['.slide:before,.slide:after{content:"";position:absolute}',
             '.element{line-height:1.13!important;z-index:3!important}']
    def place(e,x,y,w,h,size,extra=''):
        css = f'left:{x}%;top:{y}%;width:{w}%;height:{h}%;font-size:{size}px;'+extra
        rules.append('[data-element-id="'+str(e.id)+'"]{'+css.replace(';','!important;')+'}')
    title = next(e for e in slide.elements if e.role=='title')
    footer = next(e for e in slide.elements if e.role=='footer')
    body = [e for e in slide.elements if e.role=='body']
    place(footer,6,92,12,5,16)
    if key=='choice':
        place(title,6,8,90,25,79)
        for e in slide.elements:
            if not e.group_id:
                continue
            right = e.group_id=='g1'
            x,y = (56,36) if right else (6,54)
            if e.kind=='shape':
                place(e,x-2,y-6,40,37,16,'z-index:1;transform:skewY(-7deg);')
            else:
                heading = e.text_style.role=='card_title'
                place(e,x,y+(0 if heading else 12),35,18,36 if heading else 25)
        rules.append(f'.slide:after{{inset:30% 49% 6%;background:{accent};transform:skewX(-11deg)}}')
    elif key=='metric':
        place(title,4,0,96,61,340,'letter-spacing:-.08em;')
        place(body[0],8,64,76,15,37)
        place(body[1],8,80,74,8,21)
        rules.append(f'.slide:after{{inset:4% 4% 4% 82%;background:repeating-linear-gradient(45deg,{accent} 0 7px,transparent 7px 21px)}}')
    elif key=='offer':
        place(title,6,7,90,28,87)
        for i,e in enumerate(body):
            place(e,7,66+i*8,85,8,26 if not i else 18)
        rules.append(f'.slide:before{{inset:27% -10% 39%;transform:rotate(-7deg);background:repeating-radial-gradient(ellipse at 50% 140%,{accent} 0 10px,{surface} 11px 26px)}}')
    elif key=='lesson':
        place(title,6,6,90,25,108)
        place(body[0],32,72,61,20,33)
        rules.append(f'.slide:before{{inset:28% -8% 35%;background:repeating-conic-gradient(from 25deg at 30% 65%,{accent} 0 1deg,transparent 1deg 4deg);transform:rotate(-4deg)}}')
    else:
        place(title,5,10,43,44,92)
        place(body[0],6,59,38,27,29)
        place(next(e for e in slide.elements if e.kind=='image'),53,4,42,92,16)
        rules.append(f'.slide:before{{inset:0 0 0 45%;background:{fg};clip-path:polygon(35% 0,100% 0,100% 100%,0 100%)}}')
        rules.append(f'.slide:after{{inset:16% 5% 16% 50%;background:{surface};border-radius:50%}}')
    doc = doc.replace('</head>','<style>'+''.join(rules)+'</style></head>')
    (path/'page.html').write_text(doc,encoding='utf8')
    with rendered_page(doc) as page:
        rows = page.locator('[data-kind=text]').evaluate_all("""els=>els.map(e=>{
            const b=e.getBoundingClientRect()
            return [e.dataset.elementId,e.textContent,e.scrollWidth-e.clientWidth,
                    e.scrollHeight-e.clientHeight,b.x,b.y,b.right,b.bottom]})""")
        assert {r[0]:r[1] for r in rows}=={str(e.id):e.text for e in slide.elements if e.kind=='text'}
        assert all(max(r[2:4])<=1 and min(r[4:6])>=0 and r[6]<=deck.width+.1 and r[7]<=deck.height+.1 for r in rows),rows
        canvas = CanvasContext.resolve(deck.canvas)
        width,height = canvas.raster(96)
        page.screenshot(path=str(path/'page.png'),clip=dict(x=0,y=0,width=width,height=height))
        page.pdf(path=str(path/'page.pdf'),prefer_css_page_size=True,print_background=True,tagged=True)
    save(path/'oracle.json',dict(native=False,authored=True,script=False,network=False,text=rows))


def run(atlas,out):
    out.mkdir(parents=True,exist_ok=True)
    store = Store(atlas/'owned-store')
    rows,summary = [],[]
    for key,index in PAIRS.items():
        target = out/key
        target.mkdir(exist_ok=True)
        deck = Presentation.model_validate_json((atlas/key/'source.json').read_bytes())
        images,fonts = loaders(store,deck)
        for mode in ('classic','editorial','rich','declarative','creative','oracle'):
            path = target/mode
            if mode=='creative':
                path = atlas/key/str(index)
            elif mode=='oracle':
                if not (path/'oracle.json').exists():
                    oracle(deck,images,fonts,key,path)
            elif not (path/'page.pdf').exists():
                path.mkdir(exist_ok=True)
                if mode=='declarative':
                    result,report = bench.compose_declarative(deck,images,fonts,path)
                else:
                    result,report = base.compose_deck(deck,mode,images,fonts)
                save(path/'metrics.json',export(path,result,images,fonts,report))
            if mode!='oracle':
                result = Presentation.model_validate_json((path/'native.json').read_bytes())
                assert result.theme==deck.theme and result.canvas==deck.canvas
                assert not binding_violations(deck.slides[0],result.slides[0])
            rows.append((key+' / '+mode,path))
            summary.append(dict(case=key,mode=mode,native=mode!='oracle'))
            print(key,mode,flush=True)
    collect(out,rows,cols=6,width=350,height=345)
    save(out/'results.json',summary)
    ablation = out/'ablation'
    ablation.mkdir(exist_ok=True)
    variants = []
    for key in ('lesson','choice'):
        deck = Presentation.model_validate_json((atlas/key/'source.json').read_bytes())
        images,fonts = loaders(store,deck)
        intent = list(intents(key))[PAIRS[key]]
        for label,mod in [('quiet',dict(treatment='quiet',motif='none')),('type',dict(motif='none')),
                          ('vector',{}),('alternate',dict(motif='lattice'))]:
            path = ablation/key/label
            result,report = render_intent(deck,intent.model_copy(update=mod),images,fonts)
            export(path,result,images,fonts,report)
            variants.append((key+' / '+label,path))
    collect(ablation,variants)
    store.engine.dispose()


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('atlas',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    run(args.atlas,args.output)
