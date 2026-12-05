import asyncio,json
from copy import deepcopy
import pytest
from app.schemas import Brief,Outline,OutlineSlide,DesignSelection,ArtisticCompositionSpec
from app.director_contracts import DeckVisualPlan,SlideVisualIntent,DirectorLock
from app.deck_director import plan,icon_shortlist,validate_intents,enforce_policies,snapshot,wire_schema
from app.art_direction import build,snapshot as art_snapshot
from app.providers.text import MockProvider,mock_deck_plan
from app.presentation import compose
from app.design_system import profile_from_deck
from test_visual import approved
from conftest import wait_run

def fixtures(count=3):
    outline=Outline(slides=[OutlineSlide(title=f'Security check {chr(65+i)}',purpose='Explain verification',bullets=['Verify source document.','Protect private data.']) for i in range(count)])
    brief=Brief(name='QA director',topic='Isolated test',slide_count=count,deck_director='v1',context_tokens=16384)
    from uuid import uuid4
    deck=compose(str(uuid4()),brief,outline,'mock','fixture');profile=profile_from_deck(deck);art=build('educational',profile)
    return outline,brief,deck,profile,art

class Counting(MockProvider):
    def __init__(self):self.calls=[];self.fail_at=None;self.wires=[]
    async def planning(self,task,messages,schema,validate,**kw):
        self.calls.append((task,messages))
        self.wires.append(kw.get('json_schema'))
        if self.fail_at==len(self.calls):raise ValueError('Owned section interruption')
        return await super().planning(task,messages,schema,validate,**kw)

def run_plan(provider,outline,brief,profile,art,state=None,output=4096,context=16384):
    artifacts=state if state is not None else {}
    return asyncio.run(plan(provider,outline,brief,profile,art.model_dump(mode='json'),None,artifacts,lambda:None,context,output,30))

def test_global_plan_one_call_no_lecture_or_rewrite_and_closed_contract():
    o,b,d,p,a=fixtures();b.source_text='SECRET FULL LECTURE '*10000
    provider=Counting();result=run_plan(provider,o,b,p,a)
    assert len(provider.calls)==1 and provider.calls[0][0]=='deck_visual'
    assert 'SECRET FULL LECTURE' not in json.dumps(provider.calls)
    assert [v['slide_position'] for v in result['slides']]==[1,2,3]
    assert all(v['icons'] for v in result['slides']) # explicit MOCK, actual Gemma tested separately
    resource=provider.wires[0]['$defs']['VisualResource']['properties']
    assert resource['data_quotes']['maxItems']==0 and 'data_visualization' not in resource['kind']['enum']
    with pytest.raises(ValueError):DeckVisualPlan.model_validate({**result,'html':'<script/>'})
    with pytest.raises(ValueError):DeckVisualPlan.model_validate({**result,'slides':list(reversed(result['slides']))})

def test_hierarchical_plan_resumes_common_strategy_and_completed_sections():
    o,b,d,p,a=fixtures(19);provider=Counting();state={};provider.fail_at=3
    with pytest.raises(ValueError,match='interruption'):run_plan(provider,o,b,p,a,state)
    assert state['deck_visual_partial']['strategy'] and len(state['deck_visual_partial']['slides'])==8
    provider.fail_at=None;result=run_plan(provider,o,b,p,a,state)
    assert len(result['slides'])==19
    assert [t for t,_ in provider.calls].count('deck_strategy')==1
    assert len(state['deck_visual_partial']['calls'])==4
    changed=b.model_copy(update={'audience':'Different audience'})
    with pytest.raises(ValueError,match='input changed'):run_plan(provider,o,changed,p,a,state)

def test_plan_context_failure_is_explicit_preserves_state():
    o,b,d,p,a=fixtures();state={};provider=Counting()
    with pytest.raises(ValueError,match='exceeds context'):run_plan(provider,o,b,p,a,state,context=4096)
    assert not provider.calls and state['deck_visual_partial']['input_sha256']

def test_numeric_wire_quotes_are_exact_source_choices_not_model_inventions():
    o,b,d,p,a=fixtures();o.slides[1].bullets=['30'];provider=Counting();run_plan(provider,o,b,p,a)
    resource=provider.wires[0]['$defs']['VisualResource']['properties']
    assert resource['data_quotes']['items']['enum']==['30']

