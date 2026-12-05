"""Composition acceptance: native structure, measured fit, bounded ranking/resume."""
import json
from collections import Counter
from typing import get_args
from uuid import uuid4

import pytest
from pydantic import ValidationError
from app.schemas import CompositionSpec,LayoutFamily,Element,Slide,Presentation,Brief
from app.composition import choose,candidate_specs,default_spec,MAX_CANDIDATES
from app.composition_layouts import annotate,arrange
from app.composition_qa import assess
from app.design_system import profile_from_deck
from app.presentation import compose
from app.visual_design import compose_base
from app.renderers.engine import measure_candidates,export_pdf
from app.providers.text import MockProvider
from app.db import Run
from test_visual import approved
from conftest import wait_run


def fixture_deck():
    from composition_fixture import fixture
    outline,scenes=fixture();brief=Brief(name='QA',topic='Approved material',include_images=True,style='midnight')
    deck=compose(str(uuid4()),brief.model_copy(update={'include_images':False}),outline,'mock','fixture');profile=profile_from_deck(deck,brief)
    deck=compose_base(deck,outline,scenes,brief,'mock','fixture',profile)
    deck.slides=[annotate(s,scene) for s,scene in zip(deck.slides,scenes)]
    return deck,scenes,profile


def test_versioned_spec_rejects_code_instead_of_executing_and_validates_placement():
    with pytest.raises(ValidationError):CompositionSpec(css='body{display:none}')
    with pytest.raises(ValidationError):CompositionSpec(layout_family='<script>')
    with pytest.raises(ValidationError):CompositionSpec(layout_family='media-left',media_placement='right')
    with pytest.raises(ValidationError):CompositionSpec(layout_family='text-only',media_placement='bottom')
    with pytest.raises(ValidationError):Element(kind='text',shape_purpose='diagram_node',text='x',x=0,y=0,width=100,height=100)
    deck,_,_=fixture_deck();old=deck.model_dump(mode='json');old['schema_version']='1.12'
    assert Presentation.model_validate(old).schema_version=='1.14'


@pytest.mark.parametrize('index',[1,2,3,4])
def test_media_preserves_groups_panels_connections_and_exact_text(index):
    deck,scenes,profile=fixture_deck();slide=deck.slides[index];before=deck.model_dump_json()
    result,report=choose(deck,slide,default_spec(slide,scenes[index],index,len(deck.slides)),profile)
    assert deck.model_dump_json()==before
    assert Counter(e.text for e in result.elements if e.kind=='text')==Counter(e.text for e in slide.elements if e.kind=='text')
    assert {(e.id,e.group_id,e.shape_purpose,e.connector_from,e.connector_to) for e in result.elements}=={(e.id,e.group_id,e.shape_purpose,e.connector_from,e.connector_to) for e in slide.elements}
    assert 1<len(report['candidates'])<=MAX_CANDIDATES
    assert report['score']==max(c['score'] for c in report['candidates'] if c['valid'])
    assert any(e.shape_purpose in ('semantic_container','diagram_node') for e in result.elements)


def test_all_fourteen_families_render_as_editable_ir_and_pdf():
    deck,scenes,profile=fixture_deck();candidates=[]
    for family in get_args(LayoutFamily):
        index=2 if family=='bento' else 1 if family=='comparison' else 3 if family=='process' else 0
        source=deck.slides[index].model_copy(deep=True)
        needs_media=family.startswith(('media-','full-bleed-')) or family=='asymmetric-split'
        if needs_media and not any(e.kind=='image' for e in source.elements):
            source.elements.append(Element(kind='image',x=800,y=240,width=416,height=368,image_prompt='QA image'))
        # Structured families are also checked with media; text-only never hides it.
        media=any(e.kind=='image' for e in source.elements)
        placement='left' if family.endswith('-left') else 'bottom' if family=='media-bottom' else 'right' if media else 'none'
        spec=CompositionSpec(layout_family=family,media_placement=placement,content_density='compact' if family=='bento' else 'regular')
        result=arrange(source,spec,profile);candidates.append((source,result,spec))
    assert len(candidates)==14
    for start in range(0,len(candidates),6):
        batch=candidates[start:start+6];rows=measure_candidates(deck,[c for _,c,_ in batch])
        for (original,candidate,spec),measure in zip(batch,rows):
            report=assess(deck,original,candidate,profile,measure,spec)
            assert report['valid'],(spec.layout_family,report['critical'])
    # Unique IDs when combining independently copied fixtures into a normal deck.
    assert export_pdf(deck.model_copy(update={'slides':[candidates[0][1]]})).startswith(b'%PDF')


