"""Experimental slot algebra over Declarative v1. Never registered as a default."""
from __future__ import annotations

import re
from dataclasses import replace
from typing import Literal, get_args
from app.canvas import CanvasContext
from app.composition_context import build_context, ModelSnapshot
from app.composition_qa import overlap
from app.creative_graphics import Motif, drawing, TAGS
from app.declarative_compiler import compile_plan, binding_violations, canvas_kind
from app.declarative_contracts import GenerativeLayoutPlan, PlanData, VisualGroup
from app.declarative_plans import node
from app.declarative_strategy import DeclarativeStrategy
from app.measured_composition import compose
from app.page_composition import page_policy
from app.preservation import violations, raster_violations
from app.schemas import Presentation

VERSION = 'creative.v1'
Topology = Literal['poster','margin','band','axis','columns','steps','ledger','satellites','stack','gallery','circuit','hub']
Treatment = Literal['quiet','display','contrast']
COMPONENTS = {
    'poster':'statement or media beside copy',
    'margin':'graphic leading edge and editorial copy',
    'band':'headline, full strip, caption',
    'axis':'two offset reading fields framing a central graphic',
    'columns':'equal grouped comparison or horizontal process',
    'steps':'offset group track preserving reading order',
    'ledger':'vertical comparison or process with margin notes',
    'satellites':'categories around a shared center without inferred edges',
    'circuit':'closed directed four-node feedback loop',
    'hub':'central routing node with two to four connected peers',
    'gallery':'one mirrored graphic per category above aligned labels',
    'stack':'grouped horizontal sections below title and strip',
}


class Intent(PlanData):
    topology: Topology
    motif: Motif
    treatment: Treatment
    density: Literal[3,6,9] = 6


def percentage(slide):
    title = next(e.text for e in slide.elements if e.kind=='text' and e.role=='title')
    match = re.fullmatch(r'(100|[1-9]?[0-9])\s*%', title)
    return int(match[1])/100 if match else None


def facts(slide):
    groups = list(dict.fromkeys(e.group_id for e in slide.elements if e.group_id))
    loose = [e for e in slide.elements if e.kind=='text' and e.role=='body' and not e.group_id]
    images = [e for e in slide.elements if e.kind=='image']
    return groups, loose, images


def graph_order(slide, groups):
    """Recognize only proven connectivity. Do not infer edges from label order."""
    nodes = {e.id:e.group_id for e in slide.elements if e.shape_purpose=='diagram_node'}
    links = [(nodes.get(e.connector_from),nodes.get(e.connector_to))
             for e in slide.elements if e.kind=='connector']
    n = len(groups)
    if not links or len(nodes)!=n or set(nodes.values())!=set(groups):
        return None, []
    if any(not a or not b or a==b for a,b in links):
        return None, []
    if n==4 and len(links)==4:
        successor = dict(links)
        order = [groups[0]]
        for _ in range(3):
            order.append(successor.get(order[-1]))
        if set(order)==set(groups) and successor.get(order[-1])==order[0]:
            return 'circuit', order
    if 3<=n<=5 and len(links)==n-1:
        for center in groups:
            if not (all(a==center for a,b in links) or all(b==center for a,b in links)):
                continue
            leaves = [g for g in groups if g!=center]
            neighbors = {b if a==center else a for a,b in links if center in (a,b)}
            if neighbors==set(leaves):
                return 'hub',[center,*leaves]
    return None, []


