"""Isolated declarative layout experiment through the unchanged shared core."""
from uuid import uuid4,UUID
import pytest
from app.canvas import CanvasContext
from app.composition_context import build_context
from app.db import Store,Project
from app.declarative_compiler import compile_plan,binding_violations,accent_text_collisions,connector_text_collisions
from app.declarative_plans import plan_for
from app.declarative_strategy import DeclarativeStrategy,DECLARATIVE_VERSION
from app.measured_composition import compose
from app.page_composition import page_policy
from app.typography_fonts import Registry,FontStore
from app.assets import AssetStore
from canvas_acceptance_fixture import source as fixture


@pytest.mark.parametrize('case',['a4-cover','a4-text','a4-groups','a4-diagram','protected','landscape-media'])
def test_declarative_plan_compiles_to_native_and_uses_shared_core(tmp_path,case):
    pid=str(uuid4());brief,deck=fixture(case,pid);store=Store(tmp_path/case);store.migrate()
    with store.session.begin() as s:s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
    try:
        if case=='landscape-media':
            from PIL import Image,ImageDraw
            from io import BytesIO
            from app.image_contracts import ImageMedia
            image=Image.new('RGBA',(96,96),(0,0,0,0));ImageDraw.Draw(image).rectangle((16,8,80,88),fill=(70,110,90,255));buffer=BytesIO();image.save(buffer,format='PNG');raw=buffer.getvalue()
            with store.session.begin() as s:info=AssetStore(store).create(s,pid,'Owned alpha fixture',(raw,'image/png',96,96))
            for e in deck.slides[0].elements:
                if e.kind=='image':e.asset_id=UUID(info['id']);e.image_media=ImageMedia(kind='isolated_object',purpose='transparent_cutout',alpha=info['alpha'],asset_sha256=info['sha256'])
        rules=page_policy(CanvasContext.from_presentation(deck));Registry(store,pid).bind(deck,rules,brief)
        original=deck.slides[0];plan=plan_for(original,CanvasContext.from_presentation(deck));compiled=compile_plan(deck,original,plan)
        assert compile_plan(deck,original,plan).slide==compiled.slide
        images=AssetStore(store).loader(pid);fonts=FontStore(store).loader(pid)
        context=build_context(compiled.deck,compiled.slide,policy=rules,image_loader=images,font_loader=fonts)
        selected,report=compose(context,DeclarativeStrategy(compiled,plan))
        assert report['version']==DECLARATIVE_VERSION and report['shared_core']['version']=='shared-measured-composition.v1'
        assert not binding_violations(original,selected,images)
        assert not accent_text_collisions(deck,selected)
        assert not connector_text_collisions(selected)
        assert len(selected.elements)<=30 and report['model_calls']==report['gpu_calls']==0
        assert all(e.kind!='shape' or e.shape_purpose=='background_panel' for e in selected.elements if str(e.id) not in {str(x.id) for x in original.elements})
    finally:store.engine.dispose()


def test_declarative_contract_rejects_unbound_native_content():
    from app.declarative_contracts import GenerativeLayoutPlan,LayoutNode,RelativeFrame
    with pytest.raises(ValueError):RelativeFrame(x=.8,width=.3,y=0,height=1)
    with pytest.raises(ValueError):GenerativeLayoutPlan(id='invalid',intent='Invalid duplicate nodes',eligible_canvas=('physical',),
        nodes=(LayoutNode(id='same',binding='title',frame=RelativeFrame(x=0,y=0,width=1,height=.5)),
               LayoutNode(id='same',binding='loose',frame=RelativeFrame(x=0,y=.5,width=1,height=.5))))


def test_connector_text_collision_is_detected_from_actual_routing():
    from app.visual import connector_points
    brief,deck=fixture('a4-diagram',str(uuid4()));source=deck.slides[0];plan=plan_for(source,CanvasContext.from_presentation(deck))
    unsafe=plan.model_copy(update={'nodes':tuple(n.model_copy(update={'layer':1}) if n.binding=='decoration' else n for n in plan.nodes)})
    with pytest.raises(ValueError,match='layer 0'):compile_plan(deck,source,unsafe)
    compiled=compile_plan(deck,source,plan)
    slide=compiled.slide;connector=next(e for e in slide.elements if e.kind=='connector');points=[tuple(map(float,p.split(','))) for p in connector_points(connector,slide.elements).split()]
    (x1,y1),(x2,y2)=points[0],points[1];text=next(e for e in slide.elements if e.kind=='text' and not e.group_id and e.role not in ('title','footer'))
    text.x=(x1+x2)/2-5;text.y=(y1+y2)/2-5;text.width=text.height=10
    assert connector_text_collisions(slide)
