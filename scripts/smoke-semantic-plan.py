"""Browser verification of count modes, persisted plan, source links and PDF.

Creates/removes only its uniquely named project; suitable for isolated MOCK QA.
"""
import argparse
import json
import os
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--url', default='http://127.0.0.1:5173'); parser.add_argument('--compact', action='store_true'); args = parser.parse_args()
    name = 'Semantic QA · ' + uuid4().hex[:8]; pid = None
    source = '\n\n'.join(f'Слайд {i}. Учебный раздел {i}\n' + f'Пример {i}: проверьте ответ модели и сохраните оговорки. ' * 22 for i in range(1, 5)) + '\nДомашнее задание: подготовьте собственный проверенный пример.'
    if args.compact:
        source = 'Слайд 1. Доступ к ИИ\nДля начала нужны браузер, учётная запись и конкретная задача.\n\nСлайд 2. Запрос\nУкажите цель, аудиторию и формат ответа.\n\nСлайд 3. Проверка\nПроверяйте факты по первоисточникам. Модель может ошибаться.\n\nСлайд 4. Практика\nДемонстрация: сравните два ответа с официальной инструкцией. Домашнее задание: подготовьте свой проверенный пример.'
    with sync_playwright() as p:
        browser = p.chromium.launch(); context = browser.new_context(viewport={'width': 1440, 'height': 1100})
        page = context.new_page(); errors = []; page.on('pageerror', lambda error: errors.append(str(error)))
        try:
            page.goto(args.url, wait_until='networkidle')
            page.get_by_role('button', name='Новый проект', exact=True).first.click()
            dialog = page.get_by_role('dialog')
            dialog.get_by_label('Название проекта', exact=True).fill(name)
            dialog.get_by_label('О чём презентация?', exact=True).fill('Составь учебную презентацию по материалу, сохрани примеры и домашнее задание')
            dialog.get_by_label('Для кого?', exact=True).fill('Начинающие преподаватели')
            dialog.get_by_label('Текст лекции или исходный материал', exact=True).fill(source)
            dialog.get_by_role('combobox', name='Длина презентации', exact=True).select_option('target')
            dialog.get_by_label('Допустимое отклонение (± слайдов)', exact=True).fill('1')
            dialog.get_by_label('Количество слайдов', exact=True).fill('6')
            dialog.get_by_role('checkbox').uncheck()
            dialog.get_by_role('button', name='Создать презентацию', exact=True).click()
            expect(page.get_by_role('heading', name=name, exact=True)).to_be_visible(); pid = page.url.split('#')[-1]
            page.get_by_role('button', name='Создать слайды', exact=True).first.click()
            expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=300000)
            saved = context.request.get(args.url + f'/api/projects/{pid}').json()
            count = len(saved['presentation']['slides']); assert 5 <= count <= 7
            page.locator('.generation-plan summary').click()
            expect(page.locator('.generation-plan ol > li')).to_have_count(count)
            page.locator('.source-link').first.click()
            expect(page.locator('.plan-source pre')).to_contain_text('Слайд 1.')
            page.reload(wait_until='networkidle')
            page.locator('.generation-plan summary').click()
            expect(page.locator('.generation-plan ol > li')).to_have_count(count)
            runs = context.request.get(args.url + f'/api/projects/{pid}/runs').json()
            detail = context.request.get(args.url + f'/api/runs/{runs[0]["id"]}/plan').json()
            assert all(b['mode'] in ('semantic_plan', 'semantic_summary') for b in detail['source_batches'])
            response = context.request.get(args.url + f'/api/projects/{pid}/export/pdf', timeout=120000)
            assert response.ok, response.text()
            assert len(PdfReader(BytesIO(response.body())).pages) == count
            output = ROOT / 'test-results'; output.mkdir(exist_ok=True)
            (output / 'semantic-browser.pdf').write_bytes(response.body())
            page.screenshot(path=str(output / 'semantic-browser.png'), full_page=True, animations='disabled')
            page.set_viewport_size({'width': 390, 'height': 844})
            page.screenshot(path=str(output / 'semantic-mobile.png'), full_page=True, animations='disabled')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            assert not errors, errors
            report = {'slides': count, 'source_characters': len(source), 'plan_persisted': True,
                      'source_links_readable': True, 'pdf_pages': count, 'mobile_width': 390, 'js_errors': errors}
            (output / 'semantic-browser-check.json').write_text(json.dumps(report), encoding='utf-8'); print(json.dumps(report))
        finally:
            if pid:
                current = context.request.get(args.url + f'/api/projects/{pid}').json()
                if current.get('brief', {}).get('name') == name:
                    active = context.request.get(args.url + f'/api/projects/{pid}/runs').json()
                    for run in active:
                        if run['status'] in ('queued', 'running'): context.request.post(args.url + f'/api/runs/{run["id"]}/cancel')
                    removed = context.request.delete(args.url + f'/api/projects/{pid}?revision={current["revision"]}')
                    assert removed.ok
                    assert context.request.delete(args.url + f'/api/projects/{pid}/permanent?revision={removed.json()["revision"]}').ok
            browser.close()


if __name__ == '__main__': main()
