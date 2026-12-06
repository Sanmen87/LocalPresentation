"""Adversarial native composition contracts, not artistic-score assertions."""
import base64
import io
from uuid import uuid4

import pytest
from PIL import Image
from app.alpha_geometry import actual_media
from app.composition_qa import assess
from app.preservation import restore, violations, raster_violations
from app.schemas import Element, Slide, ObjectProtection, ArtisticCompositionSpec, Presentation
from app.experimental_layout import prepare
from test_typography import owned


def test_text_multiset_cannot_mask_swapped_semantic_associations(tmp_path):
    store, deck, _, profile, policy, _ = owned(tmp_path, 2)
    try:
        source = deck.slides[0]; candidate = source.model_copy(deep=True)
        texts = [e for e in candidate.elements if e.kind == 'text']
        texts[-1].text, texts[-2].text = texts[-2].text, texts[-1].text
        candidate.composition = ArtisticCompositionSpec()
        gate = assess(deck, source, candidate, profile, [], candidate.composition, policy)
        assert 'text_changed' in gate['critical']
        assert any(c.startswith('text_binding_changed:') for c in gate['critical'])
    finally: store.engine.dispose()


@pytest.mark.parametrize('field,value,reason', [
    ('group_id','other','semantic_structure_changed'),
    ('connector_from',uuid4(),'semantic_structure_changed'),
    ('asset_id',uuid4(),'media_changed'),
    ('object_fit','contain','media_changed'),
    ('focal_x',17,'media_changed'),
    ('image_media',None,'media_changed'),
    ('effects',{'shadow':'soft'},'media_changed'),
])
def test_media_and_semantic_preservation_are_per_identity(field, value, reason):
    image = Element(kind='image',x=0,y=0,width=300,height=200,asset_id=uuid4(),image_media={'kind':'rectangular','purpose':'illustration'})
    source = Slide(title='QA',layout='custom',elements=[image])
    candidate = source.model_copy(deep=True);setattr(candidate.elements[0],field,value)
    assert reason in violations(source,candidate)


def test_style_content_and_layout_protection_are_independent():
    shape = Element(kind='shape',x=80,y=650,width=120,height=38,shape_purpose='semantic_container',group_id='manual',radius=14,
        protection=ObjectProtection(provenance='user',style=True,content=True))
    source = Slide(title='QA',layout='custom',elements=[shape])
    candidate = source.model_copy(deep=True);element = candidate.elements[0]
    element.x = 280;element.fill = '#FF0000';element.radius = 0
    assert any(v.startswith('protected_style_changed') for v in violations(source,candidate))
    restore(source,candidate)
    assert element.x == 280 and element.fill == shape.fill and element.radius == shape.radius
    source.elements[0].protection.layout = True
    restore(source,candidate)
    assert element.x == shape.x and not violations(source,candidate)
    element.protection.layout = False
    assert any(v.startswith('protection_changed:') for v in violations(source,candidate))


def test_explicit_panel_style_survives_editorial_preparation_while_layout_can_move(tmp_path):
    store, deck, _, _, policy, _ = owned(tmp_path, 2)
    try:
        source=deck.slides[0]
        panel=next(e for e in source.elements if e.shape_purpose=='semantic_container')
        panel.radius=19;panel.protection=ObjectProtection(provenance='user',style=True)
        result,_=prepare(source,'groups-open',1,3,policy)
        actual=next(e for e in result.elements if e.id==panel.id)
        assert actual.radius==19 and actual.fill==panel.fill and actual.effects==panel.effects
        assert actual.protection==panel.protection
        assert (actual.x,actual.y,actual.width,actual.height)!=(panel.x,panel.y,panel.width,panel.height)
    finally:store.engine.dispose()


def test_actual_raster_digest_and_alpha_are_checked():
    def png(alpha):
        out=io.BytesIO();Image.new('RGBA',(8,8),(10,20,30,alpha)).save(out,format='PNG');return out.getvalue()
    original=png(0);changed=png(128)
    image=Element(kind='image',x=0,y=0,width=300,height=200,asset_id=uuid4(),image_media=actual_media(original))
    source=Slide(title='QA',layout='custom',elements=[image])
    loader=lambda raw:'data:image/png;base64,'+base64.b64encode(raw).decode()
    assert not raster_violations(source,lambda _:loader(original))
    errors=raster_violations(source,lambda _:loader(changed))
    assert any(e.startswith('asset_pixels_changed:') for e in errors)
    assert any(e.startswith('alpha_changed:') for e in errors)


def test_new_protection_promotes_ir_without_downgrading_or_rewriting_legacy(tmp_path):
    store,deck,*_=owned(tmp_path,2)
    try:
        assert deck.schema_version=='1.15'
        deck.slides[0].elements[0].protection=ObjectProtection(provenance='imported',style=True)
        current=Presentation.model_validate(deck.model_dump(mode='json'))
        assert current.schema_version=='1.18'
        current.slides[0].elements[0].protection=None
        assert Presentation.model_validate(current.model_dump(mode='json')).schema_version=='1.18'
        deck.slides[0].elements[0].protection=None;deck.schema_version='1.17'
        assert Presentation.model_validate(deck.model_dump(mode='json')).schema_version=='1.17'
    finally:store.engine.dispose()


def test_custom_font_cannot_be_reassigned_to_another_element():
    text=Element(kind='text',x=0,y=0,width=300,height=100,text='Exact text',font_asset_id=uuid4())
    source=Slide(title='QA',layout='custom',elements=[text]);candidate=source.model_copy(deep=True)
    candidate.elements[0].font_asset_id=uuid4()
    assert 'font_changed' in violations(source,candidate)


def test_locked_fields_reach_actual_final_chromium_measurement(tmp_path):
    from app.typography_engine import choose
    from app.experimental_engine import choose_slide
    from app.fonts import FontStore
    store,deck,spec,profile,policy,_=owned(tmp_path,2)
    try:
        fonts=FontStore(store).loader(str(deck.project_id))
        good,_=choose(deck,deck.slides[0],spec,profile,font_loader=fonts,policy=policy)
        target=next(e for e in good.elements if e.kind=='text' and e.role=='title')
        target.protection=ObjectProtection(provenance='user',layout=True,style=True,content=True)
        deck.slides=[good];observed=[]
        selected,report=choose_slide(deck,good,0,font_loader=fonts,policy=policy,capture=lambda candidates,reports,rows:observed.extend(zip(candidates,rows)))
        assert not report['fallback'] and not violations(good,selected)
        for candidate,rows in observed:
            actual=next(e for e in candidate.elements if e.id==target.id)
            measured=next(r for r in rows if r['id']==str(target.id))
            assert (actual.x,actual.y,actual.width,actual.height,actual.font_size)==(target.x,target.y,target.width,target.height,target.font_size)
            assert abs(measured['width']-target.width)<1 and abs(measured['height']-target.height)<1
    finally:store.engine.dispose()
