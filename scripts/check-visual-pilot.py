"""Create/resume the user-authorized real five-slide pilot; never modifies its source."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import time

import httpx
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8080')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--reference-pdf', type=Path, help='Local PDF reference for a new pilot')
    args = parser.parse_args()
    if not args.run: raise SystemExit('Use --run to create the authorized local-model pilot')
    source = json.loads((ROOT / 'test-results/visual-pilot-source.json').read_text(encoding='utf-8'))
    state_path = ROOT / 'test-results/visual-pilot-state.json'
    state = json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {}
    def save(): state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
    with httpx.Client(base_url=args.url + '/api', timeout=360, trust_env=False) as client:
        def request(method, path, **kwargs):
            response = client.request(method, path, **kwargs); response.raise_for_status(); return response.json()
        if not state.get('project_id'):
            p = request('POST', '/projects', json={'name': 'Пилот · смысловой дизайн (5 слайдов)', 'topic': 'Визуальный пилот на пяти утверждённых слайдах лекции «Обучение работе с LLM»', 'slide_count': 5, 'context_tokens': 8192, 'include_images': False})
            state.update(project_id=p['id'], source_project=source['source_project'], source_positions=source['source_positions']); save()
        pid = state['project_id']
        def current(): return request('GET', f'/projects/{pid}')
        p = current()
        assert p['brief']['name'] == 'Пилот · смысловой дизайн (5 слайдов)'
        if not p.get('storyboard'):
            p = request('PUT', f'/projects/{pid}/storyboard', json={'revision': p['revision'], 'outline': source['outline']})
        assert p['storyboard']['outline'] == source['outline']
        if p['storyboard']['status'] == 'draft':
            p = request('POST', f'/projects/{pid}/storyboard/approve', json={'revision': p['revision'], 'outline': source['outline']})
        if not state.get('reference_id'):
            if not args.reference_pdf: raise SystemExit('Pass --reference-pdf PATH for the pilot reference')
            pdf = args.reference_pdf
            r = request('POST', f'/projects/{pid}/files', params={'revision': p['revision'], 'role': 'reference', 'name': pdf.name}, content=pdf.read_bytes(), headers={'Content-Type': 'application/pdf'})
            state['reference_id'] = r['id']; save(); p = current()
        if not state.get('reference_ready'):
            fid = state['reference_id']
            files = request('GET', f'/projects/{pid}/files'); row = next(r for r in files if r['id'] == fid)
            settings = {**row['settings'], 'use_palette': False, 'use_typography': False, 'use_layout': True, 'use_imagery': False,
                        'comment': 'Использовать принципы схемы и связей по смыслу, не повторять композицию на каждом слайде', 'tags': ['пилот', 'схемы']}
            request('PUT', f'/projects/{pid}/files/{fid}', json={'revision': p['revision'], 'settings': settings}); p = current()
            analysis = request('POST', f'/projects/{pid}/files/{fid}/analyze', json={'revision': p['revision'], 'page': 7})
            print(json.dumps({'stage': 'reference', 'provider': analysis['analysis']['provider'], 'page': 7}), flush=True)
            p = current(); profile = request('POST', f'/projects/{pid}/style-profile/derive', params={'revision': p['revision']})
            # A single example is guidance, never a mandate to turn all slides into a diagram.
            profile['avoid'].append('Не повторять схему референса на каждом слайде; выбирать композицию по смыслу текущего текста.')
            p = request('PUT', f'/projects/{pid}/style-profile', json={'revision': p['revision'], 'profile': profile})
            state['reference_ready'] = True; save()
        if not state.get('run_id'):
            p = current(); templates = request('GET', '/templates'); template = next(r for r in templates if r.get('builtin_key') == 'soft_corners')
            run = request('POST', f'/projects/{pid}/design', json={'revision': p['revision'], 'design': {'style': 'template', 'template_id': template['id'], 'template_variant': 'ocean', 'include_images': False, 'semantic_design': True, 'vision_review': True}})
            state['run_id'] = run['id']; save()
        runs = request('GET', f'/projects/{pid}/runs'); run = next(r for r in runs if r['id'] == state['run_id'])
        if run['status'] in ('failed', 'interrupted', 'cancelled'):
            request('POST', f'/runs/{run["id"]}/resume')
        deadline = time.monotonic() + 1800; last = None
        while time.monotonic() < deadline:
            run = next(r for r in request('GET', f'/projects/{pid}/runs') if r['id'] == state['run_id'])
            marker = (run['stage'], run['progress'], run['status'])
            if marker != last: print(json.dumps({'stage': marker[0], 'progress': marker[1], 'status': marker[2]}), flush=True); last = marker
            if run['status'] not in ('queued', 'running'): break
            time.sleep(2)
        assert run['status'] == 'completed', run
        p = current(); report = request('GET', f'/runs/{run["id"]}/visual')
        assert p['storyboard']['outline'] == source['outline']
        for slide, item in zip(p['presentation']['slides'], source['outline']['slides']):
            texts = '\n'.join(e['text'] for e in slide['elements'] if e['kind'] == 'text')
            for value in [item['title'], *item['bullets']]: assert texts.count(value) == 1, value
        if not p['presentation']['generation'].get('pilot_source_project'):
            p['presentation']['generation'].update(pilot_source_project=source['source_project'], pilot_source_positions=json.dumps(source['source_positions']))
            p = request('PUT', f'/projects/{pid}/presentation', json={'revision': p['revision'], 'presentation': p['presentation']})
        pdf = client.get(f'/projects/{pid}/export/pdf', timeout=120); pdf.raise_for_status()
        assert len(PdfReader(BytesIO(pdf.content)).pages) == 5
        (ROOT / 'test-results/visual-pilot.pdf').write_bytes(pdf.content)
        (ROOT / 'test-results/visual-pilot-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        state.update(completed=True, url=args.url + '/#' + pid, scenes=[s['kind'] for s in report['scenes']], needs_review=report['qa']['needs_review']); save()
        print(json.dumps(state, ensure_ascii=True), flush=True)


if __name__ == '__main__': main()
