"""Browser verification of custom design, >12 slides, image prompts and purge.

Default target is isolated mock storage. --existing-project checks the same UI
against an already generated project without regenerating the entire deck.
The individual prompt button still uses the configured local model.
Only a project created by this invocation is permanently deleted unless the
caller explicitly passes --purge-existing-fixture for its own marked fixture.
"""
import argparse
import json
import os
from io import BytesIO
from uuid import uuid4

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader
from app.core import ROOT

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:5173')
    parser.add_argument('--existing-project')
    parser.add_argument('--purge-existing-fixture', action='store_true', help='Permanently remove the exact supplied marked QA fixture after checks')
    args = parser.parse_args()
    output = ROOT / 'test-results'; output.mkdir(exist_ok=True)
    image = output / 'custom-ready.png'; Image.new('RGB', (400, 300), '#E18B42').save(image)
    name = f'Custom smoke · {uuid4().hex[:6]}'
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={'width': 1600, 'height': 1100})
        page = context.new_page(); page.on('pageerror', lambda error: errors.append(str(error)))
        if args.existing_project:
            pid = args.existing_project
            data = context.request.get(args.url + f'/api/projects/{pid}').json()
            name = data['brief']['name']
            assert name.startswith('Custom smoke · '), 'Only a marked QA fixture may be modified'
            page.goto(args.url + '/#' + pid, wait_until='networkidle')
        else:
            page.goto(args.url, wait_until='networkidle')
            page.get_by_role('button', name='Создать презентацию', exact=True).click()
            page.get_by_role('textbox', name='Название проекта', exact=True).fill(name)
            page.get_by_role('textbox', name='О чём презентация?', exact=True).fill('Локальные AI инструменты в работе команды продукта')
            page.get_by_role('textbox', name='Для кого?', exact=True).fill('Команда продукта')
            page.get_by_role('spinbutton', name='Количество слайдов', exact=True).fill('13')
            page.locator('.style-choice.custom').click()
            page.get_by_role('textbox', name='Описание дизайна', exact=True).fill('Светлый тёплый фон, тёмно-синие заголовки, оранжевый акцент, иллюстрации справа и тезисы слева.')
            expect(page.get_by_role('checkbox')).to_be_checked()
            page.get_by_role('dialog').get_by_role('button', name='Создать презентацию', exact=True).click()
            page.wait_for_function("location.hash.length > 10")
            pid = page.url.split('#')[-1]
            page.get_by_role('button', name='Создать слайды', exact=True).first.click()
            expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=300000)
        project = context.request.get(args.url + f'/api/projects/{pid}').json()
        count = len(project['presentation']['slides'])
        assert count > 12 and project['presentation']['theme']['name'] == 'custom'
        assert project['brief']['design_prompt']
        assert page.locator('.slide-thumb').count() == count
        image_frame = page.locator('.editable-canvas [data-kind="image"]').first
        expect(image_frame.locator('.image-placeholder')).to_be_visible()
        image_frame.click()
        prompt = page.get_by_role('textbox', name='Промпт для изображения', exact=True)
        assert len(prompt.input_value()) > 10
        page.get_by_role('button', name='Составить промпт с LLM', exact=True).click()
        expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_enabled(timeout=300000)
        generated_prompt = prompt.input_value()
        page.get_by_role('button', name='Заменить изображение', exact=True).click()
        page.locator('input[accept="image/png,image/jpeg,image/webp"]').set_input_files(image)
        expect(page.locator('.editable-canvas [data-kind="image"] img')).to_be_visible()
        assert prompt.input_value() == generated_prompt
        page.get_by_role('button', name='Сохранить', exact=True).click()
        expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_disabled()
        page.reload(wait_until='networkidle')
        image_frame.click(); expect(prompt).to_have_value(generated_prompt)
        pdf = context.request.get(args.url + f'/api/projects/{pid}/export/pdf')
        assert pdf.ok and len(PdfReader(BytesIO(pdf.body())).pages) == count
        (output / 'custom-smoke.pdf').write_bytes(pdf.body())
        page.screenshot(path=str(output / 'custom-smoke-desktop.png'), full_page=True)
        page.set_viewport_size({'width': 390, 'height': 900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(output / 'custom-smoke-mobile.png'), full_page=True)
        page.set_viewport_size({'width': 1600, 'height': 1100})
        page.get_by_role('button', name='Все проекты', exact=True).click()
        page.get_by_role('button', name=f'Удалить проект: {name}', exact=True).click()
        page.get_by_role('button', name='В корзину', exact=True).click()
        page.get_by_role('button', name='Корзина', exact=True).click()
        card = page.locator('.project-card').filter(has_text=name)
        expect(card).to_be_visible()
        page.get_by_role('button', name=f'Удалить навсегда: {name}', exact=True).click()
        page.get_by_role('dialog').get_by_role('button', name='Отмена', exact=True).click()
        expect(card).to_be_visible()
        purge_fixture = not args.existing_project or args.purge_existing_fixture
        if purge_fixture:
            page.get_by_role('button', name=f'Удалить навсегда: {name}', exact=True).click()
            page.get_by_role('dialog').get_by_role('button', name='Удалить навсегда', exact=True).click()
            expect(card).to_have_count(0)
            assert context.request.get(args.url + f'/api/projects/{pid}').status == 404
            assert not any(item['id'] == pid for item in context.request.get(args.url + '/api/projects?trashed=true').json())
        assert not errors, errors
        report = {'url': args.url, 'project_id': pid, 'slides': count, 'custom_design': True, 'llm_prompt': True,
                  'prompt_preserved_on_upload_reload': True, 'pdf_pages': count, 'permanent_deleted': purge_fixture, 'page_errors': errors}
        (output / 'custom-smoke.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report), flush=True)
        browser.close()


if __name__ == '__main__':
    main()
