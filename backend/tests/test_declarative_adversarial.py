"""Adversarial contract/preservation review for the isolated declarative compiler."""
from uuid import uuid4
import pytest
from app.canvas import CanvasContext
from app.declarative_compiler import compile_plan,binding_violations
from app.declarative_contracts import LayoutNode,RelativeFrame,GenerativeLayoutPlan,VisualGroup
from app.declarative_plans import plan_for
from app.schemas import Presentation
from canvas_acceptance_fixture import source as fixture


def compiled(case='a4-groups'):
    brief,deck=fixture(case,str(uuid4()));source=deck.slides[0];plan=plan_for(source,CanvasContext.from_presentation(deck));return deck,source,plan


def test_layer_defaults_are_binding_aware_and_explicit_unsafe_layer_rejects():
    decoration=LayoutNode(id='background',binding='decoration',treatment='surface',frame=RelativeFrame(x=0,y=0,width=1,height=1))
    title=LayoutNode(id='title',binding='title',frame=RelativeFrame(x=0,y=0,width=1,height=.2))
    assert decoration.layer==0 and title.layer==5
    deck,source,plan=compiled('a4-text')
    unsafe=plan.model_copy(update={'nodes':tuple(n.model_copy(update={'layer':2}) if n.binding=='decoration' else n for n in plan.nodes)})
    with pytest.raises(ValueError,match='layer 0'):compile_plan(deck,source,unsafe)


def test_unknown_media_reference_is_a_validation_error_not_internal_keyerror():
    deck,source,plan=compiled('a4-cover');image=next(e for e in source.elements if e.kind=='image')
    bad=plan.model_copy(update={'nodes':tuple(n.model_copy(update={'ref':str(uuid4())}) if n.binding=='image' else n for n in plan.nodes)})
    with pytest.raises(ValueError,match='image reference'):compile_plan(deck,source,bad)


def test_physical_content_cannot_escape_safe_area_through_canvas_space():
    deck,source,plan=compiled('a4-text')
    bad=plan.model_copy(update={'nodes':tuple(n.model_copy(update={'space':'canvas'}) if n.binding=='title' else n for n in plan.nodes)})
    with pytest.raises(ValueError,match='physical safe'):compile_plan(deck,source,bad)


def test_binding_specific_treatment_is_rejected_instead_of_being_ignored():
    deck,source,plan=compiled('a4-text')
    bad=plan.model_copy(update={'nodes':tuple(n.model_copy(update={'treatment':'surface'}) if n.binding=='title' else n for n in plan.nodes)})
    with pytest.raises(ValueError,match='Treatment'):compile_plan(deck,source,bad)


def test_deterministic_generated_id_collision_rejects_before_native_publication(monkeypatch):
    deck,source,plan=compiled('a4-text');title=next(e for e in source.elements if e.role=='title')
    monkeypatch.setattr('app.declarative_compiler.uuid5',lambda *args:title.id)
    with pytest.raises(ValueError,match='collision'):compile_plan(deck,source,plan)


def test_missing_reused_unknown_bindings_and_negative_geometry_reject():
    deck,source,plan=compiled('a4-groups')
    missing=plan.model_copy(update={'nodes':tuple(n for n in plan.nodes if n.ref!='g0')})
    with pytest.raises(ValueError,match='unbound'):compile_plan(deck,source,missing)
    duplicate=plan.model_copy(update={'nodes':plan.nodes+tuple(n for n in plan.nodes if n.ref=='g0')})
    with pytest.raises(ValueError):compile_plan(deck,source,duplicate)
    unknown=plan.model_copy(update={'nodes':tuple(n.model_copy(update={'ref':'unknown'}) if n.ref=='g0' else n for n in plan.nodes)})
    with pytest.raises(ValueError,match='does not exist'):compile_plan(deck,source,unknown)
    with pytest.raises(ValueError):RelativeFrame(x=-.01,y=0,width=.5,height=.5)
    with pytest.raises(ValueError):RelativeFrame(x=.8,y=0,width=.5,height=.5)


def test_nested_visual_group_cycles_and_excessive_depth_reject():
    base=LayoutNode(id='title',binding='title',frame=RelativeFrame(x=0,y=0,width=1,height=.2))
    with pytest.raises(ValueError):GenerativeLayoutPlan(id='cycle',intent='Cycle',eligible_canvas=('physical',),nodes=(base,),
        visual_groups=(VisualGroup(id='a',parent='b',children=('title',),purpose='visual'),VisualGroup(id='b',parent='a',children=('a',),purpose='visual')))
    groups=[]
    for i in range(5):groups.append(VisualGroup(id=f'g{i}',parent=f'g{i+1}' if i<4 else None,children=(f'g{i+1}' if i<4 else 'title',),purpose='visual'))
    with pytest.raises(ValueError):GenerativeLayoutPlan(id='deep',intent='Too deep',eligible_canvas=('physical',),nodes=(base,),visual_groups=tuple(groups))


def test_existing_30_element_budget_rejects_additional_native_decorations():
    deck,source,plan=compiled('a4-text')
    template=next(e for e in source.elements if e.kind=='text' and e.role=='body')
    from uuid import uuid5
    while len(source.elements)<30:source.elements.append(template.model_copy(update={'id':uuid5(source.id,f'extra-{len(source.elements)}'),'text':'Approved extra text'}))
    Presentation.model_validate(deck.model_dump(mode='json'))
    with pytest.raises(ValueError,match='30-element'):compile_plan(deck,source,plan)


def test_binding_verification_detects_text_media_and_protection_changes():
    deck,source,plan=compiled('protected');result=compile_plan(deck,source,plan).slide
    original=next(e for e in source.elements if e.protection)
    changed=next(e for e in result.elements if e.id==original.id);changed.text='Changed user text'
    assert 'approved_text_changed:'+str(original.id) in binding_violations(source,result)
