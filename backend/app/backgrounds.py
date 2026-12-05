"""Typed background data → bounded CSS, shared by every server export."""
from app.schemas import BackgroundStyle


def soft_corners():
    stops = [{'color': color, 'opacity': opacity, 'offset': offset} for color, opacity, offset in
             [('#A5D7F5', .95, 0), ('#C5E6F9', .65, 18), ('#E1F2FC', .32, 35), ('#FFFFFF', 0, 58)]]
    return BackgroundStyle.model_validate({'layers': [{'kind': 'radial', 'center_x': at, 'center_y': at, 'stops': stops} for at in (0, 100)]})


def background_css(color, style=None):
    if style is None: return color
    style = BackgroundStyle.model_validate(style)
    layers = []
    if style.pattern:
        pattern = style.pattern
        rgb = ','.join(str(int(pattern.color[index:index + 2], 16)) for index in (1, 3, 5))
        ink = f'rgba({rgb},{pattern.opacity:g})'
        tile = f' 0 0/{pattern.spacing:g}px {pattern.spacing:g}px repeat'
        if pattern.kind == 'grid':
            layers.extend(f'linear-gradient({angle}deg,{ink} {pattern.thickness:g}px,transparent {pattern.thickness:g}px)' + tile for angle in (0, 90))
        else:
            layers.append(f'radial-gradient(circle,{ink} {pattern.thickness:g}px,transparent {pattern.thickness:g}px)' + tile)
    for layer in style.layers:
        stops = []
        for stop in layer.stops:
            channels = [int(stop.color[index:index + 2], 16) for index in (1, 3, 5)]
            stops.append(f"rgba({','.join(map(str, channels))},{stop.opacity:g}) {stop.offset * layer.spread / 100:g}%")
        position = f"{layer.shape} at {layer.center_x:g}% {layer.center_y:g}%" if layer.kind == 'radial' else f"{layer.angle:g}deg"
        layers.append(f"{layer.kind}-gradient({position},{','.join(stops)})")
    return ','.join([*layers, color])


def effective_style(slide, theme):
    style = slide.background_style
    if style is None and slide.background is None: style = theme.background_style
    return style


def slide_background(slide, theme):
    return background_css(slide.background or theme.background, effective_style(slide, theme))


def tint_background(style, color):
    if style is None: return None
    tinted = style.model_copy(deep=True)
    for layer in tinted.layers:
        for stop in layer.stops:
            if tintable_stop(stop): stop.color = color
    if tinted.pattern: tinted.pattern.color = color
    return tinted


def tintable_stop(stop):
    channels = [int(stop.color[index:index + 2], 16) for index in (1, 3, 5)]
    return not (stop.opacity >= .99 and (min(channels) >= 240 or max(channels) < 64))


def tint_color(style):
    if style is None: return None
    if style.pattern: return style.pattern.color
    return next((stop.color for layer in style.layers for stop in layer.stops if tintable_stop(stop)), None)
