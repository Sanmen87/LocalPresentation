"""Owned five-slide semantic design fixture: UI, attached edges, export and cleanup."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import time
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--url', default='http://127.0.0.1:5173'); args = parser.parse_args()
    output = ROOT / 'test-results'; output.mkdir(exist_ok=True)
    name = 'Visual QA · ' + uuid4().hex[:8]; pid = None
    with sync_playwright() as pw:
        browser = pw.chromium.launch(); context = browser.new_context(viewport={'width': 1600, 'height': 1100})
        page = context.new_page(); errors = []; page.on('pageerror', lambda e: errors.append(str(e)))
        def current(): return context.request.get(args.url + f'/api/projects/{pid}').json()
        try:
            titles = ['Подписка vs API', 'Принцип работы VPN', 'Способы оплаты', 'Критическая безопасность', 'Один тезис']
            p = context.request.post(args.url + '/api/projects', data={'name': name, 'topic': 'Semantic layout QA', 'slide_count': 5}).json(); pid = p['id']
            outline = {'slides': [{'title': title, 'purpose': 'Проверка композиции', 'bullets': ['Сохранённый первый тезис', 'Сохранённый второй тезис'] if i < 4 else ['Одна точная мысль'], 'notes': '', 'image_prompt': ''} for i, title in enumerate(titles)]}
            r = context.request.put(args.url + f'/api/projects/{pid}/storyboard', data={'revision': p['revision'], 'outline': outline}); assert r.ok, r.text(); p = r.json()
            r = context.request.post(args.url + f'/api/projects/{pid}/storyboard/approve', data={'revision': p['revision'], 'outline': outline}); assert r.ok
            page.goto(args.url + '/#' + pid, wait_until='networkidle')
            page.locator('.workflow-steps button').nth(1).click()
            page.get_by_role('checkbox', name='Смысловой дизайн от LLM', exact=True).check()
            page.get_by_role('checkbox', name='Проверить отрисованные слайды vision-моделью', exact=True).check()
            page.get_by_role('button', name='Создать дизайн', exact=True).click()
            deadline = time.monotonic() + 600
            while time.monotonic() < deadline:
                runs = context.request.get(args.url + f'/api/projects/{pid}/runs').json()
                if runs and runs[0]['status'] not in ('queued', 'running'): break
                page.wait_for_timeout(500)
            run = runs[0]; assert run['status'] == 'completed', run
            expect(page.locator('.editable-canvas')).to_be_visible(timeout=15000)
            p = current(); assert p['storyboard']['outline'] == outline
            report = context.request.get(args.url + f'/api/runs/{run["id"]}/visual').json()
            assert len(report['scenes']) == 5 and len(report['qa']['slides']) == 5
            assert not report['qa']['overflows']
            page.locator('.visual-report summary').click(); expect(page.locator('.visual-report')).to_contain_text('MOCK' if report['provider'] == 'mock' else 'comparison')
            graph_index = next(i for i, s in enumerate(p['presentation']['slides']) if any(e['kind'] == 'connector' for e in s['elements']))
            graph = p['presentation']['slides'][graph_index]
            edge = next(e for e in graph['elements'] if e['kind'] == 'connector')
            node = next(e for e in graph['elements'] if e['id'] == edge['connector_to'])
            page.locator('.slide-thumb').nth(graph_index).click()
            edge_locator = page.locator(f'.editable-canvas svg[data-element-id="{edge["id"]}"] polyline').last
            before = edge_locator.get_attribute('points')
            page.get_by_role('button', name='Слои', exact=True).click(); page.locator(f'[data-layer-id="{node["id"]}"]').click()
            page.get_by_role('tab', name='Свойства', exact=True).click()
            page.get_by_role('spinbutton', name='Y', exact=True).fill(str(node['y'] + 32))
            assert edge_locator.get_attribute('points') != before
            page.get_by_role('button', name='Отменить действие', exact=True).click()
            assert edge_locator.get_attribute('points') == before
            page.get_by_role('button', name='Слои', exact=True).click(); page.locator(f'[data-layer-id="{edge["id"]}"]').click()
            page.get_by_role('tab', name='Свойства', exact=True).click()
            page.get_by_role('spinbutton', name='Толщина линии', exact=True).fill('5')
            page.get_by_role('button', name='Сохранить', exact=True).click(); expect(page.get_by_role('button', name='Сохранить', exact=True)).to_be_disabled()
            page.reload(wait_until='networkidle'); p = current()
            assert next(e for e in p['presentation']['slides'][graph_index]['elements'] if e['id'] == edge['id'])['stroke_width'] == 5
            pdf = context.request.get(args.url + f'/api/projects/{pid}/export/pdf', timeout=120000); assert pdf.ok
            assert len(PdfReader(BytesIO(pdf.body())).pages) == 5; (output / 'visual-smoke.pdf').write_bytes(pdf.body())
            html = context.request.get(args.url + f'/api/projects/{pid}/export/html'); assert html.ok and '<polyline' in html.text()
            page.screenshot(path=str(output / 'visual-desktop.png'), full_page=True)
            page.set_viewport_size({'width': 390, 'height': 844}); assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            page.screenshot(path=str(output / 'visual-mobile.png'), full_page=True)
            assert not errors, errors
            result = {'url': args.url, 'provider': report['provider'], 'scenes': [s['kind'] for s in report['scenes']], 'vision_reports': 5, 'approved_text_preserved': True, 'edges_follow_nodes': True, 'undo': True, 'save_reload': True, 'pdf_pages': 5, 'js_errors': errors}
            (output / 'visual-browser.json').write_text(json.dumps(result, indent=2), encoding='utf-8'); print(json.dumps(result), flush=True)
        finally:
            if pid:
                p = current()
                if p['brief']['name'] == name:
                    runs = context.request.get(args.url + f'/api/projects/{pid}/runs').json()
                    for run in runs:
                        if run['status'] in ('queued', 'running'): context.request.post(args.url + f'/api/runs/{run["id"]}/cancel')
                    p = current(); removed = context.request.delete(args.url + f'/api/projects/{pid}?revision={p["revision"]}'); assert removed.ok
                    assert context.request.delete(args.url + f'/api/projects/{pid}/permanent?revision={removed.json()["revision"]}').ok
            browser.close()


if __name__ == '__main__': main()
