from io import BytesIO
import asyncio

import pytest
from pypdf import PdfReader

from app.presentation import compose
from app.providers.text import MockProvider
from app.renderers.engine import browser_available, export_pdf, inspect_layout, render_html
from app.schemas import Brief


@pytest.mark.parametrize("style", ["editorial", "midnight", "botanical"])
async def test_rendered_deck_and_pdf_geometry(style):
    if not await asyncio.to_thread(browser_available):
        pytest.skip("Run scripts/install-browser.py for Chromium rendering tests")
    from uuid import uuid4
    brief = Brief(name="Проверка экспорта", topic="Локальные инструменты для презентаций", style=style)
    outline = await MockProvider().outline(brief)
    deck = compose(str(uuid4()), brief, outline, "mock", "")
    assert render_html(deck).count('<section class="slide"') == brief.slide_count
    assert await asyncio.to_thread(inspect_layout, deck) == []
    content = await asyncio.to_thread(export_pdf, deck)
    assert content.startswith(b"%PDF")
    pdf = PdfReader(BytesIO(content))
    assert len(pdf.pages) == brief.slide_count
    assert float(pdf.pages[0].mediabox.width) == pytest.approx(960, abs=1)
    assert float(pdf.pages[0].mediabox.height) == pytest.approx(540, abs=1)
    # Chromium represents the deliberately tracked eyebrow as separate glyphs.
    assert "MOCK" in "".join(pdf.pages[0].extract_text().split())


def test_pdf_and_png_api(client, generated):
    if not client.get("/api/health").json()["pdf_available"]:
        pytest.skip("Chromium is not installed")
    pid = generated["id"]
    pdf = client.get(f"/api/projects/{pid}/export/pdf")
    assert pdf.status_code == 200
    assert len(PdfReader(BytesIO(pdf.content)).pages) == 6
    slide_id = generated["presentation"]["slides"][0]["id"]
    png = client.get(f"/api/projects/{pid}/slides/{slide_id}/preview.png")
    assert png.content.startswith(b"\x89PNG")
    assert client.get(f"/api/projects/{pid}/layout-check").json()["issues"] == []
