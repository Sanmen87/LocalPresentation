"""Compile an approved outline into measured native IR. Never edits an existing slide."""
from app.adaptive_layout import Direction, number_groups
from app.adaptive_director import is_table
from app.canvas import CanvasContext, CanvasSpec
from app.composition_context import canonical
from app.creative_toolkit import Intent, render_intent
from app.declarative_compiler import frame_rect
from app.page_seed import seed
from app.rich_components import eligible_components
from app.schemas import BlockEffects, Presentation
from app.themes import selected_spec


def intent_of(choice,system):
    return Intent(topology=choice.layout,motif=choice.motif,density=system.density,
                  treatment='display' if choice.treatment=='panel' else 'quiet')


def media_plan(direction,slide,canvas):
    system=direction.system
    art=system.art
    from uuid import uuid5
    from app.schemas import ImageMedia
    placement=direction.recipe.placement
    image=next(e for e in slide.elements if e.kind=='image')
    if placement in ('scene','collage'):
        extra=image.model_copy(deep=True,update={'id':uuid5(image.id,'detail')})
        slide.elements.append(extra)
    plan,_=direction.arrange(intent_of(direction.choice,system),slide,canvas)
    slots={n.id:frame_rect(n,canvas) for n in plan.nodes}
    x,y,w,h=slots['media']
    alpha=placement in ('layered','transparent','integrated')
    if placement in ('bleed','scene'):
        image.image_media=ImageMedia(kind='background',overlap_policy='explicit_background')
    elif alpha:
        image.image_media=ImageMedia(kind='isolated_object',purpose='transparent_cutout')
    image.object_fit='contain' if alpha else 'cover'
    palette=direction.spec.tokens.colors
    if placement=='framed':
        image.effects=BlockEffects(frame=art.frame,frame_color=palette.surface,border_color=palette.accent)
    inward='right' if x+w/2 < canvas.width*.45 else 'left' if x+w/2>canvas.width*.55 else 'top'
    source=image.image_prompt
    focus=art.focus
    if placement in ('scene','bleed'):
        left=direction.choice.layout=='margin'
        focus=.25 if left else .75
        inward='right' if left else 'left'
    style=(f'{art.medium}. {art.angle}, {art.lighting}, {art.texture}. '
           f'{art.saturation} colors, {art.temperature} light, {palette.background}, {palette.accent}, {palette.foreground}. ')
    # Do not let a singular framing instruction contradict an explicit plural count.
    import re
    count=re.match(r'(?i)^(two|three|four|2|3|4)\s+',source)
    subject=f'Group of exactly {count[1].lower()} distinct subjects together side by side, all visible,' if count else 'Main subject'
    framing=(f'{subject} centered {focus:.0%} across, filling {art.scale:.0%} of the height, facing {inward}. '
             f'Soft distant colors along the {inward} edge. ')
    backdrop=f'Single continuous scene filling the entire picture from edge to edge. {art.environment} tones. Pure scenery and subjects only.'
    cutout='Isolated cutout, transparent background. Complete silhouette surrounded by clear space.'
    prompt=f'{source} {style}{framing}'+(cutout if alpha else backdrop)
    if placement=='scene':
        prompt=f'Empty environmental setting for {source} {style}{backdrop}'
    detail=None
    if placement in ('scene','collage'):
        detail=f'{source} {style}'+(cutout if placement=='scene' else 'Close-up detail, alternate camera angle. '+backdrop)
        extra.image_prompt=detail if len(detail)<=2000 else source
        if placement=='scene':
            extra.image_media=ImageMedia(kind='isolated_object',purpose='transparent_cutout')
        else:
            extra.object_fit='cover'
    if len(prompt)<=2000:
        image.image_prompt=prompt
    return dict(source=source,prompt=prompt,negative=art.avoid,detail=detail,applied=image.image_prompt==prompt,slots=slots,aspect=w/h,
                alpha_requested=alpha,placement=placement,object_fit=image.object_fit)


