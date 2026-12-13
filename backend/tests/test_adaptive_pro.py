import asyncio
from copy import deepcopy
from uuid import uuid4

import pytest
from app.adaptive import prepare
from app.adaptive_director import authored
from app.db import Project,Run
from app.professional_collection import collection
from app.schemas import Brief,Presentation
from app.template_packages import TemplatePackage,validate_package
from app.workflow_api import preview_outline
from conftest import wait_run
from test_workflow import text_project


def test_portable_generation_strict():
    for package in collection():
        assert validate_package(TemplatePackage.model_validate_json(package.model_dump_json()))=={}
        data=package.model_dump(mode='json')
        for change in ('version','extra','roles','contrast','script','fonts'):
            bad=deepcopy(data)
            pro=bad['spec']['professional']
            if change=='version':bad['version']='1.0'
            if change=='extra':pro['coordinates']=[]
            if change=='roles':pro['recipes'][0]['role']='closing'
            if change=='contrast':
                colors=bad['spec']['tokens']['colors']
                colors['foreground']=colors['background']
            if change=='script':pro['art']['medium']='<script>'
            if change=='fonts':bad['spec']['theme']['font_asset_id']=str(uuid4())
            with pytest.raises(ValueError):
                TemplatePackage.model_validate(bad)


def test_native_plans_and_pre_generation_frame():
    for p in collection():
        b=Brief(name='Research',topic='Comparison of field studies',slide_count=5,
            style='template',template_id=uuid4(),include_images=True,slide_image_policies={3:'required'})
        o=preview_outline()
        ds=authored(p.spec,b,o)
        before=p.model_dump_json()
        first=prepare(b.template_id,b,o,p.spec,ds)
        assert first==prepare(b.template_id,b,o,p.spec,ds)
        plan=first[2][2]['media']
        assert plan['prompt'].startswith(o.slides[2].image_prompt)
        assert plan['aspect']>0 and 'headline' in plan['slots']
        assert p.model_dump_json()==before
        b.include_images=False
        assert all(d.role!='media' for d in authored(p.spec,b,o))


def test_install_replay_export_and_snapshot(client,app,brief):
    added=client.post('/api/templates/professional')
    assert added.status_code==200,added.text
    rows=added.json()
    assert len(rows)==5 and client.post('/api/templates/professional').json()==[]
    tid=rows[0]['id']
    package=client.get(f'/api/templates/{tid}/package').json()
    assert package['version']=='2.0'
    assert client.post('/api/templates/import',json=package).status_code==201
    assert client.post('/api/templates/import',json={**package,'version':'1.0'}).status_code==422
    design=dict(style='template',template_id=tid,template_variant='inverse',include_images=False)
    preview=client.post(f'/api/templates/{tid}/preview',json={'design':design})
    assert preview.status_code==200,preview.text
    assert len(preview.json()['slides'])==3
    project=text_project(client,brief)
    pid=project['id']
    base='/api/projects/'+pid
    outline=project['storyboard']['outline']
    approved=client.post(base+'/storyboard/approve',json={'revision':project['revision'],'outline':outline}).json()
    response=client.post(base+'/design',json={'revision':approved['revision'],'design':design})
    assert response.status_code==202,response.text
    run=wait_run(client,pid,90)
    assert run['status']=='completed',run
    with app.state.store.session() as session:
        p=session.get(Project,pid)
        deck=Presentation.model_validate(p.presentation)
        assert p.template_snapshot['spec']==package['spec']
        assert len(session.get(Run,run['id']).artifacts['professional_pages'])==3
    assert client.delete(f'/api/templates/{tid}?revision=1').is_success
    saved=client.get(base).json()
    assert Presentation.model_validate(saved['presentation'])==deck
    assert Presentation.model_validate_json((app.state.store.project_dir(pid)/'presentation.json').read_bytes())==deck
    assert deck.theme.background==package['spec']['variants'][0]['colors']['background']
    assert [s.title for s in deck.slides]==[s['title'] for s in outline['slides']]
    assert client.post(base+'/design',json={'revision':saved['revision'],'design':design}).status_code==409


