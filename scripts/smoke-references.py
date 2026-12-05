"""Phase 2 browser flow. Removes only its exact marked project and template."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader
from app.core import ROOT
from app.presentation import compose
from app.schemas import Brief, Outline, OutlineSlide
from app.renderers.engine import export_pdf

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--url', default='http://127.0.0.1:5173'); args = parser.parse_args()
    marker = uuid4().hex[:8]; name = 'Phase2 QA · ' + marker; style_name = 'Phase2 style · ' + marker
    output = ROOT / 'test-results'; output.mkdir(exist_ok=True)
    reference = output / 'reference-fixture.png'
    assert reference.exists(), 'Run scripts/check-reference-vision.py first to create the authored fixture'
    lecture = 'Слайд 1. Безопасный доступ\nПользователь выбирает установленную локальную модель.\n\nСлайд 2. Проверка ответа\nСверяйте важные факты с первоисточниками.\n\nСлайд 3. Практика\nДомашнее задание: подготовьте свой учебный пример и проверьте результат.'
    source = output / 'reference-lecture.txt'; source.write_text(lecture, encoding='utf-8', newline='\n')
    sample = compose(str(uuid4()), Brief(name='Authored reference', topic='Reference style fixture'), Outline(slides=[OutlineSlide(title=f'Authored page {i}', purpose='Reference sample', bullets=['Reference layout sample']) for i in range(1, 4)]), 'manual', '')
    pdf_path = output / 'reference-fixture.pdf'; pdf_path.write_bytes(export_pdf(sample))
    pid = None; template = None
    with sync_playwright() as p:
        browser = p.chromium.launch(); context = browser.new_context(viewport={'width': 1440, 'height': 1100})
        page = context.new_page(); errors = []; page.on('pageerror', lambda error: errors.append(str(error)))
        try:
            created = context.request.post(args.url + '/api/projects', data={'name': name, 'topic': 'Создай презентацию по исходной лекции, сохрани домашнее задание', 'slide_count': 3, 'language': 'ru', 'style': 'editorial', 'include_images': False})
            assert created.ok, created.text(); pid = created.json()['id']
            page.goto(args.url + '/#' + pid, wait_until='networkidle'); page.reload(wait_until='networkidle')
            page.get_by_role('button', name='Материалы и референсы', exact=True).click()
            dialog = page.get_by_role('dialog', name='Материалы и референсы', exact=True)
            dialog.get_by_role('tab', name='Исходники', exact=False).click()
            dialog.locator('input[type=file]').set_input_files(str(source))
            card = dialog.locator('.reference-card').filter(has=page.get_by_role('heading', name=source.name, exact=True))
            expect(card).to_be_visible(timeout=60000)
            current = context.request.get(args.url + f'/api/projects/{pid}').json(); assert current['brief']['source_text'] == ''
            card.get_by_role('button', name='Добавить в материал лекции', exact=True).click()
            expect(card.get_by_role('button', name='Добавить в материал лекции', exact=True)).to_be_enabled(timeout=60000)
            assert context.request.get(args.url + f'/api/projects/{pid}').json()['brief']['source_text'] == lecture
            dialog.get_by_role('tab', name='Референсы', exact=False).click()
            dialog.locator('input[type=file]').set_input_files([str(reference), str(pdf_path)])
            expect(dialog.locator('.reference-card')).to_have_count(2, timeout=60000)
            image_card = dialog.locator('.reference-card').filter(has=page.get_by_role('heading', name=reference.name, exact=True))
            pdf_card = dialog.locator('.reference-card').filter(has=page.get_by_role('heading', name=pdf_path.name, exact=True))
            pdf_card.get_by_role('combobox', name='Страница', exact=True).select_option('3')
            expect(pdf_card.locator('img')).to_be_visible(timeout=30000)
            image_card.get_by_text('Что перенести', exact=True).click()
            image_card.get_by_label('Приоритет', exact=True).fill('85')
            image_card.get_by_label('Теги через запятую', exact=True).fill('образование, синий')
            image_card.get_by_label('Композиция', exact=True).uncheck()
            image_card.get_by_role('button', name='Сохранить настройки', exact=True).click()
            expect(image_card.get_by_role('button', name='Сохранить настройки', exact=True)).to_be_enabled(timeout=60000)
            image_card.get_by_role('button', name='Анализ выбранной страницы', exact=True).click()
            expect(image_card.get_by_role('button', name='Повторить анализ', exact=True)).to_be_visible(timeout=300000)
            files = context.request.get(args.url + f'/api/projects/{pid}/files').json()
            ref = next(row for row in files if row['name'] == reference.name)
            assert ref['analysis'] and ref['settings']['tags'] == ['образование', 'синий'] and not ref['settings']['use_layout']
            current = context.request.get(args.url + f'/api/projects/{pid}').json()
            cache = context.request.post(args.url + f'/api/projects/{pid}/files/{ref["id"]}/analyze', data={'revision': current['revision'], 'page': 1}).json()
            assert cache['cached']
            print(json.dumps({'stage': 'vision', 'provider': ref['analysis']['provider'], 'cache': True}), flush=True)
            page.screenshot(path=str(output / 'references-gallery.png'), full_page=True, animations='disabled')
            dialog.get_by_role('tab', name='Профиль стиля', exact=True).click()
            dialog.get_by_role('button', name='Собрать из референсов', exact=True).click()
            expect(dialog.get_by_label('Акцент', exact=True)).to_be_visible(timeout=30000)
            dialog.get_by_label('Акцент', exact=True).fill('#b54422')
            dialog.get_by_role('combobox', name='Шрифт', exact=True).click()
            dialog.get_by_role('option', name='Georgia', exact=True).click()
            dialog.get_by_role('button', name='Сохранить профиль', exact=True).click()
            expect(dialog.get_by_role('button', name='Сохранить профиль', exact=True)).to_be_enabled(timeout=60000)
            current = context.request.get(args.url + f'/api/projects/{pid}').json()
            assert current['style_profile']['palette']['accent'].lower() == '#b54422'
            assert current['style_profile']['evidence'][0]['reference_id'] == ref['id']
            page.screenshot(path=str(output / 'references-profile.png'), full_page=True, animations='disabled')
            page.set_viewport_size({'width': 390, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            page.screenshot(path=str(output / 'references-mobile.png'), full_page=True, animations='disabled')
            page.set_viewport_size({'width': 1440, 'height': 1100})
            dialog.get_by_role('button', name='Закрыть', exact=True).click()
            page.reload(wait_until='networkidle')
            page.get_by_role('button', name='Подготовить текст', exact=True).first.click()
            expect(page.get_by_role('button', name='Подтвердить текст → дизайн', exact=True)).to_be_visible(timeout=300000)
            page.get_by_role('button', name='Подтвердить текст → дизайн', exact=True).click()
            page.get_by_role('button', name='Создать дизайн', exact=True).click()
            expect(page.get_by_role('button', name='Добавить блок', exact=True)).to_be_visible(timeout=300000)
            saved = context.request.get(args.url + f'/api/projects/{pid}').json(); deck = saved['presentation']
            assert deck['theme']['accent'].lower() == '#b54422' and deck['theme']['font'] == 'Georgia'
            assert len(deck['slides']) == 3 and deck['generation']['style_profile_run_id']
            pdf = context.request.get(args.url + f'/api/projects/{pid}/export/pdf', timeout=120000)
            assert pdf.ok and len(PdfReader(BytesIO(pdf.body())).pages) == 3
            (output / 'references-deck.pdf').write_bytes(pdf.body())
            page.get_by_role('button', name='Сохранить стиль в шаблоны', exact=True).click()
            page.get_by_label('Название шаблона', exact=True).fill(style_name)
            page.get_by_role('dialog').get_by_role('button', name='Сохранить', exact=True).click()
            expect(page.get_by_text('Стиль сохранён в библиотеке', exact=True)).to_be_visible()
            template = next(row for row in context.request.get(args.url + '/api/templates').json() if row['name'] == style_name)
            manifest = context.request.get(args.url + f'/api/templates/{template["id"]}/manifest').json()
            assert manifest['style_profile']['evidence'][0]['sha256'] == ref['sha256']
            assert not errors, errors
            report = {'url': args.url, 'provider': ref['analysis']['provider'], 'source_import_explicit': True, 'pdf_preview_pages': 3, 'vision_cached': True,
                'profile_saved_and_applied': True, 'template_provenance': True, 'pdf_pages': 3, 'mobile_width': 390, 'js_errors': errors}
            (output / 'references-browser.json').write_text(json.dumps(report, indent=2), encoding='utf-8'); print(json.dumps(report), flush=True)
        finally:
            if template:
                assert context.request.delete(args.url + f'/api/templates/{template["id"]}?revision={template["revision"]}').ok
            if pid:
                for run in context.request.get(args.url + f'/api/projects/{pid}/runs').json():
                    if run['status'] in ('queued', 'running'): context.request.post(args.url + f'/api/runs/{run["id"]}/cancel')
                current = context.request.get(args.url + f'/api/projects/{pid}').json()
                if current.get('brief', {}).get('name') == name:
                    trashed = context.request.delete(args.url + f'/api/projects/{pid}?revision={current["revision"]}'); assert trashed.ok
                    assert context.request.delete(args.url + f'/api/projects/{pid}/permanent?revision={trashed.json()["revision"]}').ok
            browser.close()


if __name__ == '__main__': main()
