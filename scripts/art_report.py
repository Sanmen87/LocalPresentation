"""Typeset the authored audit alongside three static page renders. Offline data only."""
import base64
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

from art_compare import GROUPS,ROOT,load

CSS = """
@page {size: 1800px 960px; margin:0}
* {box-sizing:border-box}
body {margin:0; color:#193853; background:#fff; font:24px/1.36 Arial,sans-serif}
article {width:1800px; height:960px; break-after:page; padding:56px 54px; position:relative}
article:last-of-type {break-after:auto}
header,footer {display:flex; justify-content:space-between; align-items:center}
header {font-weight:bold; font-size:19px; letter-spacing:2px; color:#ac2038}
h1 {font:bold 53px/1.18 'Trebuchet MS',Arial; margin:22px 0 42px}
main {display:grid; grid-template-columns:repeat(3,1fr); gap:24px}
h2 {font-size:21px; margin:0 0 12px}
img {width:100%; display:block}
p {margin:21px 10px 0 0}
footer {position:absolute; left:54px; right:54px; bottom:45px; font-size:19px; border-top:2px solid #dfe5e7; padding-top:17px}
b {color:#ac2038}
"""


def render():
    notes = Path('docs/research/COMPOSITION_AWARE_ART.md').read_text(encoding='utf8')
    pages = [line.strip('|').split('|') for line in notes.splitlines() if line.startswith('|0')]
    assert len(pages)==8
    acceptance = load(ROOT/'acceptance.json')
    doc = ['<!doctype html><html lang="ru"><meta charset="utf-8"><style>'+CSS+'</style><body>']
    for n,(title,*captions) in enumerate(pages,1):
        assert title.startswith(f'{n:02d} ') and len(captions)==3
        doc.append(f'<article><header><span>LOCALPRESENTATION  /  ПОЛЕВОЙ ЖУРНАЛ</span><span>{n:02d}  /  08</span></header>')
        doc.append('<h1>'+escape(title[3:])+'</h1><main>')
        names = ('Gamma  /  Референс','A  /  Исходные иллюстрации','B  /  Локальная генерация')
        for folder,name,note in zip(GROUPS,names,captions,strict=True):
            image = base64.b64encode((ROOT/folder/f'{n}.png').read_bytes()).decode('ascii')
            doc.append(f'<section><h2>{name}</h2><img alt="{name}" src="data:image/png;base64,{image}"><p>{escape(note.strip())}</p></section>')
        control = 'A и B совпадают попиксельно' if n in acceptance['identical'] else 'A и B сохраняют геометрию текста'
        count = acceptance['matched'][n-1]['text_blocks']
        doc.append(f'</main><footer><b>{control}</b><span>Текстовых блоков в IR и PDF  ·  {count}</span></footer></article>')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(viewport=dict(width=1800,height=960))
        page.route('**/*',lambda route:route.abort())
        page.set_content(''.join(doc)+'</body></html>')
        assert page.locator('img').evaluate_all('imgs=>imgs.every(x=>x.complete && x.naturalWidth)')
        assert page.locator('article').evaluate_all("""rows=>rows.every(r=>
           r.querySelector('main').getBoundingClientRect().bottom+10 < r.querySelector('footer').getBoundingClientRect().top)""")
        out = ROOT/'audit.pdf'
        page.pdf(path=str(out),prefer_css_page_size=True,print_background=True)
        browser.close()
    assert len(PdfReader(out).pages)==8


if __name__=='__main__':
    render()
