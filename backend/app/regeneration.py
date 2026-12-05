"""Bounded scoped AI proposals. Model output cannot address another slide or asset."""
from __future__ import annotations

import asyncio
import json

from app.schemas import AITrace, Element, ElementPatch, Slide, SlideRewrite

COMMON = {"x", "y", "width", "height", "z_index"}
PROPERTIES = {
    "text": COMMON | {"text", "font_size", "font_family", "color", "weight", "text_align", "line_height"},
    "shape": COMMON | {"fill", "radius"},
    "image": COMMON | {"image_prompt", "alt", "object_fit", "focal_x", "focal_y", "photo_frame", "photo_caption", "photo_rotation", "photo_color", "photo_secondary_color", "photo_caption_color"},
    "connector": {"color", "z_index"},
}


def patch_element(source, patch, accent=None):
    changes = patch.model_dump(exclude_none=True)
    invalid = changes.keys() - PROPERTIES[source.kind]
    if invalid:
        raise ValueError(f"Properties {sorted(invalid)} do not apply to a {source.kind} block")
    if "font_family" in changes:
        changes["font_asset_id"] = None
    if 'text' in changes and changes['text']!=source.text and source.text_style:
        changes['text_style']={**source.text_style.model_dump(),'spans':[]}
    photo={key:changes.pop(key) for key in ('photo_frame','photo_caption','photo_rotation','photo_color','photo_secondary_color','photo_caption_color') if key in changes}
    if photo:
        from app.photo_frames import style_element
        return style_element({**source.model_dump(),**changes},photo.get('photo_frame'),photo.get('photo_caption'),photo.get('photo_rotation'),accent,photo.get('photo_color'),photo.get('photo_secondary_color'),photo.get('photo_caption_color'))
    return Element.model_validate({**source.model_dump(), **changes})


def proposal(slide: Slide, result, element_id=None, trace: AITrace | None = None, theme=None):
    next_slide = slide.model_copy(deep=True)
    if element_id is not None:
        index = next((i for i, element in enumerate(slide.elements) if element.id == element_id), None)
        if index is None:
            raise ValueError("Selected block is not on this slide")
        changed = patch_element(slide.elements[index], ElementPatch.model_validate(result), theme.accent if theme else None)
        if changed == slide.elements[index]:
            raise ValueError("Return an actual change to the selected block")
        changed.ai = trace or changed.ai
        next_slide.elements[index] = changed
        if changed.role == "title" and changed.kind == "text":
            next_slide.title = changed.text
    else:
        result = SlideRewrite.model_validate(result)
        removed = set(result.remove_indices)
        if any(i < 0 or i >= len(slide.elements) for i in [*removed, *(c.index for c in result.changes)]):
            raise ValueError("Block index is outside the current slide")
        for change in result.changes:
            next_slide.elements[change.index] = patch_element(slide.elements[change.index], change.patch, theme.accent if theme else None)
        next_slide.elements = [element for i, element in enumerate(next_slide.elements) if i not in removed]
        surviving = {element.id for element in next_slide.elements if element.kind != 'connector'}
        next_slide.elements = [element for element in next_slide.elements if element.kind != 'connector' or (element.connector_from in surviving and element.connector_to in surviving)]
        for block in result.new_blocks:
            values = block.model_dump(exclude={"box"})
            frame=values.pop('photo_frame');caption=values.pop('photo_caption');rotation=values.pop('photo_rotation')
            color=values.pop('photo_color');secondary=values.pop('photo_secondary_color');caption_color=values.pop('photo_caption_color')
            if block.kind!='image' and (frame!='none' or caption or rotation or color or secondary or caption_color):raise ValueError('Photo styles require an image block')
            values.update(**block.box.model_dump(),z_index=0 if block.kind=='shape' else 1)
            if block.kind=='image':
                from app.photo_frames import style_element
                next_slide.elements.append(style_element(values,frame,caption,rotation,theme.accent if theme else None,color,secondary,caption_color))
            else:next_slide.elements.append(Element(**values))
        if result.title is not None:
            next_slide.title = result.title
            title = next((element for element in next_slide.elements if element.kind == "text" and element.role == "title"), None)
            if title:
                title.text = result.title
                if title.text_style:title.text_style.spans=[]
        else:
            title = next((element for element in next_slide.elements if element.kind == "text" and element.role == "title"), None)
            if title:
                next_slide.title = title.text
        if result.notes is not None: next_slide.notes = result.notes
        if result.background is not None: next_slide.background = result.background
        if result.background_style is not None: next_slide.background_style = result.background_style
        # Background shapes cannot cover smaller accent shapes at the same layer.
        next_slide.elements.sort(key=lambda el: (el.z_index, -(el.width * el.height) if el.kind == "shape" else 0))
        next_slide = Slide.model_validate(next_slide.model_dump())
        if next_slide == slide:
            raise ValueError("Return an actual change to this slide")
        if trace:
            old = {str(el.id): el for el in slide.elements}
            for element in next_slide.elements:
                if str(element.id) not in old or element != old[str(element.id)]: element.ai = trace
            next_slide.ai = trace
    return Slide.model_validate(next_slide.model_dump())


def context(brief, deck, slide, element_id=None):
    def block_info(element, index):
        result = {"index": index, "kind": element.kind, "role": element.role, "box": [element.x, element.y, element.width, element.height]}
        if element.kind == "text":
            result.update(text=element.text, font_size=element.font_size, color=element.color, weight=element.weight,
                          text_align=element.text_align, font_family=element.font_family or deck.theme.font, custom_font=bool(element.font_asset_id or deck.theme.font_asset_id))
        elif element.kind == "shape": result.update(fill=element.fill, radius=element.radius)
        elif element.kind == 'connector': result.update(color=element.color, connector_from=str(element.connector_from), connector_to=str(element.connector_to))
        else: result.update(image_prompt=element.image_prompt, alt=element.alt, has_image=element.asset_id is not None,effects=element.effects.model_dump(mode='json') if element.effects else None)
        return result
    target = next((el for el in slide.elements if el.id == element_id), None)
    payload = {"brief": {"topic": brief.topic[:800], "audience": brief.audience, "language": brief.language, "design_description": brief.design_prompt[:800]},
               "theme": deck.theme.model_dump(exclude={"font_asset_id"}), "slide_title": slide.title, "background": slide.background,
               "background_style": slide.background_style.model_dump(mode='json') if slide.background_style is not None else None}
    if target:
        payload["selected"] = block_info(target, slide.elements.index(target))
        payload["nearby_text"] = [el.text[:160] for el in slide.elements if el.kind == "text" and el.id != target.id][:4]
    else:
        payload["blocks"] = [block_info(el, i) for i, el in enumerate(slide.elements)]
        payload["notes"] = slide.notes[:1000]
    if any(el.kind=='image' for el in ([target] if target else slide.elements)):
        from app.photo_frames import guidance
        payload['photo_frames']=guidance()
    return payload


async def cancellable(request, operation):
    task = asyncio.create_task(operation)
    async def watch():
        while True:
            if await request.is_disconnected():
                return
            await asyncio.sleep(0.25)
    watcher = asyncio.create_task(watch())
    try:
        done, _ = await asyncio.wait({task, watcher}, return_when=asyncio.FIRST_COMPLETED)
        if task in done:
            return await task
        from fastapi import HTTPException
        raise HTTPException(499, "Request cancelled")
    finally:
        watcher.cancel()
        if not task.done(): task.cancel()
        await asyncio.gather(task, watcher, return_exceptions=True)
