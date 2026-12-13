"""Resolve one style into existing Creative, Rich and measured Declarative operators."""
from dataclasses import dataclass,replace
from functools import lru_cache
from uuid import uuid5

from app.adaptive_director import Decision
from app.composition_context import ModelSnapshot
from app.creative_toolkit import CreativeStrategy
from app.declarative_contracts import GenerativeLayoutPlan,RelativeFrame
from app.declarative_plans import node
from app.page_composition import page_policy
from app.schemas import TemplateSpec,Element


@lru_cache(maxsize=12)
def advances(font_uri):
    # Chromium overflow-wrap can split a long word and still report only two lines.
    import base64
    from io import BytesIO
    from fontTools.ttLib import TTFont
    with TTFont(BytesIO(base64.b64decode(font_uri.partition(',')[2]))) as face:
        mapping=face.getBestCmap()
        metrics=face['hmtx']
        return {chr(code):metrics[glyph][0]/face['head'].unitsPerEm for code,glyph in mapping.items()}


class MeasuredStyle(CreativeStrategy):
    version='professional.v1'

    def adapt(self,context,candidate,runtime,probes):
        probes=dict(probes)
        for e in candidate.elements:
            if e.role!='title' or e.kind!='text' or not e.font_asset_id:
                continue
            widths=advances(context.resources.font_loader(str(e.font_asset_id)))
            width=max((sum(widths.get(c,0) for c in word) for word in e.text.split()),default=0)
            key=str(e.id)
            variants=[v for v in probes[key]['variants'] if v['size']*width<=e.width+.1]
            if variants:
                probes[key]=dict(probes[key],variants=variants)
        slide=super().adapt(context,candidate,runtime,probes)
        # Declarative restores all decoration layers to zero during text fitting.
        # The opaque reading panel must still cover the explicit photo background.
        if self.direction.recipe.placement in ('bleed','scene'):
            for e in slide.elements:
                if e.shape_purpose=='background_panel':
                    e.z_index=1
        return slide

    def normalize_context(self,context):
        return replace(context,typography=ModelSnapshot.of(self.direction.policy(context.canvas)))


