"""Offline static HTML/CSS design oracle; no JS, network, local-file URLs or native claim."""
from pathlib import Path
import argparse,html,json,sys
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.db import Store
from app.assets import AssetStore
from app.typography_fonts import FontStore
from app.schemas import Presentation
from app.canvas import CanvasContext


def oracle_html(deck,slide,images,fonts):
    canvas=CanvasContext.from_presentation(deck);w,h=canvas.width,canvas.height
    title=next(e for e in slide.elements if e.kind=='text' and e.role=='title');footer=[e for e in slide.elements if e.kind=='text' and e.role=='footer']
    loose=[e for e in slide.elements if e.kind=='text' and e.role not in ('title','footer') and not e.group_id]
    groups={gid:[e for e in slide.elements if e.group_id==gid] for gid in dict.fromkeys(e.group_id for e in slide.elements if e.group_id)}
    image=next((e for e in slide.elements if e.kind=='image'),None);font_ids={str(e.font_asset_id) for e in slide.elements if e.kind=='text' and e.font_asset_id}
    faces=''.join("@font-face{font-family:'f"+identity+"';src:url('"+fonts(identity)+"') format('woff2');font-weight:100 900;}" for identity in font_ids)
    title_font='f'+str(title.font_asset_id);body_element=loose[0] if loose else next(e for members in groups.values() for e in members if e.kind=='text')
    body_font='f'+str(body_element.font_asset_id);esc=lambda text:html.escape(text).replace('\n','<br>')
    def texts(members):return ''.join('<div class="group-text '+('group-title' if e.weight>=600 else '')+'">'+esc(e.text)+'</div>' for e in members if e.kind=='text')
    copy=''.join('<p>'+esc(e.text)+'</p>' for e in loose);foot=''.join('<span>'+esc(e.text)+'</span>' for e in footer)
    if image:
        media=f"<div class='media'><div class='orb'></div><img src='{images(str(image.asset_id))}'></div>"
        content=f"<div class='eyebrow'>INDEPENDENT DESIGN ORACLE</div><h1>{esc(title.text)}</h1><div class='rule'></div><div class='copy'>{copy}</div>{media}<footer>{foot}</footer>"
        css=f"""body{{background:{deck.theme.background}}}h1{{position:absolute;left:8%;top:9%;width:78%;font:700 {72 if canvas.portrait else 64}px/1.02 '{title_font}';letter-spacing:-2px;z-index:2}}.eyebrow{{position:absolute;left:8%;top:5%;font:600 13px '{body_font}';letter-spacing:2px;color:{deck.theme.accent}}}.rule{{position:absolute;left:8%;top:34%;width:16%;height:7px;background:{deck.theme.accent}}}.copy{{position:absolute;left:8%;top:39%;width:42%;font:400 16px/1.55 '{body_font}';z-index:3}}.copy p{{margin:0 0 18px}}.media{{position:absolute;right:4%;bottom:6%;width:{82 if canvas.portrait else 48}%;height:{42 if canvas.portrait else 88}%;background:linear-gradient(145deg,{deck.theme.surface},{deck.theme.background});border-radius:34px;display:flex;align-items:center;justify-content:center;overflow:hidden}}.media img{{width:88%;height:88%;object-fit:contain;z-index:2}}.orb{{position:absolute;width:65%;height:65%;border:2px solid {deck.theme.accent};border-radius:50%;opacity:.32}}footer{{position:absolute;left:8%;bottom:3%;font:13px '{body_font}';color:{deck.theme.accent}}}"""
        if not canvas.portrait:css+=f"""h1{{width:44%;top:14%;font-size:58px}}.rule{{top:43%}}.copy{{top:49%;width:37%}}.media{{right:3%;top:6%;bottom:6%}}"""
    else:
        cards=''.join(f"<div class='card card-{i}'><div class='index'>0{i+1}</div>{texts(members)}</div>" for i,members in enumerate(groups.values()))
        content=f"<div class='eyebrow'>INDEPENDENT DESIGN ORACLE</div><h1>{esc(title.text)}</h1><div class='copy'>{copy}</div><div class='diagram'>{cards}</div><footer>{foot}</footer>"
        css=f"""body{{background:{deck.theme.background}}}.eyebrow{{position:absolute;left:6%;top:5%;font:600 12px '{body_font}';letter-spacing:2px;color:{deck.theme.accent}}}h1{{position:absolute;left:6%;top:9%;width:70%;font:700 {54 if canvas.physical else 60}px/1.05 '{title_font}';letter-spacing:-1.5px}}.copy{{position:absolute;left:6%;top:24%;width:60%;font:400 14px/1.5 '{body_font}'}}.copy p{{margin:0 0 9px}}.diagram{{position:absolute;inset:0}}.card{{position:absolute;width:26%;min-height:24%;padding:26px;background:{deck.theme.surface};border-top:6px solid {deck.theme.accent};border-radius:18px;font:400 15px/1.4 '{body_font}';box-shadow:0 16px 40px #20292412}}.card:after{{content:'→';position:absolute;right:-18%;top:45%;font:700 34px '{body_font}';color:{deck.theme.accent}}}.card:last-child:after{{content:''}}.card-0{{left:6%;top:48%}}.card-1{{left:37%;top:57%}}.card-2{{left:68%;top:45%}}.index{{font:700 38px '{title_font}';color:{deck.theme.accent};margin-bottom:16px}}.group-title{{font-weight:700;font-size:20px;margin-bottom:10px}}footer{{position:absolute;left:6%;bottom:3%;font:13px '{body_font}'}}"""
        if not groups:css+=f""".copy{{top:38%;width:72%;font-size:18px;line-height:1.65}}"""
    return f"""<!doctype html><html><head><meta charset='utf-8'><meta http-equiv='Content-Security-Policy' content="default-src 'none';img-src data:;font-src data:;style-src 'unsafe-inline'"><style>{faces}*{{box-sizing:border-box}}html,body{{margin:0;width:{w}px;height:{h}px;overflow:hidden}}body{{position:relative;color:{deck.theme.foreground}}}{css}</style></head><body>{content}</body></html>"""


