"""Browser check: preview/apply/undo, save a style, reuse it and delete only QA data.

Seeds a marked mock-content fixture. Inference buttons and the new presentation
use the server's actual configured provider. No existing project is modified.
"""
import argparse
import asyncio
import json
import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from app.core import ROOT
from app.presentation import compose
from app.providers.text import MockProvider
from app.schemas import Brief

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--url', default='http://127.0.0.1:5173'); args = parser.parse_args()
    output = ROOT / 'test-results'; output.mkdir(exist_ok=True)
    marker = uuid4().hex[:6]
    brief = Brief(name=f'Style AI smoke · {marker}', topic='Локальный AI в работе команды продукта', audience='Команда продукта', slide_count=3,
                  style='custom', design_prompt='Тёплый светлый фон, тёмный текст, терракотовый акцент, иллюстрации справа', include_images=True)
    provider = MockProvider(); outline = asyncio.run(provider.outline(brief)); design = asyncio.run(provider.design(brief, outline))
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(); context = browser.new_context(viewport={'width': 1600, 'height': 1100})
        page = context.new_page(); page.on('pageerror', lambda error: errors.append(str(error)))
        response = context.request.post(args.url + '/api/projects', data=brief.model_dump(mode='json')); assert response.ok, response.text()
        project = response.json(); pid = project['id']
        deck = compose(pid, brief, outline, 'mock', '', design).model_dump(mode='json')
        saved = context.request.put(args.url + f'/api/projects/{pid}/presentation', data={'revision': project['revision'], 'presentation': deck}).json()
        page.goto(args.url + '/#' + pid, wait_until='networkidle')
        title_input = page.get_by_role('textbox', name='Заголовок', exact=True)
        original_title = title_input.input_value()
        page.get_by_role('button', name='Перегенерировать блок', exact=True).click()
        page.get_by_role('textbox', name='Что изменить?', exact=True).fill('Сократи заголовок до четырёх слов, сохрани оформление')
        page.get_by_role('button', name='Предложить вариант', exact=True).click()
        expect(page.get_by_role('button', name='Применить вариант', exact=True)).to_be_visible(timeout=300000)
        assert context.request.get(args.url + f'/api/projects/{pid}').json()['presentation'] == saved['presentation']
        page.get_by_role('button', name='Применить вариант', exact=True).click()
        expect(title_input).not_to_have_value(original_title)
        proposed_title = title_input.input_value()
        page.get_by_role('button', name='Отменить действие', exact=True).click(); expect(title_input).to_have_value(original_title)
        page.get_by_role('button', name='Повторить действие', exact=True).click(); expect(title_input).to_have_value(proposed_title)
        page.get_by_role('button', name='Сохранить', exact=True).click(); expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_disabled()
        after_block = context.request.get(args.url + f'/api/projects/{pid}').json()
        assert after_block['presentation']['slides'][1:] == saved['presentation']['slides'][1:]
        source_elements = {el['id']: el for el in saved['presentation']['slides'][0]['elements']}
        target_id = next(el['id'] for el in saved['presentation']['slides'][0]['elements'] if el['kind'] == 'text' and el['role'] == 'title')
        assert all(el == source_elements[el['id']] for el in after_block['presentation']['slides'][0]['elements'] if el['id'] != target_id)
        # A whole-slide proposal is also optional until explicitly applied.
        page.get_by_role('button', name='Перегенерировать слайд', exact=True).click()
        page.get_by_role('textbox', name='Что изменить?', exact=True).fill('Сократи тезисы до двух коротких предложений, сохрани изображения и цвета')
        page.get_by_role('button', name='Предложить вариант', exact=True).click()
        expect(page.get_by_role('button', name='Применить вариант', exact=True)).to_be_visible(timeout=300000)
        page.get_by_role('button', name='Отклонить', exact=True).click()
        assert context.request.get(args.url + f'/api/projects/{pid}').json()['presentation'] == after_block['presentation']
        page.get_by_role('button', name='Сохранить стиль в шаблоны', exact=True).click()
        style_name = f'Style QA · {marker}'
        page.get_by_role('textbox', name='Название шаблона', exact=True).fill(style_name)
        page.get_by_role('textbox', name='Описание стиля', exact=True).fill('Palette and editable layout for QA')
        page.get_by_role('dialog').get_by_role('button', name='Сохранить', exact=True).click()
        expect(page.get_by_text('Стиль сохранён в библиотеке', exact=True)).to_be_visible()
        styles = context.request.get(args.url + '/api/templates').json(); style = next(item for item in styles if item['name'] == style_name)
        page.get_by_role('button', name='Шаблоны', exact=True).click()
        page.get_by_role('button', name='Мои стили', exact=True).click()
        card = page.locator('.template-library-card').filter(has_text=style_name)
        card.get_by_role('button', name='Использовать', exact=True).click()
        expect(page.get_by_role('combobox', name='Выберите шаблон', exact=True)).to_have_value(style['id'])
        target_name = f'Style AI target · {marker}'
        page.get_by_role('textbox', name='Название проекта', exact=True).fill(target_name)
        page.get_by_role('textbox', name='О чём презентация?', exact=True).fill('Планирование задач и коммуникация в команде')
        page.get_by_role('textbox', name='Для кого?', exact=True).fill('Руководители команды')
        page.get_by_role('spinbutton', name='Количество слайдов', exact=True).fill('3')
        page.get_by_role('dialog').get_by_role('button', name='Создать презентацию', exact=True).click()
        page.wait_for_function('previous => location.hash.slice(1) !== previous && location.hash.length > 10', arg=pid)
        target_pid = page.url.split('#')[-1]
        page.get_by_role('button', name='Создать слайды', exact=True).first.click()
        expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=300000)
        target = context.request.get(args.url + f'/api/projects/{target_pid}').json()
        assert target['presentation']['theme'] == after_block['presentation']['theme']
        assert target['presentation']['generation']['template_id'] == style['id']
        assert len(target['presentation']['slides']) == 3
        page.get_by_role('button', name='Шаблоны', exact=True).click()
        page.get_by_role('button', name='Мои стили', exact=True).click()
        card = page.locator('.template-library-card').filter(has_text=style_name)
        card.get_by_role('button', name=f'Удалить шаблон: {style_name}', exact=True).click()
        card.get_by_role('button', name='Удалить шаблон', exact=True).click()
        expect(card).to_have_count(0)
        page.get_by_role('dialog').get_by_role('button', name='Закрыть', exact=True).click()
        page.reload(wait_until='networkidle')
        assert context.request.get(args.url + f'/api/projects/{target_pid}').json()['presentation'] == target['presentation']
        page.screenshot(path=str(output / 'style-ai-desktop.png'), full_page=True)
        page.set_viewport_size({'width': 390, 'height': 900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(output / 'style-ai-mobile.png'), full_page=True)
        assert not errors, errors
        # Only exact IDs created above are eligible for cleanup, with names checked.
        for owned_id, owned_name in ((pid, brief.name), (target_pid, target_name)):
            owned = context.request.get(args.url + f'/api/projects/{owned_id}').json(); assert owned['brief']['name'] == owned_name
            trashed = context.request.delete(args.url + f'/api/projects/{owned_id}?revision={owned["revision"]}').json()
            removed = context.request.delete(args.url + f'/api/projects/{owned_id}/permanent?revision={trashed["revision"]}')
            assert removed.ok and removed.json()['files_removed']
        report = {'url': args.url, 'provider': context.request.get(args.url + '/api/health').json()['provider'],
                  'preview_apply_undo_redo': True, 'other_blocks_and_slides_preserved': True, 'whole_slide_discard': True,
                  'template_saved_reused_deleted': True, 'project_snapshot_preserved': True, 'mobile_width': 390,
                  'owned_fixtures_cleaned': True, 'page_errors': errors}
        (output / 'style-ai-smoke.json').write_text(json.dumps(report, indent=2), encoding='utf-8'); print(json.dumps(report), flush=True)
        browser.close()


if __name__ == '__main__': main()
