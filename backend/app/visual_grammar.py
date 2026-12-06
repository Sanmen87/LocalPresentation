"""Compile a closed artistic vocabulary into editable native IR, not model code."""
from __future__ import annotations
from uuid import uuid5,NAMESPACE_URL
from app.schemas import Element,BlockEffects
from app.typography_contracts import TextStyle
from app.composition_layouts import box
from app.typography_layout import prepare as typo_prepare,adapt as typo_adapt

PROCESS=['connected_cards','numbered_steps','horizontal_timeline','vertical_timeline']
COMPARISON=['paired_cards','open_columns','emphasized_alternative']
STATEMENT=['open_statement','icon_statement','accent_panel','editorial_quote','highlighted_phrase']
GROUPS=['plain_groups','numbered_groups','icon_groups','subtle_panels','bento_groups']

def attach_sources(slide,scene,item):
    """Only explicit unique semantic evidence, never cardinality-based pairing."""
    s=slide.model_copy(deep=True)
    if scene['kind']!='process':return s
    links={i:[n for n,node in enumerate(scene['nodes']) if i in node['bullet_indices']] for i in range(len(item.bullets))}
    if not any(len(nodes)==1 for nodes in links.values()):return s
    shared=next((e for e in s.elements if e.kind=='text' and e.role=='body' and not e.group_id and e.text=='\n'.join(item.bullets)),None)
    if shared is None:return s
    replacements=[]
    for i,bullet in enumerate(item.bullets):
        e=shared.model_copy(deep=True);e.text=bullet;e.id=shared.id if i==0 else uuid5(NAMESPACE_URL,f'lps/process/{s.id}/{i}')
        e.group_id='g'+str(links[i][0]) if len(links[i])==1 else None;replacements.append(e)
    position=s.elements.index(shared);s.elements[position:position+1]=replacements
    return s

def allowed(kind):return PROCESS if kind=='process' else COMPARISON if kind=='comparison' else GROUPS if kind=='cards' else STATEMENT

def resolve(slide,spec,art):
    requested=spec.grammar.representation
    if requested=='auto':requested=art.process if slide.semantic_kind=='process' else art.comparison if slide.semantic_kind=='comparison' else art.groups if slide.semantic_kind=='cards' else art.statement
    if requested not in allowed(slide.semantic_kind):raise ValueError('Visual grammar does not match semantic structure')
    if requested=='emphasized_alternative' and not spec.emphasis_quote:raise ValueError('An emphasized alternative requires an explicit approved quote')
    if spec.grammar.icons and spec.grammar.icon_purpose=='none':raise ValueError('Semantic icons require an explicit purpose')
    if art.iconography_style=='none' or not spec.grammar.icons:
        requested={'icon_statement':'open_statement','icon_groups':'plain_groups'}.get(requested,requested)
    return requested

def normalize_roles(slide,spec):
    """Equivalent comparison peers get roles before physical font binding."""
    s=slide.model_copy(deep=True)
    if s.semantic_kind=='comparison' and spec.grammar.representation!='emphasized_alternative':
        bodies=[e for e in s.elements if e.kind=='text' and e.group_id and e.text_style and e.text_style.role!='card_title']
        role='body' if any(len(e.text)>90 for e in bodies) else 'body_large'
        for e in s.elements:
            if e.kind!='text' or not e.text_style:continue
            if e in bodies:e.text_style=e.text_style.model_copy(update={'role':role,'dominant':False});e.weight=400
            elif e.group_id:e.text_style=e.text_style.model_copy(update={'role':'card_title','dominant':False});e.weight=700
    return s

