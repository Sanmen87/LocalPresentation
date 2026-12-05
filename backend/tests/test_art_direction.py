import json
from collections import Counter
from pathlib import Path
import pytest
from pydantic import ValidationError
from app.schemas import ArtisticCompositionSpec,Element,Brief
from app.art_contracts import GrammarSpec,ArtObservation
from app.art_direction import build,snapshot,digest
from app.art_engine import choose
from app.visual_grammar import augment,attach_sources,allowed
from app.providers.encoding import diagnose,suspicious
from app.fonts import FontStore
from app.db import Run
from test_typography import owned
from test_visual import approved
from conftest import wait_run

def spec_for(spec,rep='auto'):
    raw=spec.model_dump(mode='json');raw.update(version='2.2',grammar={'representation':rep,'icons':[],'icon_purpose':'none'});return ArtisticCompositionSpec.model_validate(raw)

def test_closed_native_icon_catalog_and_editor_export_parity():
    from app.icons import CATALOG
    if Path('frontend/src/iconCatalog.json').exists():assert CATALOG==json.loads(Path('frontend/src/iconCatalog.json').read_text())
    assert len(CATALOG)==16
    with pytest.raises(ValidationError):Element(kind='icon',x=0,y=0,width=30,height=30,icon_id='<svg onload=alert(1)>')
    with pytest.raises(ValidationError):GrammarSpec(representation='matrix',html='<script>')

@pytest.mark.parametrize('representation',allowed('process'))
def test_four_process_grammars_preserve_text_groups_connections_and_fit(tmp_path,representation):
    store,deck,spec,profile,p,_=owned(tmp_path,6);snapshot(deck,build('educational',profile));sp=spec_for(spec,representation);before=deck.slides[0]
    result,r=choose(deck,before,sp,profile,font_loader=FontStore(store).loader(str(deck.project_id)))
    assert r['grammar']==representation and r['candidate_count']<=6 and r['measurement_rounds']==2
    assert Counter(e.text for e in result.elements if e.kind=='text')==Counter(e.text for e in before.elements if e.kind=='text')
    assert {e.id for e in before.elements}<={e.id for e in result.elements}
    assert {(e.id,e.connector_from,e.connector_to) for e in before.elements if e.kind=='connector'}=={(e.id,e.connector_from,e.connector_to) for e in result.elements if e.kind=='connector'}
    assert any(row['valid'] for row in r['candidates'])

def test_comparison_peers_are_measured_at_common_size_and_long_text_is_left(tmp_path):
    store,deck,spec,profile,p,_=owned(tmp_path,4);snapshot(deck,build('editorial',profile));spec=spec_for(spec,'open_columns');spec.alignment='center'
    result,r=choose(deck,deck.slides[0],spec,profile,font_loader=FontStore(store).loader(str(deck.project_id)))
    bodies=[e for e in result.elements if e.kind=='text' and e.group_id and e.text_style.role=='body_large']
    assert len(bodies)==2 and len({e.font_size for e in bodies})==1
    assert all(e.text_align=='left' for e in bodies if len(e.text)>40)
    assert all(e.container_style=='plain' for e in result.elements if e.shape_purpose=='semantic_container')

def test_process_explanations_require_explicit_unique_evidence(tmp_path):
    from typography_fixture import typography_fixture
    store,deck,spec,profile,p,_=owned(tmp_path,6);outline,scenes,_=typography_fixture();scene=scenes[6];source=deck.slides[0]
    assert attach_sources(source,scene,outline.slides[6]).model_dump()==source.model_dump()
    scene['nodes'][1]['bullet_indices']=[0];scene['nodes'][0]['bullet_indices']=[0];scene['nodes'][2]['bullet_indices']=[2]
    result=attach_sources(source,scene,outline.slides[6]);first=next(e for e in result.elements if e.kind=='text' and e.text==outline.slides[6].bullets[0]);third=next(e for e in result.elements if e.kind=='text' and e.text==outline.slides[6].bullets[2])
    assert first.group_id is None and third.group_id=='g2'

def test_profile_contains_no_competing_palette_or_fonts_and_grammar_matches_meaning(tmp_path):
    store,deck,spec,profile,p,_=owned(tmp_path,0);original=deck.theme.model_dump();art=build('technical',profile);snapshot(deck,art)
    assert deck.theme.model_dump()==original and art.design_profile_sha256
    with pytest.raises(ValueError):augment(deck.slides[0],spec_for(spec,'paired_cards'),art)
    assert 'palette' not in type(art).model_fields and 'font' not in type(art).model_fields
    result,representation=augment(deck.slides[0],spec_for(spec,'accent_panel'),art,design=profile)
    assert representation=='accent_panel' and any(e.shape_purpose=='semantic_container' for e in result.elements)
    assert {e.id for e in deck.slides[0].elements}<={e.id for e in result.elements}

def test_mojibake_diagnostic_proves_it_exists_before_http_decoding():
    text='Слайд выполнен в соответствии с системой дизайна.';bad=text.encode('utf-8').decode('cp1251')
    assert suspicious(bad) and not suspicious(text)
    raw=json.dumps({'summary':bad},ensure_ascii=False);body={'choices':[{'message':{'content':raw}}]};wire=json.dumps(body,ensure_ascii=False).encode('utf-8')
    result=diagnose(raw,wire,body);assert result['suspicious_strings']==1 and result['wire_utf8_matches_decoder'] is True
    assert json.loads(raw)['summary']==bad # no silent content recoding

