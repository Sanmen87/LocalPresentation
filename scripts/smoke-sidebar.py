"""Exercise blocks, uploaded fonts, exports and project trash in a real browser.

Creates an explicitly marked fixture; does not invoke an AI provider.
"""
import argparse
import asyncio
import json
import os
import sys
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

from app.core import ROOT
from app.presentation import compose
from app.providers.text import MockProvider
from app.schemas import Brief

sys.path.insert(0, str(ROOT / "backend/tests"))
from font_fixture import font_bytes

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5173")
    args = parser.parse_args()
    output = ROOT / "test-results"
    output.mkdir(exist_ok=True)
    fixture = output / "studio-fixture.ttf"
    fixture.write_bytes(font_bytes())
    brief = Brief(name=f"Sidebar smoke · {uuid4().hex[:6]}", topic="Проверка блоков, шрифтов и корзины", slide_count=3)
    outline = asyncio.run(MockProvider().outline(brief))
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": 1600, "height": 1100}, accept_downloads=True)
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        response = context.request.post(args.url + "/api/projects", data=brief.model_dump(mode="json"))
        assert response.status == 201, response.text()
        project = response.json(); pid = project["id"]
        deck = compose(pid, brief, outline, "mock", "").model_dump(mode="json")
        assert context.request.put(args.url + f"/api/projects/{pid}/presentation", data={"revision": project["revision"], "presentation": deck}).ok
        page.goto(args.url + "/#" + pid, wait_until="networkidle")
        initial = page.locator('.editable-canvas [data-element-id]').count()
        page.get_by_role("button", name="Добавить блок", exact=True).click()
        page.get_by_role("button", name="Три карточки", exact=True).click()
        assert page.locator('.editable-canvas [data-element-id]').count() == initial + 6
        page.get_by_role("button", name="Отменить действие", exact=True).click()
        assert page.locator('.editable-canvas [data-element-id]').count() == initial
        page.get_by_role("button", name="Повторить действие", exact=True).click()
        assert page.locator('.editable-canvas [data-element-id]').count() == initial + 6
        page.get_by_role("textbox", name="Текст", exact=True).fill("Блок сохранён")
        page.get_by_role("spinbutton", name="Размер шрифта", exact=True).fill("36")
        page.get_by_role("combobox", name="Выравнивание", exact=True).select_option("center")
        page.get_by_label("Цвет текста", exact=True).fill("#AA2244")
        page.get_by_role("tab", name="Шрифты", exact=True).click()
        page.get_by_label("Загрузить шрифт", exact=True).set_input_files(fixture)
        expect(page.get_by_role("tab", name="Свойства", exact=True)).to_have_attribute("data-state", "active")
        expect(page.get_by_role("button", name="Сохранить", exact=True)).to_be_enabled()
        font_id = page.get_by_role("combobox", name="Шрифт", exact=True).get_attribute('data-font-value').removeprefix("asset:")
        assert len(font_id) == 36
        alias = "lps-font-" + font_id.replace("-", "")
        assert page.evaluate("alias => [...document.fonts].some(font => font.family === alias && font.status === 'loaded')", alias)
        page.get_by_role("button", name="Сохранить", exact=True).click()
        expect(page.get_by_role("button", name="Сохранить", exact=True)).to_be_disabled()
        saved = context.request.get(args.url + f"/api/projects/{pid}").json()
        assert len(saved["presentation"]["slides"][0]["elements"]) == initial + 6
        assert any(el.get("font_asset_id") == font_id and el.get("text_align") == "center" and el["color"] == "#aa2244" for el in saved["presentation"]["slides"][0]["elements"])
        page.reload(wait_until="networkidle")
        page.wait_for_function("alias => [...document.fonts].some(font => font.family === alias && font.status === 'loaded')", arg=alias)
        page.get_by_role("tab", name="Блоки", exact=True).click()
        page.screenshot(path=str(output / "sidebar-desktop.png"), full_page=True)
        pdf = context.request.get(args.url + f"/api/projects/{pid}/export/pdf")
        assert pdf.ok, pdf.text()
        (output / "sidebar-export.pdf").write_bytes(pdf.body())
        reader = PdfReader(BytesIO(pdf.body()))
        assert len(reader.pages) == 3
        fonts = reader.pages[0]["/Resources"]["/Font"]
        assert any("StudioFixture" in str(font.get_object().get("/BaseFont")) for font in fonts.values())
        html = context.request.get(args.url + f"/api/projects/{pid}/export/html").text()
        standalone = output / "sidebar-export.html"; standalone.write_text(html, encoding="utf-8")
        offline = browser.new_page()
        offline.goto(standalone.as_uri(), wait_until="load")
        offline.evaluate("document.fonts.ready")
        assert offline.evaluate("alias => [...document.fonts].some(font => font.family === alias && font.status === 'loaded')", alias)
        offline.close()
        for width in (1366, 1024, 390):
            page.set_viewport_size({"width": width, "height": 1000})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Overflow at {width}"
        page.screenshot(path=str(output / "sidebar-mobile.png"), full_page=True)
        page.set_viewport_size({"width": 1600, "height": 1100})
        page.get_by_role("button", name="Все проекты", exact=True).click()
        page.get_by_role("button", name=f"Удалить проект: {brief.name}", exact=True).click()
        page.get_by_role("button", name="В корзину", exact=True).click()
        expect(page.get_by_role("button", name=f"Удалить проект: {brief.name}", exact=True)).to_have_count(0)
        page.get_by_role("button", name="Корзина", exact=True).click()
        card = page.locator('.project-card').filter(has_text=brief.name)
        expect(card).to_be_visible()
        page.reload(wait_until="networkidle")
        # Trash is session UI state, so explicitly reopen it after reload.
        page.get_by_role("button", name="Корзина", exact=True).click()
        card.get_by_role("button", name="Восстановить", exact=True).click()
        expect(card).to_have_count(0)
        restored = context.request.get(args.url + f"/api/projects/{pid}").json()
        assert restored["presentation"] == saved["presentation"]
        assert restored["revision"] == saved["revision"] + 2
        assert not errors, errors
        report = {"url": args.url, "project_id": pid, "name": brief.name, "checks": ["preset-undo-redo", "text-style", "font-upload-load", "save-reload", "pdf-embedded-font", "offline-html-font", "responsive-1366-1024-390", "trash-restore"], "page_errors": errors}
        (output / "sidebar-smoke.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False))
        browser.close()


if __name__ == "__main__":
    main()