def test_best_candidate_is_selected_after_all_candidates_are_evaluated(monkeypatch):
    import app.composition as engine
    import app.renderers.engine as renderer
    deck,scenes,profile=fixture_deck();slide=deck.slides[1];seen=[]
    def measured(deck,candidates,*args):return [[] for _ in candidates]
    def ranked(*args):
        seen.append(args[2].composition.model_dump_json())
        return {'valid':True,'score':len(seen),'critical':[]}
    monkeypatch.setattr(renderer,'measure_candidates',measured);monkeypatch.setattr(engine,'assess',ranked)
    result,report=choose(deck,slide,default_spec(slide,scenes[1]),profile)
    assert len(seen)==report['candidate_count']<=6 and len(seen)>1
    assert result.composition.model_dump_json()==seen[-1]


def test_critical_content_group_overlap_and_font_checks_reject_candidate():
    deck,scenes,profile=fixture_deck();source=deck.slides[1];spec=default_spec(source,scenes[1]);candidate=arrange(source,spec,profile)
    body=next(e for e in candidate.elements if e.kind=='text' and e.role=='body')
    body.text='Unauthorized rewrite';body.group_id=None;body.font_size=16
    image=next(e for e in candidate.elements if e.kind=='image');image.x=body.x;image.y=body.y
    report=assess(deck,source,candidate,profile,[],spec)
    assert not report['valid'] and 'text_changed' in report['critical'] and 'semantic_structure_changed' in report['critical']
    assert any(k.startswith('content_overlap') for k in report['critical'])


def test_adding_media_to_existing_cards_retains_all_panels_and_semantic_groups():
    from app.slide_tools import Draft
    deck,_,_=fixture_deck();deck.generation['composition_version']='2.0'
    slide=deck.slides[2];slide.elements=[e for e in slide.elements if e.kind!='image']
    before={(e.id,e.group_id,e.shape_purpose) for e in slide.elements};draft=Draft(deck,slide)
    draft.call('add_image_block',{'prompt':'An existing illustration slot, no raster generation','frame':'soft'})
    draft.call('set_layout',{'layout':'media_right'})
    assert before<={(e.id,e.group_id,e.shape_purpose) for e in draft.slide.elements}
    assert len([e for e in draft.slide.elements if e.kind=='image'])==1
    assert draft.composition_report['score']==max(c['score'] for c in draft.composition_report['candidates'] if c['valid'])


def test_container_layer_occlusion_and_cross_group_collision_are_critical():
    deck,scenes,profile=fixture_deck();source=deck.slides[1];spec=default_spec(source,scenes[1]);candidate=arrange(source,spec,profile)
    panels=[e for e in candidate.elements if e.shape_purpose=='semantic_container']
    panels[0].z_index=20;panels[1].x=panels[0].x
    report=assess(deck,source,candidate,profile,[],spec)
    assert not report['valid'] and 'group_overlap' in report['critical']
    assert any(c.startswith('container_hides_text') for c in report['critical'])


def test_no_candidate_failure_preserves_draft_and_carries_diagnostic_report(monkeypatch):
    import app.composition as engine
    import app.renderers.engine as renderer
    deck,scenes,profile=fixture_deck();source=deck.slides[0];before=source.model_dump_json()
    monkeypatch.setattr(renderer,'measure_candidates',lambda deck,candidates,*a:[[] for _ in candidates])
    monkeypatch.setattr(engine,'assess',lambda *a:dict(valid=False,score=0,critical=['text_overflow']))
    with pytest.raises(ValueError) as error:choose(deck,source,default_spec(source,scenes[0]),profile)
    assert error.value.report['candidate_count']<=6 and source.model_dump_json()==before


def test_geometry_only_rejections_keep_diagnostics_without_launching_browser(monkeypatch):
    import app.composition as engine
    deck,scenes,profile=fixture_deck();source=deck.slides[1]
    def rejected(*args):raise ValueError('Unsupported geometry')
    monkeypatch.setattr(engine,'arrange',rejected)
    with pytest.raises(ValueError) as error:choose(deck,source,default_spec(source,scenes[1]),profile)
    assert error.value.report['browser_passes']==0 and 1<error.value.report['candidate_count']<=6


