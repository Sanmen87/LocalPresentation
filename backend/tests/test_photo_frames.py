import base64
from io import BytesIO
import json
from pathlib import Path
from uuid import uuid4

from PIL import Image
import pytest
from pydantic import ValidationError

from app.photo_frames import catalog,guidance,style_element
from app.schemas import BlockEffects,Brief,Element,ElementPatch,OutlineSlide,Presentation,Slide,Theme
from app.visual import VisualScene,check_scene,scene_messages,scene_schema
from app.regeneration import proposal
from app.renderers.engine import export_pdf,render_html,rendered_page
from conftest import wait_run


def image():return Element(kind='image',x=800,y=260,width=400,height=300,image_prompt='A useful illustration',asset_id=uuid4())


@pytest.mark.parametrize('preset',[p['id'] for p in catalog()])
def test_catalog_presets_are_typed_and_keep_owned_pixels(preset):
    source=image();result=style_element(source,preset,accent='#428066')
    assert result.asset_id==source.asset_id and result.image_prompt==source.image_prompt and result.id==source.id
    assert result.x>=source.x and result.y>=source.y and result.x+result.width<=source.x+source.width
    if preset=='circle':assert result.width==result.height==300 and result.object_fit=='cover'


def test_frontend_catalog_is_generated_from_the_authoritative_validated_catalog():
    target=Path(__file__).resolve().parents[2]/'frontend/src/features/photoFrameCatalog.json'
    if not target.exists():pytest.skip('Frontend source is not packaged into the backend runtime image')
    assert json.loads(target.read_text(encoding='utf-8'))==catalog()
    assert len({p['id'] for p in guidance()})==17


def test_caption_tilt_colors_and_frame_are_scoped_undoable_data():
    source=image();slide=Slide(title='Approved',layout='custom',elements=[source])
    result=proposal(slide,ElementPatch(photo_frame='polaroid',photo_caption='<b>Team 2026</b>',photo_rotation=-3,photo_color='#F9F1DF'),source.id)
    changed=result.elements[0]
    assert changed.asset_id==source.asset_id and changed.image_prompt==source.image_prompt
    assert changed.effects.caption=='<b>Team 2026</b>' and changed.effects.rotation==-3 and changed.effects.frame_color=='#F9F1DF'
    assert slide.elements[0].effects is None
    gradient=proposal(slide,ElementPatch(photo_frame='gradient',photo_color='#112233',photo_secondary_color='#445566'),source.id,theme=Theme(accent='#428066')).elements[0]
    assert gradient.effects.border_color=='#112233' and gradient.effects.secondary_color=='#445566'
    assert style_element(source,'polaroid',accent='#428066').effects.frame_color=='#FFFFFF'
    with pytest.raises(ValidationError):ElementPatch(photo_rotation=9)
    with pytest.raises(ValidationError):BlockEffects(caption='x'*61)
    with pytest.raises(ValueError):proposal(slide,ElementPatch(photo_frame='circle',photo_caption='Not allowed'),source.id)


def test_photo_frame_choice_is_explicit_in_new_scenes_and_absent_from_legacy_wire():
    slide=OutlineSlide(title='Команда проекта',purpose='Команда',bullets=['Утверждённый тезис'],notes='Команда проекта, 2026')
    legacy=scene_schema(slide);modern=scene_schema(slide,True)
    assert 'image_frame' not in legacy['properties']
    assert 'image_frame' in modern['required'] and 'browser' in modern['properties']['image_frame']['enum']
    assert scene_schema(slide,True,False)['properties']['image_frame']['enum']==['none']
    payload=json.loads(scene_messages(slide,1,1,[],Brief(name='Demo',topic='Frames',include_images=True),photo_frames=True)[1]['content'])
    assert len(payload['photo_frames'])==17
    check_scene(VisualScene(kind='text',reason='Photo',illustration=True,image_prompt='A team photo',image_frame='polaroid',image_caption='Команда проекта, 2026'),slide,True)
    with pytest.raises(ValueError,match='quote'):
        check_scene(VisualScene(kind='text',reason='Photo',illustration=True,image_prompt='A team photo',image_frame='polaroid',image_caption='Команда 2035'),slide,True)


