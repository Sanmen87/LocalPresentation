"""Owned resource/replay and explicit failure contracts, real Chromium where needed."""
import asyncio
from dataclasses import replace
from threading import Event
import pytest
from app.composition_context import build_context, ModelSnapshot
from app.composition_checkpoints import identity, verify_identity, verify_run, run_contract
from app.layout_strategies import ClassicStrategy, EditorialStrategy, CandidateProposal
from app.measured_composition import compose, CompositionFailure, bounded_call, CORE_REVISION
from app.fonts import FontStore
from test_typography import owned


@pytest.mark.parametrize('change',['source','geometry','style','policy','theme','neighbor','revision','font_bytes'])
def test_new_checkpoint_rejects_changed_dependencies(tmp_path,change):
    store,deck,spec,profile,policy,_=owned(tmp_path,2)
    try:
        fonts=FontStore(store).loader(str(deck.project_id));source=deck.slides[0].model_copy(deep=True)
        kwargs=dict(policy=policy,phase='editorial',position=0,font_loader=fonts)
        frozen=identity(deck,source,**kwargs);verify_identity(frozen,identity(deck,source,**kwargs))
        if change=='source':next(e for e in source.elements if e.kind=='text').text+=' Added'
        elif change=='geometry':next(e for e in source.elements if e.kind=='text').y+=1
        elif change=='style':next(e for e in source.elements if e.kind=='text').color='#123456'
        elif change=='policy':policy.roles['body'].preferred+=1
        elif change=='theme':deck.theme.accent='#345678'
        elif change=='neighbor':kwargs['previous']={'strategy':'original','intent':'statement-first'}
        elif change=='revision':frozen['engine_revision']='outdated'
        else:
            from app.typography_fonts import Registry
            other=Registry(store,str(deck.project_id)).resolve('Georgia',700);uri=fonts(other['id'])
            target=str(next(e.font_asset_id for e in source.elements if e.kind=='text'))
            kwargs['font_loader']=lambda identity:uri if str(identity)==target else fonts(identity)
        with pytest.raises(ValueError):
            verify_identity(frozen,identity(deck,source,**kwargs))
    finally:store.engine.dispose()


def test_run_contract_does_not_accept_missing_or_different_implementation():
    current=run_contract();verify_run(current)
    with pytest.raises(ValueError):verify_run({**current,'implementation_sha256':'old'})
    with pytest.raises(ValueError):verify_run({})


def test_strict_core_never_publishes_invalid_original(tmp_path):
    store,deck,spec,profile,policy,_=owned(tmp_path,2)
    try:
        fonts=FontStore(store).loader(str(deck.project_id));source=deck.slides[0]
        for element in source.elements:
            if element.kind=='text':element.height=1
        context=build_context(deck,source,policy=policy,font_loader=fonts)
        class OnlyOriginal(EditorialStrategy):
            def propose(self,context):return [CandidateProposal('original','original',True)]
        with pytest.raises(CompositionFailure) as failure:compose(context,OnlyOriginal())
        assert failure.value.report['fallback'] and any('text_overflow' in c for r in failure.value.report['candidates'] for c in r['critical'])
        assert context.source.copy().model_dump()==source.model_dump()
    finally:store.engine.dispose()


def test_independent_editorial_uses_complete_source_after_classic_rejection(tmp_path):
    store,deck,spec,profile,policy,_=owned(tmp_path,2)
    try:
        context=build_context(deck,deck.slides[0],preferred=spec,policy=policy,design=profile,font_loader=FontStore(store).loader(str(deck.project_id)))
        class RejectedClassic(ClassicStrategy):
            # Deliberate preparation fault injection; not a model-quality claim.
            def initial_geometry(self,*args):raise ValueError('Owned rejected Classic draft')
        with pytest.raises(ValueError):compose(context,RejectedClassic())
        selected,report=compose(context,EditorialStrategy())
        assert not report['fallback'] and report['shared_core']['version']==CORE_REVISION
        assert {e.id:e.text for e in selected.elements if e.kind=='text'}=={e.id:e.text for e in context.source.copy().elements if e.kind=='text'}
    finally:store.engine.dispose()


def test_bounded_call_drains_worker_before_cancellation_acknowledgement():
    async def scenario():
        started=Event();release=Event();finished=Event()
        def worker():started.set();release.wait(5);finished.set()
        task=asyncio.create_task(bounded_call(worker))
        while not started.is_set():await asyncio.sleep(.001)
        task.cancel();await asyncio.sleep(.01)
        assert not task.done()
        release.set()
        with pytest.raises(asyncio.CancelledError):await task
        assert finished.is_set()
    asyncio.run(scenario())
