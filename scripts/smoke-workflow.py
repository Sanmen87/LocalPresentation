"""Text review -> selective rewrite -> template design -> undoable restyle.

Uses one uniquely marked project and deletes only its own fixtures.
"""
import argparse
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT/'.cache/ms-playwright'))


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--url', default='http://127.0.0.1:5173'); args = parser.parse_args()
    output = ROOT/'test-results'; output.mkdir(exist_ok=True)
    marker = uuid4().hex[:8]; name = 'Workflow QA · ' + marker; pid = None; template = None
    lecture = 'Слайд 1. Доступ к ИИ\nВыберите установленную локальную модель.\n\nСлайд 2. Проверка ответа\nСверяйте важные факты с первоисточниками.\n\nСлайд 3. Практика\nДомашнее задание: подготовьте свой учебный пример и проверьте результат.'
    with sync_playwright() as p:
        browser = p.chromium.launch(); context = browser.new_context(viewport={'width': 1440, 'height': 1100})
        page = context.new_page(); errors = []; page.on('pageerror', lambda error: errors.append(str(error)))
        def current(): return context.request.get(args.url+f'/api/projects/{pid}').json()
        def choose_template(variant):
            card = page.locator(f'.design-preview-card[data-design-id="{row["id"]}"]')
            card.click()
            dialog = page.get_by_role('dialog', name='Настройки оформления: '+row['name'], exact=True)
            dialog.get_by_role('combobox', name='Цветовой вариант', exact=True).select_option(variant)
            expect(dialog.locator('.slide-viewport')).to_be_visible(timeout=60000)
            if variant == 'forest':
                dialog.get_by_role('combobox', name='Шрифт заголовков', exact=True).click()
                dialog.get_by_role('option', name='Georgia', exact=True).click()
                dialog.get_by_role('combobox', name='Шрифт текста', exact=True).click()
                dialog.get_by_role('option', name='Verdana', exact=True).click()
                page.screenshot(path=str(output/'workflow-design-settings.png'), full_page=True, animations='disabled')
            dialog.get_by_role('button', name='Использовать оформление', exact=True).click()
        try:
            response = context.request.post(args.url+'/api/projects', data={'name': name, 'topic': 'Подготовь учебную презентацию по лекции', 'source_text': lecture, 'slide_count': 3, 'include_images': False})
            assert response.ok, response.text(); pid = response.json()['id']
            row = next(r for r in context.request.get(args.url+'/api/templates').json() if r['builtin_key'] == 'soft_corners')
            page.goto(args.url+'/#'+pid, wait_until='networkidle'); page.reload(wait_until='networkidle')
            page.get_by_role('button', name='Подготовить текст', exact=True).first.click()
            expect(page.get_by_role('button', name='Подтвердить текст → дизайн', exact=True)).to_be_visible(timeout=300000)
            assert current()['presentation'] is None
            original = deepcopy(current()['storyboard']['outline'])
            page.get_by_label('Заголовок', exact=True).fill('Проверенный текст '+marker)
            page.get_by_label('Заметки докладчика', exact=True).fill('Сохранить эту ручную заметку без изменений')
            page.get_by_role('button', name='Сохранить текст', exact=True).click()
            expect(page.get_by_role('button', name='Сохранить текст', exact=True)).to_be_disabled()
            page.reload(wait_until='networkidle')
            expect(page.get_by_label('Заголовок', exact=True)).to_have_value('Проверенный текст '+marker)
            page.locator('.text-slide-list button').nth(1).click()
            page.get_by_label('Что изменить в тексте?', exact=True).fill('Сделай объяснение проверки фактов проще, сохрани главный смысл')
            page.get_by_role('button', name='Перегенерировать этот слайд', exact=True).click()
            dialog = page.get_by_role('dialog', name='Предложенный текст', exact=True)
            expect(dialog).to_be_visible(timeout=300000)
            # Proposals never overwrite saved text until explicitly applied/saved.
            assert current()['storyboard']['outline']['slides'][1] == original['slides'][1]
            dialog.get_by_role('button', name='Применить', exact=True).click()
            page.get_by_role('button', name='Сохранить текст', exact=True).click()
            expect(page.get_by_role('button', name='Сохранить текст', exact=True)).to_be_disabled()
            approved_outline = current()['storyboard']['outline']
            assert approved_outline['slides'][2] == original['slides'][2]
            page.screenshot(path=str(output/'workflow-text.png'), full_page=True, animations='disabled')
            page.get_by_role('button', name='Подтвердить текст → дизайн', exact=True).click()
            expect(page.locator('.generation-plan')).to_have_count(1)
            expect(page.locator('.design-preview-card')).to_have_count(len(context.request.get(args.url+'/api/templates').json()) + 4)
            expect(page.locator('.design-preview-card .slide-viewport')).to_have_count(len(context.request.get(args.url+'/api/templates').json()) + 3, timeout=60000)
            page.screenshot(path=str(output/'workflow-gallery.png'), full_page=True, animations='disabled')
            choose_template('forest')
            expect(page.locator('.generation-plan')).to_have_count(1)
            page.get_by_text('Макет слайда', exact=True).click()
            page.locator('.layout-choices select').nth(1).select_option('cards')
            page.screenshot(path=str(output/'workflow-design.png'), full_page=True, animations='disabled')
            page.set_viewport_size({'width': 390, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            page.screenshot(path=str(output/'workflow-design-mobile.png'), full_page=True, animations='disabled')
            page.set_viewport_size({'width': 1440, 'height': 1100})
            page.get_by_role('button', name='Создать дизайн', exact=True).click()
            expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=300000)
            designed = current(); deck = designed['presentation']
            assert designed['storyboard']['outline'] == approved_outline
            assert deck['slides'][0]['title'] == approved_outline['slides'][0]['title']
            assert deck['slides'][0]['notes'] == approved_outline['slides'][0]['notes']
            assert deck['theme']['background'] == '#F6F7F1' and deck['theme']['font'] == 'Verdana'
            run = context.request.get(args.url+f'/api/projects/{pid}/runs').json()[0]
            assert run['workflow'] == 'design' and not {'outline', 'plan'} & run['attempts'].keys()
            page.get_by_role('tab', name='Стиль', exact=True).click()
            choose_template('warm')
            page.get_by_role('button', name='Предпросмотр нового стиля', exact=True).click()
            dialog = page.get_by_role('dialog', name='Предпросмотр нового стиля', exact=True)
            expect(dialog).to_be_visible(timeout=60000)
            assert current()['presentation'] == deck
            dialog.get_by_role('button', name='Применить', exact=True).click()
            expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_enabled()
            page.get_by_role('button', name='Отменить действие', exact=True).click()
            expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_disabled()
            page.get_by_role('button', name='Повторить действие', exact=True).click()
            page.get_by_role('button', name='Сохранить', exact=True).click()
            expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_disabled()
            final = current()['presentation']; assert final['theme']['background'] == '#FFF8F0'
            for a, b in zip(deck['slides'], final['slides']):
                assert a['notes'] == b['notes'] and a['title'] == b['title']
                for e, f in zip(a['elements'], b['elements']):
                    assert all(e.get(k) == f.get(k) for k in ('id', 'text', 'x', 'y', 'width', 'height', 'asset_id', 'image_prompt'))
            page.reload(wait_until='networkidle')
            expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible()
            pdf = context.request.get(args.url+f'/api/projects/{pid}/export/pdf', timeout=120000)
            assert pdf.ok and len(PdfReader(BytesIO(pdf.body())).pages) == 3
            (output/'workflow-deck.pdf').write_bytes(pdf.body())
            page.get_by_role('button', name='Сохранить стиль в шаблоны', exact=True).click()
            page.get_by_label('Название шаблона', exact=True).fill('Workflow style '+marker)
            page.get_by_role('dialog').get_by_role('button', name='Сохранить', exact=True).click()
            expect(page.get_by_text('Стиль сохранён в библиотеке', exact=True)).to_be_visible()
            template = next(r for r in context.request.get(args.url+'/api/templates').json() if r['name'] == 'Workflow style '+marker)
            manifest = context.request.get(args.url+f'/api/templates/{template["id"]}/manifest').json()
            assert manifest['template_version'] == '2.0' and len(manifest['layouts']) == 8
            assert not errors, errors
            report = {'url': args.url, 'provider': run['provider'], 'review_and_reload': True, 'single_slide_proposal': True, 'explicit_approval': True,
                      'design_without_text_calls': True, 'single_plan_panel': True, 'restyle_preserves_text_geometry': True, 'restyle_undo_redo': True, 'template_v2_saved': True, 'pdf_pages': 3, 'mobile_width': 390, 'js_errors': errors}
            (output/'workflow-browser.json').write_text(json.dumps(report, indent=2), encoding='utf-8'); print(json.dumps(report), flush=True)
        finally:
            if template: assert context.request.delete(args.url+f'/api/templates/{template["id"]}?revision={template["revision"]}').ok
            if pid:
                for run in context.request.get(args.url+f'/api/projects/{pid}/runs').json():
                    if run['status'] in ('queued', 'running'): context.request.post(args.url+f'/api/runs/{run["id"]}/cancel')
                project = current()
                if project['brief']['name'] == name:
                    removed = context.request.delete(args.url+f'/api/projects/{pid}?revision={project["revision"]}'); assert removed.ok
                    assert context.request.delete(args.url+f'/api/projects/{pid}/permanent?revision={removed.json()["revision"]}').ok
            browser.close()


if __name__ == '__main__': main()
