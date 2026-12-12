"""Opt-in Rich strategy on the shared measured composition core."""
from __future__ import annotations
from dataclasses import replace
import math,time
from app.canvas import CanvasContext
from app.composition_context import ModelSnapshot,canonical,digest
from app.layout_strategies import CandidateProposal,PreparedCandidate,QualityPolicy
from app.page_composition import PAGE_VERSION,SUPPORTED,groups_for,page_policy,prepare as prepare_page,text_role
from app.preservation import restore
from app.rich_components import REGISTRY,REGISTRY_VERSION,eligible_components
from app.schemas import ArtisticCompositionSpec,Slide
from app.typography_contracts import TextStyle

RICH_VERSION='canvas-rich.v1'
QUALITY_VERSION='rich-page-quality.v1'


def _spec(source,component,variant,media):
    spec=(source.composition or ArtisticCompositionSpec()).model_copy(deep=True)
    spec.grouping='grid' if component=='adaptive-bento.v1' else 'rows'
    spec.visual_emphasis='media' if media else 'title' if component=='hero-statement.v1' else 'balanced'
    if media:
        placement='bottom' if variant=='hero' else variant
        spec.media_placement=placement;spec.layout_family='media-bottom' if placement=='bottom' else 'media-'+placement
    else:
        spec.media_placement='none'
        if component=='rich-process.v1':spec.layout_family='process'
        elif component=='rich-comparison.v1':spec.layout_family='comparison'
        elif component=='adaptive-bento.v1':spec.layout_family='bento'
        elif spec.layout_family not in ('cover','closing'):spec.layout_family='text-only'
    return spec


def _rows_for(component,gids,canvas):
    if not gids:return []
    if component=='rich-process.v1':
        return [[g] for g in gids] if canvas.portrait else [gids]
    if component=='rich-comparison.v1':return [gids]
    if component=='adaptive-bento.v1':
        if len(gids)==2:return [gids]
        return [[gids[0]]]+[gids[i:i+2] for i in range(1,len(gids),2)]
    return [gids]


def _group_widths(rows,width,gap):
    result={}
    for row in rows:
        if len(row)==1:weights=[1]
        elif len(row)==2 and len(rows)>1:weights=[1.15,.85]
        else:weights=[1]*len(row)
        available=width-gap*(len(row)-1);unit=available/sum(weights)
        for gid,weight in zip(row,weights):result[gid]=unit*weight
    return result


def _text_widths(slide,plan,canvas):
    x,y,w,h=canvas.available;kind=plan['component'];variant=plan['variant'];groups=groups_for(slide)
    widths={};group_widths=_group_widths(_rows_for(kind,list(groups),canvas),w,plan['gap'])
    for gid,members in groups.items():
        for e in members:
            if e.kind=='text':widths[str(e.id)]=max(40,group_widths[gid]-2*plan['padding']-plan['leading'])
    for e in slide.elements:
        if e.kind!='text' or str(e.id) in widths:continue
        width=w
        if e.role!='footer':
            if kind=='image-and-caption.v1' and variant in ('left','right'):width=w*.5-plan['gap']
            elif kind=='hero-statement.v1' and e.role=='title':width=w*.88
        widths[str(e.id)]=width
    return widths


def prepare(context,proposal):
    if proposal.original:
        from app.page_composition import prepare as original
        return original(context,proposal)
    source=context.source.copy();canvas=context.canvas;policy=context.typography.copy();slide=source.model_copy(deep=True)
    slide.composition=proposal.spec();slide.layout='custom';component=proposal.label.split(':')[1];variant=proposal.label.split(':')[2]
    gap=20 if canvas.physical else 28;pad=16 if canvas.physical else 22
    plan={'version':RICH_VERSION,'component':component,'variant':variant,'groups':[],'gap':gap,'padding':pad,
        'leading':(28 if canvas.physical else 40),'position':context.position,'canvas_width':canvas.width,'canvas_height':canvas.height,'canvas_identity':canvas.sha256}
    widths=_text_widths(slide,plan,canvas);x,y,w,h=canvas.available
    for e in slide.elements:
        if e.kind=='text':
            role=text_role(e,component=='hero-statement.v1' and context.position==0)
            if component=='hero-statement.v1' and e.role=='title' and context.position!=0:role='display'
            e.text_style=e.text_style or TextStyle(role=role,dominant=e.role=='title')
            if e.role=='title':e.text_style.role=role;e.text_style.dominant=True
            rule=policy.roles[e.text_style.role];e.font_size=rule.preferred;e.line_height=rule.line_height
            e.x=x;e.y=y;e.width=widths[str(e.id)];e.height=max(1,h/2)
        elif e.kind=='connector':e.x=e.y=0;e.width=canvas.width;e.height=canvas.height
    return PreparedCandidate(restore(source,slide),plan,proposal)


