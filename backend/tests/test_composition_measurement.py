"""Real Chromium cache reuse/invalidation; final geometry is never memoized."""
import copy
import pytest
from app.composition_measurement import MeasurementSession, measure
from app.typography_layout import prepare, adapt
from app.fonts import FontStore
from test_typography import owned


def test_identical_intrinsic_facts_reuse_cache_but_final_rows_are_measured(tmp_path):
    store,deck,spec,profile,policy,_=owned(tmp_path,2)
    try:
        fonts=FontStore(store).loader(str(deck.project_id));candidate,plan=prepare(deck.slides[0],spec,profile,policy)
        session=MeasurementSession()
        first=measure(deck,[candidate],[copy.deepcopy(plan)],policy,adapt,font_loader=fonts,session=session)
        second=measure(deck,[candidate],[copy.deepcopy(plan)],policy,adapt,font_loader=fonts,session=session)
        assert first[0][0].model_dump()==second[0][0].model_dump() and first[1]==second[1]
        assert first[3]['actual_font_probes']>0 and second[3]['actual_font_probes']==0
        assert second[3]['probe_cache_hits']==second[3]['font_probes']
        assert second[3]['measurement_rounds']==2 and second[3]['browser_sessions']==1
        assert session.bytes<=session.max_bytes
    finally:store.engine.dispose()


@pytest.mark.parametrize('change',['text','style','width','font_resource','theme'])
def test_probe_cache_invalidates_changed_render_inputs(tmp_path,change):
    store,deck,spec,profile,policy,_=owned(tmp_path,2)
    try:
        fonts=FontStore(store).loader(str(deck.project_id));candidate,plan=prepare(deck.slides[0],spec,profile,policy)
        session=MeasurementSession();measure(deck,[candidate],[copy.deepcopy(plan)],policy,adapt,font_loader=fonts,session=session)
        changed=candidate.model_copy(deep=True);new_plan=copy.deepcopy(plan);new_deck=deck.model_copy(deep=True)
        target=next(e for e in changed.elements if e.kind=='text')
        if change=='text':target.text+=' Exact extra words'
        elif change=='style':target.color='#234567';target.line_height=1.3
        elif change=='width':
            target.width*=.8
            for group in new_plan['groups']:group['width']*=.8
        elif change=='theme':new_deck.theme.accent='#345678'
        else:
            # Another existing verified physical face, not a resource-ID-only key.
            from app.typography_fonts import Registry
            face=Registry(store,str(deck.project_id)).resolve('Georgia',700)
            from uuid import UUID
            target.font_asset_id=UUID(face['id'])
        result=measure(new_deck,[changed],[new_plan],policy,adapt,font_loader=fonts,session=session)
        assert result[3]['probe_cache_misses']>0
    finally:store.engine.dispose()


def test_cache_budget_and_disable_are_real_bounds():
    session=MeasurementSession(50)
    session.merge({'probe:a:one':{'size':20,'height':30}},[])
    session.merge({'probe:a:two':{'size':24,'height':40}},[])
    assert session.bytes<=50
    assert session.evictions==1
    disabled=MeasurementSession(0);disabled.merge({'probe:a:one':{'height':30}},[])
    assert not disabled.entries and disabled.bytes==0
    with pytest.raises(ValueError):MeasurementSession(9*1024*1024)


@pytest.mark.parametrize('change',['same_id_font_bytes','measurement_revision','final_geometry'])
def test_cache_fingerprints_and_uncached_final_geometry(tmp_path,monkeypatch,change):
    store,deck,spec,profile,policy,_=owned(tmp_path,2)
    try:
        fonts=FontStore(store).loader(str(deck.project_id));candidate,plan=prepare(deck.slides[0],spec,profile,policy)
        session=MeasurementSession()
        # Identity adaptation isolates final geometry from strategy relocation.
        identity=lambda slide,*_:slide.model_copy(deep=True)
        first=measure(deck,[candidate],[copy.deepcopy(plan)],policy,identity,font_loader=fonts,session=session)
        changed=candidate.model_copy(deep=True)
        if change=='same_id_font_bytes':
            from app.typography_fonts import Registry
            other=Registry(store,str(deck.project_id)).resolve('Georgia',700)
            original_fonts=fonts; replacement=original_fonts(other['id'])
            target=str(next(e.font_asset_id for e in candidate.elements if e.kind=='text'))
            fonts=lambda identity: replacement if str(identity)==target else original_fonts(identity)
        elif change=='measurement_revision':
            monkeypatch.setattr('app.composition_measurement.MEASUREMENT_REVISION','test-new-measurement-revision')
        else:
            for element in changed.elements:
                if element.kind=='text':element.y+=7;element.height=2
        result=measure(deck,[changed],[copy.deepcopy(plan)],policy,identity,font_loader=fonts,session=session)
        if change=='final_geometry':
            assert result[3]['actual_font_probes']==0
            assert result[1]!=first[1]
            assert any(row['kind']=='text' and row['scroll_height']>row['client_height']+1 for row in result[1][0])
        else:assert result[3]['probe_cache_misses']>0
    finally:store.engine.dispose()
