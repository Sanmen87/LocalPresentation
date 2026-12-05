"""Theme tokens compile into ordinary IR. No generated HTML/CSS is accepted."""
import json
from uuid import UUID, uuid4

from app.schemas import (ColorVariant, Element, TemplateBlock, TemplateLayout, ThemeColors,
                         ThemeTokens, TypographyTokens)

PALETTES = {
    'ocean': ('Океан', ['#F4F8FC', '#E2EDF7', '#24374B', '#153956', '#176B9A', '#536A80', '#FFFFFF']),
    'forest': ('Лес', ['#F6F7F1', '#E4EBDD', '#29392E', '#24432F', '#397A50', '#596B5C', '#FFFFFF']),
    'warm': ('Терракота', ['#FFF8F0', '#F3E4D5', '#49372F', '#553529', '#A8472B', '#7B6255', '#FFFFFF']),
    'night': ('Ночь', ['#152332', '#22374B', '#E3EDF7', '#FFFFFF', '#82C9ED', '#B4C7D9', '#152332']),
}
COLOR_KEYS = tuple(ThemeColors.model_fields)


def all_layouts(spec):
    return {'cover': spec.cover, 'content': spec.content, 'closing': spec.closing, **spec.layouts}


def tokens_from_theme(theme):
    return ThemeTokens(colors=ThemeColors(background=theme.background, surface=theme.surface,
        foreground=theme.foreground, heading=theme.foreground, accent=theme.accent,
        muted=theme.foreground, on_accent='#FFFFFF'), typography=TypographyTokens(heading_font=theme.font, body_font=theme.font))


def bind_tokens(spec):
    """Bind only recognizable roles/colors; unusual authored values remain literal."""
    colors = spec.tokens.colors
    by_color = {getattr(spec.theme, k).lower(): k for k in ('background', 'surface', 'foreground', 'accent')}
    for name, layout in all_layouts(spec).items():
        for block in layout.elements:
            e = block.element
            if e.kind == 'text':
                block.typography_role = 'display' if e.role == 'title' and name in ('cover', 'statement', 'section') else 'title' if e.role == 'title' else 'caption' if e.role in ('eyebrow', 'footer') else 'body'
                if e.color.lower() in by_color:
                    block.color_token = 'heading' if e.role == 'title' and e.color.lower() == spec.theme.foreground.lower() else by_color[e.color.lower()]
            elif e.fill.lower() in by_color: block.fill_token = by_color[e.fill.lower()]
    return spec


def block(slot, kind, role, x, y, width, height, **kwargs):
    return TemplateBlock(slot=slot, element=Element(kind=kind, role=role, x=x, y=y, width=width, height=height, **kwargs))


def authored_layout(name, colors):
    title = block('title', 'text', 'title', 72, 72, 1136, 135, text='Заголовок', color=colors.heading, font_size=42, weight=700)
    body = block('body', 'text', 'body', 72, 250, 1136, 330, text='Содержание', color=colors.foreground, font_size=28)
    elements = [title, body]
    if name == 'split_media':
        body.element.width = 600
        elements.append(block('image', 'image', 'body', 744, 240, 464, 360, image_prompt='Illustration placeholder'))
    elif name in ('cards', 'columns'):
        elements = [title]; count = 3 if name == 'cards' else 2
        width = (1136 - 32 * (count - 1)) / count
        for index in range(count):
            x = 72 + index * (width + 32)
            if name == 'cards': elements.append(block('decoration', 'shape', 'decoration', x, 232, width, 360, fill=colors.surface, radius=20, z_index=0))
            elements.append(block('body', 'text', 'body', x + (20 if name == 'cards' else 0), 264, width - (40 if name == 'cards' else 0), 300, text='Тезис', color=colors.foreground, font_size=28))
    elif name in ('statement', 'section'):
        title.element.y = 142; title.element.height = 200
        body.element.y = 410; body.element.height = 180
        if name == 'statement':
            title.element.text_align = 'center'; body.element.text_align = 'center'
    return TemplateLayout(elements=elements)


def enhance(spec, category='personal', catalog=False):
    """Deterministic v1 adapter; only catalog templates get additional layouts."""
    spec = spec.model_copy(deep=True)
    if spec.tokens: return spec
    spec.version = '2.0'; spec.tokens = tokens_from_theme(spec.theme)
    spec.tokens.typography.heading_font = 'Georgia' if category in ('education', 'creative', 'focus') else 'Trebuchet MS' if category == 'technology' else 'Arial'
    spec.variants = [ColorVariant(id=key, name=name, colors=ThemeColors(**dict(zip(COLOR_KEYS, values)))) for key, (name, values) in PALETTES.items()]
    if catalog:
        spec.layouts = {name: authored_layout(name, spec.tokens.colors) for name in ('split_media', 'cards', 'columns', 'statement', 'section')}
    bind_tokens(spec)
    if catalog:
        for layout in all_layouts(spec).values():
            inverted = bool(layout.background and layout.background.lower() != spec.theme.background.lower())
            if inverted:
                layout.background_token = 'accent'; layout.background_style = None
            for entry in layout.elements:
                if entry.element.kind == 'text':
                    entry.color_token = 'on_accent' if inverted else 'heading' if entry.element.role == 'title' else 'accent' if entry.element.role == 'eyebrow' else 'muted' if entry.element.role == 'footer' else 'foreground'
    return spec