def _quality(context,item):
    canvas=context.canvas;slide=item.slide;rows=[r for r in item.rows if r['kind']=='text'];by_id={str(e.id):e for e in slide.elements}
    body=[e for e in slide.elements if e.kind=='text' and e.role=='body'];target=context.typography.copy().roles['body'].preferred
    readability=min(1,sum(e.font_size for e in body)/max(1,len(body))/target) if body else 1
    title=next((e for e in slide.elements if e.kind=='text' and e.role=='title'),None)
    body_size=sum(e.font_size for e in body)/max(1,len(body)) if body else max(14,target)
    hierarchy=0
    if title:
        ratio=title.font_size/max(1,body_size);ideal=2.4 if canvas.physical else 2.0
        hierarchy=max(0,1-abs(math.log(max(.01,ratio/ideal)))/.8)
    focal=min(1,title.font_size/(48 if canvas.physical and context.position==0 else 40 if canvas.physical else 64 if context.position==0 else 52)) if title else 0
    line_scores=[]
    for row in rows:
        e=by_id.get(row['id'])
        if not e or e.role=='footer':continue
        chars=row['max_line_width']/max(1,e.font_size*.5);lo,hi=(35,78) if canvas.physical else (18,58)
        line_scores.append(1 if lo<=chars<=hi else max(0,1-min(abs(chars-lo),abs(chars-hi))/45))
    line_length=sum(line_scores)/max(1,len(line_scores))
    area=canvas.width*canvas.height;ink=sum(max(0,r['painted_area'] or 0) for r in rows)
    density_ratio=ink/area;target_density=.14 if canvas.physical else .2
    density=max(0,1-abs(density_ratio-target_density)/(.22 if canvas.physical else .3))
    weighted=sum(max(0,r['painted_area'] or 0)*(r['x']+r['width']/2) for r in rows)
    center=weighted/max(1,ink)/canvas.width;balance=max(0,1-abs(center-.5)/.45)
    images=[e for e in slide.elements if e.kind=='image'];groups=groups_for(slide)
    if images:
        fraction=sum(e.width*e.height for e in images)/area
        integration=max(0,1-abs(fraction-.32)/.38)
    elif groups:integration=1 if all(any(p.shape_purpose in ('semantic_container','diagram_node') for p in slide.elements if p.group_id==gid) for gid in groups) else .5
    else:integration=.8
    components={k:round(v,4) for k,v in dict(readability=readability,semantic_hierarchy=hierarchy,line_length=line_length,
        focal_clarity=focal,optical_balance=balance,information_density=density,image_or_group_integration=integration).items()}
    score=round(25*readability+15*hierarchy+15*line_length+15*focal+10*balance+10*density+10*integration,3)
    return {'score':score,'components':components,'policy':QUALITY_VERSION,'intent':'rich-'+(slide.semantic_kind or 'statement'),
        'canvas_kind':'physical' if canvas.physical else 'presentation','measured_ink_fraction':round(density_ratio,4)}