def resolve(slide, canvas, *, expanded=False, recent=()):
    groups, loose, images = facts(slide)
    if (images and groups) or len(images)>1 or len(groups)>6:
        raise ValueError('This slot grammar cannot preserve the supplied structure')
    choices = list(get_args(Topology)[:4])
    if images:
        choices.remove('axis')
    if groups:
        choices = ['ledger','stack','columns','steps'] if canvas.portrait else ['columns','steps','ledger','stack']
        if not loose and not any(e.kind=='connector' for e in slide.elements) and 2 <= len(groups) <= 4:
            choices.insert(1,'satellites')
            choices.append('gallery')
        if len(groups)>4 or canvas.portrait and len(groups)>2:
            choices = [c for c in choices if c not in ('columns','steps')]
    graph, _ = graph_order(slide,groups)
    if graph:
        choices = [graph]
    motifs = list(get_args(Motif))
    if percentage(slide) is None or images or groups:
        motifs.remove('gauge')
    else:
        # Abstract bars/spokes next to quantitative copy read as fabricated data.
        motifs = ['none','gauge','fold','vault']
    text = ' '.join(e.text for e in slide.elements).lower()
    words = {'gauge':('%',), 'signal':('поток','сигнал','flow'), 'strata':('архитект','сло','layer'),
             'iris':('взгляд','наблюд','оптик'), 'weave':('интегр','связ','connect'),
             'vault':('город','простран','проект'), 'eclipse':('сравн','различ','или'),
             'lattice':('сеть','данн','структур'), 'pulse':('ритм','звук')}
    def rank(m):
        return 2*sum(w in text for w in words.get(m,())) - (m in recent)
    motifs.sort(key=rank, reverse=True)
    if not expanded:
        choices = choices[:3]
        motifs = ['none'] + [m for m in motifs if m!='none'][:3]
    return dict(topology={c:COMPONENTS[c] for c in choices}, motif={m:TAGS[m] for m in motifs})


def inset(rect, dx, dy, width, height):
    x,y,w,h = rect
    return x+w*dx,y+h*dy,w*width,h*height


