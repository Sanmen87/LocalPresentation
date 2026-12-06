"""Independent adversarial checks, distinct from the original Kimi acceptance."""
import base64,io
import pytest
from uuid import uuid4
from PIL import Image,ImageDraw
from app.schemas import Element,BlockEffects
from app.fonts import FontStore
from app.alpha_geometry import actual_media
from test_typography import owned

def test_original_cutout_is_measured_without_any_geometry_change(tmp_path,monkeypatch):
    import app.experimental_engine as engine
    store,deck,_,_,policy,_=owned(tmp_path,2)
    image=Image.new('RGBA',(400,400),(0,0,0,0));ImageDraw.Draw(image).rectangle((170,170,230,230),fill='red')
    stream=io.BytesIO();image.save(stream,format='PNG');raw=stream.getvalue()
    source=deck.slides[0]
    source.elements.append(Element(kind='image',x=850,y=200,width=350,height=350,asset_id=uuid4(),object_fit='contain',image_media=actual_media(raw)))
    before=source.model_dump(mode='json');captured=[]
    monkeypatch.setattr(engine,'strategies',lambda *a:['original'])
    result,report=engine.choose_slide(deck,source,0,image_loader=lambda _: 'data:image/png;base64,'+base64.b64encode(raw).decode(),font_loader=FontStore(store).loader(str(deck.project_id)),policy=policy,capture=lambda candidates,*_:captured.extend(candidates))
    assert captured[0].model_dump(mode='json')==before
    assert result.model_dump(mode='json')==before
    store.engine.dispose()

def test_resume_checks_authoritative_source_before_reusing_a_saved_slide(tmp_path):
    from app.experimental_engine import input_hash,validate_partial,VERSION
    store,deck,_,_,policy,_=owned(tmp_path,2);source=deck.slides[0]
    entry=dict(input=source.model_dump(mode='json'),input_sha256=input_hash(source,policy),slide=source.model_dump(mode='json'),report={'version':VERSION})
    validate_partial(deck,[entry],policy,VERSION)
    deck.slides[0].elements[0].text='Different authoritative source'
    with pytest.raises(ValueError,match='authoritative'):validate_partial(deck,[entry],policy,VERSION)
    with pytest.raises(ValueError,match='version changed'):validate_partial(deck,[],policy,'kimi-editorial-v1.1')
    store.engine.dispose()

def test_ir17_is_not_silently_downgraded_when_native_alpha_is_present(tmp_path):
    from app.schemas import Presentation
    store,deck,_,_,_,_=owned(tmp_path,2)
    deck.schema_version='1.17';deck.slides[0].elements.append(Element(kind='image',x=900,y=400,width=100,height=100,asset_id=uuid4(),image_media={'kind':'isolated_object','purpose':'transparent_cutout'}))
    assert Presentation.model_validate(deck.model_dump(mode='json')).schema_version=='1.17'
    store.engine.dispose()

def test_identical_geometry_has_no_strategy_label_advantage(tmp_path):
    from app.experimental_quality import assess
    from app.experimental_layout import prepare
    store,deck,_,_,policy,_=owned(tmp_path,2);slide=deck.slides[0]
    _,plan=prepare(slide,'original',0,1,policy)
    rows=[dict(id=str(e.id),kind='text',caption=False,painted_area=1000,line_count=1,characters=len(e.text)) for e in slide.elements if e.kind=='text']
    original=assess(slide,rows,plan,{})
    editorial=assess(slide,rows,{**plan,'strategy':'statement-offset'},{})
    assert original['score']==editorial['score'] and original['components']==editorial['components']
    store.engine.dispose()

def test_native_slide_without_title_falls_back_without_losing_content(tmp_path):
    from app.experimental_engine import choose_slide
    store,deck,_,_,policy,_=owned(tmp_path,2);source=deck.slides[0]
    source.elements=[e for e in source.elements if e.role!='title']
    result,report=choose_slide(deck,source,0,font_loader=FontStore(store).loader(str(deck.project_id)),policy=policy)
    assert result.model_dump(mode='json')==source.model_dump(mode='json') and report['fallback']
    store.engine.dispose()

def test_user_decorative_shape_is_not_collapsed_or_restyled(tmp_path):
    from app.experimental_layout import prepare
    store,deck,_,_,policy,_=owned(tmp_path,2);source=deck.slides[0]
    group=next(e.group_id for e in source.elements if e.kind=='text' and e.group_id)
    manual=Element(kind='shape',x=1100,y=80,width=100,height=90,group_id=group,shape_purpose='decoration',fill='#FF8844',radius=19,effects=BlockEffects(shadow='floating'))
    source.elements.append(manual)
    candidate,_=prepare(source,'statement-offset',1,3,policy)
    assert next(e for e in candidate.elements if e.id==manual.id).model_dump(mode='json')==manual.model_dump(mode='json')
    store.engine.dispose()

@pytest.mark.asyncio
async def test_cancellation_drains_inflight_cpu_work_before_resume(monkeypatch):
    import asyncio,threading
    import app.experimental_engine as engine
    started=threading.Event();finish=threading.Event();completed=[]
    def bounded_work():
        started.set();finish.wait(3);completed.append(True)
    monkeypatch.setattr(engine,'choose_slide',bounded_work)
    task=asyncio.create_task(engine.choose_slide_async())
    assert await asyncio.to_thread(started.wait,1)
    task.cancel();await asyncio.sleep(.02)
    try:assert not task.done()
    finally:finish.set()
    with pytest.raises(asyncio.CancelledError):await asyncio.wait_for(task,2)
    assert completed==[True]