def adapt(context,slide,plan,probes):
    if plan.get('original'):return slide.model_copy(deep=True)
    result=slide.model_copy(deep=True);canvas=context.canvas;x,y,w,h=canvas.available
    gap,pad=plan['gap'],plan['padding'];groups=groups_for(result);by_id={str(e.id):e for e in result.elements}
    title=next(e for e in result.elements if e.kind=='text' and e.role=='title');footer=[e for e in result.elements if e.kind=='text' and e.role=='footer']
    loose=[e for e in result.elements if e.kind=='text' and e is not title and e.role!='footer' and not e.group_id]
    images=[e for e in result.elements if e.kind=='image'];choices={}
    for e in result.elements:
        if e.kind!='text':continue
        variants=sorted(probes[str(e.id)]['variants'],key=lambda v:v['size'],reverse=True)
        if e.protection and e.protection.style:variants=[v for v in variants if v['size']==e.font_size]
        if not variants:raise ValueError('Protected font size lacks an actual Rich measurement')
        choices[str(e.id)]=variants
    def box(e,xx,yy,ww,hh):
        if min(ww,hh)<=0:raise ValueError('Rich component has no positive measured slot')
        e.x=xx;e.y=yy;e.width=ww;e.height=hh
    for level in range(6):
        heights={str(e.id):choices[str(e.id)][min(level,len(choices[str(e.id)])-1)]['height']+2 for e in result.elements if e.kind=='text'}
        th=heights[str(title.id)];fh=max([heights[str(e.id)] for e in footer] or [0]);end=y+h-(fh+gap if footer else 0)
        title_y=y+(h*(.12 if plan.get('position')==0 else .055) if plan['component']=='hero-statement.v1' else 0)
        text_x=x;text_w=w;media_box=None
        if plan['component']=='image-and-caption.v1' and plan['variant'] in ('left','right'):
            media_w=w*.44;text_w=w-media_w-gap;text_x=x+media_w+gap if plan['variant']=='left' else x
            media_box=(x if plan['variant']=='left' else x+text_w+gap,y,media_w,end-y)
        box(title,text_x,title_y,text_w,th);cursor=title_y+th+gap*1.25
        loose_boxes=[]
        for e in loose:loose_boxes.append((e,cursor,heights[str(e.id)]));cursor+=heights[str(e.id)]+gap
        rows=_rows_for(plan['component'],list(groups),canvas);widths=_group_widths(rows,w,gap)
        natural={gid:max(sum(heights[str(e.id)]+8 for e in members if e.kind=='text')-8,plan['leading'] if any(e.kind=='icon' for e in members) else 0)+2*pad for gid,members in groups.items()}
        row_heights=[max(natural[g] for g in row) for row in rows]
        required=sum(row_heights)+gap*max(0,len(rows)-1)
        if rows and cursor+required<=end+.01:
            factor=.42 if plan['component']=='rich-process.v1' else .38 if plan['component']=='rich-comparison.v1' else .48
            if not canvas.physical:factor+=.14
            target=min(end-cursor,max(required,h*factor));extra=max(0,target-required)
            weights=[.9]+[1.1]*(len(row_heights)-1) if len(row_heights)>1 else [1]
            row_heights=[rh+extra*weight/sum(weights) for rh,weight in zip(row_heights,weights)]
            required=sum(row_heights)+gap*max(0,len(rows)-1)
        image_after=None
        if images and media_box is None:
            remaining=end-cursor-gap;ih=min(h*.48,remaining)
            image_after=(x,cursor+gap,w,ih);cursor+=gap+ih
        if cursor+required>end+.01:continue
        for e,yy,hh in loose_boxes:box(e,text_x,yy,text_w,hh)
        group_cursor=cursor
        for row,rh in zip(rows,row_heights):
            gx=x
            for gid in row:
                gw=widths[gid];gy=group_cursor;cy=gy+max(pad,(rh-(natural[gid]-2*pad))/2)
                for e in groups[gid]:
                    if e.kind=='text':box(e,gx+pad+plan['leading'],cy,gw-2*pad-plan['leading'],heights[str(e.id)]);cy+=heights[str(e.id)]+8
                    elif e.kind=='icon':box(e,gx+pad,cy,plan['leading']-10,plan['leading']-10)
                    elif e.kind=='shape':box(e,gx,gy,gw,rh);e.z_index=0;e.radius=max(e.radius,6 if canvas.physical else 16)
                gx+=gw+gap
            group_cursor+=rh+gap
        for i,e in enumerate(footer):box(e,x+i*w/max(1,len(footer)),y+h-fh,w/max(1,len(footer)),heights[str(e.id)])
        if media_box:box(images[0],*media_box)
        if image_after:box(images[0],*image_after)
        for e in result.elements:
            if e.kind=='text':e.font_size=choices[str(e.id)][min(level,len(choices[str(e.id)])-1)]['size']
            elif e.kind=='connector':box(e,0,0,canvas.width,canvas.height)
        for image in images:
            if not (image.protection and image.protection.layout) and image.object_fit=='contain' and image.focal_x==image.focal_y==50:
                from app.alpha_geometry import fit_visible
                fit_visible(image,context.resources.image_loader,canvas)
                image.width=min(image.width,canvas.width-image.x);image.height=min(image.height,canvas.height-image.y)
        return restore(context.source.copy(),result)
    raise ValueError('Rich component cannot fit complete content at measured readable minima')


