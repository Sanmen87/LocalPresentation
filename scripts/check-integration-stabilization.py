"""Deterministic real-provider archive replay; no new model/GPU calls."""
import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'backend'), str(ROOT / 'backend/tests')]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))
from stabilization_fixture import frozen_case
from app.art_engine import choose
from app.experimental_engine import redesign

spec = importlib.util.spec_from_file_location('paired', ROOT / 'scripts/check-kimi-design.py')
paired = importlib.util.module_from_spec(spec); spec.loader.exec_module(paired)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--phase', choices=['before', 'after'], required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--context-adapters', action='store_true')
    args = parser.parse_args(); phase = args.phase
    if args.context_adapters:
        from app import art_engine
        from app.composition_context import build_context
        from app.layout_strategies import ClassicStrategy
        from app.measured_composition import compose as shared_compose, editorial_deck
        def contextual_choose(deck,source,spec,profile,image_loader=None,font_loader=None,policy=None,capture=None,extension=None):
            context=build_context(deck,source,preferred=spec,design=profile,policy=policy,image_loader=image_loader,font_loader=font_loader)
            return shared_compose(context,ClassicStrategy(extension),capture=capture)
        art_engine.typography_choose=contextual_choose
        global redesign
        redesign=editorial_deck
    out = args.output or ROOT / 'test-results/integration-stabilization' / ('frozen-' + phase)
    out.mkdir(parents=True, exist_ok=True)
    assert not (out / 'store').exists(), 'Archive this owned output before a fresh replay'
    store, deck, specs, profile, policy, fonts = frozen_case(out / 'store')
    def write(name, value): (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    write('source-ir.json', deck.model_dump(mode='json'))
    reports = []; captured = []
    try:
        for i, source in enumerate(deck.slides):
            try:
                result, report = choose(deck, source, specs[i], profile, font_loader=fonts, policy=policy,
                    capture=lambda candidates, *_: captured.extend(candidates))
                deck.slides[i] = result; reports.append(report)
            except ValueError as error:
                if phase != 'before': raise
                write('failure.json', {'error': str(error), 'report': error.report})
                write('rejected-candidates.json', [s.model_dump(mode='json') for s in captured])
                bad = deck.model_copy(update={'slides': [captured[0]]})
                paired.render(bad, out / 'rejected-renders', 'baseline', fonts, None)
                return
        assert phase == 'after', 'Expected the unfixed archived scenario to fail'
        write('classic-ir.json', deck.model_dump(mode='json')); write('classic-reports.json', reports)
        after, report = redesign(deck, font_loader=fonts)
        write('editorial-ir.json', after.model_dump(mode='json')); write('editorial-report.json', report)
        rows_a, perf_a = paired.render(deck, out / 'baseline-individual-slide-renders', 'baseline', fonts, None)
        rows_b, perf_b = paired.render(after, out / 'individual-slide-renders', 'candidate', fonts, None)
        paired.comparison_sheet(out / 'baseline-individual-slide-renders', out / 'individual-slide-renders', out / 'comparison-contact-sheet.png', 'frozen actual Gemma')
        # SVG inline scroll metrics are not text overflow (their glyphs have no
        # text nodes). Match the existing hard gate's text/caption criterion.
        assert not any(e['overflow'] for rows in rows_a + rows_b for e in rows if e['kind'] in ('text', 'caption'))
        write('verification.json', {'frozen_real_gemma_slides': len(deck.slides), 'fresh_model_calls': 0,
            'classic_valid': all(any(c['valid'] for c in r['candidates']) for r in reports),
            'editorial_fallbacks': report['fallbacks'], 'classic_render': perf_a, 'editorial_render': perf_b})
        print('Frozen actual Gemma replay passed', len(deck.slides), flush=True)
    finally:
        store.engine.dispose()


if __name__ == '__main__': main()
