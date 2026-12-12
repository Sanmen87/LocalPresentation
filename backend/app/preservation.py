"""Shared native composition invariants and explicit object constraints.

No geometric authorship guesses. Human edits may change these passive flags;
automatic candidates may neither clear them nor change protected dimensions.
"""
from copy import deepcopy
import hashlib

LAYOUT_FIELDS = ('x','y','width','height','z_index','connector_anchor')
STYLE_FIELDS = ('font_size','font_family','font_asset_id','text_align','line_height',
                'color','fill','weight','radius','stroke_width','effects','icon_badge','vector')
CONTENT_FIELDS = ('text','alt','asset_id','image_prompt','image_generation','image_media','ai','icon_id','vector','object_fit','focal_x','focal_y')
MEDIA_FIELDS = ('asset_id','image_prompt','image_generation','image_media','effects',
                'object_fit','focal_x','focal_y','alt','ai')
STRUCTURE_FIELDS = ('kind','role','group_id','shape_purpose','connector_from','connector_to')


def spans(element):
    return element.text_style.spans if element.text_style else []


def restore(source, candidate):
    """Mutates the private candidate only, before final actual measurement."""
    old = {e.id:e for e in source.elements}
    for element in candidate.elements:
        original = old.get(element.id)
        if original is None: continue
        element.protection = original.protection.model_copy(deep=True) if original.protection else None
        if not original.protection: continue
        for flag, fields in (('layout', LAYOUT_FIELDS), ('style', STYLE_FIELDS), ('content', CONTENT_FIELDS)):
            if getattr(original.protection, flag):
                for field in fields: setattr(element, field, deepcopy(getattr(original, field)))
        if original.protection.style and element.text_style:
            # Roles/dominance are layout semantics. Visible quoted formatting
            # is protected independently, without requiring legacy TextStyle.
            element.text_style.spans = deepcopy(spans(original))
    return candidate


def violations(source, candidate):
    errors = []
    if any(getattr(source,f) != getattr(candidate,f) for f in ('title','notes','source_ids','source_chunk_ids','semantic_kind')): errors.append('slide_content_changed')
    old, new = ({e.id:e for e in s.elements} for s in (source, candidate))
    if source.id != candidate.id or old.keys() != new.keys(): errors.append('element_identity_changed')
    for key, original in old.items():
        element = new.get(key)
        if element is None: continue
        if original.kind == 'text' and original.text != element.text:
            errors.extend(['text_changed', 'text_binding_changed:'+str(key)])
        if any(getattr(original,f) != getattr(element,f) for f in STRUCTURE_FIELDS): errors.append('semantic_structure_changed')
        if original.kind == 'image' and any(getattr(original,f) != getattr(element,f) for f in MEDIA_FIELDS): errors.append('media_changed')
        if original.kind == 'text' and (original.font_asset_id,original.font_family) != (element.font_asset_id,element.font_family): errors.append('font_changed')
        if original.protection != element.protection: errors.append('protection_changed:'+str(key))
        if not original.protection: continue
        for flag, fields in (('layout', LAYOUT_FIELDS), ('style', STYLE_FIELDS), ('content', CONTENT_FIELDS)):
            if getattr(original.protection,flag) and any(getattr(original,f) != getattr(element,f) for f in fields):
                errors.append('protected_'+flag+'_changed:'+str(key))
        if original.protection.style and spans(original) != spans(element): errors.append('protected_style_changed:'+str(key))
    return sorted(set(errors))


def raster_violations(slide, loader):
    if not loader: return []
    from app.alpha_geometry import raw_image, analyze
    errors = []
    for element in slide.elements:
        if element.kind != 'image' or not element.asset_id or not element.image_media: continue
        media = element.image_media
        if not media.asset_sha256 and not media.alpha: continue
        raw = raw_image(loader(str(element.asset_id)))
        if media.asset_sha256 and hashlib.sha256(raw).hexdigest() != media.asset_sha256:
            errors.append('asset_pixels_changed:'+str(element.id))
        if media.alpha and analyze(raw) != media.alpha.model_dump(mode='json'):
            errors.append('alpha_changed:'+str(element.id))
    return errors
