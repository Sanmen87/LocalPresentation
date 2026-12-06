"""Offline paired design benchmark from owned archived IR/fonts/rasters only."""
from __future__ import annotations
import argparse
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time
from uuid import UUID
import psutil
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.core import write_json
from app.experimental_engine import redesign
from app.renderers.engine import render_html, rendered_page
from app.schemas import Presentation
from app.typography_policy import policy
from app.design_system import check_design, profile_from_deck

CASES = ('educational', 'technical', 'corporate', 'media', 'artistic', 'heldout')


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def data_uri(path, kind):
    raw = path.read_bytes()
    mime = 'font/woff2' if kind == 'font' else 'image/png' if path.suffix == '.png' else 'image/jpeg'
    return f'data:{mime};base64,' + base64.b64encode(raw).decode()


def copy_fonts(meta, source, destination):
    destination.mkdir(parents=True, exist_ok=True)
    for fid, info in meta.items():
        path = source / 'fonts' / f'{fid}.woff2'
        if not path.exists():
            raise FileNotFoundError(f'Archived font {fid} is missing; recover exact SHA256 explicitly')
        raw = path.read_bytes()
        assert sha_bytes(raw) == info['sha256']
        shutil.copy2(path, destination / path.name)


def recover_fonts(meta, source_root, destination):
    pools = [
        source_root / 'visual-assets-v1/technical/fonts',
        source_root / 'visual-assets-v1/phase44/educational/fonts',
        source_root / 'typography-v2/store/projects/6fb63327-d57e-58f3-b4aa-c29ce78ab7da/assets/fonts',
    ]
    by_hash = {}
    for pool in pools:
        if pool.exists():
            for path in pool.glob('*.woff2'): by_hash[sha_bytes(path.read_bytes())] = path
    destination.mkdir(parents=True, exist_ok=True)
    recovery = {}
    for fid, info in meta.items():
        path = by_hash.get(info['sha256'])
        if path is None: raise FileNotFoundError(f'No archived physical font with SHA256 {info["sha256"]}')
        raw = path.read_bytes()
        target = destination / f'{fid}.woff2'
        target.write_bytes(raw)
        recovery[fid] = {'sha256': info['sha256'], 'recovered_from': str(path)}
    return recovery


def load_case(name, source_root, output):
    if name in ('educational', 'technical', 'corporate'):
        source = source_root / 'visual-assets-v1/phase44' / name
    elif name == 'heldout':
        source = source_root / 'deck-director-v1/unseen_final/candidate'
    elif name == 'media':
        source = source_root / 'image-engine-v2'
    else:
        source = source_root / 'visual-assets-v1/phase44/educational'
    target = output / name
    stored = target / 'source'
    stored.mkdir(parents=True, exist_ok=True)
    for filename in ('presentation-ir.json', 'approved-storyboard.json', 'semantic-scenes.json', 'composition-decisions.json'):
        if (source / filename).exists(): shutil.copy2(source / filename, stored / filename)
    deck = Presentation.model_validate_json((source / 'presentation-ir.json').read_text(encoding='utf-8'))
    physical_path = source / 'physical-fonts.json'
    meta = json.loads(physical_path.read_text(encoding='utf-8')) if physical_path.exists() else json.loads(deck.generation['font_manifest'])
    recovery = {}
    if (source / 'fonts').exists():
        try: copy_fonts(meta, source, stored / 'fonts')
        except FileNotFoundError: recovery = recover_fonts(meta, source_root, stored / 'fonts')
    else: recovery = recover_fonts(meta, source_root, stored / 'fonts')
    write_json(stored / 'physical-fonts.json', meta)
    images = {}
    if name == 'media':
        assets = stored / 'assets'
        assets.mkdir(exist_ok=True)
        manifest = []
        for slide in deck.slides:
            for e in slide.elements:
                if e.kind != 'image': continue
                original = source / 'assets' / f'{e.asset_id}.png'
                raw = original.read_bytes()
                if e.image_media: assert sha_bytes(raw) == e.image_media.asset_sha256
                target_asset = assets / original.name
                target_asset.write_bytes(raw)
                images[str(e.asset_id)] = target_asset
                manifest.append({'asset_id': str(e.asset_id), 'path': f'assets/{original.name}', 'sha256': sha_bytes(raw)})
        write_json(stored / 'asset-manifest.json', manifest)
    artistic_input = None
    if name == 'artistic':
        baseline = deck
        deck = artistic_profile(deck, source_root, stored)
        artistic_input = stored / 'art-directed-input-ir.json'
        write_json(artistic_input, deck.model_dump(mode='json'))
        write_json(stored / 'artistic-input-physical-fonts.json', json.loads(deck.generation['font_manifest']))
    else:
        baseline = deck
    write_json(target / 'baseline-ir.json', baseline.model_dump(mode='json'))
    font_paths = {str(p.stem): p for p in (stored / 'fonts').glob('*.woff2')}
    def fonts(fid):
        fid = str(UUID(str(fid)))
        path = font_paths.get(fid)
        if path is None:
            raise FileNotFoundError(f'Physical font {fid} not archived')
        expected = json.loads(deck.generation['font_manifest']).get(fid, {}).get('sha256')
        if expected: assert sha_bytes(path.read_bytes()) == expected
        return data_uri(path, 'font')
    def images_loader(aid):
        return data_uri(images[str(UUID(str(aid)))], 'image')
    return baseline, deck, fonts, images_loader if images else None, {'source': str(source), 'font_recovery': recovery,
        'artistic_input': str(artistic_input) if artistic_input else None}


