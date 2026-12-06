"""Content-aware editorial geometry for the opt-in Kimi design experiment."""
from __future__ import annotations
import math
import re
from app.composition_layouts import box
from app.typography_contracts import TextStyle
from app.typography_layout import preferred_size

VERSION = 'kimi-editorial-v1.1-stable.1'


def preserve_user_objects(source, candidate):
    """No authorship inference from IDs: retain two-dimensional decorations.

    Ordinary semantic panels may be restyled by this explicit design workflow;
    nontrivial effects and standalone backgrounds are conservative protections.
    """
    protected = {e.id: e for e in source.elements if e.kind == 'shape' and (
        e.shape_purpose not in ('semantic_container', 'diagram_node') and not (
            e.shape_purpose == 'decoration' and not e.effects and min(e.width,e.height) <= .12 * max(e.width,e.height)) or
        e.effects and (e.effects.frame not in ('none', 'line') or e.effects.shadow != 'none' or e.effects.rotation or e.effects.caption))}
    candidate.elements = [protected[e.id].model_copy(deep=True) if e.id in protected and protected[e.id].protection is None else e for e in candidate.elements]
    from app.preservation import restore
    return restore(source,candidate)


def intention(slide):
    emphasis = slide.composition.visual_emphasis if slide.composition else 'balanced'
    texts = [e for e in slide.elements if e.kind == 'text']
    title = next((e for e in texts if e.role == 'title'), None)
    bodies = [e for e in texts if e.role == 'body']
    numeric = any((e.text_style and e.text_style.role == 'metric') or re.fullmatch(r'[+−\-]?\d[\d\s.,]*(?:[%₽€$]|тыс\.|млн)?', e.text.strip()) for e in bodies)
    if numeric or emphasis == 'metric': return 'metric-first'
    if emphasis == 'media': return 'media-first'
    if slide.semantic_kind == 'process' or emphasis == 'diagram': return 'diagram-first'
    if emphasis in ('title', 'question') or emphasis == 'balanced' and title and '?' in title.text: return 'title-first'
    return 'statement-first'


def strategies(slide, position, total):
    images = any(e.kind == 'image' for e in slide.elements)
    groups = list(dict.fromkeys(e.group_id for e in slide.elements if e.group_id and e.kind == 'text'))
    kind = slide.semantic_kind or 'text'
    chars = sum(len(e.text) for e in slide.elements if e.kind == 'text' and e.role not in ('footer', 'eyebrow'))
    intent = intention(slide)
    values = []
    if kind == 'process' and len(groups) > 1:
        values = ['process-horizontal', 'process-vertical']
        if images: values.append('process-media-bottom')
    elif kind == 'comparison' and len(groups) > 1:
        values = ['comparison-open', 'comparison-panels']
        if chars > 300 or images: values.append('comparison-stacked')
        if images: values.extend(['media-support-right', 'media-support-left'])
    elif kind == 'cards' and len(groups) > 1:
        values = ['groups-open', 'groups-panels']
        if len(groups) > 3 or chars > 420 or images: values.append('groups-stacked')
        if images: values.extend(['media-support-right', 'media-support-left'])
    elif position == 0:
        values = ['media-hero-right', 'media-hero-left'] if images else ['cover-open', 'cover-offset']
    elif position == total - 1:
        values = ['media-hero-left', 'media-hero-right'] if images else ['closing-title', 'closing-statement'] if intent == 'title-first' else ['closing-statement', 'closing-offset']
    elif intent == 'title-first' and len(groups) < 2:
        values = ['media-support-right', 'media-support-left'] if images else ['title-focus', 'statement-offset']
    elif intent == 'media-first' and images:
        values = ['media-hero-right', 'media-hero-left']
    elif chars > 300 and not images and len(groups) < 2:
        values = ['prose-wide', 'statement-offset']
    else:
        values = ['statement-offset', 'statement-centered']
        if images: values = ['media-hero-right', 'media-hero-left', 'media-support-right']
    if images and len(groups) > 1:
        values = [v for v in values if v not in ('groups-stacked', 'comparison-stacked')]
        values.append('media-stacked-left')
    return [*values[:5], 'original']


