"""Independent PDF readback, pixel and binding controls. No model evaluates the gates."""
import json
from hashlib import sha256
from io import BytesIO
from math import floor,ceil

from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageStat
from pypdf import PdfReader
import pypdfium2 as pdfium

from app.core import write_json
from app.schemas import Presentation
from app.renderers.engine import rendered_page,render_html
from creative_atlas import Store,Project,loaders
from art_plan import ROOT,study,DeckArtDirection

GROUPS = ('reference','matched','generated')
NAMES = ('GAMMA','A   /   ORIGINAL IMAGES','B   /   LOCAL QWEN')


def load(path):
    return json.loads(path.read_bytes())


def compact(text):
    return ''.join(text.split())


def reload_pixels(folder,deck):
    store = Store(folder/load(folder/'results.json')['owned'])
    try:
        with store.session() as s:
            saved = s.get(Project,str(deck.project_id))
            assert saved.revision==2
            revived = Presentation.model_validate(saved.presentation)
        assert revived==deck
        html = render_html(revived,*loaders(store,revived))
        with rendered_page(html,raster_dpi=96) as browser:
            for i in range(len(deck.slides)):
                raw = browser.locator('.slide').nth(i).screenshot(type='png')
                reread = Image.open(BytesIO(raw)).convert('RGB')
                original = Image.open(folder/f'{i+1}.png').convert('RGB')
                assert reread.size==original.size and reread.tobytes()==original.tobytes(), (folder,i+1)
    finally:
        store.engine.dispose()


def audit(group,src):
    folder = ROOT/group
    deck = Presentation.model_validate_json((folder/'native.json').read_bytes())
    reload_pixels(folder,deck)
    pdf = folder/'deck.pdf'
    pages = PdfReader(pdf).pages
    records = []
    with pdfium.PdfDocument(pdf) as doc:
        for i,(slide,page,entry) in enumerate(zip(deck.slides,pages,src,strict=True)):
            n = i+1
            qa = load(folder/f'qa-{n}.json')
            assert all(c['valid'] and not c['critical'] for c in qa['candidates'])
            texts = [e for e in slide.elements if e.kind=='text']
            assert entry['blocks']==[e.text for e in texts]
            assert compact(page.extract_text())==compact(''.join(entry['blocks']))
            png = Image.open(folder/f'{n}.png').convert('RGB')
            item = doc[i]
            readback = item.render(scale=png.width/item.get_width()).to_pil().convert('RGB')
            assert readback.size==png.size
            difference = ImageStat.Stat(ImageChops.difference(readback,png))
            records.append(dict(n=n,pdf_recovered=True,text_blocks=len(texts),warnings=qa['candidates'][0]['warnings'],
                                pdf_png_mean_abs=round(sum(difference.mean)/3,3),critical=[],
                                png_sha=sha256(png.tobytes()).hexdigest()))
            item.close()
    return deck,records