def test_roles_interpret_generic_title_and_global_icons_do_not_guess_group_order():
    from app.director_layout import prepare_spec
    o,b,d,p,a=fixtures(1);value=run_plan(Counting(),o,b,p,a);value['slides'][0].update(narrative_role='call_to_action',attention_target='title',icons=['check','shield'])
    snapshot(d,value);s=d.slides[0];s.semantic_kind='callout'
    spec=ArtisticCompositionSpec();prepared,reasons=prepare_spec(d,s,spec)
    assert prepared.visual_emphasis=='call_to_action' and prepared.grammar.icons==['check']
    s.semantic_kind='cards';prepared,reasons=prepare_spec(d,s,spec)
    assert not prepared.grammar.icons and 'global_icon_concepts_need_local_ordered_group_binding' in reasons

def test_local_icon_wire_has_meaningful_purpose_without_an_invalid_none_default():
    from app.composition import plan as compose_plan
    o,b,d,p,a=fixtures(1);provider=Counting();global_plan=run_plan(provider,o,b,p,a)
    scene=dict(kind='text',illustration=False,nodes=[],reason='Owned fixture',edges=[],emphasis_index=0,image_prompt='')
    asyncio.run(compose_plan(provider,o,[scene],b,p,[],lambda _:None,16384,4096,30,
        spec_type=ArtisticCompositionSpec,art_context=[a.model_dump(mode='json')],deck_context=global_plan))
    wire=provider.wires[-1]['$defs']['GrammarSpec']['properties']['icon_purpose']
    assert 'none' not in wire['enum'] and 'default' not in wire

def test_existing_and_template_media_are_frozen_retained_despite_off_and_not_discarded():
    from app.director_media import freeze,retain,template_media
    from app.schemas import Element,BlockEffects
    from uuid import uuid4
    o,b,d,p,a=fixtures(1);asset=uuid4();image=Element(kind='image',x=800,y=240,width=416,height=320,asset_id=asset,image_prompt='User canonical prompt',effects=BlockEffects(frame='polaroid',caption='User caption'))
    d.slides[0].elements.append(image);frozen=freeze(d.model_dump(mode='json'),1)
    fresh=d.model_copy(deep=True);fresh.slides[0].elements=[e for e in fresh.slides[0].elements if e.kind!='image']
    fresh.slides[0].elements.append(image.model_copy(update={'id':uuid4(),'asset_id':None}))
    restored=retain(fresh,frozen);assert [e for e in restored.slides[0].elements if e.kind=='image']==[image]
    plan_value=DeckVisualPlan.model_validate(run_plan(Counting(),o,b,p,a));b.image_policy='off'
    result,reasons=enforce_policies(plan_value,b,frozen);assert result.slides[0].resource.kind=='supporting_image'
    assert reasons[0]['reason']=='existing_protected_media_retained'
    assert template_media(d,{})['1']==frozen['1']
    with pytest.raises(ValueError,match='removed slide'):freeze(d.model_dump(mode='json'),0)

def test_director_redesign_retains_uploaded_media_when_new_images_are_off(client,brief):
    import io
    from PIL import Image
    from app.schemas import Element,BlockEffects
    p=approved(client,{**brief,'context_tokens':16384});pid=p['id'];outline=Outline.model_validate(p['storyboard']['outline'])
    raw=io.BytesIO();Image.new('RGB',(640,480),'navy').save(raw,format='PNG')
    r=client.post(f'/api/projects/{pid}/assets/images?revision={p["revision"]}&name=owned.png',content=raw.getvalue(),headers={'Content-Type':'image/png'});assert r.status_code==201,r.text
    asset=r.json();p=client.get(f'/api/projects/{pid}').json();deck=compose(pid,Brief.model_validate(p['brief']),outline,'mock','fixture')
    image=Element(kind='image',x=800,y=240,width=416,height=320,asset_id=asset['id'],image_prompt='User-owned source image',effects=BlockEffects(frame='photo'))
    deck.slides[0].elements.append(image)
    r=client.put(f'/api/projects/{pid}/presentation',json=dict(revision=p['revision'],presentation=deck.model_dump(mode='json')));assert r.status_code==200,r.text;p=r.json()
    r=client.post(f'/api/projects/{pid}/design',json={'revision':p['revision'],'design':dict(semantic_design=True,composition_engine='v2',typography_engine='v2',art_direction_engine='v1',deck_director='v1',include_images=False,image_policy='off')});assert r.status_code==202,r.text
    run=wait_run(client,pid,90);assert run['status']=='completed',run
    deck=client.get(f'/api/projects/{pid}').json()['presentation'];kept=next(e for e in deck['slides'][0]['elements'] if e['id']==str(image.id))
    assert kept['asset_id']==asset['id'] and kept['image_prompt']==image.image_prompt and kept['effects']==image.effects.model_dump(mode='json')

