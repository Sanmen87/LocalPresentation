"""Actual Chromium PDF MediaBox, selectable text and PNG density checks."""
import io
import pytest
from PIL import Image
from pypdf import PdfReader
from app.canvas import CanvasSpec,CanvasContext
from app.schemas import Presentation
from app.renderers.engine import export_pdf,export_png,render_html,rendered_page
from test_canvas_contract import native


@pytest.mark.parametrize('w,h',[(210,297),(297,210)])
def test_actual_a4_media_box_selectable_text_and_density_independence(w,h):
    spec=CanvasSpec(width=w,height=h,unit='mm',preset='a4',raster_dpi=96)
    deck=Presentation.model_validate(native(spec));canvas=CanvasContext.resolve(spec)
    pdf=PdfReader(io.BytesIO(export_pdf(deck)));page=pdf.pages[0]
    assert (float(page.mediabox.width),float(page.mediabox.height))==pytest.approx(canvas.pdf_points,abs=1e-5)
    assert '/StructTreeRoot' in pdf.trailer['/Root']
    assert 'Exact content' in page.extract_text()
    second=Presentation.model_validate(native(CanvasSpec(**{**spec.model_dump(),'raster_dpi':192})))
    other=PdfReader(io.BytesIO(export_pdf(second))).pages[0]
    assert page.mediabox==other.mediabox
    for dpi in (96,192,300):
        raw=export_png(deck,0,dpi=dpi)
        assert Image.open(io.BytesIO(raw)).size==canvas.raster(dpi)


def test_custom_page_viewport_css_and_screenshot_are_one_geometry():
    deck=Presentation.model_validate(native(CanvasSpec(width=900,height=1200,raster_dpi=96)))
    with rendered_page(render_html(deck)) as page:
        assert page.viewport_size=={'width':900,'height':1200}
        assert page.locator('.slide').bounding_box()['height']==1200
    assert Image.open(io.BytesIO(export_png(deck,0))).size==(900,1200)
