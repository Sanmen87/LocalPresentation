import json
from collections import Counter
from uuid import uuid4
import pytest
from pydantic import ValidationError
from app.schemas import Brief,Element,Presentation,Slide,Theme,OutlineSlide
from app.design_system import profile_from_deck,contextual_prompt,contrast
from app.visual import VisualScene,VisualSceneV3
from app.slide_tools import Draft,run
from app.providers.text import MockProvider
from test_visual import approved
from conftest import wait_run


def small_deck():
    slide=Slide(title='Approved',layout='custom',elements=[Element(kind='text',role='title',text='Approved title',x=64,y=56,width=1100,height=150,font_size=44),Element(kind='text',role='body',text='Approved body\nAnother exact sentence',x=64,y=260,width=1100,height=340)])
    return Presentation(project_id=uuid4(),title='Design tools',theme=Theme(background='#191A31',surface='#292B49',foreground='#E3E4F6',accent='#BBA9FA'),slides=[slide])


def test_hybrid_scene_contract_is_new_and_legacy_wire_stays_restrictive():
    args={'kind':'comparison','reason':'Two options and a useful illustration','nodes':[{'label':'A','bullet_indices':[0]},{'label':'B','bullet_indices':[1]}],'illustration':True,'image_prompt':'A useful scene','media_kind':'illustration'}
    assert VisualSceneV3(**args).illustration
    with pytest.raises(ValidationError):VisualScene(**{k:v for k,v in args.items() if k!='media_kind'})


def test_current_theme_overrides_stale_token_palette_and_image_direction_is_reproducible():
    deck=small_deck();p=profile_from_deck(deck)
    assert contrast(p.colors.foreground,p.colors.surface)>10
    prompt=contextual_prompt('Natural green plant',p)
    assert '#191A31' in prompt and '#BBA9FA' in prompt and 'natural skin/plant colors' in prompt
    assert prompt.startswith('Natural green plant')


def test_explicit_image_policies_make_hybrid_placeholders_and_preserve_approved_text(client,brief):
    p=approved(client,brief);pid=p['id']
    started=client.post(f'/api/projects/{pid}/design',json={'revision':p['revision'],'design':{'style':'editorial','semantic_design':True,'include_images':True,'slide_image_policies':{'1':'required','2':'required','3':'required','4':'off','5':'off'}}})
    assert started.status_code==202,started.text
    result=wait_run(client,pid,90);assert result['status']=='completed',result
    final=client.get(f'/api/projects/{pid}').json();report=client.get(f'/api/runs/{result["id"]}/visual').json()
    assert final['presentation']['generation']['visual_version']=='3'
    assert [s['kind'] for s in report['scenes']][:3]==['comparison','process','cards']
    assert [s['illustration'] for s in report['scenes']]==[True,True,True,False,False]
    for slide,original in zip(final['presentation']['slides'],p['storyboard']['outline']['slides']):
        text='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text')
        assert original['title'] in text and all(b in text for b in original['bullets'])
        for e in slide['elements']:
            if e['kind']=='image':assert 'Presentation art direction' in e['image_prompt']
    assert not report['qa']['overflows']


async def test_tool_session_preserves_text_and_original_deck_with_measured_preview():
    deck=small_deck();before=deck.model_dump_json()
    candidate,trace,qa=await run(MockProvider(),deck,deck.slides[0],'Добавь фото и перекомпонуй')
    assert deck.model_dump_json()==before
    assert Counter(e.text for e in candidate.elements if e.kind=='text')==Counter(e.text for e in deck.slides[0].elements if e.kind=='text')
    assert len([e for e in candidate.elements if e.kind=='image'])==1
    assert [step['tool'] for step in trace]==['get_slide','add_image_block','set_layout','render_preview','finish_proposal']
    assert not qa['overflows']


def test_tool_calls_reject_unknown_handles_code_and_unrendered_finish():
    deck=small_deck();draft=Draft(deck,deck.slides[0])
    with pytest.raises(ValueError):draft.call('run_shell',{'command':'anything'})
    with pytest.raises(ValueError):draft.call('set_photo_frame',{'handle':'invented','frame':'matte'})
    with pytest.raises(ValueError):draft.call('finish_proposal',{})
    with pytest.raises(ValueError,match='captions must quote'):draft.call('set_photo_frame',{'handle':'invented','frame':'polaroid','caption':'Invented person, 2035'})
    assert draft.slide==draft.original