def test_cover_role_keeps_display_typography_in_a_hero_spatial_family(tmp_path):
    from test_typography import owned
    from app.director_layout import DirectorCompiler
    store,deck,spec,profile,policy,_=owned(tmp_path,0);art=build('educational',profile)
    intent=SlideVisualIntent(slide_position=1,narrative_role='cover',attention_target='title',preferred_compositions=['hero-statement'],design_reason='Expressive opening')
    raw=spec.model_dump(mode='json');raw.update(version='2.2',layout_family='hero-statement',visual_emphasis='title',grammar={'representation':'open_statement'})
    compiler=DirectorCompiler(art,'open_statement',deck,deck.slides[0],intent)
    result,_=compiler.prepare(deck.slides[0],ArtisticCompositionSpec.model_validate(raw),profile,policy)
    title=next(e for e in result.elements if e.kind=='text' and e.role=='title')
    assert title.text_style.role=='cover_title' and title.text_style.dominant and title.font_size>=policy.roles['cover_title'].minimum

def test_process_grammar_has_a_bounded_alternative_without_touching_legacy(tmp_path):
    from test_typography import owned
    from app.director_layout import DirectorCompiler
    store,deck,spec,profile,policy,_=owned(tmp_path,6);art=build('technical',profile)
    intent=SlideVisualIntent(slide_position=1,narrative_role='process',preferred_compositions=['process'],preferred_grammar='vertical_timeline',design_reason='Prefer a vertical flow')
    raw=spec.model_dump(mode='json');raw.update(version='2.2',grammar={'representation':'vertical_timeline'})
    compiler=DirectorCompiler(art,'vertical_timeline',deck,deck.slides[0],intent);candidates=compiler.candidates(deck.slides[0],ArtisticCompositionSpec.model_validate(raw))
    assert len(candidates)<=6 and any(s.grammar.representation=='horizontal_timeline' for s in candidates)
    horizontal=next(s for s in candidates if s.grammar.representation=='horizontal_timeline')
    source,plan=compiler.prepare(deck.slides[0],horizontal,profile,policy)
    assert plan['director_representation']=='horizontal_timeline' and plan['director_bound_process']
    from app.visual_grammar import Compiler
    _,legacy=Compiler(art,'vertical_timeline').prepare(deck.slides[0],ArtisticCompositionSpec.model_validate(raw),profile,policy)
    assert not legacy.get('director_bound_process')

def test_unsuitable_global_endpoint_hint_is_a_deviation_not_a_fatal_plan():
    from app.director_layout import DirectorCompiler
    o,b,d,p,a=fixtures(3);value=run_plan(Counting(),o,b,p,a)
    value['slides'][1]['preferred_compositions']=['cover']
    plan_value=DeckVisualPlan.model_validate(value);validate_intents(plan_value.slides,o,b,[1,2,3]);snapshot(d,value)
    compiler=DirectorCompiler(a,'open_statement',d,d.slides[1],plan_value.slides[1]);candidates=compiler.candidates(d.slides[1],ArtisticCompositionSpec())
    assert candidates and len(candidates)<=6 and all(s.layout_family!='cover' for s in candidates)

def test_director_single_bullet_wire_excludes_impossible_empty_peer_groups_only():
    from app.visual_design import plan as scene_plan
    o,b,d,p,a=fixtures(1);o.slides[0].bullets=['One approved indivisible fact.'];provider=Counting();global_plan=run_plan(provider,o,b,p,a)
    asyncio.run(scene_plan(provider,o,b,[],lambda _:None,16384,4096,30,p,art_context=[a.model_dump(mode='json')],deck_context=global_plan))
    assert provider.wires[-1]['properties']['kind']['enum']==['text','process','callout']
    asyncio.run(scene_plan(provider,o,b,[],lambda _:None,16384,4096,30,p))
    assert 'cards' in provider.wires[-1]['properties']['kind']['enum'] # legacy contract unchanged

