"""Canvas ownership, authoritative units and legacy serialization contracts."""
import copy
import math
from uuid import uuid4
import pytest
from pydantic import ValidationError
from app.canvas import CanvasSpec,CanvasContext,SafeMargins
from app.schemas import Presentation,Theme


def native(spec=None):
    return {'project_id':str(uuid4()),'title':'Owned canvas','theme':Theme().model_dump(mode='json'),
        **({'canvas':spec.model_dump(mode='json')} if spec else {}),
        'slides':[{'id':str(uuid4()),'title':'Page','layout':'custom','elements':[
            {'kind':'text','text':'Exact content','role':'title','x':30,'y':30,'width':300,'height':70,'font_size':36}]}]}


def test_legacy_adapter_does_not_add_canvas_or_change_coordinates():
    deck=Presentation.model_validate(native());encoded=deck.model_dump(mode='json')
    assert 'canvas' not in encoded and (deck.width,deck.height)==(1280,720)
    assert CanvasContext.from_presentation(deck).identity()=={'width':1280,'height':720,'unit':'px','adapter':'presentation-ir1.18-canvas'}
    assert Presentation.model_validate(encoded).model_dump(mode='json')==encoded


@pytest.mark.parametrize('unit,width,height',[('mm',210,297),('pt',210*72/25.4,297*72/25.4),('px',210*96/25.4,297*96/25.4)])
def test_physical_conversion_has_one_resolved_coordinate_space(unit,width,height):
    spec=CanvasSpec(width=width,height=height,unit=unit,preset='a4',orientation='portrait')
    canvas=CanvasContext.resolve(spec)
    assert canvas.width==pytest.approx(210*96/25.4) and canvas.height==pytest.approx(297*96/25.4)
    assert canvas.pdf_points==pytest.approx((210*72/25.4,297*72/25.4))
    assert canvas.raster(300)==(2480,3508)


def test_density_does_not_change_logical_or_pdf_geometry_but_changes_identity():
    a=CanvasSpec(width=210,height=297,unit='mm',raster_dpi=96)
    b=CanvasSpec(**{**a.model_dump(),'raster_dpi':192})
    ca,cb=CanvasContext.resolve(a),CanvasContext.resolve(b)
    assert ca.pdf_points==cb.pdf_points and ca.available==cb.available and ca.sha256!=cb.sha256
    assert ca.raster()==(794,1123) and cb.raster()==(1587,2245)


def test_owning_canvas_allows_portrait_objects_but_legacy_rejects_same_geometry():
    value=native(CanvasSpec(width=210,height=297,unit='mm'));value['slides'][0]['elements'][0].update(y=900,font_size=14)
    deck=Presentation.model_validate(value)
    assert deck.schema_version=='1.19' and deck.slides[0].elements[0].y==900
    assert Presentation.model_validate(deck.model_dump(mode='json')).model_dump()==deck.model_dump()
    value.pop('canvas')
    with pytest.raises(ValidationError):Presentation.model_validate(value)


@pytest.mark.parametrize('change',[{'x':780,'width':80},{'y':1100,'height':50}])
def test_owning_page_rejects_outside_objects(change):
    value=native(CanvasSpec(width=210,height=297,unit='mm'));value['slides'][0]['elements'][0].update(change)
    with pytest.raises(ValidationError,match='owning canvas'):Presentation.model_validate(value)


@pytest.mark.parametrize('values',[
    {'width':float('nan'),'height':1000},{'width':1000,'height':float('inf')},
    {'width':200,'height':700},{'width':5000,'height':1000},{'width':240,'height':2000},
    {'width':4096,'height':4096,'raster_dpi':300},
    {'width':900,'height':900,'orientation':'portrait'},
    {'width':210,'height':297,'unit':'mm','preset':'a5'},
    {'width':900,'height':900,'safe_margins':{'top':450,'bottom':450}},
    {'width':900,'height':900,'physical_size':{'width_mm':210,'height_mm':297}},
])
def test_canvas_caps_and_contradictory_metadata_fail(values):
    with pytest.raises(ValidationError):CanvasSpec.model_validate(values)


def test_redundant_dimension_mirrors_cannot_override_canvas_spec():
    value=native(CanvasSpec(width=210,height=297,unit='mm'));value.update(width=1280,height=720)
    with pytest.raises(ValidationError,match='mirror'):Presentation.model_validate(value)
    value.pop('width');value.pop('height');value['schema_version']='2.0'
    with pytest.raises(ValidationError,match='version'):Presentation.model_validate(value)


def test_new_connector_geometry_uses_owning_canvas():
    value=native(CanvasSpec(width=900,height=1200,raster_dpi=96));elements=value['slides'][0]['elements']
    a=elements[0];a['id']=str(uuid4());b={**a,'id':str(uuid4()),'y':500};elements.append(b)
    elements.append({'kind':'connector','x':0,'y':0,'width':900,'height':1200,'connector_from':a['id'],'connector_to':b['id']})
    assert Presentation.model_validate(value).slides[0].elements[-1].height==1200
    elements[-1]['height']=720
    with pytest.raises(ValidationError,match='owning canvas'):Presentation.model_validate(value)
