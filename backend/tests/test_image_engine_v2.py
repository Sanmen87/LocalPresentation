"""Provider/alpha safety boundaries, legacy coexistence and actual export pixels."""
import base64,hashlib,io,json
from pathlib import Path
from uuid import uuid4
import pytest
from PIL import Image,ImageDraw
from pydantic import ValidationError
from app.core import Settings
from app.image_contracts import QwenImageParameters,QWEN_ID,SIGMAS,ImageData,VisualAssignment
from app.image_providers import ImageProviderRegistry,QwenAdapter
from app.image_schemas import ImageStart,parse_parameters,ImageParameters
from app.image_prompt_compiler import compile_prompt
from app.resources import ResourceManager
from app.assets import normalize_image
from app.alpha_geometry import analyze,actual_media,masks_for,overlap,fit_visible
from app.schemas import Element,Slide,Presentation
from test_image_generation import request,wait_image

def png(size=(768,768),transparent=True):
    im=Image.new('RGBA' if transparent else 'RGB',size,(0,0,0,0) if transparent else '#135a48')
    if transparent:ImageDraw.Draw(im).rectangle((size[0]//2,size[1]//4,size[0]*3//4,size[1]*3//4),fill=(34,200,170,255))
    out=io.BytesIO();im.save(out,format='PNG');return out.getvalue()

def parameters(**kw):return QwenImageParameters(provider_id=QWEN_ID,prompt='One metal vault with a round door',research_acknowledged=True,**kw)

def test_registry_separates_contracts_and_commercial_permission(tmp_path):
    registry=ImageProviderRegistry(Settings(data_dir=tmp_path),ResourceManager());p=parameters()
    with pytest.raises(ValueError,match='disabled'):registry.validate(p,registry.qwen)
    registry.settings.experimental_images=True
    registry.validate(p,registry.qwen)
    with pytest.raises(ValueError,match='acknowledgement'):registry.validate(p.model_copy(update={'research_acknowledged':False}),registry.qwen)
    with pytest.raises(ValueError,match='commercial'):registry.validate(p.model_copy(update={'usage_mode':'commercial'}),registry.qwen)
    for unsupported in ('cfg','steps','negative_prompt','denoise','checkpoint'):
        with pytest.raises(ValidationError):parse_parameters({**p.model_dump(mode='json'),unsupported:4})
    frozen=registry.contract(p,registry.qwen);registry.qwen.url='http://127.0.0.1:8190'
    with pytest.raises(ValueError,match='Restore'):registry.validate(p,registry.qwen,frozen)
    assert ImageParameters(checkpoint='a',prompt='A subject').prompt_policy=='legacy'

async def test_qwen_can_be_default_without_changing_legacy_parameters(settings):
    from app.image_jobs import MockImages
    settings.experimental_images=True;settings.image_default_provider=QWEN_ID
    registry=ImageProviderRegistry(settings,ResourceManager())
    async def discover(refresh=False):return dict(connected=True,checkpoints=['qwen-image-2.1-turbo-Q4_K_M.gguf'],workflows=['qwen-image21-turbo.gguf.xpu.v1'])
    registry.qwen.discover=discover
    assert (await registry.catalog(MockImages()))['default']==QWEN_ID
    settings.experimental_images=False
    assert (await registry.catalog(MockImages()))['default']=='sdxl'
    assert isinstance(parse_parameters(dict(checkpoint='legacy.safetensors',prompt='One object')),ImageParameters)

def test_registry_accepts_separate_future_parameter_contract(settings):
    from typing import Literal
    from app.image_contracts import ProviderImageParameters
    class FutureParameters(ProviderImageParameters):
        provider_id:Literal['test-future-provider']
        custom_control:int
    class Future:
        id='test-future-provider';parameter_model=FutureParameters
    registry=ImageProviderRegistry(settings,ResourceManager());remote=object();registry.register(Future(),remote)
    p=parse_parameters(dict(provider_id=Future.id,custom_control=42,prompt='One object'))
    assert registry.transport(p,None) is remote
    target=dict(revision=1,slide_id=str(uuid4()),element=dict(kind='image',x=0,y=0,width=200,height=200,image_prompt='A subject'),parameters=p.model_dump())
    assert ImageStart.model_validate(target).model_dump()['parameters']['custom_control']==42
    from app.image_contracts import ProviderImageGeneration
    trace=ProviderImageGeneration(provider='comfyui',provider_id=Future.id,model_id='installed-test-model',workflow='authored-local.v1',job_id=uuid4(),prompt='One object',effective_prompt='One object',parameters=p.model_dump(),seed=42,width=768,height=768,license_status='Test-only adapter; not an installed model')
    element=Element(kind='image',x=0,y=0,width=200,height=200,image_prompt='One object',image_generation=trace)
    assert Element.model_validate_json(element.model_dump_json()).image_generation.parameters['custom_control']==42

def test_alpha_pixels_match_chromium_and_pdf_exports():
    from app.renderers.engine import export_png,export_pdf,render_html
    from app.schemas import Theme
    import pypdfium2 as pdfium
    raw=png((400,400));data='data:image/png;base64,'+base64.b64encode(raw).decode()
    image=Element(kind='image',x=100,y=100,width=400,height=400,asset_id=uuid4(),object_fit='contain',image_media=actual_media(raw))
    deck=Presentation(project_id=uuid4(),title='Alpha',language='en',theme=Theme(name='custom',background='#6b21a8',foreground='#ffffff',accent='#2dd4bf',surface='#581c87',font='Arial'),slides=[Slide(title='Alpha',layout='custom',elements=[image],notes='',source_ids=[])])
    loader=lambda _:data
    rendered=Image.open(io.BytesIO(export_png(deck,0,loader))).convert('RGB')
    assert rendered.getpixel((110,110))==(107,33,168)
    assert rendered.getpixel((350,300))==(34,200,170)
    pdf=pdfium.PdfDocument(export_pdf(deck,loader));page=pdf[0].render(scale=1280/pdf[0].get_width()).to_pil().convert('RGB')
    assert all(abs(a-b)<=1 for a,b in zip(page.getpixel((110,110)),(107,33,168)))
    assert all(abs(a-b)<=1 for a,b in zip(page.getpixel((350,300)),(34,200,170)))
    assert data in render_html(deck,loader)

def test_fixed_qwen_graph_matches_research_and_rejects_workflow_mutation():
    from app.providers.qwen_workflow import graph
    root=Path(__file__).resolve().parents[2]
    pinned=json.loads((root/'examples/image-workflows/qwen-image21-turbo.gguf.xpu.v1.json').read_text())['workflow']
    p=parameters();g=graph(p,p.prompt,42,'comparison')
    for node in pinned:
        if node not in ('4','8','10'):assert pinned[node]==g[node]
    assert g['8']['inputs']['cfg']==1 and g['7']['inputs']['sigmas']==', '.join(map(str,SIGMAS))
    assert 'negative_prompt' not in g['8']['inputs']
    source=f'lps-{uuid4()}.png';edit=graph(p.model_copy(update={'mode':'reference_edit','source_asset_id':uuid4()}),p.prompt,42,'edit',source)
    assert edit['4']['inputs']['resolution']==0 and edit['8']['inputs']['latent_image']==['4',2]
    with pytest.raises(ValueError):graph(p,p.prompt,42,'../outside')
    with pytest.raises(ValueError):graph(p.model_copy(update={'mode':'reference_edit'}),p.prompt,42,'edit','../x.png')

def test_compiler_preserves_canonical_and_requires_semantic_evidence():
    prompt='Exactly two blue folders beside one metal vault.'
    assignment=VisualAssignment(objects=[dict(id='folders',name='folders',evidence='two blue folders',count=2,count_evidence='two blue folders')],purpose='transparent_cutout',background='transparent')
    p=QwenImageParameters(provider_id=QWEN_ID,prompt=prompt,visual_assignment=assignment,palette_mode='natural')
    effective,trace=compile_prompt(p,QwenAdapter().descriptor())
    assert p.prompt==prompt and effective.startswith(prompt) and trace['canonical_unchanged']
    assert 'genuine transparent alpha' in effective
    with pytest.raises(ValueError):compile_prompt(p.model_copy(update={'visual_assignment':assignment.model_copy(update={'actions':['a green laptop']})}),QwenAdapter().descriptor())
    with pytest.raises(ValueError):compile_prompt(p.model_copy(update={'visual_assignment':assignment.model_copy(update={'objects':[assignment.objects[0].model_copy(update={'count':3})]})}),QwenAdapter().descriptor())
    unrelated=assignment.objects[0].model_copy(update={'name':'vault','evidence':'one metal vault','count':2,'count_evidence':'two blue folders'})
    with pytest.raises(ValueError):compile_prompt(p.model_copy(update={'visual_assignment':assignment.model_copy(update={'objects':[unrelated]})}),QwenAdapter().descriptor())
    photographic=parameters().model_copy(update={'prompt':'Product photography of one safe with dramatic light.'})
    effective,_=compile_prompt(photographic,QwenAdapter().descriptor(),art={'imagery_medium':'illustration','imagery_lighting':'natural','imagery_saturation':'muted'})
    assert 'illustration' not in effective and 'natural' not in effective
    explicit=photographic.model_copy(update={'prompt':'Product photography of one safe on the left in natural daylight.','visual_assignment':VisualAssignment(medium='editorial_illustration',lighting='dramatic',subject_position='right')})
    effective,trace=compile_prompt(explicit,QwenAdapter().descriptor())
    assert effective==explicit.prompt and trace['transformations'][0]['canonical_style_priority']==dict(medium=True,lighting=True,position=True)

def test_large_transparent_png_keeps_every_alpha_byte():
    raw=png((3008,512));normalized,mime,w,h=normalize_image(raw,'image/png')
    assert (w,h)==(3008,512) and mime=='image/png'
    a=Image.open(io.BytesIO(raw)).getchannel('A').tobytes();b=Image.open(io.BytesIO(normalized)).getchannel('A').tobytes()
    assert a==b
    assert analyze(normalized)['alpha_sha256']==hashlib.sha256(a).hexdigest()
    assert normalize_image(png(transparent=False),'image/png')[1]=='image/jpeg'
    assert normalize_image(png(transparent=False),'image/png',lossless_png=True)[1]=='image/png'

def test_actual_alpha_mask_ignores_forged_ir_bbox():
    raw=png((400,400));image=Element(kind='image',x=0,y=0,width=400,height=400,asset_id=uuid4(),object_fit='contain',image_media=actual_media(raw))
    image.image_media.alpha.visible_bbox=(0,0,1,1)
    slide=Slide(title='Mask',layout='custom',elements=[image],notes='',source_ids=[])
    loader=lambda _: 'data:image/png;base64,'+base64.b64encode(raw).decode()
    masks=masks_for(slide,loader)
    empty=Element(kind='text',x=0,y=100,width=100,height=100,text='Safe')
    visible=Element(kind='text',x=220,y=110,width=70,height=100,text='Collision')
    assert overlap(image,empty,masks)==0 and overlap(image,visible,masks)>6000
    from app.design_system import check_design,profile_from_deck
    from app.schemas import Theme
    checked=Presentation(project_id=uuid4(),title='Mask',language='en',theme=Theme(name='midnight',background='#14212b',foreground='#ffffff',accent='#84d3c0',surface='#203743',font='Arial'),slides=[slide.model_copy(update={'elements':[image,empty]})])
    profile=profile_from_deck(checked)
    assert check_design(checked,profile)['overlaps']
    assert not check_design(checked,profile,loader)['overlaps']
    checked.slides[0].elements[-1]=visible
    assert check_design(checked,profile,loader)['overlaps']
    image.effects={'frame':'polaroid'}
    # Frame/shadow geometry is conservative and never treated as transparent.
    from app.schemas import BlockEffects
    image.effects=BlockEffects(frame='polaroid')
    assert not masks_for(slide,loader)

def test_visible_object_sizing_keeps_original_png_and_artboard():
    raw=png();loader=lambda _: 'data:image/png;base64,'+base64.b64encode(raw).decode()
    e=Element(kind='image',x=700,y=160,width=420,height=450,asset_id=uuid4(),object_fit='contain',image_media=actual_media(raw))
    old=e.model_copy(deep=True);result=fit_visible(e,loader)
    assert result and e.image_media==old.image_media and e.asset_id==old.asset_id
    assert 0<=e.x<=1280-e.width and 0<=e.y<=720-e.height
    assert e.width>old.width and e.object_fit=='contain'

class FakeQwen:
    name='comfyui';url='http://127.0.0.1:8189';unload_verified=True;release_report=None
    def __init__(self,transparent=True):self.submissions=[];self.transparent=transparent
    async def json(self,*a,**kw):return {'queue_running':[],'queue_pending':[]}
    async def discover(self):return dict(connected=True,checkpoints=['qwen-image-2.1-turbo-Q4_K_M.gguf'],workflows=['qwen-image21-turbo.gguf.xpu.v1'],missing_nodes=[])
    async def stats(self):return dict(system={'ram_free':20*1024**3},devices=[dict(type='xpu',vram_free=16*1024**3,torch_vram_total=0)])
    async def state(self,pid):return 'absent',None
    async def submit(self,pid,tid,graph):self.submissions.append((pid,graph))
    async def wait(self,*a):return {'status':{'completed':True}}
    async def output(self,*a):return png(transparent=self.transparent),'image/png'
    async def release(self):pass
    async def cancel(self,*a):pass

@pytest.mark.parametrize('transparent',[True,False])
def test_qwen_uses_existing_jobs_and_rejects_opaque_cutout(client,app,generated,transparent):
    app.state.images.settings.experimental_images=True
    remote=FakeQwen(transparent);app.state.images.registry.transports[QWEN_ID]=remote;app.state.images.registry.qwen=remote
    payload=request(generated);payload['parameters']=parameters(visual_assignment=VisualAssignment(purpose='transparent_cutout')).model_dump(mode='json')
    response=client.post(f'/api/projects/{generated["id"]}/image-tasks',json=payload)
    assert response.status_code==202,response.text
    task=wait_image(client,generated['id'])
    assert task['status']==('completed' if transparent else 'failed'),task
    assert client.get('/api/projects/'+generated['id']).json()['presentation']==generated['presentation']
    if transparent:
        patch=task['result']['patch'];assert patch['image_generation']['provider_id']==QWEN_ID and patch['image_media']['alpha']['has_transparency']
        deck=generated['presentation'];deck['slides'][0]['elements'].append({**payload['element'],**patch})
        response=client.put(f'/api/projects/{generated["id"]}/presentation',json=dict(revision=generated['revision'],presentation=deck))
        assert response.status_code==200,response.text
        assert response.json()['presentation']['schema_version']=='1.16'
        library=client.get(f'/api/projects/{generated["id"]}/assets/images').json()
        assert library[0]['alpha']['alpha_sha256']==patch['image_media']['alpha']['alpha_sha256']
    else:assert 'native-alpha' in task['error']

def test_v2_fast_plan_uses_one_gpu_group_and_retains_text(client,app,brief):
    from test_visual import approved
    from conftest import wait_run
    p=approved(client,{**brief,'slide_count':3,'context_tokens':16384},titles=['Start','Compare','Finish'])
    design=dict(semantic_design=True,composition_engine='v2',typography_engine='v2',art_direction_engine='v1',deck_director='v1',include_images=True,image_policy='required',asset_settings=dict(engine='v2',mode='automatic',quality_mode='fast',checkpoint='MOCK.safetensors'))
    response=client.post(f'/api/projects/{p["id"]}/design',json=dict(revision=p['revision'],design=design))
    assert response.status_code==202,response.text
    run=wait_run(client,p['id'],120);assert run['status']=='completed',run
    report=client.get('/api/runs/'+run['id']+'/visual').json()
    assert report['asset_plan']['version']=='2.0'
    assert len(report['asset_plan']['execution_groups'])==1
    jobs={j['id'] for j in report['asset_jobs']}
    image_leases=[v for v in app.state.pipeline.resources.observations if v['owner_job'] in jobs]
    assert len(image_leases)==1
    actual=client.get('/api/projects/'+p['id']).json()
    for slide,source in zip(actual['presentation']['slides'],actual['storyboard']['outline']['slides']):
        texts='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text')
        assert source['title'] in texts and all(b in texts for b in source['bullets'])

def test_v2_failed_group_releases_unstarted_children_and_resume_reuses_pixels(client,app,brief,monkeypatch):
    from test_visual import approved
    from conftest import wait_run
    p=approved(client,{**brief,'slide_count':3,'context_tokens':16384},titles=['Start','Compare','Finish'])
    original=app.state.images.execute;calls=[];failed=False
    async def execute(tid):
        nonlocal failed
        calls.append(tid)
        if len(calls)==2 and not failed:
            failed=True;app.state.images.update(tid,status='failed',error='Owned group failure');return
        await original(tid)
    monkeypatch.setattr(app.state.images,'execute',execute)
    design=dict(semantic_design=True,composition_engine='v2',typography_engine='v2',art_direction_engine='v1',deck_director='v1',include_images=True,image_policy='required',asset_settings=dict(engine='v2',mode='automatic',quality_mode='fast',checkpoint='MOCK.safetensors'))
    response=client.post(f'/api/projects/{p["id"]}/design',json=dict(revision=p['revision'],design=design));assert response.status_code==202,response.text
    run=wait_run(client,p['id'],120);assert run['status']=='failed',run
    jobs=client.get('/api/runs/'+run['id']+'/visual').json()['asset_jobs']
    assert len(jobs)==3 and sorted(j['status'] for j in jobs)==['completed','failed','interrupted']
    assert app.state.pipeline.resources.active_provider is None
    first=calls[0]
    assert client.post('/api/runs/'+run['id']+'/resume').status_code==202
    assert wait_run(client,p['id'],120)['status']=='completed'
    assert calls.count(first)==1

def test_explicit_canonical_prompt_precedes_llm_metaphor_and_protected_media():
    from app.asset_engine_v2 import bind_canonical_prompts
    from app.schemas import Outline,OutlineSlide,Theme
    first=Element(kind='image',x=0,y=0,width=200,height=200,image_prompt='Unrequested decorative data')
    second=first.model_copy(update={'id':uuid4(),'image_prompt':'Current protected user prompt'})
    source=Outline(slides=[OutlineSlide(title='Source',purpose='Explain',bullets=['Approved text'],notes='',image_prompt='One physical prism, no interface')])
    deck=Presentation(project_id=uuid4(),title='Source',language='en',theme=Theme(name='midnight',background='#111827',foreground='#ffffff',accent='#2dd4bf',surface='#1e293b',font='Arial'),slides=[Slide(title='Source',layout='custom',elements=[first,second],notes='',source_ids=[])])
    artifacts={'director_protected_media':{'1':[{'id':str(second.id)}]}}
    changed=bind_canonical_prompts(deck,source,artifacts)
    assert changed.slides[0].elements[0].image_prompt==source.slides[0].image_prompt
    assert changed.slides[0].elements[1].image_prompt==second.image_prompt
    assert deck.slides[0].elements[0].image_prompt==first.image_prompt and len(artifacts['canonical_image_bindings'])==1

def test_programmatic_counts_never_turn_indefinite_articles_into_one():
    from app.asset_engine_v2 import bind_explicit_counts
    assignment=VisualAssignment(objects=[dict(id='hand',name='human hand',evidence='human hand'),dict(id='prism',name='clear glass prism',evidence='clear glass prism'),dict(id='bench',name='workbench',evidence='workbench')])
    canonical='A human hand directs light through one clear glass prism onto a workbench.'
    result=bind_explicit_counts(assignment,canonical)
    assert [o.count for o in result.objects]==[None,1,None]
    assert result.objects[1].count_evidence=='one clear glass prism'
    assert all(o.count is None for o in assignment.objects)

def test_study_is_separate_hidden_and_keeps_production_turbo_graph(settings):
    from app.image_study import StudyParameters,StudyAdapter,ID
    from app.providers.qwen_workflow import graph
    settings.experimental_images=True;settings.image_study_enabled=True
    registry=ImageProviderRegistry(settings,ResourceManager());assert registry.adapters[ID].internal_only
    p=StudyParameters(provider_id=ID,prompt='One vault',research_acknowledged=True)
    a=registry.adapter(p);baseline=graph(p,p.prompt,42,'study');assert a.build(p,p.prompt,'',42,'study',None)==baseline
    changed=a.build(p.model_copy(update={'tiled':True,'encoder_device':'cpu'}),p.prompt,'',42,'study',None)
    assert changed['9']['class_type']=='VAEDecodeTiled' and changed['2']['inputs']['device']=='cpu'
    assert changed['7']==baseline['7'] and changed['8']==baseline['8']
    assert registry.qwen.url!=registry.transports[ID].url
    with pytest.raises(ValueError):a.budget(dict(system={'argv':[],'ram_free':20*1024**3},devices=[dict(type='xpu',vram_free=16*1024**3)]),p)
    with pytest.raises(ValueError):a.parameters_for_plan(None,None,None)

def test_study_executes_through_existing_jobs_and_standard_future_trace(client,app,generated):
    from app.image_study import StudyParameters,StudyAdapter,ID
    app.state.images.settings.experimental_images=True;app.state.images.settings.image_study_enabled=True
    class FakeStudy(FakeQwen):
        url='http://127.0.0.1:8190'
        async def stats(self):
            value=await super().stats();value['system']['argv']=['--cpu-vae'];return value
    primary=FakeQwen();app.state.images.registry.qwen=primary;app.state.images.registry.transports[QWEN_ID]=primary
    study=FakeStudy();app.state.images.registry.register(StudyAdapter(),study)
    payload=request(generated);payload['parameters']=StudyParameters(provider_id=ID,prompt='One vault',research_acknowledged=True,palette_mode='natural').model_dump(mode='json')
    response=client.post(f'/api/projects/{generated["id"]}/image-tasks',json=payload);assert response.status_code==202,response.text
    task=wait_image(client,generated['id']);assert task['status']=='completed',task
    trace=task['result']['patch']['image_generation'];assert trace['provider_id']==ID and trace['version']=='image-provider.v1'
    assert trace['prompt']==trace['effective_prompt']=='One vault' and trace['parameters']['vae_device']=='cpu'
    assert not primary.submissions and len(study.submissions)==1
    assert client.get('/api/projects/'+generated['id']).json()['presentation']==generated['presentation']

def test_qwen_disconnect_preserves_first_variant_and_resume_does_not_repeat_it(client,app,generated):
    import httpx
    app.state.images.settings.experimental_images=True
    class Disconnected(FakeQwen):
        def __init__(self):super().__init__();self.waits=0;self.disconnected=False
        async def wait(self,*a):
            self.waits+=1
            if self.waits==2 and not self.disconnected:self.disconnected=True;raise httpx.RemoteProtocolError('Owned test disconnect')
            return await super().wait(*a)
    remote=Disconnected();app.state.images.registry.qwen=remote;app.state.images.registry.transports[QWEN_ID]=remote
    payload=request(generated);payload['parameters']=parameters(variant_count=2,palette_mode='natural',seed=42).model_dump(mode='json')
    response=client.post(f'/api/projects/{generated["id"]}/image-tasks',json=payload);assert response.status_code==202,response.text
    task=wait_image(client,generated['id']);assert task['status']=='interrupted' and task['completed_variants']==1 and task['remote_unconfirmed']
    first=task['result']['variants'][0]['asset']['id']
    response=client.post(f'/api/projects/{generated["id"]}/image-tasks/{task["id"]}/resume');assert response.status_code==202,response.text
    task=wait_image(client,generated['id']);assert task['status']=='completed' and task['completed_variants']==2
    assert task['result']['variants'][0]['asset']['id']==first
    assert [v['patch']['image_generation']['seed'] for v in task['result']['variants']]==[42,43]
