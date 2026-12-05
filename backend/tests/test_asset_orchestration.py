import json
from copy import deepcopy
import pytest
from app.asset_contracts import AssetSettings,AssetPlan
from app.db import Run,ImageTask
from test_visual import approved
from conftest import wait_run

def start(client,brief,mode='automatic'):
    p=approved(client,{**brief,'slide_count':3,'context_tokens':16384},titles=['Выбор инструмента','Проверка результата','Один тезис'])
    design=dict(semantic_design=True,composition_engine='v2',typography_engine='v2',art_direction_engine='v1',deck_director='v1',include_images=True,image_policy='required',
        asset_settings=dict(engine='v1',mode=mode,checkpoint='MOCK.safetensors',variants=2))
    response=client.post(f'/api/projects/{p["id"]}/design',json={'revision':p['revision'],'design':design})
    assert response.status_code==202,response.text
    return p['id'],response.json()['id']

def test_automatic_assets_publish_real_registered_pixels_and_keep_text(client,app,brief):
    pid,rid=start(client,brief);r=wait_run(client,pid,120);assert r['status']=='completed',r
    p=client.get('/api/projects/'+pid).json();report=client.get('/api/runs/'+rid+'/visual').json()
    plan=AssetPlan.model_validate(report['asset_plan']);assert all(r.status=='ready' for r in plan.resources)
    assert len(report['asset_jobs'])==3 and all(j['completed_variants']==1 for j in report['asset_jobs'])
    for slide,source in zip(p['presentation']['slides'],p['storyboard']['outline']['slides']):
        texts='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text');assert source['title'] in texts and all(b in texts for b in source['bullets'])
        images=[e for e in slide['elements'] if e['kind']=='image'];assert images and all(e['asset_id'] and e['object_fit']=='contain' and e['image_generation']['effective_prompt'] for e in images)
    assert all(v['candidate_count']<=6 and v['measurement_rounds']<=2 for v in report['composition_report'])
    assert client.get(f'/api/projects/{pid}/export/pdf').status_code==200

def test_assisted_wait_has_no_lease_revision_choice_and_resume_reuses_jobs(client,app,brief):
    pid,rid=start(client,brief,'assisted');r=wait_run(client,pid,120);assert r['status']=='awaiting_selection',r
    assert app.state.pipeline.resources.active_provider is None
    project=client.get('/api/projects/'+pid).json();assert project['presentation'] is None
    report=client.get('/api/runs/'+rid+'/visual').json();assert len(report['asset_jobs'])==3
    assert all(j['completed_variants']==2 for j in report['asset_jobs'])
    assert client.post('/api/runs/'+rid+'/resume').status_code==409
    assert client.delete(f'/api/projects/{pid}?revision={project["revision"]}').status_code==409
    resource=report['asset_plan']['resources'][0]
    response=client.post(f'/api/runs/{rid}/assets/{resource["resource_id"]}/regenerate',json={'revision':project['revision'],'expected_job_id':resource['job_id']})
    assert response.status_code==202,response.text
    assert wait_run(client,pid,120)['status']=='awaiting_selection'
    updated=client.get('/api/runs/'+rid+'/visual').json()
    assert len(updated['asset_jobs'])==4
    assert updated['asset_plan']['resources'][0]['job_id']!=resource['job_id']
    assert [r['job_id'] for r in updated['asset_plan']['resources'][1:]]==[r['job_id'] for r in report['asset_plan']['resources'][1:]]
    stale=client.post('/api/runs/'+rid+'/assets/select',json=dict(revision=project['revision'],resource_id=resource['resource_id'],expected_job_id=resource['job_id'],variant=1))
    assert stale.status_code==409
    report=updated
    for resource in report['asset_plan']['resources']:
        path='/api/runs/'+rid+'/assets/select'
        assert client.post(path,json=dict(revision=project['revision']-1,resource_id=resource['resource_id'],expected_job_id=resource['job_id'],variant=2)).status_code==409
        assert client.post(path,json=dict(revision=project['revision'],resource_id=resource['resource_id'],expected_job_id=resource['job_id'],variant=None)).status_code==409
        assert client.post(path,json=dict(revision=project['revision'],resource_id=resource['resource_id'],expected_job_id=resource['job_id'],variant=2)).status_code==200
    assert client.post('/api/runs/'+rid+'/resume').status_code==202
    result=wait_run(client,pid,120);assert result['status']=='completed',result
    final=client.get('/api/runs/'+rid+'/visual').json();assert [j['id'] for j in final['asset_jobs']]==[j['id'] for j in report['asset_jobs']]
    assert all(j['completed_variants']==2 for j in final['asset_jobs'])
    assert all(e['image_generation']['variant_index']==2 for s in client.get('/api/projects/'+pid).json()['presentation']['slides'] for e in s['elements'] if e['kind']=='image')

