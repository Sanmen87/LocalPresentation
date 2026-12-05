import base64
from io import BytesIO
from uuid import uuid4

from PIL import Image
import pypdfium2 as pdfium
import pytest
from pydantic import ValidationError

from app.schemas import BlockEffects, Element, Presentation, Slide, Theme
from app.renderers.engine import export_pdf, render_html, rendered_page


def test_polaroid_pixels_shadow_and_pdf_use_the_same_geometry():
    stream=BytesIO();Image.new('RGB',(100,100),(40,80,120)).save(stream,format='PNG')
    uri='data:image/png;base64,'+base64.b64encode(stream.getvalue()).decode()
    element=Element(kind='image',x=400,y=200,width=300,height=240,asset_id=uuid4(),effects=BlockEffects(frame='polaroid',shadow='soft',frame_width=14))
    deck=Presentation(project_id=uuid4(),title='Effects',theme=Theme(name='custom',background='#FFFFFF',surface='#EEEEEE',foreground='#000000',accent='#006600',font='Arial'),slides=[Slide(title='Effects',layout='custom',elements=[element])])
    with rendered_page(render_html(deck,lambda _:uri)) as page:
        node=page.locator(f'[data-element-id="{element.id}"]')
        style=node.evaluate('(el)=>({padding:getComputedStyle(el).paddingBottom,shadow:getComputedStyle(el).boxShadow})')
        assert float(style['padding'].replace('px',''))==pytest.approx(39.2)
        assert style['shadow']!='none'
        pixels=Image.open(BytesIO(page.locator('.slide').screenshot())).convert('RGB')
        assert pixels.getpixel((550,300))==(40,80,120)
        assert pixels.getpixel((410,250))==(255,255,255)
        assert pixels.getpixel((550,425))==(255,255,255)
        assert max(pixels.getpixel((550,446)))<255
    pdf=export_pdf(deck,lambda _:uri)
    with pdfium.PdfDocument(pdf) as document:
        bitmap=document[0].render(scale=4/3).to_pil().convert('RGB')
        assert bitmap.size==(1280,720)
        assert bitmap.getpixel((550,425))==(255,255,255)
        assert max(bitmap.getpixel((550,446)))<255


@pytest.mark.parametrize('bad',[{'shadow':'url(https://example.test/a)'},{'frame_color':'red;position:fixed'},{'border_width':13},{'frame_width':41}])
def test_effects_accept_only_bounded_typed_properties(bad):
    with pytest.raises(ValidationError):BlockEffects.model_validate(bad)


def test_effects_do_not_change_old_image_appearance_or_allow_photo_frames_on_text():
    from app.block_effects import effect_styles
    image=Element(kind='image',x=100,y=100,width=100,height=100,image_prompt='An illustration',radius=20)
    assert effect_styles(image)['outer']==''
    with pytest.raises(ValidationError):Element(kind='text',x=100,y=100,width=100,height=100,text='Text',effects=BlockEffects())
    with pytest.raises(ValidationError):Element(kind='shape',x=100,y=100,width=100,height=100,effects=BlockEffects(frame='polaroid'))
