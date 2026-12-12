"""Real measured page strategies and checkpointed API generation, no real model."""
from collections import Counter
import pytest
from app.canvas import CanvasSpec,CanvasContext
from app.page_composition import page_policy
from app.page_seed import seed
from app.schemas import Brief,Outline,ArtisticCompositionSpec,Presentation
from app.typography_fonts import Registry,FontStore
from app.design_system import profile_from_deck
from app.typography_engine import choose
from app.experimental_engine import choose_slide
from app.db import Store,Project
from uuid import uuid4
from conftest import wait_run


def owned_page(tmp_path,spec):
    store=Store(tmp_path/'page-owned');store.migrate();pid=str(uuid4())
    brief=Brief(name='Owned page',topic='Measured native page',canvas=spec)
    with store.session.begin() as s:s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
    outline=Outline(slides=[{'title':'A measured page title','purpose':'Owned source','bullets':['First exact approved paragraph.','Second exact approved paragraph.']}])
    deck=seed(pid,brief,outline,'mock','fixture');rules=page_policy(CanvasContext.resolve(spec))
    Registry(store,pid).bind(deck,rules,brief)
    return store,deck,rules,FontStore(store).loader(pid)


@pytest.mark.parametrize('spec',[CanvasSpec(width=210,height=297,unit='mm',preset='a4'),CanvasSpec(width=297,height=210,unit='mm',preset='a4'),CanvasSpec(width=900,height=900,raster_dpi=96)])
def test_classic_editorial_real_measurements_on_owning_canvas(tmp_path,spec):
    store,deck,rules,fonts=owned_page(tmp_path,spec);source=deck.slides[0]
    try:
        selected,report=choose(deck,source,source.composition,profile_from_deck(deck),font_loader=fonts,policy=rules)
        assert report['version']=='canvas-classic.v1' and not report['fallback']
        assert report['measurement_rounds']==2 and report['candidate_count']<=6
        assert Counter(e.text for e in source.elements if e.kind=='text')==Counter(e.text for e in selected.elements if e.kind=='text')
        deck.slides[0]=selected;Presentation.model_validate(deck.model_dump(mode='json'))
        after,editorial=choose_slide(deck,selected,0,font_loader=fonts,policy=rules)
        assert not editorial['fallback'] and editorial['version']=='canvas-editorial.v1'
        assert all(a['canvas_sha256']==CanvasContext.resolve(spec).sha256 for a in editorial['alternatives'])
    finally:store.engine.dispose()


def test_page_workflow_finishes_in_existing_pipeline(client,brief):
    from test_visual import approved
    spec=CanvasSpec(width=210,height=297,unit='mm',preset='a4',raster_dpi=96)
    p=approved(client,{**brief,'canvas':spec.model_dump(mode='json')})
    response=client.post(f"/api/projects/{p['id']}/design",json={'revision':p['revision'],'design':{'style':'editorial','include_images':False,'experimental_design':'kimi-editorial-v1',
        'semantic_design':False,'composition_engine':'v2','typography_engine':'v2','art_direction_engine':'legacy','deck_director':'legacy'}})
    assert response.status_code==202,response.text
    run=wait_run(client,p['id'],90);assert run['status']=='completed',run
    result=client.get(f"/api/projects/{p['id']}").json()['presentation']
    assert result['schema_version']=='1.19' and result['canvas']['preset']=='a4'
    assert result['generation']['experimental_design_version']=='canvas-editorial.v1'


@pytest.mark.parametrize('citations',[[[],[]],[[0],[0]]])
def test_process_citations_never_drop_or_duplicate_approved_bullets(citations):
    pid=str(uuid4());spec=CanvasSpec(width=210,height=297,unit='mm')
    brief=Brief(name='Owned process',topic='Exact approved process',canvas=spec)
    outline=Outline(slides=[{'title':'Process','purpose':'Preservation','bullets':['First exact paragraph','Second exact paragraph','Third exact paragraph']}])
    scene={'kind':'process','nodes':[{'label':'Input','bullet_indices':citations[0]},{'label':'Result','bullet_indices':citations[1]}],
        'edges':[{'source':0,'target':1}],'shared_bullet_indices':[]}
    deck=seed(pid,brief,outline,'authored-fixture','none',scenes=[scene])
    texts=Counter(e.text for e in deck.slides[0].elements if e.kind=='text')
    assert all(texts[text]==1 for text in outline.slides[0].bullets)
    assert len([e for e in deck.slides[0].elements if e.kind=='connector'])==1


def test_page_measurement_cache_is_scoped_to_density_and_final_geometry_is_fresh(tmp_path):
    from app.composition_context import build_context
    from app.composition_measurement import MeasurementSession
    from app.page_composition import CanvasStrategy
    from app.measured_composition import compose
    from app.composition_checkpoints import identity,verify_identity
    spec=CanvasSpec(width=210,height=297,unit='mm',raster_dpi=96)
    store,deck,rules,fonts=owned_page(tmp_path,spec)
    try:
        session=MeasurementSession()
        def measure():return compose(build_context(deck,deck.slides[0],policy=rules,font_loader=fonts),CanvasStrategy(),session=session)
        first,cold=measure();second,warm=measure()
        assert first==second and warm['probe_cache_hits']>0 and warm['probe_cache_misses']==0
        assert warm['measurement_rounds']==2 and warm['shared_core']['measurements']['candidates']
        old=identity(deck,deck.slides[0],policy=rules,phase='classic',position=0,font_loader=fonts)
        deck.canvas=spec.model_copy(update={'raster_dpi':192})
        _,different=measure();assert different['probe_cache_misses']>0
        with pytest.raises(ValueError):verify_identity(old,identity(deck,deck.slides[0],policy=rules,phase='classic',position=0,font_loader=fonts))
    finally:store.engine.dispose()


