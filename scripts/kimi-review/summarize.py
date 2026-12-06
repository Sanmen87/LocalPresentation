"""Summarize retained real evidence without model calls or project mutations."""
import hashlib
import json
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'test-results/kimi-independent-review'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def metrics(path):
    rows = read(path)['artifacts']['metrics']
    return {
        'requests': len(rows),
        'summed_request_seconds': round(sum(v['latency_seconds'] for v in rows), 3),
        'prompt_tokens': sum(v.get('prompt_tokens') or 0 for v in rows),
        'completion_tokens': sum(v.get('completion_tokens') or 0 for v in rows),
        'encoding_suspicious_strings': sum(v.get('encoding', {}).get('suspicious_strings', 0) for v in rows),
    }


def main():
    summary = {'cases': {}, 'margin_sensitivity': {}, 'live': {}}
    choices = {margin: [] for margin in (0, 1.5, 3)}
    for path in sorted((OUT / 'integrated-replay').glob('*/layout-decisions.json')):
        folder = path.parent
        report = read(path)
        # The inherited artistic case deliberately changes palette/fonts before
        # Editorial. Check preservation against its actual engine input.
        artistic_input = folder / 'source/art-directed-input-ir.json'
        before = read(artistic_input if artistic_input.exists() else folder / 'baseline-ir.json')
        after = read(folder / 'candidate-ir.json')
        assert [s['id'] for s in before['slides']] == [s['id'] for s in after['slides']]
        for source, target in zip(before['slides'], after['slides']):
            a = {e['id']: e for e in source['elements']}
            b = {e['id']: e for e in target['elements']}
            assert a.keys() == b.keys(), (folder.name, source['id'], 'element IDs')
            for key, element in a.items():
                for field in ('kind', 'text', 'group_id', 'connector_from', 'connector_to',
                              'asset_id', 'font_asset_id', 'image_prompt', 'image_generation',
                              'image_media', 'ai', 'object_fit', 'focal_x', 'focal_y'):
                    assert element.get(field) == b[key].get(field), (folder.name, key, field)
                if element['kind'] == 'image':
                    assert element.get('effects') == b[key].get('effects')
        valid_originals = 0
        for slide in report['slides']:
            valid = [c for c in slide['candidates'] if c['valid']]
            original = next((c for c in valid if c['strategy'] == 'original'), None)
            best = max(valid, key=lambda c: c['score']) if valid else None
            valid_originals += original is not None
            for margin in choices:
                selected = original if best and original and best['score'] < original['score'] + margin else best
                choices[margin].append(selected['strategy'] if selected else 'baseline_fallback')
        summary['cases'][folder.name] = {
            **read(folder / 'performance-report.json'),
            'original_selections': sum(s['selected_strategy'] == 'original' for s in report['slides']),
            'valid_originals': valid_originals,
            'native_options': sum(len(s.get('alternatives', [])) for s in report['slides']),
            'report_bytes': path.stat().st_size,
            'max_slide_report_compact_bytes': max(len(json.dumps(s, ensure_ascii=False).encode()) for s in report['slides']),
            'fallbacks': report['fallbacks'],
            'identity_content_groups_media_fonts_preserved': True,
            'artistic_fixture_changes_style_before_engine': artistic_input.exists(),
            'pdf_pages': len(PdfReader(folder / 'kimi-candidate.pdf').pages),
        }
    for margin, selected in choices.items():
        summary['margin_sensitivity'][str(margin)] = {
            'original_selections': selected.count('original'),
            'changes_from_1.5': sum(a != b for a, b in zip(selected, choices[1.5])),
            'note': 'Frozen candidate scores only; no perceptual calibration or iterative reranking.',
        }
    for case in ('web', 'web-park'):
        folder = OUT / case
        samples = read(folder / 'samples.json')
        summary['live'][case] = {
            'text': metrics(folder / 'text-run.json'),
            'design': metrics(folder / 'design-run.json'),
            'health_samples': len(samples),
            'all_health_200': all(s['health'] == 200 for s in samples),
            'minimum_sampled_host_available_ram_bytes': min(s['host_available_bytes'] for s in samples),
            'sampled_design_elapsed_seconds': round(samples[-1]['unix'] - samples[0]['unix'], 3),
            'status': read(folder / 'design-run.json')['status'],
        }
    park = OUT / 'web-park'
    outline = read(park / 'approved-storyboard.json')['outline']['slides']
    deck = read(park / 'presentation-ir.json')
    pdf = PdfReader(park / 'presentation.pdf')
    assert len(deck['slides']) == len(outline) == len(pdf.pages)
    normalize = lambda value: re.sub(r'\s+', '', value)
    for slide, approved, page in zip(deck['slides'], outline, pdf.pages):
        texts = [e['text'] for e in slide['elements'] if e['kind'] == 'text']
        assert approved['title'] in texts
        assert all(any(value in text for text in texts) for value in approved['bullets'])
        extracted = normalize(page.extract_text())
        assert all(normalize(value) in extracted for value in [approved['title'], *approved['bullets']])
    summary['live']['web-park']['approved_text_present_verbatim_in_ir'] = True
    summary['live']['web-park']['approved_text_present_in_pdf_ignoring_whitespace'] = True
    summary['live']['web-park']['pdf_pages'] = len(pdf.pages)
    summary['live']['web-park']['editorial_seconds'] = read(park / 'editorial-report.json')['seconds']
    summary['asset_hashes'] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (OUT / 'integrated-replay/media/source/assets').glob('*.png')
    }
    (OUT / 'evidence-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
