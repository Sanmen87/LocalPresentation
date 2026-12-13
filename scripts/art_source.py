"""One reviewed, hash-pinned PDF. Breaks encode reading order, not artwork."""
import argparse
import io
from collections import Counter
from ctypes import byref,c_uint
from pathlib import Path
from hashlib import sha256

import pypdfium2 as pdfium
from PIL import Image
from pypdf import PdfReader

from app.core import write_json
from art_plan import ROOT, study
from creative_atlas import WIDE

SHA = '1089408fb92274991d71e0090fe6be2e53586432fb679749b8ddb888bdfdaf2f'
# End of each reviewed paragraph in pypdf line order. Never ask an LLM to rewrite it.
BREAKS = (
    (2,6),
    (1,4,6,8,11,14),
    (1,6,9,10,11,12,14,16,18,19,20,22,23,24,25,26),
    (1,3,5,6,7,8,11,12,13,14,16,17),
    (1,4,6,8,10),
    (1,4,6,9),
    (1,3,4,5,6,9,10,11,13,14,15,17),
    (1,4,7,10,12,13,15,16,17,18,19)
)


def typography(page):
    counts = Counter()
    for obj in page.get_objects(filter=[pdfium.raw.FPDF_PAGEOBJ_TEXT]):
        rgba = [c_uint() for _ in range(4)]
        if pdfium.raw.FPDFPageObj_GetFillColor(obj,*[byref(x) for x in rgba]):
            face = obj.get_font().get_base_name().split('+')[-1]
            # This reviewed document uses axis-aligned text.
            pt = round(obj.get_font_size()*abs(obj.get_matrix().d),2)
            colour = '#'+''.join(f'{v.value:02x}' for v in rgba[:3])
            counts[(face,pt,colour)] += 1
    return [dict(face=f,pt=p,colour=c,objects=k) for (f,p,c),k in counts.most_common()]


def extract(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=SHA:
        raise ValueError('Unreviewed source, supply a separate reading-order adapter')
    reader = PdfReader(io.BytesIO(raw))
    plan = study()
    ref = ROOT/'reference'
    ref.mkdir(parents=True,exist_ok=True)
    data = []
    with pdfium.PdfDocument(raw) as document:
        for n,(page,ends,design) in enumerate(zip(reader.pages,BREAKS,plan.pages,strict=True),1):
            lines = [s.strip() for s in page.extract_text().splitlines()]
            assert len(lines)==ends[-1]
            blocks = [' '.join(lines[i:j]) for i,j in zip((0,)+ends,ends)]
            if design.intent=='decision':
                blocks[4] = lines[10]+lines[11]
            assert ''.join(''.join(blocks).split())==''.join(page.extract_text().split())
            entry = dict(blocks=blocks)
            if design.plate:
                pic, = [i for i in page.images if i.name.endswith('.jpg')]
                stream = page['/Resources']['/XObject']['/'+pic.name.split('.')[0]].get_object().get_data()
                assert Image.open(io.BytesIO(stream)).format=='JPEG'
                (ref/f'{n}.jpg').write_bytes(stream)
                entry.update(source=pic.name,asset_sha256=sha256(stream).hexdigest())
            data.append(entry)
            p = document[n-1]
            entry['typography'] = typography(p)
            p.render(scale=WIDE.width/p.get_width()).to_pil().save(ref/f'{n}.png')
            p.close()
    write_json(ROOT/'source.json',dict(pdf_sha256=SHA,pages=data))
    write_json(ROOT/'direction.json',plan.model_dump(mode='json'))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    extract(parser.parse_args().source)