@pytest.mark.parametrize('phase',['compose','experimental_design','rich'])
def test_page_actual_cancel_drain_and_resume_reuses_completed_native_prefix(client,app,brief,monkeypatch,phase):
    import time
    from threading import Event,Timer
    from app.db import Run
    from test_visual import approved
    import app.typography_engine as classic
    import app.experimental_engine as editorial
    engine=classic if phase=='compose' else editorial
    name='choose' if phase=='compose' else 'choose_slide'
    actual=getattr(engine,name);entered=Event();release=Event();seen=[]
    def held(deck,slide,*args,**kwargs):
        seen.append(str(slide.id))
        if len(seen)==2:entered.set();assert release.wait(25)
        return actual(deck,slide,*args,**kwargs)
    monkeypatch.setattr(engine,name,held)
    spec=CanvasSpec(width=210,height=297,unit='mm',raster_dpi=96)
    project=approved(client,{**brief,'canvas':spec.model_dump(mode='json')});pid=project['id']
    r=client.post(f'/api/projects/{pid}/design',json={'revision':project['revision'],'design':{'include_images':False,
        'experimental_design':'kimi-rich-v1' if phase=='rich' else 'kimi-editorial-v1' if phase=='experimental_design' else 'legacy'}})
    assert r.status_code==202,r.text
    assert entered.wait(30),'Real measured pipeline did not reach its second page'
    run=client.get(f'/api/projects/{pid}/runs').json()[0];rid=run['id']
    key='canvas_layout_partial' if phase=='compose' else 'experimental_design_partial'
    with app.state.store.session() as s:
        saved=s.get(Run,rid).artifacts[key][0]['slide']
    fonts_before={f['id'] for f in client.get(f'/api/projects/{pid}/assets/fonts').json()}
    Timer(.2,release.set).start()
    assert client.post(f'/api/runs/{rid}/cancel').status_code==200
    assert client.get(f'/api/projects/{pid}/runs').json()[0]['status']=='cancelled'
    assert client.post(f'/api/runs/{rid}/resume').status_code==202
    result=wait_run(client,pid,90);assert result['status']=='completed',result
    current=client.get(f'/api/projects/{pid}').json()['presentation']
    assert current['slides'][0]==saved and seen.count(seen[0])==1
    assert {f['id'] for f in client.get(f'/api/projects/{pid}/assets/fonts').json()}==fonts_before


@pytest.mark.parametrize('case,component',[
    ('a4-text','hero-statement.v1'),('a4-diagram','rich-process.v1'),
    ('a4-comparison','rich-comparison.v1'),('a4-groups','adaptive-bento.v1'),
    ('landscape-media','image-and-caption.v1')])
def test_rich_components_real_chromium_preserve_native_source(tmp_path,case,component):
    from canvas_acceptance_fixture import source as fixture
    from app.assets import AssetStore
    from app.composition_context import build_context
    from app.measured_composition import compose
    from app.rich_strategy import RichStrategy,RICH_VERSION
    from app.preservation import violations
    from uuid import UUID
    pid=str(uuid4());brief,deck=fixture(case,pid);store=Store(tmp_path/case);store.migrate()
    with store.session.begin() as s:s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
    try:
        rules=page_policy(CanvasContext.from_presentation(deck));Registry(store,pid).bind(deck,rules,brief)
        context=build_context(deck,deck.slides[0],policy=rules,font_loader=FontStore(store).loader(pid),image_loader=AssetStore(store).loader(pid))
        selected,report=compose(context,RichStrategy())
        assert report['version']==RICH_VERSION and report['candidate_count']<=6
        assert any(r.get('component')==component for r in report['candidates'])
        assert not violations(deck.slides[0],selected)
        assert Counter(e.text for e in deck.slides[0].elements if e.kind=='text')==Counter(e.text for e in selected.elements if e.kind=='text')
        assert {e.id for e in deck.slides[0].elements}=={e.id for e in selected.elements}
        assert report['shared_core']['version']=='shared-measured-composition.v1'
        assert report['model_calls']==report['gpu_calls']==0
    finally:store.engine.dispose()


def test_rich_registry_is_typed_and_source_bound():
    from app.rich_components import REGISTRY,manifest
    assert len(REGISTRY)==5 and len(manifest())==5
    assert all(c.child_ids=='stable-source-element-ids' for c in REGISTRY.values())
    assert all(c.native_compilation.endswith('ir1.19') for c in REGISTRY.values())
    assert all('object_protection' in c.preservation for c in REGISTRY.values())


def test_rich_page_workflow_uses_existing_checkpointed_pipeline(client,brief):
    from test_visual import approved
    spec=CanvasSpec(width=210,height=297,unit='mm',preset='a4',raster_dpi=96)
    p=approved(client,{**brief,'canvas':spec.model_dump(mode='json')})
    response=client.post(f"/api/projects/{p['id']}/design",json={'revision':p['revision'],'design':{'style':'editorial','include_images':False,'experimental_design':'kimi-rich-v1',
        'semantic_design':False,'composition_engine':'v2','typography_engine':'v2','art_direction_engine':'legacy','deck_director':'legacy'}})
    assert response.status_code==202,response.text
    run=wait_run(client,p['id'],90);assert run['status']=='completed',run
    result=client.get(f"/api/projects/{p['id']}").json()['presentation']
    assert result['generation']['experimental_design_version']=='canvas-rich.v1'
    report=client.get(f"/api/runs/{run['id']}/visual").json()['experimental_design_report']
    assert report['version']=='canvas-rich.v1' and report['model_calls']==0
