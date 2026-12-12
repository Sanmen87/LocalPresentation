"""Versioned format-aware base strategies. No legacy slide rescaling or inference."""
from __future__ import annotations
from dataclasses import replace
import math
import time
from app.canvas import CanvasContext
from app.composition_context import ModelSnapshot,canonical,digest
from app.layout_strategies import CandidateProposal,PreparedCandidate,QualityPolicy
from app.schemas import Slide,ArtisticCompositionSpec
from app.typography_contracts import TextStyle,TypographyPolicy,RolePolicy
from app.preservation import restore

PAGE_VERSION='canvas-base.v1'
SUPPORTED={'text-only','media-left','media-right','media-bottom','comparison','bento','process','cover','closing'}


def page_policy(canvas,profile='educational'):
    from app.typography_policy import BOUNDS
    body=15 if canvas.physical else max(16,min(30,round(min(canvas.available[2:])/32)))
    minimum=14 if canvas.physical else max(14,body-3)
    title=(30,40,48) if canvas.physical else (28,44,64)
    sizes={r:(minimum,body,body+3) for r in BOUNDS}
    for r in ('slide_title','section_title'):sizes[r]=title if r=='slide_title' else (20,26,32)
    for r in ('display','cover_title','hero_statement','call_to_action','quote','metric'):
        sizes[r]=(40,56,72) if r=='cover_title' else (28,40,60)
    for r in ('card_title','lead','body_large'):sizes[r]=(18,22,28) if r=='card_title' else (minimum,body+1,body+4)
    for r in ('caption','footer','eyebrow','supporting_text'):sizes[r]=(12,13,15) if canvas.physical else (14,16,20)
    roles={}
    for role,(lo,preferred,hi) in sizes.items():
        weight=700 if role in ('cover_title','slide_title','section_title','card_title','display','metric') else 400
        line=1.15 if weight==700 else 1.4
        roles[role]=RolePolicy(minimum=lo,preferred=preferred,maximum=hi,weights=[400,600,700],preferred_weight=weight,
            line_height=line,minimum_line_height=1,maximum_line_height=1.6,alignments=['left','center','right'])
    return TypographyPolicy(version='page-typography.v1',profile=profile,roles=roles)


def text_role(element,cover=False):
    if element.text_style:return element.text_style.role
    return ('cover_title' if cover else 'slide_title') if element.role=='title' else element.role if element.role in ('footer','eyebrow') else 'card_title' if element.group_id and element.weight>=600 else 'body'


def groups_for(slide):
    return {gid:[e for e in slide.elements if e.group_id==gid] for gid in dict.fromkeys(e.group_id for e in slide.elements if e.group_id)
        if any(e.kind in ('text','icon') and e.group_id==gid for e in slide.elements)}