def artistic_profile(deck, source_root, stored):
    result = deck.model_copy(deep=True)
    result.theme.background = '#F5F1E8'
    result.theme.background_style = None
    result.theme.foreground = '#25231F'
    result.theme.accent = '#A44832'
    result.theme.surface = '#E8DCC8'
    report = json.loads((source_root / 'typography-v2/font-report.json').read_text(encoding='utf-8'))
    bold_id = next(fid for fid, info in report['faces'].items() if info['face'] == 'Trebuchet MS Bold')
    regular_id = next(fid for fid, info in report['faces'].items() if info['face'] == 'Arial')
    source_fonts = source_root / 'typography-v2/store/projects/6fb63327-d57e-58f3-b4aa-c29ce78ab7da/assets/fonts'
    for fid in (bold_id, regular_id):
        raw = (source_fonts / f'{fid}.woff2').read_bytes()
        assert sha_bytes(raw) == report['faces'][fid]['sha256']
        (stored / 'fonts' / f'{fid}.woff2').write_bytes(raw)
    manifest = {fid: report['faces'][fid] for fid in (bold_id, regular_id)}
    for slide in result.slides:
        slide.background = None
        slide.background_style = None
        for e in slide.elements:
            if e.kind == 'text':
                dominant = e.text_style and e.text_style.dominant
                e.color = result.theme.accent if dominant and e.role == 'body' else result.theme.foreground
                is_bold = e.weight >= 600 or e.role == 'title'
                e.font_asset_id = UUID(bold_id if is_bold else regular_id)
                e.font_family = None
                e.weight = 700 if is_bold else 400
            elif e.kind in ('icon', 'connector'): e.color = result.theme.accent
            elif e.kind == 'shape': e.fill = result.theme.surface
    result.theme.font_asset_id = UUID(regular_id)
    result.generation['font_manifest'] = json.dumps(manifest, ensure_ascii=False)
    result.generation['typography_policy'] = policy('marketing').model_dump_json()
    from app.art_direction import build
    direction = build('marketing', profile_from_deck(result))
    result.generation['art_direction_profile'] = direction.model_dump_json()
    result.generation['kimi_free_art_experiment'] = 'marketing; Trebuchet MS Bold + Arial; warm editorial palette'
    return result


def render(deck, target, prefix, fonts, images):
    target.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    cpu = time.process_time()
    rows = []
    with rendered_page(render_html(deck, image_loader=images, font_loader=fonts)) as page:
        for i in range(len(deck.slides)):
            page.locator('.slide').nth(i).screenshot(path=str(target / f'slide-{i + 1:02d}.png'))
        pdf_name = 'baseline.pdf' if prefix == 'baseline' else 'kimi-candidate.pdf'
        page.pdf(path=str(target.parent / pdf_name), print_background=True, prefer_css_page_size=True, tagged=True)
        rows = page.locator('.slide').evaluate_all("""slides => slides.map(slide => {
          const outer=slide.getBoundingClientRect();
          return [...slide.querySelectorAll('.element,.effect-caption')].map(e=>{
            const r=e.getBoundingClientRect(),lines=new Set();
            if(e.dataset.kind==='text') {const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);
              while(walker.nextNode()){const range=document.createRange();range.selectNodeContents(walker.currentNode);
                for(const q of range.getClientRects()) if(q.width>0) lines.add(Math.round(q.y));}}
            return {id:e.dataset.elementId||e.closest('[data-element-id]').dataset.elementId,kind:e.dataset.kind||'caption',
              x:r.x-outer.x,y:r.y-outer.y,width:r.width,height:r.height,lines:lines.size,
              overflow:e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1,
              painted_area:0};});})""")
    return rows, {'seconds': round(time.perf_counter() - started, 4), 'cpu_seconds': round(time.process_time() - cpu, 4)}