def test_required_failure_resume_does_not_repeat_completed_resources(client,app,brief,monkeypatch):
    original=app.state.images.execute;calls=[];failed=False
    async def execute(tid):
        nonlocal failed
        calls.append(tid)
        if len(calls)==2 and not failed:
            failed=True;app.state.images.update(tid,status='failed',error='Owned test failure');return
        await original(tid)
    monkeypatch.setattr(app.state.images,'execute',execute)
    pid,rid=start(client,brief);r=wait_run(client,pid,120);assert r['status']=='failed',r
    first=calls[0];assert client.get('/api/projects/'+pid).json()['presentation'] is None
    assert client.post('/api/runs/'+rid+'/resume').status_code==202
    r=wait_run(client,pid,120);assert r['status']=='completed',r
    assert calls.count(first)==1

def test_asset_setting_defaults_and_explicit_installed_checkpoint():
    assert AssetSettings().engine=='legacy'
    with pytest.raises(ValueError):AssetSettings(engine='v1',mode='automatic')
    with pytest.raises(ValueError):AssetSettings(engine='v1',mode='automatic',checkpoint='local',variants=5)

def test_comfy_completion_between_history_and_queue_reads_is_not_lost(settings):
    import asyncio
    from uuid import uuid4
    from app.providers.comfyui import ComfyUI
    from app.resources import ResourceManager
    provider=ComfyUI(settings,ResourceManager());pid=str(uuid4());calls=[]
    async def request(method,path,**kwargs):
        calls.append(path)
        return {'queue_running':[],'queue_pending':[]} if path=='/queue' else {} if len(calls)==1 else {pid:{'status':{'completed':True,'status_str':'success'}}}
    provider.json=request
    status,history=asyncio.run(provider.state(pid));assert status=='finished' and history['status']['completed']
    assert calls==[f'/history/{pid}','/queue',f'/history/{pid}']

def test_protected_empty_frame_is_not_mistaken_for_completed_pixels():
    from test_deck_director import fixtures,run_plan,Counting
    from app.asset_orchestration import build
    from app.schemas import Element,ArtisticCompositionSpec
    o,b,d,p,a=fixtures();b.include_images=True;b.asset_settings=AssetSettings(engine='v1',mode='automatic',checkpoint='local.safetensors')
    image=Element(kind='image',x=800,y=240,width=416,height=320,image_prompt='User-owned empty illustration frame')
    d.slides[0].elements.append(image);d.slides[0].composition=ArtisticCompositionSpec(layout_family='media-right',media_placement='right')
    artifacts=dict(design_profile=p.model_dump(mode='json'),art_direction_profile=a.model_dump(mode='json'),art_slide_profiles=[a.model_dump(mode='json')]*len(o.slides),
        deck_visual=run_plan(Counting(),o,b,p,a),visual=[dict(kind='text',reason='Source text',media_kind='illustration')]*len(o.slides),director_protected_media={'1':[image.model_dump(mode='json')]})
    r=build(d,o,b,artifacts,'mock').resources[0]
    assert r.provider=='mock' and r.status=='planned' and r.provenance['protected_block'] and not r.provenance['protected']
    b.include_images=False;r=build(d,o,b,artifacts,'mock').resources[0]
    assert r.status=='manual' and r.status!='ready'