def arrange(intent, slide, canvas):
    """Emit disjoint normalized slots. Shared fields may underlay media only."""
    groups, loose, images = facts(slide)
    t = intent.topology
    allowed = resolve(slide,canvas,expanded=True)
    if t not in allowed['topology'] or intent.motif not in allowed['motif']:
        raise ValueError('Ineligible topology or unsupported numeric source')
    nodes = []
    def put(key, binding, frame, **kw):
        nodes.append(node(key,binding,*frame,anchor='center',**kw))
    def group(i, frame):
        pad = min(17, frame[2]*canvas.available[2]*.08, frame[3]*canvas.available[3]*.1)
        put('unit-'+str(i),'group',frame,ref=groups[i],padding=pad,gap=6,
            treatment='plain' if intent.treatment=='quiet' or t=='satellites' else 'panel')
    n = len(groups)
    portrait = canvas.portrait
    if t in ('circuit','hub'):
        graph,order = graph_order(slide,groups)
        if graph!=t:
            raise ValueError('Requested graph has no source evidence')
        title = (0,0,1,.19)
        if portrait or intent.treatment=='quiet':
            # Explanatory band above a graph, sharing a baseline with its illustration.
            art,copy = (0,.20,.245,.18),(.28,.2,.72,.18)
            field = (0,.42,1,.50)
        else:
            art,copy = (0,.23,.26,.38),(0,.64,.27,.25)
            field = (.32,.23,.68,.67)
        groups = order
        if graph=='circuit':
            for i,(x,y) in enumerate(((0,0),(.58,0),(.58,.65),(0,.65))):
                group(i,inset(field,x,y,.42,.35))
        else:
            group(0,inset(field,.34,.37,.32,.26))
            for i,(x,y) in enumerate(((0,.37),(.71,.37),(.355,0),(.355,.74))[:n-1]):
                group(i+1,inset(field,x,y,.29,.26))
    elif t=='gallery':
        title, art, copy = (0,0,1,.21), (0,.25,1,.32), None
        for i in range(n):
            group(i,((i+.025)/n,.60,.95/n,.32))
    elif not n:
        if t=='axis':
            title,art,copy = (0,0,.79,.27),(.02,.30,.96,.35),(.26,.68,.74,.24)
        elif t=='band':
            title,art,copy = (0,0,1,.25),(0,.28,1,.42),(0,.73,1,.20)
        elif portrait:
            top = t=='margin'
            title,art,copy = ((0,.5,1,.19),(0,0,1,.47),(0,.7,.95,.23)) if top else (
                (0,.01,1,.2),(0,.46,1,.46),(0,.23,.95,.2))
        else:
            left = t=='margin'
            x = .52 if left else 0
            title,art,copy = (x,.03,.48,.44),(0 if left else .52,.02,.48,.89),(x,.49,.48,.4)
        if images:
            put('media','image',art,layer=3)
    elif t=='satellites':
        title, art, copy = (0,0,1,.21),(.355,.33,.29,.48),None
        for i in range(n):
            col, row = i%2,i//2
            single = n==2 or n==3 and col==1
            group(i,(col*.675,.36 if single else .235+.35*row,.325,.40 if single else .33))
    elif t=='ledger':
        title,art,copy = (0,0,1,.19),(0,.24,.31,.32 if loose else .65),(0,.58,.32,.35)
        for i in range(n):
            group(i,inset((.355,.22,.645,.71),0,i/n,1,.87/n))
    elif t=='stack':
        title,art,copy = (0,0,1,.17),(0,.185,1,.12),(0,.32,1,.16)
        start = .5 if loose else .325
        for i in range(n):
            group(i,inset((0,start,1,.94-start),0,i/n,1,.85/n))
    else:
        title,art,copy = (0,0,.68,.27),(.71,0,.29,.27),(0,.29,1,.2)
        start = .51 if loose else .32
        track = (0,start,1,.92-start)
        for i in range(n):
            offset = .30*i/max(1,n-1) if t=='steps' else 0
            group(i,inset(track,i/n,offset,.89/n if slide.semantic_kind=='process' else .95/n,
                          .69 if t=='steps' else 1))
    put('headline','title',title,priority=5)
    if loose:
        put('copy','loose',copy,gap=8)
    put('folio','footer',(0,.955,.16,.042),gap=0)
    _,_,w,h = canvas.available
    if intent.motif not in ('signal','weave','pulse','lattice','none'):
        side = min(w*art[2],h*art[3])
        art = (art[0]+(art[2]-side/w)/2,art[1]+(art[3]-side/h)/2,side/w,side/h)
    layers = drawing(intent.motif,intent.density,t=='margin' and intent.motif!='gauge',percentage(slide))
    if t=='gallery':
        layers = []
        side = min(.8*w/n,h*.32)
        for i in range(n):
            frame = ((i+.5)/n-side/(2*w),.41-side/(2*h),side/w,side/h)
            for layer in drawing(intent.motif,max(3,intent.density-i),bool(i%2)):
                put('ink-'+str(len(layers)),'decoration',frame,treatment='surface',layer=0)
                layers.append(layer)
    else:
        for j in range(len(layers)):
            put('ink-'+str(j),'decoration',art,treatment='surface',layer=0)
    plan = GenerativeLayoutPlan(id='creative-'+t,intent=COMPONENTS[t],
        eligible_canvas=tuple(canvas_kind(canvas)),component_ids=(t,intent.motif),
        visual_groups=(VisualGroup(id='page',purpose='visual',children=tuple(n.id for n in nodes)),),
        nodes=tuple(nodes))
    return plan,layers


