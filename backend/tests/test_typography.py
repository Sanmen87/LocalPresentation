import json
from collections import Counter
from pathlib import Path
from uuid import UUID,uuid4
import pytest
from pydantic import ValidationError
from app.schemas import Element,AdaptiveCompositionSpec,Presentation,Brief
from app.typography_contracts import TextStyle,TextSpan,TypographyPolicy
from app.typography_policy import policy,PAIRS,text_segments
from app.typography_fonts import Registry,local_face,describe,coverage,valid_weight,FontStore
from app.typography_layout import assign_roles
from app.typography_engine import choose
from app.typography_scoring import WEIGHTS
from app.db import Store,Project,Run
from app.presentation import compose
from app.design_system import profile_from_deck
from app.visual_design import compose_base
from app.composition_layouts import annotate
from app.renderers.engine import export_pdf,render_html
from typography_fixture import typography_fixture
from test_visual import approved
from conftest import wait_run


def owned(tmp_path,index=0):
    store=Store(tmp_path/'owned');store.migrate();pid=str(uuid4());p=policy()
    outline,scenes,specs=typography_fixture();brief=Brief(name='QA',topic='Typography fixture',style='midnight')
    with store.session.begin() as s:s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
    outline=type(outline)(slides=[outline.slides[index]]);base=compose(pid,brief,outline,'mock','fixture');profile=profile_from_deck(base)
    deck=compose_base(base,outline,[scenes[index]],brief,'mock','fixture',profile);spec=AdaptiveCompositionSpec(**specs[index])
    if index==1:spec.visual_emphasis='question'
    if index==8:spec.visual_emphasis='metric'
    deck.slides=[assign_roles(annotate(deck.slides[0],scenes[index]),spec,p)];registry=Registry(store,pid);fonts=registry.bind(deck,p)
    return store,deck,spec,profile,p,fonts


def test_dense_grouped_quote_uses_a_readable_lead_instead_of_hero_minimum(tmp_path):
    store,existing,_,_,p,_=owned(tmp_path)
    outline,scenes,_=typography_fixture();outline=type(outline)(slides=[outline.slides[7]])
    scene=dict(scenes[5],nodes=[dict(label=label,bullet_indices=[i]) for i,label in enumerate(['Контекстное окно','Целостность данных','Общие ресурсы GPU'])])
    pid=str(existing.project_id)
    brief=Brief(name='QA dense cards',topic='Bounded measured emphasis',style='midnight')
    base=compose(pid,brief,outline,'mock','fixture');profile=profile_from_deck(base)
    deck=compose_base(base,outline,[scene],brief,'mock','fixture',profile)
    spec=AdaptiveCompositionSpec(layout_family='bento',visual_emphasis='key_statement',emphasis_quote=outline.slides[0].bullets[0],spacing='relaxed',grouping='grid')
    deck.slides=[assign_roles(annotate(deck.slides[0],scene),spec,p)];Registry(store,pid).bind(deck,p)
    result,report=choose(deck,deck.slides[0],spec,profile,font_loader=FontStore(store).loader(pid),policy=p)
    assert any(e.text_style and e.text_style.dominant and e.text_style.role=='lead' for e in result.elements)
    assert any(r['valid'] for r in report['candidates'])
    assert Counter(e.text for e in result.elements if e.kind=='text')==Counter(e.text for e in deck.slides[0].elements if e.kind=='text')


def test_span_offsets_are_codepoints_and_quote_existing_text_without_markup():
    e=Element(kind='text',x=0,y=0,width=600,height=100,text='🙂 Проверка <script>',text_style=TextStyle(spans=[TextSpan(start=2,end=10,text='Проверка',color='#123456')]))
    assert ''.join(s['text'] for s in text_segments(e))==e.text
    with pytest.raises(ValidationError):Element.model_validate({**e.model_dump(),'text':'Changed'})
    with pytest.raises(ValidationError):TextSpan(start=0,end=1,text='A',color='url(anything)')
    with pytest.raises(ValidationError):AdaptiveCompositionSpec(html='<script>')


def test_policy_is_complete_bounded_and_font_styles_are_six_local_pairs():
    assert len(PAIRS)==6
    for name in PAIRS:
        p=policy(name);assert len(p.roles)==16 and p.max_font_probes==6 and p.max_measurement_rounds==2
        assert all(r.minimum<=r.preferred<=r.maximum<=100 for r in p.roles.values())
    with pytest.raises(ValidationError):TypographyPolicy(roles={})
    assert all(abs(sum(w.values())-1)<.00001 for w in WEIGHTS.values())