def augment(slide,spec,art,design=None):
    s=normalize_roles(slide,spec);rep=resolve(s,spec,art)
    if rep=='accent_panel' and not any(e.shape_purpose=='semantic_container' for e in s.elements):
        bodies=[e for e in s.elements if e.kind=='text' and e.role=='body' and not e.group_id]
        if bodies and design:
            group='art-statement'
            for e in bodies:e.group_id=group
            s.elements.append(Element(id=uuid5(NAMESPACE_URL,f'lps/art1/{s.id}/statement-panel'),kind='shape',role='decoration',group_id=group,shape_purpose='semantic_container',x=64,y=240,width=1152,height=220,fill=design.colors.surface,z_index=max(0,min(e.z_index for e in bodies)-1)))
    groups=list(dict.fromkeys(e.group_id for e in s.elements if e.group_id and e.kind=='text'))
    markers=rep in ('numbered_steps','horizontal_timeline','vertical_timeline','numbered_groups')
    icons=spec.grammar.icons if art.iconography_style!='none' else []
    targets=groups if groups else [None] if rep in ('icon_statement','editorial_quote') else []
    if rep=='icon_statement' and not icons:targets=[] # no arbitrary decorative icon
    for i,group in enumerate(targets):
        icon=('step-'+str(i+1)) if markers else icons[i] if i<len(icons) else 'quote' if rep=='editorial_quote' else None
        if not icon:continue
        identity=uuid5(NAMESPACE_URL,f'lps/art1/{s.id}/{group}/{icon}')
        if any(e.id==identity for e in s.elements):continue
        s.elements.append(Element(id=identity,kind='icon',role='decoration',group_id=group,x=64,y=200,width=28,height=28,icon_id=icon,icon_badge=rep in ('horizontal_timeline','vertical_timeline'),color='#000000',stroke_width=2,z_index=5,alt=spec.grammar.icon_purpose if icons else 'Step number' if markers else 'Quotation'))
    if len(s.elements)>30:raise ValueError('Art grammar exceeds the existing 30-element budget; choose a grammar with fewer icons')
    return s,rep

