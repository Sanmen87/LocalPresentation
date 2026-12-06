"""Explainable visual heuristics; numeric scores never replace rendered review."""
from __future__ import annotations
import math

CANVAS = 1280 * 720
WEIGHTS = {
    'hierarchy': .16, 'focal_scale': .17, 'optical_balance': .12, 'grouping': .13,
    'line_length': .12, 'alignment': .08, 'space_quality': .08,
    'media_integration': .07, 'restraint': .04, 'deck_rhythm': .03,
}


def _average(values, default=1.0):
    return sum(values) / len(values) if values else default


def assess(slide, measurements, plan, gate, previous=None):
    rows = {r['id']: r for r in measurements if r['kind'] == 'text' and not r['caption']}
    texts = [e for e in slide.elements if e.kind == 'text' and e.role not in ('footer', 'eyebrow')]
    bodies = [e for e in texts if e.role == 'body']
    title = next((e for e in texts if e.role == 'title'), None)
    images = [e for e in slide.elements if e.kind == 'image']
    icons = [e for e in slide.elements if e.kind == 'icon']
    strategy = plan['strategy']
    dominant = [e for e in texts if e.text_style and e.text_style.dominant]
    ordinary = [e.font_size for e in texts if e not in dominant]
    focus_size = max((e.font_size for e in dominant), default=title.font_size if title else 0)
    hierarchy_ratio = focus_size / max(24, max(ordinary, default=28))
    if strategy.startswith(('statement', 'closing', 'cover', 'media-hero')):
        hierarchy = min(1, max(0, (hierarchy_ratio - .95) / .8))
        target_size = 68 if not strategy.startswith('cover') else 76
        focal_scale = min(1, focus_size / target_size)
    elif strategy.startswith('process'):
        diagram = [e for e in slide.elements if e.shape_purpose in ('diagram_node', 'semantic_container')]
        area = sum(e.width * e.height for e in diagram) / CANVAS
        focal_scale = min(1, area / .28) * min(1, max((e.width for e in icons), default=48) / 48)
        hierarchy = min(1, (title.font_size if title else 48) / 48)
    else:
        focal_scale = min(1, (title.font_size if title else 48) / 48)
        hierarchy = min(1, max(.65, hierarchy_ratio / 1.25))
    masses = []
    for e in texts:
        row = rows[str(e.id)]
        mass = max(1, row.get('painted_area', e.width * e.height)) * (.8 + e.font_size / 64)
        masses.append((e.x + e.width / 2, e.y + e.height / 2, mass))
    alpha = gate.get('alpha_geometry', {})
    for e in images:
        mass = alpha.get(str(e.id), {}).get('visible_pixels', e.width * e.height)
        masses.append((e.x + e.width / 2, e.y + e.height / 2, mass))
    for e in icons:
        masses.append((e.x + e.width / 2, e.y + e.height / 2, e.width * e.height * .7))
    total_mass = sum(m[2] for m in masses)
    center_x = sum(x * m for x, _, m in masses) / max(1, total_mass)
    center_y = sum(y * m for _, y, m in masses) / max(1, total_mass)
    target_x = 500 if strategy in ('media-hero-right', 'media-support-right') else 780 if strategy in ('media-hero-left', 'media-support-left') else 640
    optical_balance = max(0, 1 - abs(center_x - target_x) / 520)
    if 190 <= center_y <= 540: optical_balance = min(1, optical_balance + .1)
    line_scores = []
    for e in texts:
        row = rows[str(e.id)]
        lines = max(1, row.get('line_count', 1))
        chars = row.get('characters', len(e.text)) / lines
        if e.role == 'title':
            line_scores.append(max(0, 1 - max(0, lines - 3) / 4))
        elif len(e.text) > 50:
            line_scores.append(max(0, 1 - abs(chars - 46) / 50) * max(.35, 1 - max(0, lines - 8) / 12))
        else:
            line_scores.append(max(0, 1 - max(0, lines - 4) / 5))
    line_length = _average(line_scores)
    groups = {}
    for e in bodies:
        if e.group_id: groups.setdefault(e.group_id, []).append(e)
    group_scores = []
    align_scores = []
    for members in groups.values():
        if len(members) > 1:
            group_scores.append(max(0, 1 - (max(e.y for e in members) - min(e.y for e in members)) / 180))
            align_scores.append(max(0, 1 - (max(e.x for e in members) - min(e.x for e in members)) / 120))
    if slide.semantic_kind == 'comparison':
        for role in {e.text_style.role for e in bodies if e.text_style}:
            sizes = [e.font_size for e in bodies if e.text_style and e.text_style.role == role]
            if len(sizes) > 1: group_scores.append(1 if len(set(sizes)) == 1 else .25)
        group_plans = plan['groups']
        if len(group_plans) == 2:
            align_scores.append(1 if abs(group_plans[0]['y'] - group_plans[1]['y']) < 2 else .8)
    if title and bodies and plan['statement']:
        nearest = min(bodies, key=lambda e: abs(e.y - (title.y + title.height)))
        gap = nearest.y - (title.y + title.height)
        group_scores.append(max(0, 1 - abs(gap - 64) / 240))
    grouping = _average(group_scores)
    alignment = _average(align_scores)
    painted_text = sum(rows[str(e.id)].get('painted_area', 0) for e in texts)
    media_area = sum(alpha.get(str(e.id), {}).get('visible_pixels', e.width * e.height) for e in images)
    occupied = (painted_text + media_area + sum(e.width * e.height * .5 for e in icons)) / CANVAS
    if strategy.startswith(('statement', 'closing')) and not images: low, high = .025, .34
    elif strategy.startswith('cover') and not images: low, high = .025, .32
    elif images: low, high = .08, .72
    else: low, high = .035, .55
    space_quality = 1 if low <= occupied <= high else max(0, 1 - (low - occupied if occupied < low else occupied - high) / max(low, .2))
    if not images:
        media_integration = 1
    else:
        area = media_area / CANVAS
        desired = .30 if strategy.startswith('media-hero') else .08
        media_integration = min(1, area / desired)
    painted = [e for e in slide.elements if e.shape_purpose in ('semantic_container', 'diagram_node') and e.container_style != 'plain']
    restraint = .9 if painted and strategy.endswith('panels') else .82 if painted else 1
    repeated = bool(previous and previous == strategy)
    deck_rhythm = .82 if repeated and slide.semantic_kind not in ('comparison', 'process') else 1
    components = {
        'hierarchy': hierarchy, 'focal_scale': focal_scale, 'optical_balance': optical_balance,
        'grouping': grouping, 'line_length': line_length, 'alignment': alignment,
        'space_quality': space_quality, 'media_integration': media_integration,
        'restraint': restraint, 'deck_rhythm': deck_rhythm,
    }
    score = round(100 * sum(components[k] * WEIGHTS[k] for k in WEIGHTS), 3)
    return {
        'score': score, 'components': {k: round(v, 4) for k, v in components.items()},
        'weights': WEIGHTS, 'strategy': strategy, 'visual_mass_center': [round(center_x, 2), round(center_y, 2)],
        'occupied_fraction': round(occupied, 4), 'focus_font_size': focus_size,
        'interpretation': 'Measured geometry plus design heuristics; not a proof of artistic quality. Inspect the actual render.',
    }


def pareto_flags(reports):
    names = list(WEIGHTS)
    valid = [r for r in reports if r.get('valid') and 'quality' in r]
    flags = {}
    for report in valid:
        values = [report['quality']['components'][k] for k in names]
        dominated = any(other is not report and all(other['quality']['components'][k] >= value for k, value in zip(names, values))
            and any(other['quality']['components'][k] > value for k, value in zip(names, values)) for other in valid)
        flags[report['strategy']] = not dominated
    return flags