def test_measured_process_falls_back_to_horizontal_without_losing_media(tmp_path):
    from test_typography import owned
    from app.art_engine import choose
    from app.fonts import FontStore
    from app.schemas import Element,BlockEffects
    store,deck,spec,profile,policy,_=owned(tmp_path,6)
    image=Element(kind='image',x=800,y=240,width=416,height=320,image_prompt='Owned QA illustration placeholder',effects=BlockEffects(frame='photo'))
    deck.slides[0].elements.append(image);original=deck.slides[0].model_copy(deep=True);art=build('technical',profile);art_snapshot(deck,art)
    intent=SlideVisualIntent(slide_position=1,narrative_role='process',preferred_compositions=['process'],preferred_grammar='vertical_timeline',design_reason='Prefer vertical, readability must win',resource={'kind':'supporting_image','placement':'bottom'})
    value=DeckVisualPlan(storytelling_strategy='One source workflow',consistency_requirements='Keep approved text',media_strategy='Existing media remains',sections=[{'start':1,'end':1,'reason':'Process'}],slides=[intent]);snapshot(deck,value.model_dump(mode='json'),{1:DirectorLock(family='media-bottom')})
    raw=spec.model_dump(mode='json');raw.update(version='2.2',layout_family='process',media_placement='bottom',grammar={'representation':'vertical_timeline'})
    result,r=choose(deck,original,ArtisticCompositionSpec.model_validate(raw),profile,font_loader=FontStore(store).loader(str(deck.project_id)))
    assert r['grammar']=='horizontal_timeline' and len(r['candidates'])<=6 and r['measurement_rounds']<=2
    assert any(d['reason']=='preferred_grammar_invalid_or_lower_measured_score' for d in r['deck_deviations'])
    assert next(e for e in result.elements if e.id==image.id).image_prompt==image.image_prompt
    assert [e.text for e in original.elements if e.kind=='text']==[e.text for e in result.elements if e.kind=='text']

def test_resources_numeric_evidence_icons_and_authority():
    o,b,d,p,a=fixtures();data=run_plan(Counting(),o,b,p,a);plan_value=DeckVisualPlan.model_validate(data)
    v=plan_value.slides[0];v.icons=['chart']
    with pytest.raises(ValueError,match='shortlisted'):validate_intents([v],o,b,[1])
    v.icons=[];v.resource.kind='data_visualization';v.resource.data_quotes=['42%']
    with pytest.raises(ValueError,match='exact approved'):validate_intents([v],o,b,[1])
    v.resource.kind='hero_image';v.resource.data_quotes=[]
    b.include_images=True;b.slide_image_policies={1:'off',2:'required'};b.director_locks={3:DirectorLock(family='hero-statement')}
    result,reasons=enforce_policies(plan_value,b)
    assert result.slides[0].resource.kind=='typography_only' and result.slides[1].resource.kind=='supporting_image'
    assert result.slides[2].preferred_compositions==['hero-statement'] and len(reasons)==3
    o.slides[0].bullets=['42%'];v.resource.kind='data_visualization';v.resource.data_quotes=['42%']
    validate_intents([v],o,b,[1])