def _rect(value):
    return dict(x=value[0], y=value[1], width=value[2], height=value[3])


def _family(strategy, images):
    if strategy == 'media-hero-right': return 'full-bleed-right'
    if strategy == 'media-hero-left': return 'full-bleed-left'
    if strategy in ('media-support-left', 'media-stacked-left'): return 'media-left'
    if strategy == 'media-support-right': return 'media-right'
    if strategy == 'process-media-bottom': return 'media-bottom'
    if strategy.startswith('process'): return 'process'
    if strategy.startswith('comparison'): return 'comparison'
    if strategy.startswith('groups'): return 'bento'
    if strategy.startswith('cover'): return 'cover'
    if strategy.startswith('closing'): return 'closing'
    if strategy.startswith('prose'): return 'text-only'
    return 'hero-statement'


def _role(element, position, total, statement, grouped, intent):
    if element.role == 'footer': return 'footer'
    if element.role == 'eyebrow': return 'eyebrow'
    if element.role == 'title':
        if position == 0: return 'cover_title'
        if intent == 'title-first' and len(element.text) <= 70: return 'display'
        return 'slide_title'
    if (element.text_style and element.text_style.role == 'metric') or re.fullmatch(r'[+−\-]?\d[\d\s.,]*(?:[%₽€$]|тыс\.|млн)?', element.text.strip()):
        return 'metric'
    if grouped and not statement:
        return 'card_title' if element.weight >= 600 or element.text_style and element.text_style.role == 'card_title' else 'body_large' if len(element.text) < 90 else 'body'
    if intent == 'title-first': return 'lead' if len(element.text) < 130 else 'body'
    if position == total - 1: return 'call_to_action'
    if statement and len(element.text) <= 165: return 'hero_statement'
    if len(element.text) < 130: return 'lead'
    return 'body'


def _set_text(element, rect, role, policy, dominant=False, align='left'):
    box(element, (rect['x'], rect['y'], rect['width'], rect['height']))
    previous = element.text_style or TextStyle()
    element.text_style = previous.model_copy(update={'role': role, 'dominant': dominant})
    rule = policy.roles[role]
    element.font_size = preferred_size(element, policy)
    element.line_height = rule.line_height
    element.text_align = align


def _media_slot(strategy, count):
    if strategy == 'media-hero-right': return (672, 0, 608, 720)
    if strategy == 'media-hero-left': return (0, 0, 608, 720)
    if strategy == 'media-support-right': return (784, 160, 432, 432)
    if strategy in ('media-support-left', 'media-stacked-left'): return (64, 160, 432, 432)
    if strategy == 'process-media-bottom': return (64, 526, 1152, 132)
    return None


def _content_slot(strategy):
    if strategy == 'media-hero-right': return (64, 64, 568, 592)
    if strategy == 'media-hero-left': return (672, 64, 544, 592)
    if strategy == 'media-support-right': return (64, 52, 672, 588)
    if strategy in ('media-support-left', 'media-stacked-left'): return (544, 52, 672, 588)
    return (64, 52, 1152, 588)