class RichStrategy:
    name='rich';version=RICH_VERSION
    quality=QualityPolicy('rich-editorial-components',QUALITY_VERSION,1.5)
    def normalize_context(self,context):return replace(context,typography=ModelSnapshot.of(page_policy(context.canvas,context.typography.copy().profile)))
    def eligible(self,context):
        source=context.source.copy();preferred=context.preferred() or source.composition or ArtisticCompositionSpec()
        return not context.canvas.legacy and preferred.layout_family in SUPPORTED and any(e.kind=='text' and e.role=='title' for e in source.elements)
    def propose(self,context):
        if not self.eligible(context):raise ValueError(f'{RICH_VERSION} requires a supported explicit CanvasSpec family and native title')
        source=context.source.copy();media=any(e.kind=='image' for e in source.elements)
        values=[CandidateProposal('original','original',True)]
        for component in eligible_components(source,context.canvas,context.position,context.total):
            if component.id=='image-and-caption.v1':
                variants=['hero'] if context.canvas.portrait and context.position==0 else (['right','left'] if context.position%2 else ['left','right'])
                if context.canvas.portrait and context.position!=0:variants.append('hero')
            elif component.id=='hero-statement.v1':variants=['hero'] if media else ['editorial']
            else:variants=['composition']
            for variant in variants:
                label=f'rich:{component.id}:{variant}';spec=_spec(source,component.id,variant,media)
                values.append(CandidateProposal(label,canonical(spec.model_dump(mode='json'))))
        return values[:context.budgets.candidates]
    def initial_geometry(self,context,proposal):return prepare(context,proposal)
    def adapt(self,context,candidate,plan,probes):return adapt(context,candidate,plan,probes)
    def diagnostics(self,context):return {'strategy':self.name,'page_policy':PAGE_VERSION,'component_registry':REGISTRY_VERSION,
        'original_margin':self.quality.original_margin,**context.manifest(strategy_version=self.version,quality_revision=self.quality.revision)}
    def select(self,context,batch,started,cpu,capture=None):
        from app.measured_composition import CORE_REVISION,CompositionFailure,measurement_facts
        reports=[];valid=[]
        for item in batch.candidates:
            report={'strategy':item.proposal.label,'valid':False,'critical':['geometry_validation'] if item.error else item.gate['critical'],'error':item.error}
            if not item.error:
                quality=_quality(context,item);score=quality['score']
                report.update(valid=not item.gate['critical'],score=score,quality=quality,warnings=item.gate['warnings'],
                    component=item.plan.get('component'),spec=item.slide.composition.model_dump(mode='json') if item.slide.composition else None)
                if report['valid']:valid.append((score,item,report))
            reports.append(report)
        reports += [{'strategy':p.label,'valid':False,'critical':['geometry_validation'],'error':error} for p,error in batch.failures]
        summary={'version':self.version,'input_sha256':digest(context.source.sha256+context.canvas.sha256+context.typography.sha256+REGISTRY_VERSION),
            'slide_id':str(context.source.copy().id),'slide_position':context.position+1,'candidate_count':len(reports),'candidates':reports,
            'component_decisions':[{'proposal':p.label,'component':None if p.original else p.label.split(':')[1],
                'definition':None if p.original else REGISTRY[p.label.split(':')[1]].model_dump(mode='json')} for p in self.propose(context)],
            **batch.instrumentation,'seconds':round(time.perf_counter()-started,4),'cpu_seconds':round(time.process_time()-cpu,4),
            'model_calls':0,'gpu_calls':0,'canvas_identity':context.canvas.identity(),'canvas_sha256':context.canvas.sha256,
            'shared_core':{'version':CORE_REVISION,'context':self.diagnostics(context),'measurements':measurement_facts(batch)}}
        if capture:capture(batch.optimized,reports,batch.measurements)
        if not valid:raise CompositionFailure('No Rich candidate passed owning bounds, content, font and preservation gates',summary)
        selected=max(valid,key=lambda v:v[0]);original=next((v for v in valid if v[1].proposal.original),None);reason='highest_measured_rich_component_score'
        if original and selected[0]<original[0]+self.quality.original_margin:selected=original;reason='original_preserved_without_meaningful_score_improvement'
        score,item,report=selected;retained=[selected]
        for option in ([original] if original and original is not selected else [])+sorted(valid,key=lambda v:v[0],reverse=True):
            if all(option is not old for old in retained):retained.append(option)
            if len(retained)==3:break
        summary.update(fallback=False,selected_strategy=item.proposal.label,selected=item.slide.composition.model_dump(mode='json') if item.slide.composition else None,
            score=score,quality=report['quality'],source_intent=report['quality']['intent'],selection_reason=reason,
            original_comparison={'margin':self.quality.original_margin,'original_score':original[0] if original else None,'best_valid_score':max(v[0] for v in valid)},
            typography_decisions=[{'id':str(e.id),'size':e.font_size} for e in item.slide.elements if e.kind=='text'],
            alternatives=[{'strategy':r['strategy'],'score':sc,'quality':r['quality'],'slide':it.slide.model_dump(mode='json'),
                'canvas_sha256':context.canvas.sha256,'source_sha256':context.source.sha256,'geometry_policy':RICH_VERSION} for sc,it,r in retained])
        return Slide.model_validate(item.slide.model_dump(mode='json'),context={'canvas':context.canvas}),summary
