"""Exercise the full browser flow against the local running backend and frontend.

Usage: .venv/Scripts/python scripts/smoke.py [--url http://127.0.0.1:5173]
Creates a clearly named smoke project; artifacts are written under test-results/.
"""
import argparse
import json
import os
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache/ms-playwright"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5173")
    parser.add_argument("--slides", type=int, choices=range(3, 13), default=6)
    parser.add_argument("--generation-timeout-ms", type=int, default=20000)
    parser.add_argument('--canvas',choices=('legacy','a4-portrait','a4-landscape'),default='legacy')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    artifacts = args.output or ROOT / "test-results"
    artifacts.mkdir(exist_ok=True)
    errors = []
    name = f"Smoke · {uuid4().hex[:6]}"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": 1440, "height": 1100}, accept_downloads=True)
        page = context.new_page()
        page.on("pageerror", lambda error: (errors.append(str(error)), print("Browser error:", error, flush=True)))
        page.goto(args.url, wait_until="networkidle")
        expect(page.get_by_role("heading", name="Идея обретает форму.")).to_be_visible()
        page.screenshot(path=str(artifacts / "dashboard.png"), full_page=True)
        page.get_by_role("button", name="Создать презентацию", exact=True).click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Название проекта").fill(name)
        dialog.get_by_label("О чём презентация?").fill("Локальные AI-инструменты для команды продукта")
        dialog.get_by_label("Для кого?").fill("Команда продукта")
        dialog.get_by_label("Количество слайдов").fill(str(args.slides))
        if args.canvas!='legacy':dialog.get_by_label('Формат страницы').select_option(args.canvas)
        dialog.get_by_role("button", name="Создать презентацию", exact=True).click()
        expect(page.get_by_role("heading", name=name, exact=True)).to_be_visible()
        page.get_by_role("button", name="Подготовить текст", exact=True).first.click()
        expect(page.get_by_role('button', name='Подтвердить текст → дизайн', exact=True)).to_be_visible(timeout=args.generation_timeout_ms)
        page.get_by_role('button', name='Подтвердить текст → дизайн', exact=True).click()
        page.get_by_role('button', name='Создать страницы' if args.canvas!='legacy' else 'Создать дизайн', exact=True).click()
        expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=args.generation_timeout_ms)
        page.screenshot(path=str(artifacts / "generated.png"), full_page=True)
        title = page.get_by_role("textbox", name="Заголовок", exact=True)
        title.fill("Проверено в браузере")
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.get_by_role("button", name="Все проекты", exact=True).click()
        expect(title).to_have_value("Проверено в браузере")
        page.get_by_role("textbox", name="Заметки докладчика", exact=True).fill("Сохранено в сквозном тесте")
        page.get_by_role("button", name="Сохранить", exact=True).click()
        expect(page.get_by_text("Сохранено локально", exact=True)).to_be_visible()
        page.reload(wait_until="networkidle")
        expect(page.get_by_role("textbox", name="Заголовок", exact=True)).to_have_value("Проверено в браузере")
        expect(page.get_by_role("textbox", name="Заметки докладчика", exact=True)).to_have_value("Сохранено в сквозном тесте")
        page.screenshot(path=str(artifacts / "workspace.png"), full_page=True, animations="disabled")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Horizontal overflow in mobile editor"
        page.screenshot(path=str(artifacts / "mobile-workspace.png"), full_page=True, animations="disabled")
        page.set_viewport_size({"width": 1440, "height": 1100})
        with page.expect_download() as downloaded:
            page.get_by_role("button", name="PDF", exact=True).click()
        pdf_path = artifacts / "presentation.pdf"
        downloaded.value.save_as(pdf_path)
        pdf = PdfReader(BytesIO(pdf_path.read_bytes()))
        assert len(pdf.pages) == args.slides
        assert "Проверено в браузере" in pdf.pages[0].extract_text()
        page.get_by_role("button", name="Создать текст заново", exact=True).click()
        page.get_by_role("dialog").get_by_role("button", name="Создать текст заново", exact=True).click()
        expect(page.get_by_role('button', name='Подтвердить текст → дизайн', exact=True)).to_be_enabled(timeout=args.generation_timeout_ms)
        page.get_by_role('button', name='Подтвердить текст → дизайн', exact=True).click()
        page.get_by_role('button', name='Создать страницы' if args.canvas!='legacy' else 'Создать дизайн', exact=True).click()
        expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=args.generation_timeout_ms)
        expect(page.get_by_role("textbox", name="Заголовок", exact=True)).not_to_have_value("Проверено в браузере")
        page.get_by_role("button", name="Сменить тему").click()
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        page.get_by_role("button", name="Все проекты", exact=True).click()
        page.get_by_role("button", name="Switch to English").click()
        expect(page.get_by_role("heading", name="Give your ideas a shape.")).to_be_visible()
        page.get_by_role("button", name="Переключить на русский").click()
        page.get_by_role("button", name="Сменить тему").click()
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=str(artifacts / "mobile.png"), full_page=True, animations="disabled")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Horizontal overflow on mobile"
        assert not errors, errors
        summary = {"browser_flow": "passed", "base_url": args.url, "pdf_pages": len(pdf.pages), "mobile_width": 390, "console_errors": errors, "project": name}
        (artifacts / "smoke.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False))
        context.close()
        browser.close()


if __name__ == "__main__":
    main()