def sheet(target,modes):
    paths=[(mode,target/('oracle.png' if mode=='oracle' else f'{mode}-page-01.png')) for mode in modes];w,h=330,470
    result=Image.new('RGB',(w*len(paths),h),'#DDE1E5');draw=ImageDraw.Draw(result)
    for i,(mode,path) in enumerate(paths):
        draw.text((i*w+10,8),mode,fill='#17221C')
        if path.exists():
            image=Image.open(path).convert('RGB');image.thumbnail((w-20,h-40));result.paste(image,(i*w+(w-image.width)//2,30))
    result.save(target/'comparison-with-oracle.png')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--benchmark',type=Path,required=True);args=parser.parse_args();store=Store(args.benchmark/'owned-store')
    from playwright.sync_api import sync_playwright
    reports=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for case in ('a4-cover','a4-diagram','landscape-media'):
            target=args.benchmark/case;deck=Presentation.model_validate(json.loads((target/'source-ir.json').read_text(encoding='utf-8')));slide=deck.slides[0];pid=str(deck.project_id)
            images=AssetStore(store).loader(pid);fonts=FontStore(store).loader(pid);document=oracle_html(deck,slide,images,fonts)
            assert '<script' not in document.lower() and 'http://' not in document and 'https://' not in document and 'file://' not in document
            (target/'oracle.html').write_text(document,encoding='utf-8');canvas=CanvasContext.from_presentation(deck)
            context=browser.new_context(viewport={'width':round(canvas.width),'height':round(canvas.height)},java_script_enabled=False,offline=True)
            page=context.new_page();page.set_content(document,wait_until='load');page.screenshot(path=str(target/'oracle.png'),full_page=False);context.close()
            sheet(target,['classic','editorial','rich','declarative','oracle'])
            report={'case':case,'native_ir':False,'javascript':False,'network':False,'local_file_access':False,'resources':'inline verified data URIs only','editable_native_claim':False}
            (target/'oracle-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');reports.append(report)
        browser.close()
    store.engine.dispose();(args.benchmark/'oracle-summary.json').write_text(json.dumps(reports,indent=2),encoding='utf-8')


if __name__=='__main__':main()
