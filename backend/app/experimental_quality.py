"""Explainable visual heuristics; numeric scores never replace rendered review."""
from __future__ import annotations

WEIGHTS = {
    'hierarchy': .14, 'focal_scale': .14, 'optical_balance': .10, 'grouping': .11,
    'line_length': .10, 'alignment': .07, 'space_quality': .06,
    'media_integration': .06, 'restraint': .04, 'deck_rhythm': .02, 'intent_fit': .16,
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
    intent = plan['intent']
    dominant = [e for e in texts if e.text_style and e.text_style.dominant]
    dominant_bodies = [e for e in bodies if e in dominant]
    focus_size = max((e.font_size for e in dominant), default=title.font_size if title else 0)
    title_size = title.font_size if title else 0
    body_size = max((e.font_size for e in bodies), default=28)
    canvas_area = plan['canvas_width'] * plan['canvas_height']
    media_area = sum(gate.get('alpha_geometry', {}).get(str(e.id), {}).get('visible_pixels', e.width * e.height) for e in images)
    media_fraction = media_area / canvas_area
    diagram = [e for e in slide.elements if e.shape_purpose in ('diagram_node', 'semantic_container')]
    diagram_fraction = sum(e.width * e.height for e in diagram) / canvas_area
    metric = next((e for e in bodies if e.text_style and e.text_style.role == 'metric'), None)
    if intent == 'title-first':
        focal_scale = min(1, title_size / 76)
        hierarchy = min(1, title_size / max(1, body_size) / 1.35)
        intent_fit = .5 * min(1, title_size / 64) + .3 * int(title in dominant) + .2 * int(not dominant_bodies)
    elif intent == 'metric-first':
        focal_scale = min(1, (metric.font_size if metric else focus_size) / 96)
        hierarchy = 1 if metric in dominant else .5
        intent_fit = .6 * focal_scale + .4 * int(metric in dominant)
    elif intent == 'media-first':
        focal_scale = min(1, media_fraction / .35)
        hierarchy = 1 if images else 0
        intent_fit = min(1, media_fraction / .30)
    elif intent == 'diagram-first':
        focal_scale = min(1, diagram_fraction / .28) * min(1, max((e.width for e in icons), default=48) / 48)
        hierarchy = min(1, title_size / 48)
        intent_fit = .7 * min(1, diagram_fraction / .22) + .3 * min(1, max((e.width for e in icons), default=48) / 48)
    else:
        focal_scale = min(1, focus_size / 68)
        hierarchy = min(1, max(0, (body_size / max(24, title_size) - .8) / .5))
        intent_fit = .5 * min(1, focus_size / 56) + .3 * int(bool(dominant_bodies)) + .2 * min(1, body_size / max(24, title_size))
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
    # Equal measured geometry receives equal scoring, including `original`.
    # Strategy labels must not grant an optical-balance advantage by themselves.
    if images:
        principal=max(images,key=lambda e:e.width*e.height)
        bounds=alpha.get(str(principal.id),{}).get('visible_bbox')
        media_center=(bounds[0]+bounds[2])/2 if bounds else principal.x+principal.width/2
        target_x=plan['canvas_width']*(.39 if media_center>plan['canvas_width']*.55 else .61 if media_center<plan['canvas_width']*.45 else .5)
    else:target_x=plan['canvas_width']/2
    optical_balance = max(0, 1 - abs(center_x - target_x) / (plan['canvas_width'] * .41))
    if plan['canvas_height'] * .26 <= center_y <= plan['canvas_height'] * .75: optical_balance = min(1, optical_balance + .1)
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
    occupied = (painted_text + media_area + sum(e.width * e.height * .5 for e in icons)) / canvas_area
    if not images and intent in ('statement-first','metric-first'): low, high = .025, .34
    elif not images and plan.get('narrative_role') in ('cover','closing'): low, high = .025, .32
    elif images: low, high = .08, .72
    else: low, high = .035, .55
    space_quality = 1 if low <= occupied <= high else max(0, 1 - (low - occupied if occupied < low else occupied - high) / max(low, .2))
    if not images:
        media_integration = 1
    else:
        desired = .30 if intent == 'media-first' else .08
        required = max(desired, plan.get('original_media_area', 0) * .9)
        media_integration = min(1, media_fraction / required) if required else 1
    painted = [e for e in slide.elements if e.shape_purpose in ('semantic_container', 'diagram_node') and e.container_style != 'plain']
    restraint = .9 if painted else 1
    previous = previous if isinstance(previous, dict) else {}
    repeated = bool(previous.get('strategy') and previous.get('strategy') == strategy)
    previous_icons = set(previous.get('icons', []))
    current_icons = {e.icon_id for e in icons}
    repeated_icons = previous_icons & current_icons
    quiet = set(plan.get('quiet_icons', []))
    icon_penalty = .1 * len(repeated_icons) if not quiet else .04 * len(repeated_icons)
    deck_rhythm = (.82 if repeated and slide.semantic_kind not in ('comparison', 'process') else 1) * max(.7, 1 - icon_penalty)
    components = {
        'hierarchy': hierarchy, 'focal_scale': focal_scale, 'optical_balance': optical_balance,
        'grouping': grouping, 'line_length': line_length, 'alignment': alignment,
        'space_quality': space_quality, 'media_integration': media_integration,
        'restraint': restraint, 'deck_rhythm': deck_rhythm, 'intent_fit': intent_fit,
    }
    score = round(100 * sum(components[k] * WEIGHTS[k] for k in WEIGHTS), 3)
    return {
        'score': score, 'components': {k: round(v, 4) for k, v in components.items()},
        'weights': WEIGHTS, 'strategy': strategy, 'intent': intent,
        'visual_mass_center': [round(center_x, 2), round(center_y, 2)],
        'occupied_fraction': round(occupied, 4), 'focus_font_size': focus_size,
        'media_area_fraction': round(media_fraction, 4), 'repeated_icons': sorted(repeated_icons),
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