def prepare(project_id,brief,outline,spec,choices,provider='manual',model='native',stamp=None):
    spec=selected_spec(spec,brief)
    canvas=brief.canvas or CanvasSpec(width=1280,height=720,preset='16:9',raster_dpi=96)
    ctx=CanvasContext.resolve(canvas)
    if ctx.physical or ctx.width<=ctx.height:
        raise ValueError('Professional v1 поддерживает только горизонтальные слайды в px')
    scenes=[]
    for item,d in zip(outline.slides,choices,strict=True):
        kind={'groups':'cards','comparison':'comparison','process':'process'}.get(d.role,'text')
        labels=item.bullets
        if d.role=='groups' and is_table(item):
            labels=[part for b in item.bullets for part in (b[:b.index('|')+1],b[b.index('|')+1:])]
        nodes=[] if kind=='text' else [dict(label=b,bullet_indices=[]) for b in labels]
        edges=[dict(source=j,target=j+1) for j in range(len(nodes)-1)] if kind=='process' else []
        scenes.append(dict(kind=kind,illustration=d.role=='media',nodes=nodes,edges=edges))
    deck=seed(project_id,brief.model_copy(update={'canvas':canvas}),outline,provider,model,theme=spec.theme,
              scenes=scenes,created_at=stamp)
    deck.schema_version='1.20'
    deck.generation.update(template_id=str(brief.template_id),professional=spec.professional.key,
                           professional_version=spec.professional.version)
    t=spec.tokens.typography
    plans=[]
    for i,(slide,d) in enumerate(zip(deck.slides,choices)):
        if d.role=='process':
            slide.elements=[e for e in slide.elements if not (e.kind=='text' and e.role=='body' and not e.group_id)]
        if d.role=='groups' and is_table(outline.slides[i]):
            for e in slide.elements:
                if e.group_id:
                    e.group_id='cell'+e.group_id[1:]
        number_groups(slide,d)
        for e in slide.elements:
            if e.kind=='text':
                e.font_family=t.heading_font if e.role in ('title','eyebrow') else t.body_font
        direction=Direction(spec,d,brief.typography_scale)
        media=media_plan(direction,slide,ctx) if d.role=='media' else None
        components=eligible_components(slide,ctx,i,len(choices))
        expected={'comparison':'rich-comparison.v1','process':'rich-process.v1','groups':'adaptive-bento.v1',
                  'media':'image-and-caption.v1'}.get(d.role,'hero-statement.v1')
        if not any(c.id==expected for c in components):
            raise ValueError(f'No eligible Rich component for {d.role}')
        plans.append(dict(choice=d.model_dump(),media=media,components=[c.id for c in components]))
    return Presentation.model_validate_json(deck.model_dump_json()),spec,plans


def bind(deck,spec,brief,registry=None,frozen=None):
    """Preview fonts live only in process. Production uses the project registry."""
    import base64
    from uuid import UUID
    from app.typography_fonts import normalized_local,local_face,describe,coverage,valid_weight
    from app.page_composition import page_policy
    t=spec.tokens.typography
    policy=page_policy(CanvasContext.from_presentation(deck))
    for name,rule in policy.roles.items():
        rule.preferred_weight=t.heading_weight if name in ('display','cover_title','slide_title','card_title','metric') else t.body_weight
    if registry:
        selection=brief.model_copy(update=dict(heading_font=t.heading_font,body_font=t.body_font))
        return registry.bind(deck,policy,selection,frozen)
    faces={}
    for slide in deck.slides:
        for e in slide.elements:
            if e.kind!='text':
                continue
            wanted=policy.roles[e.text_style.role].preferred_weight
            family=t.heading_font if e.text_style.role in ('cover_title','slide_title','card_title') else t.body_font
            data,_=normalized_local(str(local_face(family,wanted)))
            meta=describe(data)
            coverage(meta,e.text)
            e.font_family=None
            e.font_asset_id=UUID(meta['sha256'][:32])
            e.weight=valid_weight(meta,wanted)
            faces[str(e.font_asset_id)]='data:font/woff2;base64,'+base64.b64encode(data).decode('ascii')
    return lambda key: faces[str(key)]


def page(deck,spec,brief,outline,i,choice,images=None,fonts=None):
    attempts=[choice]
    table=choice.role=='groups' and is_table(outline.slides[i])
    if choice.role!='media' and not table:
        groups=choice.role in ('process','comparison','groups')
        for layout in (('ledger','columns') if groups else ('poster',)):
            alt=choice.model_copy(update=dict(layout=layout,motif='none',treatment='open'))
            if alt not in attempts:
                attempts.append(alt)
    errors=[]
    for d in attempts:
        try:
            result,report=render_intent(deck,intent_of(d,spec.professional),images,fonts,position=i,
                                        direction=Direction(spec,d,brief.typography_scale))
            slide=result.slides[i]
            item=outline.slides[i]
            texts=[e.text for e in slide.elements if e.kind=='text' and e.role in ('title','body')]
            if table:
                texts=[texts[0]]+[a+b for a,b in zip(texts[1::2],texts[2::2],strict=True)]
            if texts!=[item.title,*item.bullets] or slide.notes!=item.notes:
                raise ValueError('Approved text mismatch')
            report.update(actual=d.model_dump(),fallback=errors)
            return slide,report
        except ValueError as exc:
            errors.append(str(exc)[:400])
    raise ValueError(f'Professional, слайд {i+1}: {errors}')


def finish(deck,slides,reports):
    deck=deck.model_copy(update={'slides':list(slides)})
    deck.generation['professional_decisions']=canonical([r['actual'] for r in reports])
    return Presentation.model_validate_json(deck.model_dump_json())
