"""Render the authored frame catalog on three backgrounds, without AI calls."""
import base64
from io import BytesIO
import json
from pathlib import Path
import sys
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from PIL import Image
from app.photo_frames import catalog,style_element
from app.schemas import Element,Presentation,Slide,Theme
from app.renderers.engine import export_pdf,inspect_layout,render_html,rendered_page


def main():
    out=ROOT/'test-results';out.mkdir(exist_ok=True)
    photo=out/'image-generated-comfyui.jpg'
    if not photo.exists():raise SystemExit('Existing local demo photograph is required; no images are downloaded.')
    uri='data:image/jpeg;base64,'+base64.b64encode(photo.read_bytes()).decode()
    slides=[]
    for bg,fg in [('#F4F5F7','#182B40'),('#152536','#F5F8FC'),('#63BFE2','#FFFFFF')]:
        rows=catalog()
        for start in range(0,len(rows),6):
            elements=[Element(kind='text',x=64,y=24,width=1152,height=45,text='Оформление фотографий · библиотека рамок',font_size=28,color=fg)]
            for i,row in enumerate(rows[start:start+6]):
                col,line=i%3,i//3;x,y=80+col*400,110+line*286
                el=Element(kind='image',x=x,y=y,width=300,height=208,asset_id=uuid4(),image_prompt='Existing local QA photo')
                elements.append(style_element(el,row['id'],caption='Команда проекта, 2026' if row['id']=='polaroid' else None))
                elements.append(Element(kind='text',x=x-10,y=y+230,width=330,height=32,text=row['name_ru'],font_size=21,color=fg))
            slides.append(Slide(title=f'Frames {bg} {start//6+1}',layout='custom',background=bg,elements=elements))
    deck=Presentation(project_id=uuid4(),title='Библиотека рамок',theme=Theme(),slides=slides)
    issues=inspect_layout(deck,lambda _:uri);assert not issues,issues
    html=render_html(deck,lambda _:uri);(out/'photo-frames-catalog.html').write_text(html,encoding='utf-8')
    (out/'photo-frames-catalog.pdf').write_bytes(export_pdf(deck,lambda _:uri))
    with rendered_page(html) as page:
        thumbs=[]
        for i in range(len(slides)):
            raw=page.locator('.slide').nth(i).screenshot()
            if i<3:(out/f'photo-frames-light-{i+1}.png').write_bytes(raw)
            thumbs.append(Image.open(BytesIO(raw)).resize((640,360)))
        sheet=Image.new('RGB',(1920,1080),'white')
        for i,thumb in enumerate(thumbs):sheet.paste(thumb,((i%3)*640,(i//3)*360))
        sheet.save(out/'photo-frames-contact-sheet.jpg',quality=92)
    result={'styles':len(catalog()),'backgrounds':3,'pages':len(slides),'overflow':issues,'image_source':str(photo),'AI_calls':0}
    (out/'photo-frames-render.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':main()
