"""One typed design context for planning, composition, proposals and image jobs."""
from __future__ import annotations
import hashlib
import json
from typing import Literal
from pydantic import Field
from app.schemas import Schema,ThemeColors,TypographyTokens,ThemeTokens


class DesignProfile(Schema):
    version: Literal['1.0']='1.0'
    colors: ThemeColors
    typography: TypographyTokens
    radius: int=Field(default=18,ge=0,le=80)
    spacing: int=Field(default=32,ge=16,le=64)
    scale: float=Field(default=1,ge=.8,le=1.2)
    safe_margin: int=64
    image_style: Literal['cohesive','natural']='cohesive'


def profile_from_deck(deck,brief=None):
    from app.themes import tokens_from_theme
    tokens=ThemeTokens.model_validate_json(deck.generation['style_tokens']) if deck.generation.get('style_tokens') else tokens_from_theme(deck.theme)
    # Current IR colors override stale token snapshots after manual editing.
    tokens.colors=ThemeColors(**{**tokens.colors.model_dump(),**{k:getattr(deck.theme,k) for k in ('background','foreground','accent','surface')}})
    if brief:
        for key in ('heading_font','body_font'):
            if getattr(brief,key):setattr(tokens.typography,key,getattr(brief,key))
    else:
        title=next((e for s in deck.slides for e in s.elements if e.kind=='text' and e.role=='title'),None)
        body=next((e for s in deck.slides for e in s.elements if e.kind=='text' and e.role=='body'),None)
        if title:tokens.typography.heading_font=title.font_family or deck.theme.font
        if body:tokens.typography.body_font=body.font_family or deck.theme.font
    return DesignProfile(colors=tokens.colors,typography=tokens.typography,radius=tokens.radius,spacing=tokens.spacing,
                         scale=brief.typography_scale if brief else float(deck.generation.get('typography_scale','1')))


def profile_hash(profile):return hashlib.sha256(profile.model_dump_json().encode()).hexdigest()


def luminance(color):
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    return sum(a*b for a,b in zip(rgb,(.2126,.7152,.0722)))


def contrast(a,b):
    low,high=sorted((luminance(a),luminance(b)));return (high+.05)/(low+.05)


def color_words(color):
    import colorsys
    r,g,b=[int(color[i:i+2],16)/255 for i in (1,3,5)];h,l,s=colorsys.rgb_to_hls(r,g,b)
    if s<.12:return 'near black' if l<.18 else 'soft gray' if l<.8 else 'off white'
    hue=['red','orange','yellow','green','teal','cyan','blue','indigo','violet','purple','magenta','rose'][int(h*12)%12]
    return ('deep ' if l<.3 else 'pale ' if l>.72 else 'muted ')+hue


def image_hint(profile):
    c=profile.colors
    return (f'Presentation art direction: {color_words(c.background)} surroundings ({c.background}), '
            f'{color_words(c.accent)} secondary accents ({c.accent}), restrained saturation, cohesive lighting and generous negative space. '
            'Keep recognizable subjects and natural skin/plant colors; apply the palette to surroundings, lighting and accessories. '
            'No typography, logos, watermark, painted photo frame or caption.')


def contextual_prompt(prompt,profile):
    # Canonical user prompt stays intact; effective generator input is separately recorded.
    hint=image_hint(profile)
    return prompt if prompt.endswith(hint) else prompt+'\n\n'+hint


def policy_at(brief,position):
    if not brief.include_images or brief.image_policy=='off':return 'off'
    return brief.slide_image_policies.get(position,brief.image_policy)


def profile_guidance(profile):
    return {**profile.model_dump(mode='json'),'rules':[
        'Use the supplied semantic color roles and font pair, not a new unrelated palette.',
        'Use clear title/subheading/body/caption hierarchy; keep the approved text verbatim.',
        'Use consistent spacing and safe margins. A photo and a diagram/card structure can coexist.',
        'Ordinary text contrast target 4.5:1; large text 3:1. Rendered checks still apply.',
        'Images should explain subjects, demonstrate concrete examples or establish relevant context; avoid purely decorative repetition.',
    ],'image_direction':image_hint(profile)}


def check_design(deck,profile,image_loader=None):
    from app.canvas import CanvasContext
    canvas=CanvasContext.from_presentation(deck)
    issues=[];overlaps=[]
    for slide in deck.slides:
        from app.alpha_geometry import masks_for,overlap as alpha_overlap
        masks=masks_for(slide,image_loader,canvas)
        readable=[e for e in slide.elements if e.kind in ('text','image')]
        for i,a in enumerate(readable):
            for b in readable[i+1:]:
                if a.kind==b.kind=='image':continue
                dx=min(a.x+a.width,b.x+b.width)-max(a.x,b.x);dy=min(a.y+a.height,b.y+b.height)-max(a.y,b.y)
                image=a if a.kind=='image' else b if b.kind=='image' else None
                other=b if image is a else a
                allowed=image and image.image_media and image.image_media.overlap_policy=='explicit_background' and image.z_index<other.z_index
                visible=alpha_overlap(a,b,masks) if masks else max(0,dx)*max(0,dy)
                if dx>3 and dy>3 and visible>9 and not allowed:overlaps.append({'slide_id':str(slide.id),'elements':[str(a.id),str(b.id)],'kind':'overlap'})
        for el in slide.elements:
            if el.kind!='text' or not el.text.strip():continue
            bg=slide.background or deck.theme.background
            # Topmost authored solid surface behind the text center; gradients are
            # separately reviewed in actual rendered previews, not certified here.
            cx,cy=el.x+el.width/2,el.y+el.height/2
            surfaces=[e for e in slide.elements if e.kind=='shape' and e.container_style!='plain' and e.z_index<el.z_index and e.x<=cx<=e.x+e.width and e.y<=cy<=e.y+e.height]
            if surfaces:bg=max(surfaces,key=lambda e:e.z_index).fill
            ratio=contrast(el.color,bg);minimum=3 if el.font_size>=24 or (el.font_size>=18.67 and el.weight>=600) else 4.5
            if ratio<minimum:issues.append({'slide_id':str(slide.id),'element_id':str(el.id),'kind':'contrast','ratio':round(ratio,2),'minimum':minimum})
    return {'version':'1.0','profile_sha256':profile_hash(profile),'solid_color_issues':issues,'overlaps':overlaps,'gradient_review':'rendered vision when enabled'}
