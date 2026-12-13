"""Exercise authored placements against owned PNGs with real alpha. No provider calls."""
import argparse
import base64
import json
from uuid import UUID,uuid5,NAMESPACE_URL
from pathlib import Path
from PIL import Image,ImageDraw
from pypdf import PdfWriter
from app.adaptive import prepare,bind,page,finish
from app.adaptive_director import authored
from app.alpha_geometry import analyze
from app.core import write_json
from app.composition_context import digest
from app.template_packages import TemplatePackage
from app.schemas import Brief,Outline,ImageMedia
from app.renderers.engine import export_png,export_pdf,inspect_layout
from adaptive_study import OUT,collection


def run(root):
    folder=OUT/'placements'
    folder.mkdir(exist_ok=True,parents=True)
    pixels={}
    for n in (1,5):
        png=(root/f'{n}.png').read_bytes()
        meta=json.loads((root/f'{n}.json').read_bytes())
        assert digest(png)==meta['sha']
        alpha=analyze(png)
        if n==1:
            assert alpha['transparent_pixels']>0 and 0<alpha['visible_fraction']<.5
        else:
            assert alpha['transparent_pixels']==0 and alpha['visible_fraction']==1
        pixels[n]=(png,alpha)
        (folder/f'asset-{n}.png').write_bytes(png)
        write_json(folder/f'asset-{n}.json',dict(sha=meta['sha'],params=meta['params'],alpha=alpha))
    data=collection()
    index={'editorial':0,'edge':2,'framed':3,'layered':1,'transparent':4,'integrated':0,'bleed':2,'collage':3,'scene':1}
    out=Image.new('RGB',(1410,876),'#e7e8eb')
    draw=ImageDraw.Draw(out)
    pdf=PdfWriter()
    for j,(mode,k) in enumerate(index.items()):
        raw=data[k].model_dump(mode='json')
        recipe=next(r for r in raw['spec']['professional']['recipes'] if r['role']=='media')
        recipe.update(placement=mode,motifs=['orbit'] if mode=='layered' else ['none'])
        p=TemplatePackage.model_validate(raw)
        pid=uuid5(NAMESPACE_URL,'adaptive/'+mode)
        b=Brief(name='Сервер в лаборатории',topic='Вычислительная инфраструктура',style='template',template_id=pid,
                include_images=True,image_policy='required',slide_count=1)
        o=Outline(slides=[dict(title='Сервер в лаборатории',purpose='Показать оборудование',
                   bullets=['Исследователь подключает ноутбук к локальному вычислительному узлу.'],
                   image_prompt='Compact computing equipment in a laboratory.')])
        ds=authored(p.spec,b,o)
        deck,spec,plans=prepare(pid,b,o,p.spec,ds)
        loaders={}
        for i,e in enumerate(e for e in deck.slides[0].elements if e.kind=='image'):
            cutout=mode in ('layered','transparent','integrated') or i==1
            content,a=pixels[1 if cutout else 5]
            old=e.image_media or ImageMedia()
            e.asset_id=UUID(digest(content)[:32])
            e.image_media=ImageMedia(kind='isolated_object' if cutout else old.kind,
                purpose='transparent_cutout' if cutout else 'illustration',alpha=a,asset_sha256=digest(content),
                overlap_policy=old.overlap_policy)
            if cutout:
                e.object_fit='contain'
            loaders[str(e.asset_id)]='data:image/png;base64,'+base64.b64encode(content).decode()
        fonts=bind(deck,spec,b)
        s,r=page(deck,spec,b,o,0,ds[0],loaders.__getitem__,fonts)
        assert not r['fallback']
        result=finish(deck,[s],[r])
        assert not inspect_layout(result,loaders.__getitem__,fonts)
        png=folder/(mode+'.png')
        png.write_bytes(export_png(result,0,loaders.__getitem__,fonts))
        file=folder/(mode+'.pdf')
        file.write_bytes(export_pdf(result,loaders.__getitem__,fonts))
        pdf.append(file)
        write_json(folder/(mode+'.json'),dict(deck=result.model_dump(mode='json'),plans=plans,report=r))
        x,y=(j%3)*470+5,(j//3)*292+5
        draw.text((x,y),mode+' / '+p.spec.professional.key,fill='black')
        out.paste(Image.open(png).resize((460,259),Image.Resampling.LANCZOS),(x,y+18))
        print(mode,flush=True)
    out.save(folder/'placements.png')
    pdf.write(folder/'placements.pdf')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('images',type=Path)
    run(parser.parse_args().images)