async def test_model_wire_schema_excludes_hidden_or_invented_media_per_slide():
    from app.composition import plan
    from app.schemas import Outline
    from composition_fixture import fixture
    outline,scenes=fixture();deck,_,profile=fixture_deck();seen=[]
    class Checked(MockProvider):
        async def planning(self,task,messages,*args,**kwargs):
            data=json.loads(messages[-1]['content']);media=data['scene']['illustration'];schema=kwargs['json_schema']
            placements=schema['properties']['media_placement']['enum'];families=schema['properties']['layout_family']['enum']
            assert ('none' not in placements and 'text-only' not in families) if media else placements==['none']
            if data['position']!=1:assert 'cover' not in families
            if data['position']!=data['total']:assert 'closing' not in families
            assert set(schema['required'])==set(schema['properties']);seen.append(media)
            return await super().planning(task,messages,*args,**kwargs)
    checkpoints=[]
    result=await plan(Checked(),outline,scenes,Brief(name='QA',topic='Approved material'),profile,[],checkpoints.append,16384,4096,30)
    assert len(result)==len(checkpoints)==len(outline.slides) and any(seen) and not all(seen)


def test_opt_in_pipeline_and_scoped_tools_preserve_native_metadata(client,brief):
    p=approved(client,brief);pid=p['id']
    run=client.post(f'/api/projects/{pid}/design',json={'revision':p['revision'],'design':{'semantic_design':True,'composition_engine':'v2','include_images':True,'slide_image_policies':{'1':'required','2':'required','3':'required'}}})
    assert run.status_code==202,run.text
    done=wait_run(client,pid,90);assert done['status']=='completed',done
    p=client.get(f'/api/projects/{pid}').json();deck=p['presentation']
    assert deck['generation']['composition_version']=='2.0' and deck['generation']['visual_version']=='3'
    report=client.get(f'/api/runs/{done["id"]}/visual').json()
    assert len(report['compositions'])==len(report['composition_report'])==5
    assert not report['qa']['overflows']
    from app.slide_tools import Draft
    d=Presentation.model_validate(deck);slide=d.slides[0];draft=Draft(d,slide)
    draft.call('set_layout',{'layout':'media_left'})
    assert {e.id for e in draft.slide.elements}=={e.id for e in slide.elements}
    assert all(e.group_id for e in draft.slide.elements if e.shape_purpose=='semantic_container')
    assert client.get(f'/api/projects/{pid}').json()['presentation']==deck


def test_composition_plan_resume_reuses_successful_model_calls(client,app,brief):
    p=approved(client,brief);pid=p['id'];seen=[]
    class FailOnce(MockProvider):
        failed=False
        async def planning(self,task,messages,*args,**kwargs):
            if task=='composition':
                position=json.loads(messages[-1]['content'])['position'];seen.append(position)
                if position==2 and not self.failed:self.failed=True;raise ValueError('Interrupted composition plan')
            return await super().planning(task,messages,*args,**kwargs)
    provider=FailOnce();app.state.pipeline.registry.get=lambda *a:provider
    response=client.post(f'/api/projects/{pid}/design',json={'revision':p['revision'],'design':{'semantic_design':True,'composition_engine':'v2'}})
    assert response.status_code==202
    failed=wait_run(client,pid,90);assert failed['stage']=='composition' and failed['status']=='failed'
    assert client.get(f'/api/projects/{pid}').json()['presentation'] is None
    assert client.post(f'/api/runs/{failed["id"]}/resume').status_code==202
    assert wait_run(client,pid,90)['status']=='completed'
    assert seen==[1,2,2,3,4,5]


def test_composed_slide_resume_reuses_measured_native_checkpoint(client,app,brief,monkeypatch):
    import app.composition as engine
    p=approved(client,brief);pid=p['id'];actual=engine.choose;seen=[];failed=False
    def interrupted(deck,slide,*args):
        nonlocal failed
        seen.append(slide.title)
        if len(seen)==2 and not failed:failed=True;raise ValueError('Interrupted composition evaluation')
        return actual(deck,slide,*args)
    monkeypatch.setattr(engine,'choose',interrupted)
    response=client.post(f'/api/projects/{pid}/design',json={'revision':p['revision'],'design':{'semantic_design':True,'composition_engine':'v2'}})
    assert response.status_code==202
    run=wait_run(client,pid,90);assert run['status']=='failed' and run['stage']=='compose'
    with app.state.store.session() as session:checkpoint=session.get(Run,run['id']).artifacts['composition_layout_partial'][0]['slide']
    assert client.post(f'/api/runs/{run["id"]}/resume').status_code==202
    assert wait_run(client,pid,90)['status']=='completed'
    p=client.get(f'/api/projects/{pid}').json();assert p['presentation']['slides'][0]==checkpoint
    assert seen.count(p['presentation']['slides'][0]['title'])==1