def contact_sheet(folder, output, label):
    images = []
    for path in sorted(folder.glob('*.png')):
        image = Image.open(path).convert('RGB')
        image.thumbnail((576, 324))
        images.append(image.copy())
    sheet = Image.new('RGB', (1184, ((len(images) + 1) // 2) * 354), (230, 230, 230))
    draw = ImageDraw.Draw(sheet)
    for i, image in enumerate(images):
        x, y = (i % 2) * 592 + 8, (i // 2) * 354 + 22
        sheet.paste(image, (x, y))
        draw.text((x, y - 17), f'{label} {i + 1:02d}', fill=(20, 20, 20))
    sheet.save(output)


def comparison_sheet(baseline_folder, candidate_folder, output, label):
    baseline = sorted(baseline_folder.glob('*.png'))
    candidate = sorted(candidate_folder.glob('*.png'))
    assert len(baseline) == len(candidate)
    sheet = Image.new('RGB', (1184, len(baseline) * 354), (230, 230, 230))
    draw = ImageDraw.Draw(sheet)
    for i, (before, after) in enumerate(zip(baseline, candidate)):
        y = i * 354 + 22
        draw.text((8, i * 354 + 5), f'{label} {i + 1:02d} — legacy', fill=(20, 20, 20))
        draw.text((600, i * 354 + 5), f'{label} {i + 1:02d} — editorial', fill=(20, 20, 20))
        for x, path in ((8, before), (600, after)):
            image = Image.open(path).convert('RGB')
            image.thumbnail((576, 324))
            sheet.paste(image, (x, y))
    sheet.save(output)


def facts(deck, rows):
    result = []
    for slide, elements in zip(deck.slides, rows):
        texts = [e for e in slide.elements if e.kind == 'text' and e.role not in ('footer', 'eyebrow')]
        icons = [e for e in slide.elements if e.kind == 'icon']
        images = [e for e in slide.elements if e.kind == 'image']
        nodes = [e for e in slide.elements if e.shape_purpose in ('diagram_node', 'semantic_container')]
        title = next(e for e in texts if e.role == 'title')
        result.append({'slide_id': str(slide.id), 'title': slide.title, 'family': slide.composition.layout_family if slide.composition else slide.layout,
            'title_font_size': title.font_size, 'maximum_body_font': max((e.font_size for e in texts if e.role == 'body'), default=0),
            'maximum_icon_size': max((e.width for e in icons), default=0),
            'diagram_area_fraction': round(sum(e.width * e.height for e in nodes) / (1280 * 720), 4),
            'image_area_fraction': round(sum(e.width * e.height for e in images) / (1280 * 720), 4),
            'overflows': [r['id'] for r in elements if r['overflow'] and r['kind'] in ('text', 'caption')],
            'maximum_text_lines': max((r['lines'] for r in elements if r['kind'] == 'text'), default=0)})
    return result


def integrity(before, after, artistic=False):
    assert len(before.slides) == len(after.slides)
    for a, b in zip(before.slides, after.slides):
        assert a.id == b.id and a.title == b.title
        assert Counter(e.text for e in a.elements if e.kind == 'text') == Counter(e.text for e in b.elements if e.kind == 'text')
        assert {e.id for e in a.elements} == {e.id for e in b.elements}
        assert {(e.id, e.kind, e.group_id, e.shape_purpose, e.connector_from, e.connector_to) for e in a.elements} == {
            (e.id, e.kind, e.group_id, e.shape_purpose, e.connector_from, e.connector_to) for e in b.elements}
        for old in a.elements:
            new = next(e for e in b.elements if e.id == old.id)
            if old.kind == 'image':
                assert (old.asset_id, old.image_prompt, old.image_generation, old.effects, old.image_media) == (
                    new.asset_id, new.image_prompt, new.image_generation, new.effects, new.image_media)
            if not artistic and old.kind == 'text': assert old.font_asset_id == new.font_asset_id
    if not artistic: assert before.theme == after.theme


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=ROOT / 'test-results/kimi-design-review-v1.1')
    parser.add_argument('--case', choices=CASES)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    summary = {'cases': {}, 'source_root': str(args.source_root), 'network_calls': 0, 'model_calls': 0, 'gpu_calls': 0}
    for name in (args.case,) if args.case else CASES:
        started = time.perf_counter()
        baseline, source, fonts, images, provenance = load_case(name, args.source_root, args.output)
        target = args.output / name
        before_ram = psutil.virtual_memory().available
        baseline_rows, baseline_render = render(baseline, target / 'baseline-individual-slide-renders', 'baseline', fonts, images)
        candidate, report = redesign(source, image_loader=images, font_loader=fonts)
        integrity(baseline, candidate, artistic=name == 'artistic')
        write_json(target / 'candidate-ir.json', candidate.model_dump(mode='json'))
        write_json(target / 'layout-decisions.json', report)
        candidate_rows, candidate_render = render(candidate, target / 'individual-slide-renders', 'candidate', fonts, images)
        contact_sheet(target / 'baseline-individual-slide-renders', target / 'baseline-contact-sheet.png', f'{name} baseline')
        contact_sheet(target / 'individual-slide-renders', target / 'candidate-contact-sheet.png', f'{name} candidate')
        comparison_sheet(target / 'baseline-individual-slide-renders', target / 'individual-slide-renders',
            target / 'comparison-contact-sheet.png', name)
        baseline_facts = facts(baseline, baseline_rows)
        candidate_facts = facts(candidate, candidate_rows)
        quality = {'version': '1.0', 'case': name, 'integrity': 'passed', 'baseline': baseline_facts, 'candidate': candidate_facts,
            'selected_strategies': [r['selected_strategy'] for r in report['slides']],
            'candidate_scores': [r.get('score') for r in report['slides']], 'fallbacks': report['fallbacks'],
            'source_intents': [r.get('source_intent') for r in report['slides']],
            'selection_reasons': [r.get('selection_reason') for r in report['slides']],
            'original_selected': sum(r['selected_strategy'] == 'original' for r in report['slides']),
            'saved_alternatives': [len(r.get('alternatives', [])) for r in report['slides']],
            'left_anchored_process_slides': [r['slide_position'] for r in report['slides']
                if any(e.kind == 'connector' and e.connector_anchor == 'left' for e in candidate.slides[r['slide_position'] - 1].elements)],
            'baseline_design_checks': check_design(baseline, profile_from_deck(baseline), images),
            'candidate_design_checks': check_design(candidate, profile_from_deck(candidate), images),
            'manual_visual_review': {'status': 'pending', 'individual_pages': len(candidate.slides), 'whole_deck': False},
            'limitations': ['Numeric components and successful gates do not certify artistic quality.', 'Archived inputs only; no fresh Gemma or image generation.']}
        if name == 'artistic': quality['intentional_changes'] = source.generation['kimi_free_art_experiment']
        write_json(target / 'quality-report.json', quality)
        performance = {'case': name, 'slides': len(candidate.slides), 'baseline_render': baseline_render,
            'candidate_engine_seconds': report['seconds'], 'candidate_engine_cpu_seconds': report['cpu_seconds'],
            'candidate_render': candidate_render, 'total_seconds': round(time.perf_counter() - started, 4),
            'candidate_count': report['candidate_count'], 'model_calls': 0, 'gpu_calls': 0,
            'host_available_ram_before_bytes': before_ram, 'host_available_ram_after_bytes': psutil.virtual_memory().available,
            'font_recovery': provenance['font_recovery']}
        write_json(target / 'performance-report.json', performance)
        summary['cases'][name] = {'slides': len(candidate.slides), 'fallbacks': report['fallbacks'],
            'seconds': performance['total_seconds'], 'overflows': sum(len(r['overflows']) for r in candidate_facts)}
        print(json.dumps({'case': name, **summary['cases'][name]}), flush=True)
    write_json(args.output / 'benchmark-summary.json', summary)


if __name__ == '__main__':
    main()