def test_physical_fonts_cyrillic_weights_and_missing_glyphs_are_explicit():
    meta=describe(local_face('Arial',400).read_bytes());coverage(meta,'Русский текст Ёж')
    assert valid_weight(meta,700)==400 and meta['cyrillic']
    with pytest.raises(ValueError,match='glyphs'):coverage(meta,'\U0010ffff')


@pytest.mark.parametrize('index',[0,1,2,3,4,5,6,7,8,9,10,11])
def test_acceptance_cases_measured_invariants_and_bounded_probes(tmp_path,index):
    store,deck,spec,profile,p,fonts=owned(tmp_path,index);source=deck.slides[0];before=deck.model_dump_json()
    result,report=choose(deck,source,spec,profile,font_loader=FontStore(store).loader(str(deck.project_id)),policy=p)
    assert deck.model_dump_json()==before
    assert Counter(e.text for e in source.elements if e.kind=='text')==Counter(e.text for e in result.elements if e.kind=='text')
    assert {(e.id,e.group_id,e.shape_purpose,e.connector_from,e.connector_to,e.font_asset_id) for e in source.elements}=={(e.id,e.group_id,e.shape_purpose,e.connector_from,e.connector_to,e.font_asset_id) for e in result.elements}
    assert report['candidate_count']<=6 and report['browser_sessions']==1 and report['measurement_rounds']==2
    assert report['font_probes']<=6*6*30
    assert report['score']==max(r['score'] for r in report['candidates'] if r['valid'])
    assert all(f['isCustomFont'] for values in report['font_audit'].values() for f in values if f['glyphCount'])
    if index==0:assert next(e for e in result.elements if e.role=='title').font_size>=64
    if index==8:assert any(e.text_style and e.text_style.role=='metric' and e.font_size>=64 for e in result.elements)
    if index==10:assert next(e for e in result.elements if e.role=='title').height>100
    assert export_pdf(deck.model_copy(update={'slides':[result]}),font_loader=FontStore(store).loader(str(deck.project_id))).startswith(b'%PDF')
    store.engine.dispose()


def test_custom_font_id_is_not_replaced_and_synthetic_weight_is_not_used(tmp_path):
    store,deck,spec,profile,p,_=owned(tmp_path,11);source=deck.slides[0];custom=next(e.font_asset_id for e in source.elements if e.kind=='text')
    for e in source.elements:
        if e.kind=='text':e.font_asset_id=custom
    registry=Registry(store,str(deck.project_id));registry.bind(deck,p)
    assert all(e.font_asset_id==custom for e in deck.slides[0].elements if e.kind=='text')
    meta=describe(registry.fonts.get(str(deck.project_id),str(custom)))
    assert all(meta['weight_min']<=e.weight<=meta['weight_max'] for e in deck.slides[0].elements if e.kind=='text')
    store.engine.dispose()


def test_frozen_face_snapshot_resumes_without_rereading_system_fonts(tmp_path,monkeypatch):
    import app.typography_fonts as module
    store,deck,spec,profile,p,faces=owned(tmp_path,0);expected={str(e.id):e.font_asset_id for e in deck.slides[0].elements if e.kind=='text'}
    fresh=deck.model_copy(deep=True);fresh.theme.font_asset_id=None
    for e in fresh.slides[0].elements:
        if e.kind=='text':e.font_asset_id=None;e.font_family='Arial'
    def missing(*args):raise ValueError('System fonts were changed or removed')
    monkeypatch.setattr(module,'local_face',missing)
    Registry(store,str(deck.project_id)).bind(fresh,p,frozen=faces)
    assert {str(e.id):e.font_asset_id for e in fresh.slides[0].elements if e.kind=='text'}==expected
    store.engine.dispose()


def test_one_overflowing_candidate_is_rejected_without_aborting_valid_variants(tmp_path,monkeypatch):
    import app.typography_engine as engine
    store,deck,spec,profile,p,_=owned(tmp_path,2);actual=engine.adapt;calls=0
    def broken_first(*args):
        nonlocal calls
        result=actual(*args);calls+=1
        if calls==1:next(e for e in result.elements if e.kind=='text').x=1280
        return result
    monkeypatch.setattr(engine,'adapt',broken_first)
    result,report=engine.choose(deck,deck.slides[0],spec,profile,font_loader=FontStore(store).loader(str(deck.project_id)),policy=p)
    assert any('geometry_validation' in r['critical'] for r in report['candidates'])
    assert result and report['score']==max(r['score'] for r in report['candidates'] if r['valid'])
    store.engine.dispose()


def test_empty_structured_focus_does_not_randomly_emphasize_first_parallel_card(tmp_path):
    store,deck,spec,profile,p,_=owned(tmp_path,5)
    for e in deck.slides[0].elements:e.text_style=None
    spec.visual_emphasis='content';result=assign_roles(deck.slides[0],spec,p)
    assert all(not e.text_style.dominant for e in result.elements if e.kind=='text' and e.role=='body')
    assert next(e for e in result.elements if e.role=='title').text_style.dominant
    store.engine.dispose()


