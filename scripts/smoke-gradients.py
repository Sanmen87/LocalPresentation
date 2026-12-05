"""Exercise gradient library → tint → editor → saved style → HTML/PDF.

Creates/removes only its own marked projects and style. Works with MOCK or LM Studio.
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
    parser = argparse.ArgumentParser(); parser.add_argument('--url', default='http://127.0.0.1:5173'); args = parser.parse_args()
    marker = uuid4().hex[:8]; name = 'Gradient QA · ' + marker; style_name = 'Gradient style · ' + marker
    output = ROOT / 'test-results'; output.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={'width': 1440, 'height': 1100}, accept_downloads=True)
        page = context.new_page(); errors = []; page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(args.url, wait_until='networkidle')
        page.get_by_role('button', name='Шаблоны', exact=True).click()
        page.get_by_role('button', name='Обучение и лекции', exact=True).click()
        card = page.locator('.template-library-card').filter(has=page.get_by_role('heading', name='Мягкие углы', exact=True))
        card.get_by_label('Цвет градиента: Мягкие углы', exact=True).fill('#9955cc')
        assert '153, 85, 204' in card.locator('.template-sample').evaluate('el => getComputedStyle(el).backgroundImage')
        card.get_by_role('button', name='Использовать', exact=True).click()
        dialog = page.get_by_role('dialog')
        dialog.get_by_label('Название проекта', exact=True).fill(name)
        dialog.get_by_label('О чём презентация?', exact=True).fill('Понятный план обучения работе с искусственным интеллектом')
        dialog.get_by_label('Для кого?', exact=True).fill('Участники курса')
        dialog.get_by_label('Количество слайдов', exact=True).fill('3')
        expect(dialog.get_by_label('Цвет градиента', exact=True)).to_have_value('#9955cc')
        dialog.get_by_role('button', name='Создать презентацию', exact=True).click()
        expect(page.get_by_role('heading', name=name, exact=True)).to_be_visible()
        pid = page.url.split('#')[-1]
        page.get_by_role('button', name='Создать слайды', exact=True).first.click()
        expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=300000)
        generated = context.request.get(args.url + f'/api/projects/{pid}').json()
        assert generated['brief']['template_tint'].lower() == '#9955cc'
        assert all(el['kind'] != 'shape' for slide in generated['presentation']['slides'] for el in slide['elements'])
        page.get_by_role('tab', name='Фон', exact=True).click()
        scope = page.get_by_role('combobox', name='Область применения', exact=True)
        color = page.get_by_label('Цвет перехода 1.1', exact=True)
        color.fill('#e65b3b')
        page.get_by_role('button', name='Отменить действие', exact=True).click()
        expect(color).to_have_value('#9955cc')
        page.get_by_role('button', name='Повторить действие', exact=True).click()
        expect(color).to_have_value('#e65b3b')
        scope.select_option('slide')
        color.fill('#009955')
        page.get_by_role('button', name='Сохранить', exact=True).click()
        expect(page.get_by_text('Сохранено локально', exact=True)).to_be_visible()
        page.reload(wait_until='networkidle')
        saved = context.request.get(args.url + f'/api/projects/{pid}').json()
        assert saved['presentation']['slides'][0]['background_style']['layers'][0]['stops'][0]['color'] == '#009955'
        assert saved['presentation']['theme']['background_style']['layers'][0]['stops'][0]['color'] == '#e65b3b'
        assert saved['presentation']['slides'][1]['background_style'] is None
        assert 'radial-gradient' in page.locator('.editable-canvas .slide-artboard').evaluate('el => getComputedStyle(el).backgroundImage')
        page.get_by_role('button', name='Сохранить стиль в шаблоны', exact=True).click()
        page.get_by_label('Название шаблона', exact=True).fill(style_name)
        page.get_by_role('dialog').get_by_role('button', name='Сохранить', exact=True).click()
        expect(page.get_by_text('Стиль сохранён в библиотеке', exact=True)).to_be_visible()
        page.get_by_role('button', name='Шаблоны', exact=True).click()
        page.get_by_role('button', name='Мои стили', exact=True).click()
        own_card = page.locator('.template-library-card').filter(has=page.get_by_role('heading', name=style_name, exact=True))
        assert '0, 153, 85' in own_card.locator('.template-sample').evaluate('el => getComputedStyle(el).backgroundImage')
        style = next(row for row in context.request.get(args.url + '/api/templates').json() if row['name'] == style_name)
        page.get_by_role('dialog').get_by_role('button', name='Закрыть', exact=True).click()
        with page.expect_download() as downloaded: page.get_by_role('button', name='PDF', exact=True).click()
        pdf_path = output / 'gradient-editor.pdf'; downloaded.value.save_as(pdf_path)
        assert len(PdfReader(BytesIO(pdf_path.read_bytes())).pages) == 3
        html = context.request.get(args.url + f'/api/projects/{pid}/export/html').text()
        assert html.count('radial-gradient(') == 6 and 'rgba(0,153,85,0.95)' in html
        page.get_by_role('tab', name='Фон', exact=True).click()
        page.screenshot(path=str(output / 'gradient-editor-desktop.png'), full_page=True, animations='disabled')
        page.set_viewport_size({'width': 390, 'height': 844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(output / 'gradient-editor-mobile.png'), full_page=True, animations='disabled')
        # Snapshot the saved style into an exact marked fixture, then delete its library source.
        target_name = 'Gradient reuse · ' + marker
        response = context.request.post(args.url + '/api/projects', data={**saved['brief'], 'name': target_name, 'template_id': style['id'], 'template_tint': None})
        assert response.ok, response.text(); target = response.json(); target_id = target['id']
        assert context.request.delete(args.url + f'/api/templates/{style["id"]}?revision={style["revision"]}').ok
        assert context.request.post(args.url + f'/api/projects/{target_id}/generate').ok
        page.goto(args.url + '/#' + target_id, wait_until='networkidle')
        page.reload(wait_until='networkidle')
        expect(page.get_by_role('heading', name=target_name, exact=True)).to_be_visible()
        expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=300000)
        reused = context.request.get(args.url + f'/api/projects/{target_id}').json()
        assert reused['presentation']['slides'][0]['background_style'] == saved['presentation']['slides'][0]['background_style']
        assert reused['presentation']['theme'] == saved['presentation']['theme']
        for owned_id, owned_name in ((pid, name), (target_id, target_name)):
            owned = context.request.get(args.url + f'/api/projects/{owned_id}').json(); assert owned['brief']['name'] == owned_name
            trashed = context.request.delete(args.url + f'/api/projects/{owned_id}?revision={owned["revision"]}').json()
            removed = context.request.delete(args.url + f'/api/projects/{owned_id}/permanent?revision={trashed["revision"]}')
            assert removed.ok and removed.json()['files_removed']
        assert not errors, errors
        report = {'url': args.url, 'provider': context.request.get(args.url + '/api/health').json()['provider'],
                  'library_tint': True, 'manual_stops_undo_redo': True, 'slide_override_reload': True,
                  'template_snapshot_after_delete': True, 'pdf_pages': 3, 'html_gradients': 6, 'mobile_width': 390,
                  'page_errors': errors, 'owned_fixtures_removed': True}
        (output / 'gradient-browser-check.json').write_text(json.dumps(report, indent=2), encoding='utf-8'); print(json.dumps(report), flush=True)
        browser.close()


if __name__ == '__main__': main()
