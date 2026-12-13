"""Contract tests only. No models or document required."""
import pytest
from app.canvas import CanvasSpec
from app.image_contracts import QwenImageParameters
from art_plan import DeckArtDirection,Page,box,study


def test_free_space_is_a_gate():
    with pytest.raises(ValueError,match='reserved copy'):
        Page(intent='opener',text=box(0,0,.7,1),plate=study().pages[0].plate)
    with pytest.raises(ValueError):
        box(.2,.3,.81,.2)
    with pytest.raises(ValueError):
        DeckArtDirection.model_validate({**study().model_dump(),'code':'ignored'})


def test_ratio_and_palette_follow_context():
    plan = study()
    for w,h in ((1280,720),(900,900),(720,960)):
        for n,page in enumerate(plan.pages,1):
            canvas = CanvasSpec(width=w,height=h)
            if not page.plate:
                with pytest.raises(ValueError,match='No media'):
                    plan.request(n,canvas)
                continue
            p = QwenImageParameters(**plan.request(n,canvas))
            frame = page.plate.frame
            assert p.width/p.height==pytest.approx(w*frame.w/(h*frame.h),rel=.025)
            assert all(c in p.prompt for c in (plan.accent,plan.paper,plan.ink))
            assert ('transparent background' in p.prompt)==page.plate.transparent
            assert p.research_acknowledged and p.usage_mode=='research'


def test_revision_changes_only_one_subject():
    a,b = study(),study(revised=True)
    assert a==DeckArtDirection.model_validate_json(a.model_dump_json())
    assert [i for i,(l,r) in enumerate(zip(a.pages,b.pages),1) if l!=r]==[2]
    first = a.pages[1].plate
    second = b.pages[1].plate
    assert first.model_copy(update={'subject':second.subject})==second