def prepare(context,proposal):
    source=context.source.copy();canvas=context.canvas;policy=context.typography.copy()
    if proposal.original:return PreparedCandidate(source,{'original':True,'groups':[],'canvas_width':canvas.width,'canvas_height':canvas.height},proposal)
    spec=proposal.spec();slide=source.model_copy(deep=True);slide.composition=spec;slide.layout='custom'
    x,y,width,height=canvas.available;gap=18 if canvas.physical else 24;pad=12 if canvas.physical else 16
    images=[e for e in slide.elements if e.kind=='image'];groups=groups_for(slide)
    placement=spec.media_placement if images else 'none'
    columns=1 if spec.grouping=='rows' or width<600 or slide.semantic_kind=='process' and canvas.portrait else min(2,max(1,len(groups)))
    if slide.semantic_kind=='process' and not canvas.portrait and spec.grouping!='rows':columns=min(max(1,len(groups)),max(1,int(width//260)))
    media_height=min(height*.42,width*.85) if images and placement=='bottom' else 0
    media_width=width*.43 if images and placement in ('left','right') else 0
    if media_width:
        width-=media_width+gap
        if placement=='left':x+=media_width+gap
        columns=1
    group_width=(width-gap*(columns-1))/columns
    plans=[]
    for gid,members in groups.items():
        icons=[e for e in members if e.kind=='icon'];leading=(24 if canvas.physical else 32)+12 if icons else 0
        plans.append({'id':gid,'width':group_width,'padding':pad,'leading':leading})
    for e in slide.elements:
        if e.kind=='text':
            role=text_role(e,spec.layout_family=='cover');e.text_style=e.text_style or TextStyle(role=role,dominant=e.role=='title')
            rule=policy.roles[e.text_style.role];e.font_size=rule.preferred;e.line_height=rule.line_height
            group=next((g for g in plans if g['id']==e.group_id),None)
            e.x=x;e.y=y;e.width=group['width']-2*pad-group['leading'] if group else width;e.height=max(1,height/2)
        elif e.kind=='connector':e.x=e.y=0;e.width=canvas.width;e.height=canvas.height
    plan={'version':PAGE_VERSION,'groups':plans,'fixed_group_widths':True,'columns':columns,'gap':gap,'padding':pad,
        'x':x,'y':y,'width':width,'height':height,'media_width':media_width,'media_height':media_height,
        'placement':placement,'canvas_width':canvas.width,'canvas_height':canvas.height,'canvas_identity':canvas.sha256}
    return PreparedCandidate(restore(source,slide),plan,proposal)


def adapt(context,slide,plan,probes):
    if plan.get('original'):return slide.model_copy(deep=True)
    result=slide.model_copy(deep=True);canvas=context.canvas;groups=groups_for(result)
    x,y,w,h=plan['x'],plan['y'],plan['width'],plan['height'];gap,pad=plan['gap'],plan['padding']
    title=next(e for e in result.elements if e.kind=='text' and e.role=='title')
    footer=[e for e in result.elements if e.kind=='text' and e.role=='footer']
    loose=[e for e in result.elements if e.kind=='text' and e is not title and e.role!='footer' and e.group_id not in groups]
    images=[e for e in result.elements if e.kind=='image']
    by_id={str(e.id):e for e in result.elements}
    choices={}
    for e in result.elements:
        if e.kind!='text':continue
        variants=sorted(probes[str(e.id)]['variants'],key=lambda v:v['size'],reverse=True)
        if e.protection and e.protection.style:variants=[v for v in variants if v['size']==e.font_size]
        if not variants:raise ValueError('Protected font size lacks an actual page measurement')
        choices[str(e.id)]=variants
    def selected(e,level):
        values=choices[str(e.id)];return values[min(level,len(values)-1)]
    arrangement=None
    for level in range(6):
        heights={str(e.id):selected(e,level)['height']+2 for e in result.elements if e.kind=='text'}
        th=heights[str(title.id)];fh=max([heights[str(e.id)] for e in footer] or [0])
        body_y=y+th+gap;end=y+h-(fh+gap if footer else 0)-(plan['media_height']+gap if images and plan['placement']=='bottom' else 0)
        cursor=body_y
        loose_boxes=[]
        for e in loose:loose_boxes.append((e.id,cursor,heights[str(e.id)]));cursor+=heights[str(e.id)]+gap
        natural={gid:max(sum(heights[str(e.id)]+8 for e in members if e.kind=='text')-8,24 if any(e.kind=='icon' for e in members) else 0)+2*pad for gid,members in groups.items()}
        gids=list(groups);rows=[gids[i:i+plan['columns']] for i in range(0,len(gids),plan['columns'])]
        row_heights=[max(natural[g] for g in row) for row in rows]
        required=sum(row_heights)+gap*max(0,len(rows)-1)
        if cursor+required<=end+.01:
            arrangement=(level,heights,th,fh,cursor,rows,row_heights,loose_boxes,end);break
    if arrangement is None:raise ValueError('Page content cannot fit at measured readable minima; no text was removed or repaginated')
    level,heights,th,fh,cursor,rows,row_heights,loose_boxes,end=arrangement
    def box(e,xx,yy,ww,hh):e.x=xx;e.y=yy;e.width=max(1,ww);e.height=max(1,hh)
    box(title,x,y,w,th)
    for eid,yy,hh in loose_boxes:box(by_id[str(eid)],x,yy,w,hh)
    for row,rh in zip(rows,row_heights):
        for col,gid in enumerate(row):
            gp=next(g for g in plan['groups'] if g['id']==gid);gx=x+col*(gp['width']+gap);gy=cursor;cy=gy+pad
            for e in groups[gid]:
                if e.kind=='text':box(e,gx+pad+gp['leading'],cy,gp['width']-2*pad-gp['leading'],heights[str(e.id)]);cy+=heights[str(e.id)]+8
                elif e.kind=='icon':box(e,gx+pad,gy+pad,gp['leading']-12,gp['leading']-12)
                elif e.kind=='shape':box(e,gx,gy,gp['width'],rh)
        cursor+=rh+gap
    for i,e in enumerate(footer):
        ew=w/max(1,len(footer));box(e,x+i*ew,y+h-fh,ew,heights[str(e.id)])
    for e in result.elements:
        if e.kind=='text':e.font_size=selected(e,level)['size']
    for i,image in enumerate(images):
        if plan['placement']=='bottom':
            ix,iy,iw,ih=canvas.available[0],end+gap,canvas.available[2],plan['media_height']
        else:
            ix=canvas.available[0] if plan['placement']=='left' else x+w+gap
            iy=y+th+gap;iw=plan['media_width'];ih=h-th-gap-(fh+gap if footer else 0)
        iw=(iw-gap*(len(images)-1))/len(images)
        if iw<=0 or ih<=0:raise ValueError('No valid page media slot')
        if image.effects and image.effects.frame=='circle':iw=ih=min(iw,ih)
        box(image,ix+i*(iw+gap),iy,iw,ih)
        if not (image.protection and image.protection.layout) and image.object_fit=='contain' and image.focal_x==image.focal_y==50:
            from app.alpha_geometry import fit_visible
            fit_visible(image,context.resources.image_loader,canvas)
    return restore(context.source.copy(),result)


class CanvasStrategy:
    def __init__(self,mode='classic',original_margin=1.5):
        self.name=mode;self.version='canvas-'+mode+'.v1'
        self.quality=QualityPolicy('page-'+mode,'page-quality.v1',original_margin if mode=='editorial' else 0)

    def normalize_context(self,context):
        return replace(context,typography=ModelSnapshot.of(page_policy(context.canvas,context.typography.copy().profile)))
    def eligible(self,context):return not context.canvas.legacy and any(e.kind=='text' and e.role=='title' for e in context.source.copy().elements)
    def propose(self,context):
        preferred=context.preferred() or context.source.copy().composition or ArtisticCompositionSpec()
        if preferred.layout_family not in SUPPORTED:raise ValueError(f'{PAGE_VERSION} does not support family {preferred.layout_family}; original content retained')
        source=context.source.copy();media=any(e.kind=='image' for e in source.elements)
        values=[]
        if self.name=='editorial':values.append(CandidateProposal('original','original',True))
        modes=[('stack','rows','bottom' if media else 'none'),('grid','grid','bottom' if media else 'none')]
        if media and context.canvas.available[2]>=500:modes.extend([('media-left','rows','left'),('media-right','rows','right')])
        for label,grouping,placement in modes:
            spec=preferred.model_copy(deep=True);spec.grouping=grouping;spec.media_placement=placement
            if media:spec.layout_family='media-bottom' if placement=='bottom' else 'media-'+placement
            values.append(CandidateProposal('page-'+label,canonical(spec.model_dump(mode='json'))))
        return values
    def initial_geometry(self,context,proposal):return prepare(context,proposal)
    def adapt(self,context,candidate,plan,probes):return adapt(context,candidate,plan,probes)
    def diagnostics(self,context):return {'strategy':self.name,'page_policy':PAGE_VERSION,'original_margin':self.quality.original_margin,**context.manifest(strategy_version=self.version,quality_revision=self.quality.revision)}
    def select(self,context,batch,started,cpu,capture=None):
        from app.measured_composition import CORE_REVISION,CompositionFailure,measurement_facts
        reports=[];valid=[]
        for item in batch.candidates:
            report={'strategy':item.proposal.label,'valid':False,'critical':['geometry_validation'] if item.error else item.gate['critical'],'error':item.error}
            if not item.error:
                canvas=context.canvas;rows=[r for r in item.rows if r['kind']=='text'];ink=sum(r['painted_area'] for r in rows)
                body=[e.font_size for e in item.slide.elements if e.kind=='text' and e.role=='body']
                target=context.typography.copy().roles['body'].preferred
                readability=min(1,sum(body)/max(1,len(body))/target) if body else 1
                space=max(0,1-abs(ink/(canvas.width*canvas.height)-.18)/.5)
                score=round(80*readability+20*space,3)
                quality={'score':score,'intent':'page-'+(item.slide.semantic_kind or 'text'),'components':{'readability':readability,'space_use':space},'policy':'page-quality.v1'}
                report.update(valid=not item.gate['critical'],score=score,quality=quality,warnings=item.gate['warnings'],spec=item.slide.composition.model_dump(mode='json') if item.slide.composition else None)
                if report['valid']:valid.append((score,item,report))
            reports.append(report)
        reports += [{'strategy':p.label,'valid':False,'critical':['geometry_validation'],'error':error} for p,error in batch.failures]
        summary={'version':self.version,'input_sha256':digest(context.source.sha256+context.canvas.sha256+context.typography.sha256),
            'slide_id':str(context.source.copy().id),'slide_position':context.position+1,'candidate_count':len(reports),'candidates':reports,
            **batch.instrumentation,'seconds':round(time.perf_counter()-started,4),'cpu_seconds':round(time.process_time()-cpu,4),
            'model_calls':0,'gpu_calls':0,'canvas_identity':context.canvas.identity(),'canvas_sha256':context.canvas.sha256,
            'shared_core':{'version':CORE_REVISION,'context':self.diagnostics(context),'measurements':measurement_facts(batch)}}
        if capture:capture(batch.optimized,reports,batch.measurements)
        if not valid:raise CompositionFailure('No page candidate passed owning bounds, content, font and preservation gates',summary)
        selected=max(valid,key=lambda v:v[0]);original=next((v for v in valid if v[1].proposal.original),None)
        reason='highest_measured_page_score'
        if original and selected[0]<original[0]+self.quality.original_margin:selected=original;reason='original_preserved_without_meaningful_score_improvement'
        score,item,report=selected;retained=[selected]
        for option in ([original] if original and original is not selected else [])+sorted(valid,key=lambda v:v[0],reverse=True):
            if all(option is not old for old in retained):retained.append(option)
            if len(retained)==3:break
        summary.update(fallback=False,selected_strategy=item.proposal.label,selected=item.slide.composition.model_dump(mode='json') if item.slide.composition else None,
            score=score,quality=report['quality'],source_intent=report['quality']['intent'],selection_reason=reason,
            typography_decisions=[{'id':str(e.id),'size':e.font_size} for e in item.slide.elements if e.kind=='text'],
            alternatives=[{'strategy':r['strategy'],'score':sc,'quality':r['quality'],'slide':it.slide.model_dump(mode='json'),
                'canvas_sha256':context.canvas.sha256,'source_sha256':context.source.sha256,'geometry_policy':PAGE_VERSION} for sc,it,r in retained])
        return Slide.model_validate(item.slide.model_dump(mode='json'),context={'canvas':context.canvas}),summary