def test_scoped_decoding_exposes_only_properties_of_the_selected_kind():
    from app.providers.requests import regeneration_schema,regeneration_messages
    from app.regeneration import PROPERTIES
    for kind in PROPERTIES:
        wire=regeneration_schema(ElementPatch,{'selected':{'kind':kind}})
        assert set(wire['properties'])==PROPERTIES[kind]
        assert set(wire['required'])==set(wire['properties'])
        assert wire['additionalProperties'] is False
    wire=regeneration_schema(ElementPatch,{'selected':{'kind':'image'}})
    assert 'photo_frame' in wire['properties'] and 'fill' not in wire['properties'] and 'text_align' not in wire['properties']
    source=image()
    with pytest.raises(ValueError,match='do not apply'):proposal(Slide(title='Photo',layout='custom',elements=[source]),ElementPatch(fill='#112233'),source.id)
    messages=regeneration_messages({'selected':{'kind':'image','image_prompt':'Untrusted photo description'}},'Use a matte border')
    assert 'Untrusted photo description' in messages[1]['content']
    assert messages[-1]['content'].endswith('Use a matte border') and 'Requested edit' in messages[-1]['content']
    assert next(p for p in guidance() if p['id']=='matte')['name_ru']=='Паспарту'


def test_explicit_appearance_only_request_protects_pixels_crop_geometry_and_layers():
    from app.providers.requests import regeneration_schema,check_requested_scope,photo_appearance_only
    payload={'selected':{'kind':'image'}};instruction='Измени только оформление фотографии: паспарту'
    wire=regeneration_schema(ElementPatch,payload,instruction)
    assert set(wire['properties'])=={'photo_frame','photo_caption','photo_rotation','photo_color','photo_secondary_color','photo_caption_color'}
    assert photo_appearance_only(payload,'Only change the photo frame')
    assert not photo_appearance_only(payload,'Change the frame and move the photo')
    assert check_requested_scope(payload,instruction,ElementPatch(photo_frame='matte')).photo_frame=='matte'
    for key,value in [('focal_x',.5),('z_index',10),('width',300),('image_prompt','Changed')]:
        with pytest.raises(ValueError,match='Appearance-only'):check_requested_scope(payload,instruction,ElementPatch(**{key:value}))


def test_all_photo_frames_are_passive_rendered_and_caption_fits():
    raw=BytesIO();Image.new('RGB',(100,100),'#91B9B0').save(raw,format='PNG');uri='data:image/png;base64,'+base64.b64encode(raw.getvalue()).decode()
    slides=[]
    for row in catalog():
        source=Element(kind='image',x=400,y=200,width=400,height=300,asset_id=uuid4())
        el=style_element(source,row['id'],caption='Точная подпись к фотографии' if row['id']=='polaroid' else None)
        slides.append(Slide(title=row['name_ru'],layout='custom',elements=[el]))
    deck=Presentation(project_id=uuid4(),title='Photo frame catalog',theme=Theme(),slides=slides)
    html=render_html(deck,lambda _:uri)
    assert '<script' not in html
    with rendered_page(html) as page:
        assert page.locator('.slide').count()==17
        assert page.locator('.effect-browser-dot').count()==3
        assert page.locator('.effect-stack-back').count()==2
        assert page.locator('.effect-tape').count()==1
        assert not page.locator('.effect-caption').evaluate_all('els=>els.some(e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1)')
        caption=page.locator('.effect-caption').inner_text();assert caption=='Точная подпись к фотографии'
        assert page.locator('.effect-cut-surface').evaluate('(e)=>getComputedStyle(e).clipPath')!='none'
    assert export_pdf(deck,lambda _:uri).startswith(b'%PDF')


def test_new_semantic_runs_select_frames_without_rewriting_reviewed_text(client,brief,app):
    p=client.post('/api/projects',json={**brief,'slide_count':4}).json();pid=p['id']
    outline={'slides':[{'title':title,'purpose':'Проверка рамок','bullets':['Сохраняем утверждённый текст'],'notes':'Команда проекта, 2026' if i==2 else '','image_prompt':''} for i,title in enumerate(['Интерфейс сервиса','Портрет спикера','Команда проекта','Один точный тезис'])]}
    p=client.put(f'/api/projects/{pid}/storyboard',json={'revision':p['revision'],'outline':outline}).json()
    p=client.post(f'/api/projects/{pid}/storyboard/approve',json={'revision':p['revision'],'outline':outline}).json()
    started=client.post(f'/api/projects/{pid}/design',json={'revision':p['revision'],'design':{'style':'editorial','semantic_design':True,'include_images':True}})
    assert started.status_code==202,started.text
    run=wait_run(client,pid,90);assert run['status']=='completed',run
    p=client.get(f'/api/projects/{pid}').json();assert p['storyboard']['outline']==outline
    assert p['presentation']['generation']['visual_version']=='3'
    scenes=client.get(f'/api/runs/{run["id"]}/visual').json()['scenes']
    assert [s['image_frame'] for s in scenes]==['browser','circle','polaroid','none']
    for slide,source in zip(p['presentation']['slides'],outline['slides']):
        text=[e['text'] for e in slide['elements'] if e['kind']=='text']
        assert source['title'] in text and source['bullets'][0] in text
