"""Browser verification of manual text/image editing without any AI inference.

Creates an explicitly marked mock fixture project through the API. Checks actual
drag/resize, upload/replace, undo/redo, persistence and self-contained HTML/PDF.
"""
import argparse
import asyncio
import json
import os
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

from app.core import ROOT
from app.presentation import compose
from app.providers.text import MockProvider
from app.schemas import Brief

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5173")
    args = parser.parse_args()
    output = ROOT / "test-results"
    output.mkdir(exist_ok=True)
    first, second = output / "editor-input.png", output / "editor-replacement.png"
    for path, color in [(first, "#3268A0"), (second, "#226644")]:
        image = Image.new("RGB", (480, 320), color)
        draw = ImageDraw.Draw(image)
        draw.rectangle((30, 30, 190, 290), fill="#E6AD78")
        draw.ellipse((250, 80, 420, 250), fill="#D9E5C5")
        image.save(path)
    name = f"Editor smoke · {uuid4().hex[:6]}"
    errors = []
    brief = Brief(name=name, topic="Ручное редактирование текста и изображений", slide_count=3)
    outline = asyncio.run(MockProvider().outline(brief))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": 1600, "height": 1100}, accept_downloads=True)
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        response = context.request.post(args.url + "/api/projects", data=brief.model_dump(mode="json"))
        assert response.status == 201, response.text()
        project = response.json()
        deck = compose(project["id"], brief, outline, "mock", "").model_dump(mode="json")
        response = context.request.put(args.url + f"/api/projects/{project['id']}/presentation", data={"revision": project["revision"], "presentation": deck})
        assert response.status == 200, response.text()
        page.goto(args.url + "/#" + project["id"], wait_until="networkidle")
        title = page.get_by_role("textbox", name="Заголовок", exact=True)
        title.fill("Ручной редактор проверен")
        page.get_by_role("spinbutton", name="Размер шрифта").fill("42")
        page.get_by_role("button", name="Добавить текст", exact=True).click()
        page.get_by_role("textbox", name="Текст", exact=True).fill("Подпись добавлена вручную")
        page.get_by_role("spinbutton", name="Y", exact=True).fill("560")
        page.get_by_role("spinbutton", name="Высота", exact=True).fill("70")
        selected_id = page.get_by_role("combobox", name="Выбранный элемент").input_value()
        block = page.locator(f'.editable-canvas [data-element-id="{selected_id}"]')
        block.scroll_into_view_if_needed()
        box = block.bounding_box()
        page.mouse.move(box["x"] + 50, box["y"] + 10)
        page.mouse.down(); page.mouse.move(box["x"] + 80, box["y"] - 5, steps=5); page.mouse.up()
        moved_x = page.get_by_role("spinbutton", name="X", exact=True).input_value()
        assert moved_x != "72", "Drag did not change the IR coordinates"
        page.get_by_role("button", name="Отменить действие").click()
        expect(page.get_by_role("spinbutton", name="X", exact=True)).to_have_value("72")
        page.get_by_role("button", name="Повторить действие").click()
        expect(page.get_by_role("spinbutton", name="X", exact=True)).to_have_value(moved_x)
        page.locator('input[accept="image/png,image/jpeg,image/webp"]').set_input_files(first)
        expect(page.get_by_role("button", name="Заменить изображение")).to_be_visible()
        image = page.locator('.editable-canvas [data-kind="image"]')
        expect(image.locator("img")).to_be_visible()
        image_id = image.get_attribute("data-element-id")
        first_asset = image.get_attribute("data-asset-id")
        page.get_by_role("spinbutton", name="X", exact=True).fill("850")
        page.get_by_role("spinbutton", name="Y", exact=True).fill("280")
        page.get_by_role("spinbutton", name="Ширина", exact=True).fill("300")
        page.get_by_role("spinbutton", name="Высота", exact=True).fill("200")
        page.get_by_role("combobox", name="Размещение картинки").select_option("contain")
        page.get_by_role("button", name="Заменить изображение").click()
        page.locator('input[accept="image/png,image/jpeg,image/webp"]').set_input_files(second)
        expect(image).not_to_have_attribute("data-asset-id", first_asset)
        expect(image).to_have_attribute("data-element-id", image_id)
        expect(page.get_by_role("spinbutton", name="X", exact=True)).to_have_value("850")
        expect(page.get_by_role("spinbutton", name="Ширина", exact=True)).to_have_value("300")
        image.scroll_into_view_if_needed()
        handle = page.get_by_role("button", name="Изменить размер элемента")
        box = handle.bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.down(); page.mouse.move(box["x"] + 25, box["y"] + 20, steps=5); page.mouse.up()
        assert int(page.get_by_role("spinbutton", name="Ширина", exact=True).input_value()) > 300
        page.get_by_role("button", name="Удалить элемент").click()
        expect(page.locator('.editable-canvas [data-kind="image"]')).to_have_count(0)
        page.get_by_role("button", name="Отменить действие").click()
        expect(page.locator('.editable-canvas [data-kind="image"]')).to_have_count(1)
        page.get_by_role("button", name="Сохранить", exact=True).click()
        expect(page.get_by_text("Сохранено локально", exact=True)).to_be_visible()
        saved = context.request.get(args.url + f"/api/projects/{project['id']}").json()
        saved_image = next(el for el in saved["presentation"]["slides"][0]["elements"] if el["kind"] == "image")
        assert saved_image["asset_id"] != first_asset and saved_image["object_fit"] == "contain"
        assert saved_image["id"] == image_id and saved_image["width"] > 300
        assert saved["presentation"]["slides"][0]["title"] == "Ручной редактор проверен"
        page.reload(wait_until="networkidle")
        expect(page.get_by_role("textbox", name="Заголовок", exact=True)).to_have_value("Ручной редактор проверен")
        expect(page.locator('.editable-canvas [data-kind="image"] img')).to_be_visible()
        assert page.locator('.editable-canvas [data-kind="image"] img').evaluate("el => el.complete && el.naturalWidth > 0")
        page.get_by_role("combobox", name="Выбранный элемент").select_option(image_id)
        page.screenshot(path=str(output / "editor.png"), full_page=True, animations="disabled")
        with page.expect_download() as downloaded:
            page.get_by_role("button", name="PDF", exact=True).click()
        pdf_path = output / "editor.pdf"; downloaded.value.save_as(pdf_path)
        pdf = PdfReader(BytesIO(pdf_path.read_bytes()))
        assert len(pdf.pages) == 3 and len(pdf.pages[0].images) >= 1
        assert "Ручной редактор проверен" in pdf.pages[0].extract_text()
        html = context.request.get(args.url + f"/api/projects/{project['id']}/export/html").text()
        assert 'src="data:image/' in html
        offline = context.new_page(); offline.set_content(html, wait_until="load")
        assert offline.locator("img").evaluate_all("images => images.every(img => img.complete && img.naturalWidth > 0)")
        offline.close()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile editor overflows horizontally"
        page.screenshot(path=str(output / "editor-mobile.png"), full_page=True, animations="disabled")
        assert not errors, errors
        report = {"editor_flow": "passed", "url": args.url, "project_id": project["id"], "text_edit": True, "image_upload_replace": True,
                  "drag_resize": True, "undo_redo": True, "saved_reload": True, "offline_html_images": True, "pdf_pages": len(pdf.pages), "pdf_has_images": True, "mobile_width": 390, "page_errors": errors}
        (output / "editor-smoke.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False))
        browser.close()


if __name__ == "__main__":
    main()