def test_tools_endpoint_is_proposal_only_and_revision_checked(client,generated):
    deck=generated['presentation'];slide=deck['slides'][0];pid=generated['id']
    response=client.post(f'/api/projects/{pid}/regenerate',json={'revision':generated['revision'],'presentation':deck,'slide_id':slide['id'],'method':'tools','instruction':'Добавь фото и перекомпонуй'})
    assert response.status_code==200,response.text
    result=response.json();assert result['tool_trace'][-1]['tool']=='finish_proposal' and result['mock']
    assert any(e['kind']=='image' for e in result['slide']['elements'])
    assert client.get(f'/api/projects/{pid}').json()['presentation']==deck
    response=client.post(f'/api/projects/{pid}/regenerate',json={'revision':generated['revision']-1,'presentation':deck,'slide_id':slide['id'],'method':'tools','instruction':'Добавь фото'})
    assert response.status_code==409


def test_scoped_proposal_trace_cannot_replace_content_protected_object_provenance(client,generated):
    import copy
    deck=copy.deepcopy(generated['presentation']);slide=deck['slides'][0];pid=generated['id']
    title=next(e for e in slide['elements'] if e['kind']=='text' and e['role']=='title')
    old_trace=copy.deepcopy(title.get('ai'))
    title['protection']={'version':'1.0','provenance':'user','layout':False,'style':False,'content':True}
    response=client.post(f'/api/projects/{pid}/regenerate',json={'revision':generated['revision'],'presentation':deck,'slide_id':slide['id'],'method':'tools','instruction':'Добавь фото и перекомпонуй'})
    assert response.status_code==200,response.text
    result=response.json()['slide'];protected=next(e for e in result['elements'] if e['id']==title['id'])
    assert protected['ai']==old_trace and protected['text']==title['text']
    assert result['ai'] is not None, 'The proposal still records its slide-level edit trace'


async def test_unassigned_comparison_example_is_retained_and_reported_as_shared_content():
    from app.visual_design import plan,compose_base
    from app.presentation import compose
    from app.schemas import Outline
    source=Outline(slides=[OutlineSlide(title='A vs B',purpose='Compare and retain a common example',bullets=['Alternative A','Alternative B','One common example'])])
    class Partial(MockProvider):
        async def planning(self,*args,**kwargs):return VisualSceneV3(kind='comparison',reason='Two alternatives',nodes=[{'label':'A','bullet_indices':[0]},{'label':'B','bullet_indices':[1]}])
    brief=Brief(name='QA',topic='Compare alternatives',include_images=False);base=compose(str(uuid4()),brief,source,'mock','demo');profile=profile_from_deck(base)
    checkpoints=[];scenes=await plan(Partial(),source,brief,[],checkpoints.append,16384,4096,30,profile)
    assert scenes[0]['coverage_repaired'] and scenes[0]['shared_bullet_indices']==[2]
    result=compose_base(base,source,scenes,brief,'mock','demo',profile)
    text='\n'.join(e.text for e in result.slides[0].elements if e.kind=='text')
    for bullet in source.slides[0].bullets:assert text.count(bullet)==1
    assert source.slides[0].bullets==['Alternative A','Alternative B','One common example']


def test_v3_review_knows_planned_slots_and_keeps_legacy_review_contract():
    from app.visual import review_messages
    old=review_messages(b'preview','image/jpeg',{})
    modern=review_messages(b'preview','image/jpeg',{'design_context':{},'media_status':[{'has_pixels':False,'expected_placeholder':True}]})
    assert old[0]['content']==modern[0]['content']
    modern=review_messages(b'preview','image/jpeg',{'design_context':{'colors':{'background':'#191A31'}},'media_status':[{'has_pixels':False,'expected_placeholder':True}]})
    assert 'BEFORE optional raster generation' in modern[0]['content'] and 'not connection/overflow/missing-image errors' in modern[0]['content']
    profile=profile_from_deck(small_deck());p=contextual_prompt('My scene',profile);assert contextual_prompt(p,profile)==p


def test_process_media_keeps_connections_and_a_normal_photo_aspect():
    from app.slide_layouts import reflow
    deck=small_deck();s=deck.slides[0]
    a=Element(kind='shape',x=64,y=268,width=400,height=132);b=Element(kind='shape',x=816,y=268,width=400,height=132)
    s.elements.extend([a,b,Element(kind='connector',x=0,y=0,width=1280,height=720,connector_from=a.id,connector_to=b.id),Element(kind='text',x=82,y=296,width=364,height=90,text='Source',weight=700),Element(kind='text',x=834,y=296,width=364,height=90,text='Destination',weight=700),Element(kind='image',x=64,y=488,width=1152,height=160,image_prompt='A useful photo')])
    # Keep the explanatory paragraph below the diagram in the source snapshot.
    s.elements[1].y=450;s.elements[1].height=192
    result=reflow(deck,s,'media_right',profile_from_deck(deck))
    photo=next(e for e in result.elements if e.kind=='image')
    assert 1.5<photo.width/photo.height<1.8 and photo.y==374
    edge=next(e for e in result.elements if e.kind=='connector');assert edge.connector_from==a.id and edge.connector_to==b.id
    assert Counter(e.text for e in result.elements if e.kind=='text')==Counter(e.text for e in s.elements if e.kind=='text')
