"""Experimental browser, replay and contract guards."""
import asyncio
import json
from uuid import uuid4

import pytest

from app.canvas import CanvasContext, CanvasSpec
from app.creative_graphics import drawing, TAGS
from app.creative_replay import compile_series
from app.creative_toolkit import Intent, arrange, resolve, render_intent
from app.db import Store, Project
from app.page_composition import page_policy
from app.page_seed import seed
from app.preservation import restore, violations
from app.schemas import Presentation, Brief, Outline, Vector, ObjectProtection
from app.typography_fonts import Registry, FontStore

INTENT = Intent(topology='poster',motif='signal',treatment='display')


def source(title='Test'):
    brief = Brief(name='Owned QA',topic='Creative review',include_images=False,
                  canvas=CanvasSpec(width=1000,height=700))
    deck = seed(str(uuid4()),brief,Outline(slides=[
        dict(title=t,purpose='Test',bullets=['Keep this exactly.']) for t in (title,'Second')]),
        'authored','none')
    return brief,deck


@pytest.mark.parametrize('bad', [
    {'mode':'script'}, {'path':'M0,0'}, {'opacity':float('nan')},
    {'contours':[[(-1,0),(20,30)]]}, {'contours':[[(1.2,0),(20,30)]]},
    {'contours':[[(1,0),(20,30)]]*33}, {'contours':[[(1,1)]*260]*2},
    {'mode':'solid'}, {'version':'vector.v2'},
])
def test_bad_numeric_input(bad):
    with pytest.raises(ValueError):
        Vector.model_validate(dict({'mode':'line','contours':[[(0,1),(2,3)]]},**bad))


def test_vector_guard_and_lock():
    _,deck = source()
    assert 'vector' not in deck.model_dump_json()
    p = deck.model_dump(mode='json')
    shape = dict(kind='shape',id=str(uuid4()),x=100,y=100,width=100,height=100,
                 shape_purpose='background_panel',container_style='panel',
                 protection=dict(style=True),vector=dict(mode='line',contours=[[(0,1)]*512]))
    p['slides'][0]['elements'].append(shape)
    with pytest.raises(ValueError,match='1.20'):
        Presentation.model_validate(p)
    p['schema_version']='1.20'
    slide = Presentation.model_validate(p).slides[0]
    copy = slide.model_copy(deep=True)
    copy.elements[-1].vector.opacity = .3
    assert violations(slide,copy)
    assert not violations(slide,restore(slide,copy))
    for _ in range(4):
        p['slides'][0]['elements'].append(dict(shape,id=str(uuid4())))
    with pytest.raises(ValueError,match='2048'):
        Presentation.model_validate(p)


def test_closed_vocabulary_and_percent_evidence():
    for motif in TAGS:
        for density in (3,6,9):
            drawing(motif,density,fraction=.9)
    with pytest.raises(ValueError):
        Intent.model_validate(dict(INTENT.model_dump(),code='anything'))
    for title in ('82%','82% growth','182%','0.82','82 kg'):
        _,deck = source(title)
        slide = deck.slides[0]
        canvas = CanvasContext.resolve(deck.canvas)
        menu = resolve(slide,canvas)
        assert len(menu['topology'])<=3 and len(menu['motif'])<=4
        assert ('gauge' in menu['motif'])==(title=='82%')
        if title!='82%':
            with pytest.raises(ValueError):
                arrange(INTENT.model_copy(update={'motif':'gauge'}),slide,canvas)


@pytest.mark.parametrize(('links','expected'), [
    ([(0,1),(1,2)],None),
    ([(0,1),(0,2)],'hub'),
    ([(1,0),(2,0),(3,0)],'hub'),
    ([(0,2),(2,3),(3,1),(1,0)],'circuit'),
    ([(0,1),(1,0),(2,3),(3,2)],None),
])
def test_connections_are_evidence_not_decoration(links,expected):
    brief,_ = source()
    nodes = [dict(label=f'Node {i}') for i in range(1+max(max(edge) for edge in links))]
    scene = dict(kind='process',nodes=nodes,edges=[dict(source=a,target=b) for a,b in links])
    deck = seed(str(uuid4()),brief,Outline(slides=[
        dict(title='Source graph',purpose='Research',bullets=['Source note'])]),
        'authored','none',scenes=[scene])
    choices = resolve(deck.slides[0],CanvasContext.resolve(deck.canvas),expanded=True)['topology']
    assert set(choices).intersection({'hub','circuit'})==({expected} if expected else set())


def test_interrupted_real_chromium_replay_and_binding(tmp_path):
    brief,deck = source()
    store = Store(tmp_path)
    store.migrate()
    pid = str(deck.project_id)
    with store.session.begin() as s:
        s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
    Registry(store,pid).bind(deck,page_policy(CanvasContext.resolve(deck.canvas)),brief)
    fonts = FontStore(store).loader(pid)
    raw = deck.model_dump_json()
    path = tmp_path/'resume.json'
    plans = [INTENT,INTENT]
    def interrupt(prefix):
        path.write_text(json.dumps(prefix))
        raise asyncio.CancelledError
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(compile_series(deck,plans,None,fonts,[],interrupt))
    prefix = json.loads(path.read_text())
    assert len(prefix)==1
    with pytest.raises(ValueError,match='checkpoint'):
        asyncio.run(compile_series(deck,[INTENT.model_copy(update={'motif':'iris'}),INTENT],None,fonts,prefix,interrupt))
    calls = []
    result = asyncio.run(compile_series(deck,plans,None,fonts,prefix,lambda pages:calls.append(len(pages))))
    assert calls==[2] and deck.model_dump_json()==raw
    assert result.slides[0].model_dump(mode='json')==prefix[0]['slide']
    assert [s.id for s in result.slides]==[s.id for s in deck.slides]
    prefix[0]['slide']['elements'][0]['text']='Changed'
    with pytest.raises(ValueError,match='Damaged'):
        asyncio.run(compile_series(deck,plans,None,fonts,prefix,interrupt))
    deck.slides[0].elements[0].protection=ObjectProtection(layout=True)
    deck.slides[0].elements[0].y=deck.slides[0].elements[1].y
    # The protected object either remains fixed or the candidate is rejected.
    try:
        protected,_ = render_intent(deck,INTENT,None,fonts)
    except ValueError as exc:
        assert 'candidate' in str(exc)
    else:
        assert protected.slides[0].elements[0].y==deck.slides[0].elements[0].y
    store.engine.dispose()
