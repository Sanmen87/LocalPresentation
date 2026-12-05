"""Authored photo-frame catalog; models choose IDs, never executable CSS."""
import json
from functools import lru_cache
from pathlib import Path
from pydantic import TypeAdapter
from app.schemas import BlockEffects, Color, Element, PhotoFramePreset


@lru_cache(maxsize=1)
def catalog():
    entries=json.loads(Path(__file__).with_name('photo_frame_catalog.json').read_text(encoding='utf-8'))
    seen=set()
    for item in entries:
        TypeAdapter(PhotoFramePreset).validate_python(item['id'])
        if item['id'] in seen:raise ValueError('Duplicate photo preset')
        seen.add(item['id'])
        if item['effects'] is not None:BlockEffects.model_validate(item['effects'])
    return entries


def guidance():return [{'id':p['id'],'name_ru':p['name_ru'],'name_en':p['name_en'],'use':p['use']} for p in catalog()]


def mock_hint(text):
    """Explicit demo-provider choices; never substituted for real model output."""
    value=text.lower()
    groups=[('none',('без рамки','no frame')),('matte',('паспарту','matte')),('gradient',('градиент','gradient')),('offset',('подложк','offset')),('inset',('внутренн','inset')),('corners',('видоиск','focus corners')),('cut',('срез','cut corners')),('tape',('скотч','tape')),('leaf',('лепест','leaf')),('stack',('стопк','stack')),('browser',('браузер','интерфейс','скриншот','browser','screenshot','dashboard')),('circle',('портрет','спикер','круг','portrait','speaker','circle')),('polaroid',('полароид','команда','polaroid','team'))]
    return next((name for name,words in groups if any(word in value for word in words)),None)


def style_element(values, preset=None, caption=None, rotation=None, accent=None, color=None, secondary_color=None, caption_color=None):
    values=values.model_dump(mode='json') if isinstance(values,Element) else dict(values)
    if values['kind']!='image':raise ValueError('Photo styles require an image block')
    current=BlockEffects.model_validate(values['effects']) if values.get('effects') else None
    if preset is not None:
        row=next(p for p in catalog() if p['id']==preset)
        effect=BlockEffects.model_validate(row['effects']) if row['effects'] is not None else None
        if effect and current:effect.caption=current.caption
        if effect and accent:
            accent_color=TypeAdapter(Color).validate_python(accent)
            for name in row['tint']:setattr(effect,name,accent_color)
        values['radius']=row['radius']
    else:effect=current or BlockEffects()
    if caption is not None:
        if caption and (not effect or effect.frame!='polaroid'):raise ValueError('A photo caption requires a Polaroid frame')
        if effect:effect.caption=caption
    if rotation is not None:
        effect=effect or BlockEffects();effect.rotation=rotation
    if color or secondary_color or caption_color:
        effect=effect or BlockEffects()
        if color:
            key='border_color' if effect.frame in ('line','matte','gradient','inset','circle','corners','cut','leaf') else 'frame_color'
            setattr(effect,key,color)
        if secondary_color:effect.secondary_color=secondary_color
        if caption_color:effect.caption_color=caption_color
    if effect and effect.frame=='circle':
        size=min(values['width'],values['height'])
        values.update(x=values['x']+(values['width']-size)/2,y=values['y']+(values['height']-size)/2,width=size,height=size,object_fit='cover')
    values['effects']=effect.model_dump(mode='json') if effect else None
    return Element.model_validate(values)