def selected_spec(spec, selection):
    spec = spec.model_copy(deep=True)
    if not spec.tokens and (selection.template_variant or selection.heading_font or selection.body_font or selection.typography_scale != 1):
        spec = enhance(spec)
    if selection.template_variant:
        variant = next((v for v in spec.variants if v.id == selection.template_variant), None)
        if not variant: raise ValueError('Цветовой вариант отсутствует в шаблоне')
        spec.tokens.colors = variant.colors.model_copy(deep=True)
        # A palette switch replaces backgrounds coherently; old gradient hues
        # cannot retain the previous palette underneath the new text colors.
        from app.backgrounds import tint_background
        spec.theme.background_style = tint_background(spec.theme.background_style, variant.colors.accent)
        for layout in all_layouts(spec).values():
            if layout.background: layout.background = variant.colors.background
            layout.background_style = tint_background(layout.background_style, variant.colors.accent)
        # Replace neutral opaque gradient bases as well as tinting their hue.
        for style in [spec.theme.background_style, *(l.background_style for l in all_layouts(spec).values())]:
            if style:
                for layer in style.layers:
                    for stop in layer.stops:
                        rgb = [int(stop.color[i:i+2], 16) for i in (1, 3, 5)]
                        if max(rgb) - min(rgb) < 20 and (min(rgb) > 210 or max(rgb) < 50): stop.color = variant.colors.background
    if spec.tokens:
        if selection.heading_font: spec.tokens.typography.heading_font = selection.heading_font
        if selection.body_font: spec.tokens.typography.body_font = selection.body_font
        colors, typography = spec.tokens.colors, spec.tokens.typography
        for key in ('background', 'foreground', 'accent', 'surface'): setattr(spec.theme, key, getattr(colors, key))
        spec.theme.font = typography.body_font
        if selection.body_font: spec.theme.font_asset_id = None
        for layout in all_layouts(spec).values():
            if layout.background_token: layout.background = getattr(colors, layout.background_token)
            for entry in layout.elements:
                e = entry.element
                if entry.color_token: e.color = getattr(colors, entry.color_token)
                if entry.fill_token: e.fill = getattr(colors, entry.fill_token)
                role = entry.typography_role
                if role:
                    heading = role in ('display', 'title')
                    e.font_size = max(16, min(100, round(getattr(typography, role) * selection.typography_scale)))
                    e.weight = typography.heading_weight if heading else typography.body_weight
                    e.line_height = typography.heading_line_height if heading else typography.body_line_height
                    if not e.font_asset_id or (selection.heading_font if heading else selection.body_font):
                        e.font_asset_id = None; e.font_family = typography.heading_font if heading else typography.body_font
    return spec


def choose_layout(spec, item, index, total, images, choices):
    available = all_layouts(spec)
    chosen = choices.get(index + 1)
    if chosen:
        if chosen not in available: raise ValueError(f'Макет {chosen} отсутствует в шаблоне')
        return chosen, available[chosen]
    name = 'cover' if index == 0 else 'closing' if index == total - 1 else 'split_media' if images and item.image_prompt else 'cards' if len(item.bullets) == 3 and max(map(len, item.bullets)) <= 100 else 'statement' if len(item.bullets) == 1 else 'columns' if len(item.bullets) == 2 else 'content'
    if name not in available: name = 'content'
    return name, available[name]


def restyle(deck, spec, selection):
    """Colors/fonts/backgrounds only. Preserve text, geometry, assets and IDs."""
    result = deck.model_copy(deep=True); old = deck.theme
    spec = selected_spec(spec, selection); new = spec.theme
    tokens = spec.tokens or tokens_from_theme(new)
    old_tokens = tokens_from_theme(old)
    if deck.generation.get('style_tokens'):
        old_tokens = ThemeTokens.model_validate_json(deck.generation['style_tokens'])
    old_colors = old_tokens.colors; new_colors = tokens.colors
    mapping = {getattr(old_colors, key).lower(): getattr(new_colors, key) for key in COLOR_KEYS}
    mapping[old.foreground.lower()] = new.foreground
    old_font_set = {old.font, old_tokens.typography.heading_font, old_tokens.typography.body_font}
    for slide in result.slides:
        local_gradient = slide.background_style is not None and slide.background_style != old.background_style
        if not local_gradient and (slide.background is None or slide.background.lower() == old.background.lower()):
            slide.background = None; slide.background_style = None
        for e in slide.elements:
            if e.kind == 'text':
                if e.color.lower() in mapping:
                    e.color = new_colors.heading if e.role == 'title' else mapping[e.color.lower()]
                if e.text_style:
                    for span in e.text_style.spans:
                        if span.color and span.color.lower() in mapping:span.color=mapping[span.color.lower()]
                if e.font_asset_id is None and (e.font_family is None or e.font_family in old_font_set):
                    e.font_family = tokens.typography.heading_font if e.role == 'title' else tokens.typography.body_font
                role = 'display' if e.role == 'title' and slide == result.slides[0] else 'title' if e.role == 'title' else 'caption' if e.role in ('footer', 'eyebrow') else 'body'
                try: previous_scale = float(deck.generation.get('typography_scale', '1'))
                except ValueError: previous_scale = 1
                if not .8 <= previous_scale <= 1.2: previous_scale = 1
                if e.font_size == round(getattr(old_tokens.typography, role) * previous_scale):
                    e.font_size = round(getattr(tokens.typography, role) * selection.typography_scale)
            elif e.kind == 'shape' and e.fill.lower() in mapping: e.fill = mapping[e.fill.lower()]
    result.theme = new.model_copy(deep=True)
    result.generation.update(style_tokens=tokens.model_dump_json(), typography_scale=str(selection.typography_scale))
    return result
