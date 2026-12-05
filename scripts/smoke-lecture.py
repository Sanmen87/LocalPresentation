"""Check a user-provided TXT lecture without retaining it in the repository.

Default: storage/form only. --generate is restricted to an isolated MOCK server.
Only the exact newly created fixture is removed. Reports contain metrics only.
"""
import argparse
import json
import os
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:5173')
    parser.add_argument('--source-file', type=Path, required=True)
    parser.add_argument('--generate', action='store_true')
    args = parser.parse_args()
    source = args.source_file.read_text(encoding='utf-8-sig')
    name = 'Lecture smoke · ' + uuid4().hex[:8]
    output = ROOT / 'test-results'; output.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={'width': 1440, 'height': 1100})
        provider = context.request.get(args.url + '/api/health').json()['provider']
        if args.generate: assert provider == 'mock', 'Full fixture generation is restricted to MOCK storage'
        page = context.new_page(); errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(args.url, wait_until='networkidle')
        page.get_by_role('button', name='Создать презентацию', exact=True).click()
        dialog = page.get_by_role('dialog')
        dialog.get_by_label('Название проекта', exact=True).fill(name)
        dialog.get_by_label('О чём презентация?', exact=True).fill('Составь учебную презентацию по лекции, сохрани порядок и домашнее задание')
        dialog.get_by_label('Для кого?', exact=True).fill('Участники курса по искусственному интеллекту')
        dialog.locator('input[type=file]').set_input_files(args.source_file)
        expect(dialog.get_by_label('Текст лекции или исходный материал', exact=True)).to_have_value(source)
        dialog.get_by_role('button', name='Использовать это количество', exact=True).click()
        count = int(dialog.get_by_label('Количество слайдов', exact=True).input_value())
        assert count == 24
        dialog.locator('details.context-settings summary').click()
        dialog.get_by_role('combobox', name='Размер окна контекста', exact=True).select_option('81920')
        page.set_viewport_size({'width': 390, 'height': 844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.set_viewport_size({'width': 1440, 'height': 1100})
        dialog.get_by_role('button', name='Создать презентацию', exact=True).click()
        expect(page.get_by_role('heading', name=name, exact=True)).to_be_visible()
        pid = page.url.split('#')[-1]
        project = context.request.get(args.url + f'/api/projects/{pid}').json()
        assert project['brief']['source_text'] == source
        assert project['brief']['context_tokens'] == 81920
        page.reload(wait_until='networkidle')
        page.get_by_role('button', name='Задание', exact=True).click()
        expect(page.get_by_label('Текст лекции или исходный материал', exact=True)).to_have_value(source)
        page.locator('details.context-settings summary').click()
        expect(page.get_by_role('combobox', name='Размер окна контекста', exact=True)).to_have_value('81920')
        page.get_by_role('dialog').get_by_role('button', name='Закрыть', exact=True).click()
        if args.generate:
            page.get_by_role('button', name='Создать слайды', exact=True).first.click()
            expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=60000)
            project = context.request.get(args.url + f'/api/projects/{pid}').json()
            assert len(project['presentation']['slides']) == count
            assert project['presentation']['generation']['context_tokens'] == '81920'
        assert not errors, errors
        # Verify ownership before removing the exact fixture; leave user projects alone.
        project = context.request.get(args.url + f'/api/projects/{pid}').json()
        assert project['brief']['name'] == name
        trashed = context.request.delete(args.url + f'/api/projects/{pid}?revision={project["revision"]}').json()
        removed = context.request.delete(args.url + f'/api/projects/{pid}/permanent?revision={trashed["revision"]}')
        assert removed.ok and removed.json()['files_removed']
        report = {'url': args.url, 'provider': provider, 'source_characters': len(source), 'detected_slides': count,
                  'selected_context': 81920, 'source_preserved_after_reload': True, 'mock_generation': args.generate,
                  'mobile_width': 390, 'fixture_removed': True, 'page_errors': errors}
        path = output / ('lecture-mock-smoke.json' if args.generate else 'lecture-storage-smoke.json')
        path.write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report), flush=True)
        browser.close()


if __name__ == '__main__': main()
