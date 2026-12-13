"""Field journal strategy. Bind approved semantic groups to measured, editable slots."""
from dataclasses import replace
from uuid import uuid5

from app.composition_context import ModelSnapshot
from app.creative_graphics import drawing
from app.creative_toolkit import CreativeStrategy
from app.declarative_contracts import GenerativeLayoutPlan
from app.declarative_plans import node
from app.page_composition import page_policy


class Journal(CreativeStrategy):
    version = 'field-notes.v1'

    def normalize_context(self,context):
        policy = page_policy(context.canvas,context.typography.copy().profile)
        unit = min(context.canvas.available[2:])
        scales = dict(display=.083,cover_title=.098,lead=.039,body=.032,card_title=.038,
                      eyebrow=.024,caption=.026,metric=.083,supporting_text=.029)
        for key,fraction in scales.items():
            rule = policy.roles[key]
            if key=='display' and self.intent.intent in ('sequence','decision'):
                fraction = .103
            rule.preferred = min(140,max(rule.minimum,round(unit*fraction)))
            rule.maximum = max(rule.maximum,rule.preferred)
            rule.line_height = 1.06 if key in ('display','cover_title','metric') else 1.23
        return replace(context,typography=ModelSnapshot.of(policy))


def layout(page,blocks,sid,art,media,canvas):
    elements,nodes = [],[]
    zone = page.text
    kind = page.intent
    def add(key,typ,**values):
        w,h = (canvas.width,canvas.height) if typ=='connector' else (100,40)
        elements.append(dict(id=uuid5(sid,key),kind=typ,x=0,y=0,width=w,height=h,**values))
    def slot(key,binding,x,y,w,h,**opts):
        nodes.append(node(key,binding,zone.x+x*zone.w,zone.y+y*zone.h,w*zone.w,h*zone.h,space='canvas',**opts))
    def group(gid,rect,rows,*,anchor='top_left',panel=None,gap=12,pad=0,center=False):
        title = gid=='headline'
        if panel:
            add('surface-'+gid,'shape',role='decoration',group_id=gid,fill=panel,radius=10,
                shape_purpose='diagram_node' if kind in ('decision','loop') else 'semantic_container',
                container_style='panel',z_index=0)
        slot(gid,'title' if title else 'group',*rect,ref=None if title else gid,priority=5 if title else 3,
             treatment='panel' if panel else 'plain',gap=gap,padding=pad,anchor=anchor)
        for i,role in rows:
            text = blocks[i]
            bright = role in ('display','metric','eyebrow')
            spans = []
            if kind=='evidence' and role=='body' and ':' in text:
                length = text.index(':')+1
                spans = [dict(start=0,end=length,text=text[:length],color=art.accent)]
            add('copy-'+str(i),'text',text=text,role='title' if title else 'body',font_size=24,
                group_id=None if title else gid,text_style=dict(role=role,dominant=title,spans=spans),
                color=art.paper if panel in (art.ink,art.accent) else art.accent if bright else art.ink,
                text_align='center' if center else 'left',weight=700 if bright or role=='card_title' else 400)
    def edge(a,b,anchor='auto'):
        add('path-'+a+'-'+b,'connector',role='decoration',color=art.accent,z_index=2,
            connector_from=uuid5(sid,'surface-'+a),connector_to=uuid5(sid,'surface-'+b),connector_anchor=anchor)
    if page.plate:
        r = page.plate.frame
        nodes.append(node('plate','image',r.x,r.y,r.w,r.h,space='canvas',layer=3))
        add('image','image',role='decoration',**media)
    if kind=='opener':
        group('headline',(0,.015,1,.60),[(0,'display')],anchor='bottom_left')
        group('deck',(0,.69,.97,.30),[(1,'lead')])
    else:
        group('section',(0,0,.98 if page.plate else .54,.055),[(0,'eyebrow')])
    if kind=='evidence':
        dense = len(blocks)>5
        end = .292 if dense else .39
        group('headline',(0,.075,1,end-.075),[(1,'display')],anchor='center')
        group('story',(0,end+.025,1,.975-end),[(i,'lead' if i==2 else 'body')
              for i in range(2,len(blocks))],gap=14 if dense else 24)
    if kind=='loop':
        group('headline',(0,.16,.51,.5),[(1,'display')],anchor='center')
        group('point',(0,.71,.47,.28),[(2,'lead')])
        for j,gid in enumerate(('data','model','process')):
            start = 3+4*j
            group(gid,(.62,.015+.37*j,.38,.245),[(start,'card_title')]+[(i,'caption') for i in range(start+1,start+4)],
                  anchor='center',panel=art.accent if j==1 else art.wash,pad=10,gap=4,center=True)
        edge('data','model')
        edge('model','process')
        edge('process','model','left')
        group('feedback',(.54,.64,.075,.105),[(15,'caption')],anchor='center',center=True)
    if kind in ('contrast','sequence'):
        group('headline',(0,.071,.715 if kind=='contrast' else .60,.234),[(1,'display')])
        group('intro',(0,.32,.985,.13),[(2,'lead')])
        if kind=='contrast':
            group('scope',(0,.455,1,.07),[(3,'caption')])
            for j in range(2):
                start = 4+4*j
                group('option-'+str(j),(.51*j,.54,.49,.46),
                      list(enumerate(('metric','card_title','body','eyebrow'),start)),
                      panel=art.ink if j else art.wash,anchor='center',pad=23,gap=10)
        else:
            for j,_ in enumerate(drawing('fold',3)):
                slot('fold-'+str(j),'decoration',0,.46,1,.105,layer=0,treatment='surface')
            for j in range(3):
                x = .343*j
                group('step-'+str(j),(x,.60,.313,.40),list(enumerate(('metric','card_title','body'),3+3*j)),gap=14)
    if kind=='decision':
        group('headline',(0,.07,.87,.235),[(1,'display')])
        group('context',(0,.34,.355,.65),[(2,'body'),(3,'body')],gap=24,anchor='center')
        group('hub',(.39,.55,.245,.21),[(4,'card_title')],anchor='center',panel=art.accent,pad=10,center=True)
        for j in range(3):
            gid = 'branch-'+str(j)
            group(gid,(.702,.315+j*.24,.298,.205),[(5+j*2,'card_title'),(6+j*2,'caption')],
                  anchor='center',panel=art.wash,pad=11,gap=6)
            edge('hub',gid)
    plan = GenerativeLayoutPlan(id='journal-'+kind,intent='field notes / '+kind,eligible_canvas=('landscape',),
                                nodes=tuple(nodes))
    return dict(id=sid,title=blocks[0 if kind=='opener' else 1],layout='custom',elements=elements,
                semantic_kind=dict(loop='process',decision='process',contrast='comparison',sequence='cards').get(kind,'text')),plan
