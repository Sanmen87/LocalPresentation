import io
import pytest
from PIL import Image
from app.canvas import CanvasSpec
from test_canvas_contract import native


def test_filled_project_format_change_is_rejected_without_revision_or_content_loss(client,brief):
    spec=CanvasSpec(width=210,height=297,unit='mm',preset='a4',raster_dpi=96)
    p=client.post('/api/projects',json={**brief,'canvas':spec.model_dump(mode='json')}).json()
    value=native(spec);value['project_id']=p['id']
    response=client.put(f"/api/projects/{p['id']}/presentation",json={'revision':p['revision'],'presentation':value})
    assert response.status_code==200,response.text
    saved=response.json();changed={**value,'canvas':CanvasSpec(width=297,height=210,unit='mm',preset='a4').model_dump(mode='json')}
    response=client.put(f"/api/projects/{p['id']}/presentation",json={'revision':saved['revision'],'presentation':changed})
    assert response.status_code==409,response.text
    response=client.put(f"/api/projects/{p['id']}/brief",json={**saved['brief'],'revision':saved['revision'],'canvas':changed['canvas']})
    assert response.status_code==409,response.text
    current=client.get(f"/api/projects/{p['id']}").json()
    assert current['revision']==saved['revision'] and current['presentation']==saved['presentation']


def test_new_canvas_png_preview_density_is_explicit_and_bounded(client,brief):
    spec=CanvasSpec(width=210,height=297,unit='mm',preset='a4',raster_dpi=96)
    p=client.post('/api/projects',json={**brief,'canvas':spec.model_dump(mode='json')}).json()
    value=native(spec);value['project_id']=p['id']
    response=client.put(f"/api/projects/{p['id']}/presentation",json={'revision':p['revision'],'presentation':value})
    assert response.status_code==200,response.text
    sid=response.json()['presentation']['slides'][0]['id'];path=f"/api/projects/{p['id']}/slides/{sid}/preview.png"
    for query,size in [('',(794,1123)),('?dpi=192',(1587,2245))]:
        response=client.get(path+query);assert response.status_code==200,response.text
        assert Image.open(io.BytesIO(response.content)).size==size
    assert client.get(path+'?dpi=600').status_code==422


def test_image_job_target_uses_page_bounds_without_changing_provider_limits():
    from app.image_schemas import ImageStart
    spec=CanvasSpec(width=210,height=297,unit='mm',preset='a4',raster_dpi=96)
    value=native(spec);image={'kind':'image','x':40,'y':800,'width':300,'height':240,'image_prompt':'Owned existing image target','font_size':15}
    value['slides'][0]['elements'].append(image)
    from app.schemas import Presentation
    deck=Presentation.model_validate(value);target=deck.slides[0].elements[-1]
    request=ImageStart.model_validate({'revision':1,'presentation':deck.model_dump(mode='json'),'slide_id':str(deck.slides[0].id),
        'element':target.model_dump(mode='json'),'parameters':{'checkpoint':'installed.safetensors','prompt':'Owned typed parameters','width':1024,'height':576}})
    assert request.element.y==800 and request.parameters.width==1024 and request.parameters.height==576