def test_local_font_resolver_is_revision_checked_and_deduplicates(client,brief):
    project=client.post('/api/projects',json=brief).json();pid=project['id']
    payload={'revision':project['revision'],'family':'Arial','weight':400}
    a=client.post(f'/api/projects/{pid}/assets/fonts/resolve',json=payload);assert a.status_code==201,a.text
    b=client.post(f'/api/projects/{pid}/assets/fonts/resolve',json=payload);assert a.json()['id']==b.json()['id']
    assert a.json()['weight_min']==a.json()['weight_max']==400 and a.json()['cyrillic']
    assert client.post(f'/api/projects/{pid}/assets/fonts/resolve',json={**payload,'revision':99}).status_code==409
    assert len(client.get('/api/typography').json()['profiles'])==6


def test_adaptive_workflow_uses_same_two_planning_calls_per_slide_and_resumes(client,app,brief):
    from app.providers.text import MockProvider
    project=approved(client,brief);pid=project['id'];seen=[]
    class Count(MockProvider):
        failed=False
        async def planning(self,task,messages,*args,**kwargs):
            payload=json.loads(messages[-1]['content']);seen.append((task,payload.get('position')))
            if task=='composition':
                assert 'emphasis_quote' in kwargs['json_schema']['required']
                if payload['position']==2 and not self.failed:self.failed=True;raise ValueError('Typography checkpoint interruption')
            return await super().planning(task,messages,*args,**kwargs)
    app.state.pipeline.registry.get=lambda *a:provider
    provider=Count()
    r=client.post(f'/api/projects/{pid}/design',json={'revision':project['revision'],'design':{'semantic_design':True,'composition_engine':'v2','typography_engine':'v2','include_images':False}})
    assert r.status_code==202,r.text
    run=wait_run(client,pid,90);assert run['status']=='failed' and run['stage']=='composition'
    assert client.post(f'/api/runs/{run["id"]}/resume').status_code==202
    final=wait_run(client,pid,90);assert final['status']=='completed',final
    project=client.get(f'/api/projects/{pid}').json();deck=project['presentation'];assert deck['generation']['composition_version']=='2.1'
    assert len([c for c in seen if c[0]=='visual'])==5 and len([c for c in seen if c[0]=='composition'])==6
    assert deck['generation']['typography_version']=='2.0' and all(e['font_asset_id'] for s in deck['slides'] for e in s['elements'] if e['kind']=='text')
    report=client.get(f'/api/runs/{final["id"]}/visual').json();assert len(report['composition_report'])==5 and report['typography_fonts']['faces']


def test_layout_resume_keeps_font_faces_source_ids_and_completed_typography(client,app,brief,monkeypatch):
    import app.typography_engine as engine
    project=approved(client,brief);pid=project['id'];actual=engine.choose;seen=[];failed=False
    def interrupted(deck,slide,*args,**kwargs):
        nonlocal failed
        seen.append(slide.title)
        if len(seen)==2 and not failed:failed=True;raise ValueError('Interrupted typography layout')
        return actual(deck,slide,*args,**kwargs)
    monkeypatch.setattr(engine,'choose',interrupted)
    r=client.post(f'/api/projects/{pid}/design',json={'revision':project['revision'],'design':{'semantic_design':True,'composition_engine':'v2','typography_engine':'v2','include_images':False}});assert r.status_code==202
    run=wait_run(client,pid,90);assert run['stage']=='compose' and run['status']=='failed'
    with app.state.store.session() as s:saved=s.get(Run,run['id']).artifacts['composition_layout_partial'][0]['slide']
    font_ids={f['id'] for f in client.get(f'/api/projects/{pid}/assets/fonts').json()}
    assert client.post(f'/api/runs/{run["id"]}/resume').status_code==202
    result=wait_run(client,pid,90);assert result['status']=='completed',result
    deck=client.get(f'/api/projects/{pid}').json()['presentation'];assert deck['slides'][0]==saved
    assert {f['id'] for f in client.get(f'/api/projects/{pid}/assets/fonts').json()}==font_ids
    assert seen.count(saved['title'])==1


def test_text_rewrite_clears_stale_span_offsets_and_keeps_role():
    from app.regeneration import patch_element
    from app.schemas import ElementPatch
    e=Element(kind='text',x=0,y=0,width=600,height=100,text='Exact quote',text_style=TextStyle(role='lead',spans=[TextSpan(start=0,end=5,text='Exact')]))
    result=patch_element(e,ElementPatch(text='New approved wording'))
    assert result.text=='New approved wording' and result.text_style.role=='lead' and result.text_style.spans==[]