class Compiler:
    def __init__(self,art,representation):self.art=art;self.rep=representation

    def candidates(self,slide,spec):
        from app.composition import candidate_specs
        variants=candidate_specs(slide,spec);choices=[spec]
        if not any(e.kind=='image' for e in slide.elements):
            for family in self.art.composition_preferences:
                choices.append(spec.model_copy(update={'layout_family':family,'media_placement':'none','alignment':'left'}))
        choices.extend(variants);seen=set();result=[]
        for choice in choices:
            key=choice.model_dump_json()
            if key not in seen:seen.add(key);result.append(choice)
            if len(result)==6:break
        return result

    def prepare(self,slide,spec,design,policy):
        from app.design_system import contrast
        # Grammar changes presentation; composition still owns media and columns.
        s,plan=typo_prepare(slide,spec,design,policy)
        plan['gap']={'compact':16,'balanced':24,'generous':32}[self.art.whitespace]
        plan['top']={'compact':188,'balanced':204,'airy':228}[self.art.visual_density]
        if s.semantic_kind=='process' and any(sum(e.kind=='text' and e.group_id==g['id'] for e in s.elements)>1 for g in plan['groups']):plan['process_cap']=320
        if self.rep=='vertical_timeline':
            plan['process']=False
            plan['measured_rows']=True
            plan['fixed_group_widths']=True
            compact=spec.content_density=='compact' or self.art.visual_density=='compact'
            if compact:plan['gap']=min(plan['gap'],16)
            for i,g in enumerate(plan['groups']):g.update(x=plan['x'],y=204+i*100,width=plan['width'],padding=12 if compact else 16)
        if self.rep in ('numbered_steps','horizontal_timeline'):
            for g in plan['groups']:g['padding']=40
        for g in plan['groups']:
            if self.rep!='vertical_timeline' and any(e.kind=='icon' and e.group_id==g['id'] for e in s.elements):g['padding']=max(40,g['padding'])
        for e in s.elements:
            if e.kind=='text' and (len(e.text)>65 or e.role=='body' and len(e.text)>40):e.text_align='left'
            if e.kind=='shape':
                semantic=e.shape_purpose in ('semantic_container','diagram_node','background_panel')
                e.radius={'square':0,'rounded':12,'soft':24}[self.art.geometry] if semantic else 0
                if not semantic:
                    if e.shape_purpose=='decoration':e.container_style='plain';e.effects=None
                    continue
                painted=self.rep in ('connected_cards','paired_cards','accent_panel','subtle_panels','bento_groups','emphasized_alternative')
                if self.rep=='emphasized_alternative':painted=any(t.group_id==e.group_id and t.kind=='text' and spec.emphasis_quote in t.text for t in s.elements)
                e.container_style='panel' if painted else 'plain'
                e.effects=BlockEffects(frame='line',border_width=1,border_color=design.colors.accent) if painted and self.art.border_usage!='none' else None
            if e.kind=='icon':
                e.color=design.colors.accent if min(contrast(design.colors.accent,c) for c in (slide.background or design.colors.background,design.colors.surface))>=3 else design.colors.foreground
                e.stroke_width=2
        # Width probes must see final padding, including semantic icons.
        for g in plan['groups']:
            for e in s.elements:
                if e.kind=='text' and e.group_id==g['id']:e.width=max(1,g['width']-2*g['padding'])
        return s,plan

    def adapt(self,slide,plan,probes,policy):
        s=typo_adapt(slide,plan,probes,policy)
        if s.semantic_kind=='comparison' and self.rep!='emphasized_alternative':
            peers={}
            for e in s.elements:
                if e.kind=='text' and e.group_id:peers.setdefault(e.text_style.role,[]).append(e)
            for members in peers.values():
                sizes=set.intersection(*[{v['size'] for v in probes[str(e.id)]['variants']} for e in members])
                possible=[v for v in sizes if v<=min(e.font_size for e in members)]
                if not possible:continue
                size=max(possible)
                for e in members:
                    v=next(v for v in probes[str(e.id)]['variants'] if v['size']==size)
                    e.font_size=size;e.height=round(v['height']+2,3)
        for e in s.elements:
            if e.kind!='icon':continue
            panel=next((p for p in s.elements if p.group_id==e.group_id and p.shape_purpose in ('semantic_container','diagram_node')),None) if e.group_id else None
            if panel:box(e,(max(8,panel.x-36) if self.rep=='vertical_timeline' else panel.x+8,panel.y+12,26,26))
            else:
                focus=next((t for t in s.elements if t.kind=='text' and t.text_style and t.text_style.dominant),next(t for t in s.elements if t.role=='title'))
                # Place in the safe margin rather than over approved text.
                box(e,(max(8,focus.x-44),focus.y,28,28))
        return s

    def score(self,slide):
        icons=[e for e in slide.elements if e.kind=='icon'];panels=[e for e in slide.elements if e.shape_purpose in ('semantic_container','diagram_node')]
        painted=sum(e.container_style!='plain' for e in panels)
        appropriate=int(self.rep in allowed(slide.semantic_kind));consistency=int(len({(e.stroke_width,e.color) for e in icons})<=1)
        peers=[e.font_size for e in slide.elements if e.kind=='text' and e.group_id and e.text_style and e.text_style.role in ('body','body_large')]
        parity=1 if slide.semantic_kind!='comparison' or self.rep=='emphasized_alternative' or len(set(peers))<=1 else 0
        restraint=1 if self.art.card_usage!='none' or painted==0 else .5
        if self.rep in self.art.avoid_grammars:restraint=0;appropriate=.5
        profile_fit=int(slide.composition.layout_family in self.art.composition_preferences)
        return dict(score=100*(.25*profile_fit+.25*appropriate+.2*parity+.15*consistency+.15*restraint),profile_fit=profile_fit,semantic_fit=appropriate,peer_parity=parity,icon_consistency=consistency,restraint=restraint,representation=self.rep,icons=len(icons),painted_panels=painted)