@pytest.mark.parametrize('kind',['bleed','scene','collage','integrated','transparent','layered','framed','edge','editorial'])
def test_media_recipe_measured(kind):
    from app.adaptive import page,bind
    raw=collection()[0].model_dump(mode='json')
    r=next(r for r in raw['spec']['professional']['recipes'] if r['role']=='media')
    r.update(placement=kind,motifs=['orbit'] if kind=='layered' else ['none'])
    p=TemplatePackage.model_validate(raw)
    b=Brief(name='Research',topic='Portable meter',slide_count=1,include_images=True,image_policy='required')
    o=preview_outline()
    o.slides=o.slides[2:3]
    ds=authored(p.spec,b,o)
    deck,spec,plans=prepare(uuid4(),b,o,p.spec,ds)
    slide,report=page(deck,spec,b,o,0,ds[0],fonts=bind(deck,spec,b))
    assert not report['fallback']
    media=[e for e in slide.elements if e.kind=='image']
    assert len(media)==(2 if kind in ('scene','collage') else 1)
    if kind in ('bleed','scene'):
        assert media[0].width==deck.width
        assert media[0].image_media.overlap_policy=='explicit_background'
        panel=next(e for e in slide.elements if e.shape_purpose=='background_panel')
        for e in slide.elements:
            if e.kind=='text':
                assert panel.x<=e.x and e.x+e.width<=panel.x+panel.width+.01
                assert media[0].z_index<panel.z_index<e.z_index


def test_table_cells_and_deterministic_replay():
    from app.adaptive import page,bind
    b=Brief(name='QA',topic='Approved rows',slide_count=1,include_images=False)
    o=preview_outline()
    o.slides=o.slides[:1]
    o.slides[0].bullets=['Показатель | Значение','Пилот | 68%','Цель | 72%']
    p=collection()[0]
    ds=authored(p.spec,b,o)
    deck,spec,_=prepare(uuid4(),b,o,p.spec,ds)
    fonts=bind(deck,spec,b)
    slide,r=page(deck,spec,b,o,0,ds[0],fonts=fonts)
    assert len({e.group_id for e in slide.elements if e.group_id})==6
    assert slide==page(deck,spec,b,o,0,ds[0],fonts=fonts)[0]


def test_checkpoint_plan_with_interruption():
    from app.adaptive_director import direct,Selection
    class Planner:
        calls=0
        async def planning(self,*args,**kwargs):
            self.calls+=1
            return Selection(picks=[0]*kwargs['json_schema']['properties']['picks']['minItems'])
    p=collection()[1]
    b=Brief(name='Test',topic='Approved pages',slide_count=10)
    o=preview_outline()
    o.slides*=2
    state={}
    provider=Planner()
    def interrupted():
        raise RuntimeError('stop')
    with pytest.raises(RuntimeError,match='stop'):
        asyncio.run(direct(p.spec,b,o,provider,state,interrupted))
    assert len(state['choices'])==8
    result=asyncio.run(direct(p.spec,b,o,provider,state,lambda:None))
    assert len(result)==10 and provider.calls==2
    b.name='Changed'
    with pytest.raises(ValueError,match='changed'):
        asyncio.run(direct(p.spec,b,o,provider,state,lambda:None))


def test_cancel_after_measured_page_and_resume(client,app,brief):
    import time
    p=text_project(client,brief)
    pid=p['id']
    base='/api/projects/'+pid
    approved=client.post(base+'/storyboard/approve',json={'revision':p['revision'],'outline':p['storyboard']['outline']}).json()
    tid=client.post('/api/templates/professional').json()[2]['id']
    design=dict(style='template',template_id=tid,include_images=False)
    assert client.post(base+'/design',json={'revision':approved['revision'],'design':design}).status_code==202
    deadline=time.monotonic()+70
    while time.monotonic()<deadline:
        run=client.get(base+'/runs').json()[0]
        if run['status']=='running' and run['progress']>0:
            break
        time.sleep(.05)
    assert run['status']=='running' and run['stage']=='compose'
    rid=run['id']
    assert client.post(f'/api/runs/{rid}/cancel').is_success
    with app.state.store.session() as session:
        saved=session.get(Run,rid).artifacts['professional_partial'][0]['slide']
    assert client.post(f'/api/runs/{rid}/resume').status_code==202
    run=wait_run(client,pid,90)
    assert run['status']=='completed',run
    assert client.get(base).json()['presentation']['slides'][0]==saved