class CreativeStrategy(DeclarativeStrategy):
    name = 'creative'
    version = VERSION

    def __init__(self, compiled, plan, intent):
        super().__init__(compiled,plan)
        self.intent = intent

    def propose(self, context):
        # The unmeasured compiler draft is not an alternative to an accepted original.
        return super().propose(context)[1:]

    def normalize_context(self, context):
        policy = page_policy(context.canvas,context.typography.copy().profile)
        size = min(context.canvas.available[2:])
        scale = .26 if percentage(self.compiled.slide) is not None else .135
        if self.intent.treatment=='quiet':
            scale = .078
        for key in ('cover_title','display'):
            r = policy.roles[key]
            target = min(190,max(r.minimum,round(size*scale)))
            r.maximum = max(target,r.maximum)
            r.preferred = target
            r.line_height = 1.07
        r = policy.roles['card_title']
        r.maximum = r.preferred = min(42,max(24,round(size*.06)))
        r = policy.roles['body']
        r.preferred = max(r.minimum, min(30, round(size*.029 if context.canvas.physical else size*.044)))
        r.maximum = max(r.maximum,r.preferred)
        r.line_height = 1.28
        return replace(context,typography=ModelSnapshot.of(policy))

    def adapt(self, context, candidate, runtime, probes):
        # Independently fit each node; no global title penalty for dense footnotes.
        custom = dict(probes)
        for slot in runtime['nodes']:
            keys = [k for k,v in runtime['text_nodes'].items() if v==slot['id']]
            if not keys:
                continue
            available = slot['rect'][3]-slot['gap']*(len(keys)-1)
            if slot['binding']=='group':
                available -= 2*slot['padding']
            options = {}
            for key in keys:
                e = next(e for e in candidate.elements if str(e.id)==key)
                vals = sorted(probes[key]['variants'],key=lambda x:-x['size'])
                if e.protection and e.protection.style:
                    vals = [v for v in vals if v['size']==e.font_size]
                if e.role=='title' or (e.text_style and e.text_style.role=='card_title'):
                    # A short heading may wrap between words, never into more lines than words.
                    vals = [v for v in vals if v['line_count'] <= len(e.text.split())]
                if not vals:
                    raise ValueError('No legible heading or protected probe')
                options[key] = vals
            for level in range(6):
                best = {k:v[min(level,len(v)-1)] for k,v in options.items()}
                if sum(item['height']+2 for item in best.values()) <= available+.01:
                    for k,v in best.items():
                        custom[k] = dict(probes[k],variants=[v])
                    break
            else:
                raise ValueError('Creative slot cannot fit: '+slot['id'])
        return super().adapt(context,candidate,runtime,custom)


def render_intent(deck, intent, images=None, fonts=None, position=0, *, direction=None):
    source = deck.slides[position]
    canvas = CanvasContext.from_presentation(deck)
    if canvas.legacy:
        raise ValueError('Explicit CanvasSpec required')
    plan,layers = direction.arrange(intent,source,canvas) if direction else arrange(intent,source,canvas)
    compiled = compile_plan(deck,source,plan)
    originals = {e.id:e for e in source.elements}
    for e in compiled.slide.elements:
        original = originals.get(e.id)
        if original and original.protection and original.protection.style:
            e.container_style = original.container_style
    by_node = {compiled.runtime['element_nodes'].get(str(e.id)):e for e in compiled.slide.elements}
    for j,(token,width,vector) in enumerate(layers):
        e = by_node['ink-'+str(j)]
        e.vector,e.fill,e.stroke_width = vector,getattr(deck.theme,token),width
        e.alt = f'{intent.motif} / {j+1}'
    for e in compiled.slide.elements:
        if e.kind=='text' and not (e.protection and e.protection.style):
            if intent.treatment=='contrast' and e.role=='title':
                e.color = deck.theme.accent
            if (intent.topology in ('band','satellites','stack','gallery') or e.group_id and source.semantic_kind=='process') and e.role!='footer':
                e.text_align = 'center'
    if direction:
        direction.paint(compiled.slide)
    compiled.deck.schema_version = '1.20'
    draft = Presentation.model_validate_json(compiled.deck.model_dump_json())
    context = build_context(draft,draft.slides[position],policy=page_policy(canvas),
                            image_loader=images,font_loader=fonts,position=position)
    strategy = direction.strategy(compiled,plan,intent) if direction else CreativeStrategy(compiled,plan,intent)
    selected,report = compose(context,strategy)
    # Compare against pre-compile IDs as well as the compiled draft checked in core.
    old = {e.id for e in source.elements}
    filtered = selected.model_copy(update={'elements':[e for e in selected.elements if e.id in old]})
    errors = violations(source,filtered)+binding_violations(source,selected)+raster_violations(selected,images)
    for vector in (e for e in selected.elements if e.vector):
        for other in selected.elements:
            if other.kind in ('text','icon') and overlap(vector,other)>0:
                errors.append('graphic crosses protected reading space')
            if other.kind=='image' and overlap(vector,other) and other.z_index<=vector.z_index:
                errors.append('graphic obscures media')
    if errors:
        raise ValueError(str(errors))
    draft.slides[position] = selected
    report.update(intent=intent.model_dump(),creative_draft_sha256=context.source.sha256)
    return Presentation.model_validate_json(draft.model_dump_json()),report