def test_locks_and_rank_preserve_existing_media_and_native_structure(tmp_path):
    from test_typography import owned
    from app.art_engine import choose
    from app.fonts import FontStore
    from app.deck_quality import report
    store,deck,spec,profile,policy,_=owned(tmp_path,3)
    from app.schemas import Element,BlockEffects
    deck.slides[0].elements.append(Element(kind='image',x=800,y=240,width=416,height=320,image_prompt='User-owned meaningful image',effects=BlockEffects(frame='photo')))
    before=deck.slides[0].model_copy(deep=True);art=build('technical',profile);art_snapshot(deck,art)
    intent=SlideVisualIntent(slide_position=1,preferred_compositions=['text-only'],design_reason='No optional image needed',resource={'kind':'typography_only'})
    plan_value=DeckVisualPlan(storytelling_strategy='Keep source',consistency_requirements='Original fonts',media_strategy='Existing images retained',sections=[{'start':1,'end':1,'reason':'One slide'}],slides=[intent])
    snapshot(deck,plan_value.model_dump(mode='json'))
    raw=spec.model_dump(mode='json');raw.update(version='2.2',grammar={'representation':'auto'})
    result,r=choose(deck,before,ArtisticCompositionSpec.model_validate(raw),profile,font_loader=FontStore(store).loader(str(deck.project_id)))
    assert {e.id for e in before.elements}<={e.id for e in result.elements}
    old=[(e.id,e.asset_id,e.image_prompt,e.effects) for e in before.elements if e.kind=='image']
    assert old==[(e.id,e.asset_id,e.image_prompt,e.effects) for e in result.elements if e.kind=='image']
    assert len(r['candidates'])<=6 and r['measurement_rounds']<=2
    assert r['deck_deviations'] and r['selected']['layout_family']!='text-only'
    deck.slides=[result];q=report(deck,[r]);assert q['facts']['slide_count']==1
    snapshot(deck,plan_value.model_dump(mode='json'),{1:DirectorLock(family='text-only')})
    with pytest.raises(ValueError,match='No valid'):choose(deck,before,ArtisticCompositionSpec.model_validate(raw),profile,font_loader=FontStore(store).loader(str(deck.project_id)))

def test_director_pipeline_snapshot_resume_api_and_no_candidate_model_calls(client,app,brief,monkeypatch):
    from app.db import Run
    import app.art_engine as engine
    original=engine.choose;seen=[];failed=False
    def interrupt(deck,slide,*args,**kw):
        nonlocal failed
        seen.append(slide.title)
        if len(seen)==2 and not failed:failed=True;raise ValueError('Owned director interruption')
        return original(deck,slide,*args,**kw)
    monkeypatch.setattr(engine,'choose',interrupt)
    project=approved(client,{**brief,'context_tokens':16384});pid=project['id']
    r=client.post(f'/api/projects/{pid}/design',json={'revision':project['revision'],'design':dict(semantic_design=True,composition_engine='v2',typography_engine='v2',art_direction_engine='v1',deck_director='v1',include_images=False)})
    assert r.status_code==202,r.text
    run=wait_run(client,pid,90);assert run['status']=='failed',run
    with app.state.store.session() as s:
        artifacts=s.get(Run,run['id']).artifacts;frozen=deepcopy(artifacts['deck_visual']);first=artifacts['composition_layout_partial'][0]['slide']
    assert client.post(f'/api/runs/{run["id"]}/resume').status_code==202
    run=wait_run(client,pid,90);assert run['status']=='completed',run
    project=client.get(f'/api/projects/{pid}').json();assert project['presentation']['slides'][0]==first and seen.count(first['title'])==1
    assert json.loads(project['presentation']['generation']['deck_visual_plan'])==frozen
    report=client.get(f'/api/runs/{run["id"]}/visual').json()
    assert report['deck_visual_plan']==frozen and report['deck_quality_report']['facts']['slide_count']==len(frozen['slides'])
    assert len(report['deck_visual_telemetry']['calls'])==1

def test_legacy_defaults_and_director_dependency_validation(client,brief):
    assert Brief.model_validate(brief).deck_director=='legacy' and DesignSelection().director_locks=={}
    p=approved(client,brief)
    r=client.post(f'/api/projects/{p["id"]}/design',json={'revision':p['revision'],'design':{'deck_director':'v1'}})
    assert r.status_code==409

def test_rhythm_comparable_series_is_consistency_not_forbidden_repetition():
    from app.director_layout import DirectorCompiler
    from types import SimpleNamespace
    o,b,deck,p,art=fixtures(2);intent=SlideVisualIntent(slide_position=2,preferred_compositions=['text-only'],design_reason='Comparable examples',visual_continuity='comparable_series')
    from app.schemas import CompositionSpec
    deck.slides[0].composition=CompositionSpec();deck.slides[1].composition=CompositionSpec()
    snapshot(deck,run_plan(Counting(),o,b,p,art))
    compiler=DirectorCompiler(art,'open_statement',deck,deck.slides[1],intent);gate={'score':80}
    # Rank without model calls; actual measurements used for text penalties.
    rows=[dict(id=str(e.id),caption=False,line_count=2) for e in deck.slides[1].elements if e.kind=='text']
    compiler.rank(deck.slides[1],gate,rows)
    assert gate['deck_director']['comparable_series'] and gate['deck_director']['score']==100
