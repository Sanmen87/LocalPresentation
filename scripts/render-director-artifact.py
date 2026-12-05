"""Re-render archived native IR and verified local QA fonts, without DB/model calls."""
import argparse,base64,hashlib,json,sys
from pathlib import Path
from uuid import UUID
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.schemas import Presentation
from app.renderers.engine import render_html,rendered_page,inspect_layout

def main():
    ap=argparse.ArgumentParser();ap.add_argument('folder',type=Path);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    deck=Presentation.model_validate_json((args.folder/'presentation-ir.json').read_text(encoding='utf-8'));meta=json.loads((args.folder/'physical-fonts.json').read_text(encoding='utf-8'))
    def fonts(fid):
        fid=str(UUID(str(fid)));raw=(args.folder/'fonts'/(fid+'.woff2')).read_bytes();assert hashlib.sha256(raw).hexdigest()==meta[fid]['sha256']
        return 'data:font/woff2;base64,'+base64.b64encode(raw).decode()
    manifest=json.loads((args.folder/'asset-manifest.json').read_text(encoding='utf-8')) if (args.folder/'asset-manifest.json').exists() else []
    def images(aid):
        aid=str(UUID(str(aid)));entry=next(v for v in manifest if v['asset_id']==aid)
        path=(args.folder/entry['path']).resolve()
        if not path.is_relative_to((args.folder/'assets').resolve()) or path.suffix not in ('.png','.jpg'):raise ValueError('Invalid archived raster path')
        raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==entry['sha256']
        return 'data:image/'+('png' if path.suffix=='.png' else 'jpeg')+';base64,'+base64.b64encode(raw).decode()
    args.output.mkdir(exist_ok=True,parents=True);html=render_html(deck,image_loader=images,font_loader=fonts)
    if deck.generation.get('qa_baseline_status')=='FAILED_UNPUBLISHED_NATIVE_DRAFT':
        html=html.replace('</head>','<style>.slide::after {content:"UNPUBLISHED BASELINE: LAYOUT FAILED";position:absolute;right:24px;top:12px;font:12px sans-serif;color:#EDF3F5;background:#14212B;padding:2px;z-index:99;}</style></head>')
    with rendered_page(html) as page:
        for i in range(len(deck.slides)):page.locator('.slide').nth(i).screenshot(path=str(args.output/f'slide-{i+1:02d}.png'))
        page.pdf(path=str(args.output/'presentation.pdf'),print_background=True,prefer_css_page_size=True,tagged=True)
    (args.output/'text-overflow.json').write_text(json.dumps(inspect_layout(deck,image_loader=images,font_loader=fonts),indent=2),encoding='utf-8')
    print('Archived IR/fonts rendered without model, database or external assets')

if __name__=='__main__':main()