def test_legacy_checkpoint_hash_uses_original_snapshot_without_new_ir_defaults(tmp_path):
    import hashlib
    from app.composition import input_hash
    from app.typography_engine import checkpoint_hash
    store,deck,spec,profile,p,_=owned(tmp_path,0);original=deck.slides[0].model_dump(mode='json')
    for element in original['elements']:element.pop('icon_id',None);element.pop('icon_badge',None)
    old=hashlib.sha256(json.dumps(dict(slide=original,spec=spec.model_dump(mode='json'),profile=profile.model_dump(mode='json'),version='2.0'),sort_keys=True).encode()).hexdigest()
    assert input_hash(original,spec,profile)==old
    assert checkpoint_hash(original,spec,profile,p)==hashlib.sha256((old+p.model_dump_json()).encode()).hexdigest()
    assert input_hash(deck.slides[0],spec,profile)!=old

def test_art_pipeline_and_resume_reuse_snapshots_without_extra_model_calls(client,app,brief,monkeypatch):
    import app.art_engine as engine
    original=engine.choose;seen=[];failed=False
    def interrupt(deck,slide,*args,**kw):
        nonlocal failed
        seen.append(slide.title)
        if len(seen)==2 and not failed:failed=True;raise ValueError('Owned checkpoint test')
        return original(deck,slide,*args,**kw)
    monkeypatch.setattr(engine,'choose',interrupt)
    project=approved(client,brief);pid=project['id']
    r=client.post(f'/api/projects/{pid}/design',json={'revision':project['revision'],'design':dict(semantic_design=True,composition_engine='v2',typography_engine='v2',art_direction_engine='v1',art_direction_style='technical',include_images=False)})
    assert r.status_code==202,r.text
    run=wait_run(client,pid,90);assert run['status']=='failed',run
    with app.state.store.session() as s:
        artifacts=s.get(Run,run['id']).artifacts;first=artifacts['composition_layout_partial'][0]['slide'];frozen=artifacts['art_direction_profile']
    assert client.post(f'/api/runs/{run["id"]}/resume').status_code==202
    run=wait_run(client,pid,90);assert run['status']=='completed',run
    result=client.get(f'/api/projects/{pid}').json()['presentation'];assert result['slides'][0]==first and seen.count(first['title'])==1
    assert result['generation']['composition_version']=='2.2' and json.loads(result['generation']['art_direction_profile'])==frozen

def test_reference_art_observations_are_cached_and_derive_without_source_import(client,brief):
    import io
    from PIL import Image
    project=client.post('/api/projects',json=brief).json();pid=project['id'];image=io.BytesIO();Image.new('RGB',(800,450),'white').save(image,format='PNG')
    r=client.post(f'/api/projects/{pid}/files?revision={project["revision"]}&name=owned.png&role=reference',content=image.getvalue(),headers={'Content-Type':'image/png'});assert r.status_code==201,r.text
    row=r.json();data=dict(revision=row['project_revision'],art_direction=True)
    r=client.post(f'/api/projects/{pid}/files/{row["id"]}/analyze',json=data);assert r.status_code==200,r.text
    data['revision']=r.json()['project_revision'];r=client.post(f'/api/projects/{pid}/files/{row["id"]}/analyze',json=data);assert r.json()['cached'] is True
    profile=client.post(f'/api/projects/{pid}/style-profile/derive?revision={data["revision"]}').json();assert profile['art_direction']
    assert client.get(f'/api/projects/{pid}').json()['brief']['source_text']==''

def test_art_image_job_freezes_direction_and_preserves_canonical_prompts(client,generated):
    from test_image_generation import request,wait_image
    from app.schemas import Presentation
    from app.design_system import profile_from_deck
    deck=Presentation.model_validate(generated['presentation']);art=build('editorial',profile_from_deck(deck));snapshot(deck,art)
    payload=request(generated);payload['presentation']=deck.model_dump(mode='json');payload['parameters']['negative_prompt']='User negative guidance'
    r=client.post(f'/api/projects/{generated["id"]}/image-tasks',json=payload);assert r.status_code==202,r.text
    task=wait_image(client,generated['id']);assert task['status']=='completed',task
    trace=task['result']['patch']['image_generation']
    assert trace['prompt']==payload['parameters']['prompt'] and trace['negative_prompt']=='User negative guidance'
    assert art.imagery_lighting in trace['effective_prompt'] and trace['art_direction_sha256']==digest(art)
    assert 'User negative guidance' in trace['effective_negative_prompt']

def test_art_semantic_media_preserves_the_full_canonical_prompt_before_generation():
    from uuid import uuid4
    from typography_fixture import typography_fixture
    from app.presentation import compose
    from app.visual_design import compose_base
    from app.design_system import profile_from_deck
    outline,scenes,_=typography_fixture();outline=type(outline)(slides=[outline.slides[0]])
    prompt='A meaningful workspace illustration, no labels. '+('detail '*270)
    scene={**scenes[0],'illustration':True,'media_kind':'illustration','image_prompt':prompt}
    brief=Brief(name='QA canonical prompt',topic='Preserve source',style='midnight',art_direction_engine='v1')
    base=compose(str(uuid4()),brief,outline,'mock','fixture')
    deck=compose_base(base,outline,[scene],brief,'mock','fixture',profile_from_deck(base))
    assert next(e for e in deck.slides[0].elements if e.kind=='image').image_prompt==prompt