@dataclass(frozen=True)
class Direction:
    spec: TemplateSpec
    choice: Decision
    scale: float

    @property
    def system(self):
        return self.spec.professional

    @property
    def recipe(self):
        return self.system.recipe(self.choice.role)

    def strategy(self,compiled,plan,intent):
        strategy=MeasuredStyle(compiled,plan,intent)
        strategy.direction=self
        return strategy

    def policy(self,canvas):
        policy=page_policy(canvas)
        t=self.spec.tokens.typography
        factor=min(canvas.available[2:])/640*self.scale
        hero=self.choice.role in ('cover','closing','section')
        title=t.display*self.system.hero if hero else t.title
        if self.choice.role=='metric':
            title=t.display*self.system.metric
        for key,px in dict(display=title,cover_title=title,card_title=t.body*1.1,body=t.body,
                           footer=t.caption,eyebrow=t.title*.85).items():
            rule=policy.roles[key]
            rule.preferred=min(185,max(rule.minimum,round(px*factor)))
            rule.maximum=max(rule.maximum,rule.preferred)
            rule.line_height=t.heading_line_height if key in ('display','cover_title','eyebrow') else t.body_line_height
        return policy

    def arrange(self,intent,slide,canvas):
        from app.creative_toolkit import arrange
        primary=slide
        if self.recipe.placement in ('collage','scene'):
            photos=[e for e in slide.elements if e.kind=='image']
            if len(photos)!=2:
                raise ValueError('Expected exactly two authored media slots')
            primary=slide.model_copy(update={'elements':[e for e in slide.elements if e.id!=photos[1].id]})
        plan,layers=arrange(intent,primary,canvas)
        return self.refine(plan,layers,canvas,slide)

    def refine(self,plan,layers,canvas,slide):
        d,r=self.choice,self.recipe
        nodes=[]
        group_count=sum(n.binding=='group' for n in plan.nodes)
        full=not group_count and d.role!='media' and not layers
        spacing=self.spec.tokens.spacing
        for n in plan.nodes:
            f=n.frame
            rect=(f.x,f.y,f.width,f.height)
            def put(**changes):
                return n.model_copy(update=dict(frame=RelativeFrame(**dict(zip(('x','y','width','height'),rect))),**changes))
            if n.binding=='group':
                pad=min(spacing*.61,f.height*canvas.available[3]*.16)
                if n.ref.startswith('cell'):
                    row,col=divmod(int(n.ref[4:]),2)
                    step=.67/(group_count//2)
                    rect=(.412 if col else 0,.245+step*row,.588 if col else .4,step-.015)
                    pad=min(15,spacing/2)
                if d.layout=='gallery' and not layers:
                    rect=(f.x,.32,f.width,.54)
                if d.role=='process' and d.layout in ('columns','steps'):
                    rect=(f.x+.017,f.y,f.width-.034,f.height)
                if d.treatment in ('rail','ribbon'):
                    k=int(n.id.split('-')[1])
                    thickness=.009 if d.treatment=='rail' else .037
                    nodes.append(node('rule-'+str(k),'decoration',rect[0],f.y,rect[2],thickness,
                                      treatment='accent' if k%2==0 else 'surface'))
                    rect=(rect[0],f.y+thickness+.01,rect[2],f.height-thickness-.01)
                nodes.append(put(padding=pad if d.treatment=='panel' else 4,gap=5))
                continue
            if n.binding=='footer':
                right=d.role=='media' and d.layout=='margin'
                rect=(.88 if right else 0,.954,.12,.045)
            if n.binding in ('title','loose'):
                title=n.binding=='title'
                if full:
                    x={'left':0,'center':.08,'right':.16}[r.align]
                    split=.45 if len(slide.title)<45 else .52
                    rect=(x,.035,.84,split) if title else (x,split+.07,.84,.83-split)
                elif d.role=='media' and d.layout in ('poster','margin'):
                    start=r.share+.045 if d.layout=='margin' else 0
                    rect=(start,f.y,1-r.share-.045,f.height)
                elif group_count and not layers and title:
                    rect=(0,.13,.31,.76) if d.layout=='ledger' else (0,0,1,.26 if d.layout in ('steps','columns') else .19)
                if (full or d.layout in ('poster','margin')) and not group_count:
                    nodes.append(put(anchor='bottom_left' if title else 'top_left'))
                    continue
            if n.binding=='image' and d.layout in ('poster','margin'):
                left=d.layout=='margin'
                if r.placement in ('bleed','scene'):
                    photos=[e for e in slide.elements if e.kind=='image']
                    rect=(0,0,1,1)
                    nodes.append(put(space='canvas',ref=str(photos[0].id),layer=0))
                    boundary=(canvas.available[0]+canvas.available[2]*(r.share+.02 if left else .98-r.share))/canvas.width
                    nodes.append(node('paper','decoration',boundary if left else 0,0,1-boundary if left else boundary,1,
                                      treatment='surface',space='canvas',layer=0))
                    if r.placement=='scene':
                        # A scene already has a visual subject. Keep a second object
                        # near the inner lower corner, outside the upper focal region.
                        width=r.share*.48
                        height=self.system.art.scale*.54
                        rect=(r.share-width if left else 1-r.share,.92-height,width,height)
                        nodes.append(put(id='subject',ref=str(photos[1].id),layer=3))
                    continue
                if r.placement=='collage':
                    photos=[e for e in slide.elements if e.kind=='image']
                    start=0 if left else 1-r.share
                    rect=(start,.015,r.share*.9,.50)
                    nodes.append(put(ref=str(photos[0].id)))
                    rect=(start+r.share*.15,.54,r.share*.85,.38)
                    nodes.append(put(id='detail',ref=str(photos[1].id)))
                    continue
                if r.placement=='edge':
                    width=r.share*canvas.available[2]/canvas.width
                    rect=(0 if left else 1-width,0,width,1)
                    nodes.append(put(space='canvas'))
                    continue
                rect=(0 if left else 1-r.share,.025,r.share,.86)
                if r.placement in ('layered','integrated'):
                    rect=(rect[0]+r.share*.065,.085,r.share*.87,.74)
            nodes.append(put())
        data=plan.model_dump(mode='json')
        data.update(nodes=[n.model_dump(mode='json') for n in nodes],id='pro-'+d.role+'-'+d.layout)
        data['visual_groups'][0]['children']=[n.id for n in nodes]
        if d.motif=='gauge' and self.system.gauge!='ring':
            from app.creative_toolkit import percentage
            from app.schemas import Vector
            def bar(amount):
                contours=[]
                rows=10 if self.system.gauge=='strips' else 1
                for j in range(rows):
                    fill=min(1,max(0,amount*rows-j))
                    if fill:
                        top=950-(j+1)*90 if rows>1 else 250
                        right=round(900*fill)+50
                        bottom=top+(65 if rows>1 else 500)
                        contours.append([(50,top),(right,top),(right,bottom),(50,bottom)])
                return Vector(mode='solid',contours=contours)
            layers=[(color,width,bar(percentage(slide) if j else 1)) for j,(color,width,_) in enumerate(layers)]
        layers=[(color,self.system.stroke if vector.mode=='line' else width,
                 vector.model_copy(update={'opacity':max(.05,vector.opacity*self.system.opacity)}))
                for color,width,vector in layers]
        return GenerativeLayoutPlan.model_validate(data),layers

    def paint(self,slide):
        c=self.spec.tokens.colors
        for e in slide.elements:
            if e.protection and e.protection.style:
                continue
            if self.recipe.placement in ('bleed','scene') and e.shape_purpose=='background_panel':
                e.z_index=1
            if e.kind=='shape' and e.group_id:
                e.radius=self.spec.tokens.radius
            if e.kind=='connector':
                e.color=getattr(c,self.system.diagram)
                e.stroke_width=min(3,self.system.stroke)
                if self.choice.layout in ('ledger','stack') and self.recipe.align=='left':
                    e.connector_anchor='left'
            if e.kind=='text':
                if e.role=='title':
                    e.color=c.accent if self.choice.role in ('metric','section') else c.heading
                elif e.role=='footer':
                    e.color=c.muted
                elif e.role=='eyebrow':
                    e.color=c.accent
                else:
                    e.color=c.foreground
                    label=e.text.casefold().lstrip()
                    if label.startswith(('риск:', 'важно:', 'risk:', 'warning:')):
                        e.color=getattr(c,self.system.warning)
                    elif label.startswith(('успех:', 'готово:', 'success:')):
                        e.color=getattr(c,self.system.positive)
                if e.role!='footer':
                    e.text_align=self.recipe.align


def number_groups(slide,choice):
    if choice.treatment!='index':
        return
    items=[]
    for e in slide.elements:
        if e.group_id and e.kind=='text':
            i=int(e.group_id[1:])+1
            items.append(Element(id=uuid5(e.id,'ordinal'),kind='text',role='eyebrow',x=0,y=0,width=70,height=45,
                                 text=f'{i:02d}',text_style={'role':'eyebrow'},weight=700,group_id=e.group_id))
        items.append(e)
    slide.elements=items