def test_standalone_semantic_icon_reserves_measured_group_width(tmp_path):
    from test_typography import owned
    from app.art_direction import build,snapshot as art_snapshot
    from app.deck_director import snapshot
    from app.director_contracts import DeckVisualPlan,SlideVisualIntent
    from app.schemas import ArtisticCompositionSpec
    from app.art_engine import choose
    from app.fonts import FontStore
    store,deck,spec,profile,policy,_=owned(tmp_path,2);art=build('corporate',profile);art_snapshot(deck,art)
    intent=SlideVisualIntent(slide_position=1,preferred_compositions=['hero-statement'],preferred_grammar='icon_statement',design_reason='A standalone warning symbol, not a list bullet',resource={'kind':'semantic_icons'},icons=['warning'])
    value=DeckVisualPlan(storytelling_strategy='One clear statement',consistency_requirements='Source text unchanged',media_strategy='Native symbol',sections=[{'start':1,'end':1,'reason':'Statement'}],slides=[intent]);snapshot(deck,value.model_dump(mode='json'));deck.generation['visual_assets_version']='1.0'
    raw=spec.model_dump(mode='json');raw.update(version='2.2',grammar={'representation':'icon_statement','icons':['warning'],'icon_purpose':'warning'})
    result,r=choose(deck,deck.slides[0],ArtisticCompositionSpec.model_validate(raw),profile,font_loader=FontStore(store).loader(str(deck.project_id)))
    assert max(e.width for e in result.elements if e.kind=='icon')==112
    assert [e.text for e in result.elements if e.kind=='text']==[e.text for e in deck.slides[0].elements if e.kind=='text']
    assert r['candidate_count']<=6 and r['measurement_rounds']<=2

def test_final_composition_resume_keeps_assets_and_completed_layout_prefix(client,app,brief,monkeypatch):
    import app.art_engine as engine
    original=engine.choose;seen=[];failed=False
    def choose(deck,slide,*args,**kwargs):
        nonlocal failed
        if deck.generation.get('asset_plan_sha256'):
            seen.append(str(slide.id))
            if len(seen)==2 and not failed:failed=True;raise ValueError('Owned final layout interruption')
        return original(deck,slide,*args,**kwargs)
    monkeypatch.setattr(engine,'choose',choose)
    pid,rid=start(client,brief);r=wait_run(client,pid,120);assert r['status']=='failed',r
    first=seen[0];before=client.get('/api/runs/'+rid+'/visual').json()
    assert client.post('/api/runs/'+rid+'/resume').status_code==202
    r=wait_run(client,pid,120);assert r['status']=='completed',r
    after=client.get('/api/runs/'+rid+'/visual').json()
    assert [j['id'] for j in before['asset_jobs']]==[j['id'] for j in after['asset_jobs']]
    assert seen.count(first)==1

def test_protected_generated_image_survives_automatic_redesign_with_images_off(client,app,brief):
    pid,rid=start(client,brief);r=wait_run(client,pid,120);assert r['status']=='completed',r
    project=client.get('/api/projects/'+pid).json()
    old=[(e['id'],e['asset_id'],e['image_prompt'],e['effects'],e['image_generation']) for s in project['presentation']['slides'] for e in s['elements'] if e['kind']=='image']
    design=dict(semantic_design=True,composition_engine='v2',typography_engine='v2',art_direction_engine='v1',deck_director='v1',include_images=False,image_policy='off',asset_settings=dict(engine='v1',mode='automatic',checkpoint='MOCK.safetensors'))
    response=client.post('/api/projects/'+pid+'/design',json={'revision':project['revision'],'design':design});assert response.status_code==202,response.text
    r=wait_run(client,pid,120);assert r['status']=='completed',r
    report=client.get('/api/runs/'+r['id']+'/visual').json();assert report['asset_jobs']==[]
    new=[(e['id'],e['asset_id'],e['image_prompt'],e['effects'],e['image_generation']) for s in client.get('/api/projects/'+pid).json()['presentation']['slides'] for e in s['elements'] if e['kind']=='image']
    assert old==new