def prepare(source, strategy, position, total, policy, previous=None):
    slide = source.model_copy(deep=True)
    images = [e for e in slide.elements if e.kind == 'image']
    title = next((e for e in slide.elements if e.kind == 'text' and e.role == 'title'), None)
    if title is None: raise ValueError('Editorial strategies require a title element; retain this native slide unchanged')
    intent = intention(source)
    if strategy == 'original':
        groups = []
        for gid in dict.fromkeys(e.group_id for e in slide.elements if e.group_id and e.kind == 'text'):
            members = [e for e in slide.elements if e.group_id == gid]
            panel = next((e for e in members if e.shape_purpose in ('semantic_container', 'diagram_node')), None)
            if panel:
                rect = _rect((panel.x, panel.y, panel.width, panel.height))
            else:
                left, top = min(e.x for e in members), min(e.y for e in members)
                rect = _rect((left, top, max(e.x + e.width for e in members) - left, max(e.y + e.height for e in members) - top))
            groups.append({**rect, 'id': gid, 'padding': 0, 'leading': 0})
        return slide, {'version': VERSION, 'strategy': strategy, 'original': True,
            'family': slide.composition.layout_family if slide.composition else slide.layout,
            'statement': slide.semantic_kind not in ('cards', 'comparison', 'process') or len(groups) <= 1,
            'process': slide.semantic_kind == 'process', 'groups': groups, 'loose': [],
            'title': _rect((title.x, title.y, title.width, title.height)), 'media': [], 'position': position,
            'intent': intent, 'original_media_area': sum(e.width * e.height for e in images) / (1280 * 720),
            'canvas_width': 1280, 'canvas_height': 720}
    grouped_ids = list(dict.fromkeys(e.group_id for e in slide.elements if e.group_id and e.kind == 'text' and e.role != 'title'))
    multi = len(grouped_ids) > 1 and (slide.semantic_kind in ('cards', 'comparison', 'process') or strategy.startswith(('groups', 'comparison', 'process')))
    statement = not multi
    chars = sum(len(e.text) for e in slide.elements if e.kind == 'text' and e.role not in ('footer', 'eyebrow'))
    density = 'compact' if chars > 500 else 'airy' if chars < 150 else 'regular'
    family = _family(strategy, bool(images))
    base = slide.composition
    if base is None:
        from app.schemas import ArtisticCompositionSpec
        base = ArtisticCompositionSpec()
    placement = 'none'
    if images:
        placement = 'bottom' if strategy == 'process-media-bottom' else 'left' if strategy in ('media-hero-left', 'media-support-left', 'media-stacked-left') else 'right'
    slide.composition = base.model_copy(update={'layout_family': family, 'media_placement': placement, 'content_density': density,
        'alignment': 'left', 'typography_variant': 'display' if statement else 'editorial'})
    slide.layout = 'custom'
    content = _content_slot(strategy)
    cx, cy, cw, ch = content
    plan = {'version': VERSION, 'strategy': strategy, 'family': family, 'fixed_group_widths': True,
        'statement': statement, 'process': strategy.startswith('process'), 'groups': [], 'loose': [],
        'title': _rect((cx, cy, cw, 164)), 'media': [], 'position': position, 'intent': intent,
        'original_media_area': sum(e.width * e.height for e in images) / (1280 * 720),
        'canvas_width': 1280, 'canvas_height': 720, 'quiet_icons': []}
    if strategy in ('cover-open', 'cover-offset', 'closing-title'):
        plan['title'] = _rect((96 if strategy != 'cover-offset' else 152, 168, 1000 if strategy != 'cover-offset' else 928, 260))
    elif strategy == 'title-focus':
        plan['title'] = _rect((64, 140, 1152, 300))
    elif statement and not multi:
        plan['title'] = _rect((cx, 72 if position not in (0, total - 1) else 112, cw, 170))
    if strategy in ('media-hero-right', 'media-hero-left'):
        plan['title'] = _rect((cx, 128 if position == 0 else 82, cw, 220))
    title_rect = plan['title']
    _set_text(title, title_rect, _role(title, position, total, statement, False, intent), policy,
        dominant=intent == 'title-first' or position == 0 and intent != 'media-first', align='left')
    texts = [e for e in slide.elements if e.kind == 'text' and e.role == 'body']
    loose = [e for e in texts if not e.group_id or e.group_id not in grouped_ids]
    if statement:
        body_x = cx + (56 if strategy in ('statement-offset', 'closing-offset', 'cover-offset') else 0)
        body_w = cw - (56 if body_x != cx else 0)
        body_y = 292 if position not in (0, total - 1) else 390
        if strategy in ('media-hero-right', 'media-hero-left'): body_y = 390
        if strategy == 'prose-wide': body_x, body_w, body_y = 112, 1000, 250
        if grouped_ids:
            gid = grouped_ids[0]
            group_y = 250 if loose else body_y
            group_h = 180 if loose else 220 if strategy != 'prose-wide' else 360
            rect = _rect((body_x, group_y, body_w, group_h))
            icon = next((e for e in slide.elements if e.kind == 'icon' and e.group_id == gid), None)
            has_rule = any(e.kind == 'shape' and e.group_id == gid and e.shape_purpose == 'decoration' for e in slide.elements)
            plan['groups'].append({**rect, 'id': gid, 'padding': 0, 'leading': 104 if icon else 16 if has_rule else 0,
                'icon_id': str(icon.id) if icon else None, 'statement': True})
        for e in loose:
            rect = _rect((cx, 500, cw, 110)) if grouped_ids else _rect((body_x, body_y, body_w, 260 if strategy != 'prose-wide' else 370))
            plan['loose'].append({'id': str(e.id), **rect})
    elif multi:
        group_top = 236
        group_bottom = 500 if loose else 620
        if strategy.startswith('process'):
            group_top = 224
            group_bottom = 450 if strategy == 'process-media-bottom' else 490 if loose else 548
        count = len(grouped_ids)
        vertical = strategy in ('process-vertical', 'comparison-stacked', 'groups-stacked', 'media-stacked-left')
        columns = 1 if vertical else count if count <= 3 else 2
        rows = math.ceil(count / columns)
        gap = 28 if strategy.startswith('process') else 36
        gw = (cw - gap * (columns - 1)) / columns
        gh = (group_bottom - group_top - gap * (rows - 1)) / rows
        for i, gid in enumerate(grouped_ids):
            gx = cx + (i % columns) * (gw + gap)
            gy = group_top + (i // columns) * (gh + gap)
            if strategy == 'process-vertical':
                gx = cx + 28
                gw = cw - 28
            icon = next((e for e in slide.elements if e.kind == 'icon' and e.group_id == gid), None)
            has_rule = any(e.kind == 'shape' and e.group_id == gid and e.shape_purpose == 'decoration' for e in slide.elements)
            leading = 84 if icon else 16 if has_rule else 0
            padding = 24 if strategy.endswith('panels') else 0
            plan['groups'].append({'id': gid, 'x': gx, 'y': gy, 'width': gw, 'height': gh,
                'padding': padding, 'leading': leading, 'icon_id': str(icon.id) if icon else None,
                'icon_offset': -28 if strategy == 'process-vertical' and icon else 0,
                'statement': False, 'process': strategy.startswith('process')})
        for e in loose:
            loose_y = 520 if strategy.startswith('process') else 530
            plan['loose'].append({'id': str(e.id), **_rect((cx, loose_y, cw, 112))})
    else:
        for i, e in enumerate(loose):
            plan['loose'].append({'id': str(e.id), **_rect((cx, 224 + i * 100, cw, 300))})
    group_by_id = {g['id']: g for g in plan['groups']}
    for e in texts:
        role = _role(e, position, total, statement, bool(e.group_id), intent)
        rect = group_by_id.get(e.group_id) or next((r for r in plan['loose'] if r['id'] == str(e.id)), None)
        if rect is None: continue
        inner = {'x': rect['x'] + rect.get('padding', 0) + rect.get('leading', 0),
            'y': rect['y'] + rect.get('padding', 0),
            'width': rect['width'] - 2 * rect.get('padding', 0) - rect.get('leading', 0), 'height': rect['height']}
        _set_text(e, inner, role, policy, dominant=statement and intent in ('statement-first', 'metric-first') and len(e.text) <= 240)
    for image in images:
        slot = _media_slot(strategy, len(images))
        if slot is None:
            slot = (cx, 220, cw, 320)
        cols = 1 if len(images) == 1 else 2
        gap = 20
        iw = (slot[2] - gap * (cols - 1)) / cols
        index = images.index(image)
        ih = slot[3] / math.ceil(len(images) / cols) - gap * (math.ceil(len(images) / cols) - 1) / math.ceil(len(images) / cols)
        rect = (slot[0] + (index % cols) * (iw + gap), slot[1] + (index // cols) * (ih + gap), iw, ih)
        box(image, rect)
        plan['media'].append({'id': str(image.id), **_rect(rect)})
    painted = strategy.endswith('panels') or strategy == 'process-horizontal' and base.visual_emphasis == 'diagram'
    for shape in [e for e in slide.elements if e.kind == 'shape']:
        if shape.group_id in group_by_id and shape.shape_purpose in ('semantic_container', 'diagram_node', 'background_panel'):
            g = group_by_id[shape.group_id]
            box(shape, (g['x'], g['y'], g['width'], g['height']))
            shape.container_style = 'panel' if painted else 'plain'
            shape.effects = shape.effects if painted else None
            shape.radius = 18 if painted else 0
        elif shape.group_id in group_by_id:
            g = group_by_id[shape.group_id]
            box(shape, (g['x'], g['y'], 4, g['height']))
            shape.container_style = 'plain'
        elif shape.shape_purpose == 'background_panel':
            box(shape, (cx - 16, 208, cw + 32, 400))
        elif shape.width <= 120 and shape.height <= 12:
            box(shape, (title_rect['x'], title_rect['y'] + title_rect['height'] + 12, min(96, title_rect['width']), 4))
    repeated_icons = set((previous or {}).get('icons', [])) if isinstance(previous, dict) else set()
    for icon in [e for e in slide.elements if e.kind == 'icon']:
        quiet = icon.icon_id in repeated_icons and slide.semantic_kind != 'process'
        if quiet: plan['quiet_icons'].append(str(icon.id))
        if icon.group_id in group_by_id:
            g = group_by_id[icon.group_id]
            size = (48 if not g.get('statement') else 56) if quiet else 56 if not g.get('statement') else 72
            box(icon, (g['x'] + g.get('padding', 0) + g.get('icon_offset', 0), g['y'] + max(12, g.get('padding', 0)), size, size))
        else:
            box(icon, (title_rect['x'], max(16, title_rect['y'] - 64), 40 if quiet else 48, 48 if not quiet else 40))
    if strategy == 'process-vertical':
        for connector in [e for e in slide.elements if e.kind == 'connector']: connector.connector_anchor = 'left'
    for e in slide.elements:
        if e.role == 'footer': box(e, (1152, 668, 64, 24)); e.font_size = 16
        elif e.role == 'eyebrow': box(e, (title_rect['x'], 24, title_rect['width'], 24)); e.font_size = 18
    return preserve_user_objects(source, slide), plan


def adapt(slide, plan, probes, policy):
    result = slide.model_copy(deep=True)
    if plan.get('original'): return result
    by_id = {str(e.id): e for e in result.elements}

    def pick(element, rect, cap=None):
        variants = probes[str(element.id)]['variants']
        height_cap = min(rect['height'], cap) if cap is not None else rect['height']
        valid = [v for v in variants if v['height'] + 2 <= height_cap]
        chosen = max(valid, key=lambda v: v['size']) if valid else min(variants, key=lambda v: v['size'])
        element.font_size = chosen['size']
        box(element, (rect['x'], rect['y'], rect['width'], math.ceil(chosen['height']) + 2))
        return chosen

    title = next(e for e in result.elements if e.kind == 'text' and e.role == 'title')
    pick(title, plan['title'])
    group_plans = plan['groups']
    for group in group_plans:
        members = [e for e in result.elements if e.kind == 'text' and e.group_id == group['id']]
        pad, leading = group['padding'], group.get('leading', 0)
        remaining = group['height'] - 2 * pad - 12 * max(0, len(members) - 1)
        for i, element in enumerate(members):
            reserve = sum(min(v['height'] for v in probes[str(other.id)]['variants']) + 2 for other in members[i + 1:])
            rect = {'x': group['x'] + pad + leading, 'y': group['y'] + pad,
                'width': group['width'] - 2 * pad - leading, 'height': max(1, remaining - reserve)}
            pick(element, rect)
            remaining -= element.height
        total_height = sum(e.height for e in members) + 12 * max(0, len(members) - 1)
        y = group['y'] + max(pad, (group['height'] - total_height) / 2)
        for element in members:
            element.y = round(y, 3)
            y += element.height + 12
        group['content_height'] = total_height
        if group.get('icon_id'):
            icon = by_id[group['icon_id']]
            size = icon.width
            icon_y = group['y'] + max(pad, (group['height'] - size) / 2)
            box(icon, (group['x'] + pad + group.get('icon_offset', 0), icon_y, size, size))
    for item in plan['loose']:
        pick(by_id[item['id']], item)
    if plan['statement'] and len(group_plans) == 1 and group_plans[0].get('statement'):
        group = group_plans[0]
        members = [e for e in result.elements if e.kind == 'text' and e.group_id == group['id']]
        icon = by_id.get(group.get('icon_id'))
        content_height = max(group['content_height'], icon.height if icon else 0)
        loose = [by_id[item['id']] for item in plan['loose']]
        gap = 72 if not loose else 56
        loose_height = sum(e.height for e in loose) + 24 * max(0, len(loose) - 1)
        total_height = title.height + gap + content_height + (48 + loose_height if loose else 0)
        start = max(72, (plan['canvas_height'] - total_height) / 2 - 12)
        if plan['position'] == 0: start = max(120, start)
        title.y = round(start, 3)
        new_y = title.y + title.height + gap
        delta = new_y - group['y']
        for element in result.elements:
            if element.group_id == group['id']: element.y = round(element.y + delta, 3)
        group['y'] = new_y
        group['height'] = content_height
        for element in result.elements:
            if element.group_id == group['id'] and element.kind == 'shape':
                if element.shape_purpose in ('semantic_container', 'diagram_node', 'background_panel'):
                    box(element, (group['x'], new_y, group['width'], content_height))
                else:
                    box(element, (group['x'], new_y, 4, content_height))
        text_y = new_y + (content_height - group['content_height']) / 2
        for member in members:
            member.y = round(text_y, 3)
            text_y += member.height + 12
        if icon:
            icon.y = round(new_y + (content_height - icon.height) / 2, 3)
        y = new_y + content_height + 48
        for body in loose:
            body.y = round(y, 3)
            y += body.height + 24
    if plan['statement'] and not group_plans and plan['loose']:
        bodies = [by_id[item['id']] for item in plan['loose']]
        total_height = title.height + 44 + sum(e.height for e in bodies) + 24 * (len(bodies) - 1)
        y = max(100, (plan['canvas_height'] - total_height) / 2 - 12)
        if plan['position'] == 0: y = max(140, y)
        title.y = round(y, 3)
        y += title.height + 44
        for body in bodies:
            body.y = round(y, 3)
            y += body.height + 24
    for shape in [e for e in result.elements if e.kind == 'shape' and not e.group_id and e.width <= 120 and e.height <= 12]:
        box(shape, (title.x, min(640, title.y + title.height + 16), shape.width, shape.height))
    for icon in [e for e in result.elements if e.kind == 'icon' and e.group_id not in {g['id'] for g in group_plans}]:
        box(icon, (title.x, max(16, title.y - 64), icon.width, icon.height))
    if plan['family'] == 'comparison':
        peers = {}
        for e in result.elements:
            if e.kind == 'text' and e.group_id and e.text_style:
                peers.setdefault(e.text_style.role, []).append(e)
        for members in peers.values():
            common = set.intersection(*[{v['size'] for v in probes[str(e.id)]['variants']} for e in members])
            possible = [s for s in common if s <= min(e.font_size for e in members)]
            if not possible: continue
            size = max(possible)
            for e in members:
                variant = next(v for v in probes[str(e.id)]['variants'] if v['size'] == size)
                e.font_size = size
                e.height = math.ceil(variant['height']) + 2
    return result