def contact(folder):
    sheet = Image.new('RGB',(1464,1660),'#BCC4C7')
    for i in range(8):
        pic = Image.open(folder/f'{i+1}.png').convert('RGB')
        sheet.paste(pic.resize((720,405),Image.Resampling.LANCZOS),(8+i%2*728,8+i//2*413))
    sheet.save(folder/'contact.png')


def compare():
    art = study()
    src = load(ROOT/'source.json')['pages']
    (a,ra),(b,rb) = [audit(group,src) for group in GROUPS[1:]]
    final = DeckArtDirection.model_validate(load(ROOT/'generated'/'direction.json'))
    revised = final.pages[1]!=art.pages[1]
    faces = [json.loads(deck.generation['font_manifest']) for deck in (a,b)]
    identical = []
    text_regions = 0
    for i,(left,right,design) in enumerate(zip(a.slides,b.slides,art.pages,strict=True)):
        assert left.id==right.id
        frames = [Image.open(ROOT/group/f'{i+1}.png').convert('RGB') for group in GROUPS[1:]]
        assert frames[0].size==frames[1].size==(a.width,a.height)
        delta = ImageChops.difference(*frames)
        for x,y in zip(left.elements,right.elements,strict=True):
            assert (x.id,x.kind,x.group_id)==(y.id,y.kind,y.group_id)
            if x.kind!='image':
                assert x.model_dump(exclude={'font_asset_id'})==y.model_dump(exclude={'font_asset_id'})
                if x.kind=='text':
                    assert faces[0][str(x.font_asset_id)]['sha256']==faces[1][str(y.font_asset_id)]['sha256']
                    bounds = (floor(x.x),floor(x.y),ceil(x.x+x.width),ceil(x.y+x.height))
                    assert delta.crop(bounds).getbbox() is None, (i+1,x.id)
                    text_regions += 1
            else:
                assert x.image_media.asset_sha256==src[i]['asset_sha256']
                origin = 'scenery' if final.pages[i].plate.scene_only else 'revision' if revised and i==1 else 'images'
                assert y.image_media.asset_sha256==load(ROOT/origin/f'{i+1}.json')['sha']
        same = ra[i]['png_sha']==rb[i]['png_sha']
        assert same==(design.plate is None)
        if same:
            identical.append(i+1)
    write_json(ROOT/'acceptance.json',dict(matched=ra,generated=rb,identical=identical,
               identical_text_rasters=text_regions,non_media_ir_equal=True,sqlite_pixel_replay=True))
    for group in GROUPS:
        contact(ROOT/group)
    font = ImageFont.load_default(size=20)
    sheet = Image.new('RGB',(1952,8*410+8),'#162F42')
    draw = ImageDraw.Draw(sheet)
    for i in range(8):
        for j,group in enumerate(GROUPS):
            x,y = 8+648*j,410*i
            draw.text((x+4,y+12),f'{i+1:02d}     {NAMES[j]}',fill='#FFFFFF',font=font)
            im = Image.open(ROOT/group/f'{i+1}.png')
            sheet.paste(im.resize((640,360),Image.Resampling.LANCZOS),(x,y+43))
    sheet.save(ROOT/'comparison.png')


def summary():
    vision = ROOT/'vision'
    calls,usage,lookup = {},[],{}
    for group in GROUPS:
        lookup[group] = []
        for n in range(1,9):
            ref = load(vision/f'{group}-{n}.json')
            assert ref['image_sha']==sha256((ROOT/group/f'{n}.png').read_bytes()).hexdigest()
            detail = load(vision/ref['review'])
            assert detail['raw'] and detail['answer']
            lookup[group].append(ref['review'])
            if ref['review'] not in calls:
                calls[ref['review']] = detail
                usage.extend(detail['usage'])
    write_json(ROOT/'gemma.json',dict(page_index=lookup,responses=calls))
    rows = []
    for log in sorted(p for run in ('images','revision','scenery') for p in (ROOT/run).glob('[0-9].json')):
        data = load(log)
        samples = data['measurements']
        rows.append(dict(n=int(log.stem),run=log.parent.name,seconds=data['seconds'],params=data['params'],alpha_zero=data['clear'],
                         min_ram_free=min(m['ram_free'] for m in samples),
                         peak_torch_reserved=max(m['gpu']['torch_vram_total'] for m in samples),
                         peak_torch_live=max(m['gpu']['torch_vram_total']-m['gpu']['torch_vram_free'] for m in samples)))
    write_json(ROOT/'metrics.json',dict(vision=dict(unique=len(calls),requests=len(usage),
        seconds=sum(v['seconds'] for v in calls.values()),tokens=sum(v['total_tokens'] for v in usage)),
        images=rows,render={g:load(ROOT/g/'results.json') for g in GROUPS[1:]},
        leases={p.relative_to(ROOT).as_posix():load(p) for p in [*vision.glob('lease-*.json'),*ROOT.glob('*/lease.json')]}))


if __name__=='__main__':
    compare()
    summary()
