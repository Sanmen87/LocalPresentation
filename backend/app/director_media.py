"""Freeze existing/fixed media before fresh semantic generation can replace it."""
from app.schemas import Presentation,Element

def freeze(existing,total):
    result={}
    if not existing:return result
    deck=Presentation.model_validate(existing)
    for i,slide in enumerate(deck.slides):
        images=[e.model_dump(mode='json') for e in slide.elements if e.kind=='image']
        if not images:continue
        if i>=total:raise ValueError('Existing media belongs to a removed slide. Move/remove it explicitly before redesigning fewer slides.')
        if len(images)>4:raise ValueError('Preserving existing media exceeds the four-image layout budget')
        result[str(i+1)]=images
    return result

def template_media(base,frozen):
    result=dict(frozen or {})
    for i,slide in enumerate(base.slides):
        if str(i+1) in result:continue
        fixed=[e.model_dump(mode='json') for e in slide.elements if e.kind=='image' and (e.asset_id or e.image_generation)]
        if fixed:result[str(i+1)]=fixed
    return result

def retain(deck,frozen):
    result=deck.model_copy(deep=True)
    for position,items in (frozen or {}).items():
        slide=result.slides[int(position)-1]
        # These are fresh optional placeholders, not user elements. Existing
        # media is copied verbatim including IDs, assets, prompts, frames/groups.
        slide.elements=[e for e in slide.elements if e.kind!='image']
        slide.elements.extend(Element.model_validate(e) for e in items)
        if len(slide.elements)>30:raise ValueError('Retained media exceeds native element budget; previous presentation preserved')
    return result
