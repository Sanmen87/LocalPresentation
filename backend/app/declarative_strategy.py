"""One experimental LayoutStrategy adapter for declarative compiled native drafts."""
from __future__ import annotations
from dataclasses import replace
import time
from app.composition_context import ModelSnapshot,canonical,digest
from app.declarative_compiler import COMPILER_VERSION,binding_violations,accent_text_collisions,connector_text_collisions
from app.layout_strategies import CandidateProposal,PreparedCandidate,QualityPolicy
from app.page_composition import page_policy,prepare as prepare_page,text_role
from app.preservation import restore
from app.rich_strategy import _quality
from app.schemas import ArtisticCompositionSpec,Slide
from app.typography_contracts import TextStyle

DECLARATIVE_VERSION='declarative-generative.v1'
DECLARATIVE_QUALITY='declarative-layout-quality.v1'


class DeclarativeStrategy:
    name='declarative';version=DECLARATIVE_VERSION
    quality=QualityPolicy('declarative-spatial-plan',DECLARATIVE_QUALITY,0)
    def __init__(self,compiled,plan):self.compiled=compiled;self.plan=plan
    def normalize_context(self,context):return replace(context,typography=ModelSnapshot.of(page_policy(context.canvas,context.typography.copy().profile)))
    def eligible(self,context):return not context.canvas.legacy
    def propose(self,context):
        spec=context.source.copy().composition or ArtisticCompositionSpec()
        return [CandidateProposal('original','original',True),CandidateProposal('declarative:'+self.plan.id,canonical(spec.model_dump(mode='json')))]
    def diagnostics(self,context):return {'strategy':self.name,'compiler':COMPILER_VERSION,'plan_id':self.plan.id,'compiled_draft_margin':0,
        **context.manifest(strategy_version=self.version,quality_revision=self.quality.revision)}
    def initial_geometry(self,context,proposal):
        if proposal.original:return prepare_page(context,proposal)
        slide=context.source.copy();policy=context.typography.copy();runtime=self.compiled.runtime
        for e in slide.elements:
            if e.kind!='text':continue
            node_id=runtime['text_nodes'][str(e.id)];node=next(n for n in runtime['nodes'] if n['id']==node_id);x,y,w,h=node['rect']
            role=text_role(e,context.position==0)
            if e.role=='title' and node['priority']>=4:role='cover_title' if context.position==0 else 'display'
            e.text_style=e.text_style or TextStyle(role=role,dominant=e.role=='title');e.text_style.role=role if e.role=='title' else e.text_style.role
            rule=policy.roles[e.text_style.role];e.font_size=rule.preferred;e.line_height=rule.line_height
            if node['binding']=='group':w-=2*node['padding']
            e.width=w;e.height=h
        return PreparedCandidate(restore(context.source.copy(),slide),runtime,proposal)
    def adapt(self,context,candidate,runtime,probes):
        if runtime.get('original'):return candidate.model_copy(deep=True)
        result=candidate.model_copy(deep=True);by_id={str(e.id):e for e in result.elements};choices={}
        for e in result.elements:
            if e.kind!='text':continue
            values=sorted(probes[str(e.id)]['variants'],key=lambda v:v['size'],reverse=True)
            if e.protection and e.protection.style:values=[v for v in values if v['size']==e.font_size]
            if not values:raise ValueError('Protected declarative font size lacks a measurement')
            choices[str(e.id)]=values
        for level in range(6):
            heights={str(e.id):choices[str(e.id)][min(level,len(choices[str(e.id)])-1)]['height']+2 for e in result.elements if e.kind=='text'}
            failed=False
            for node in runtime['nodes']:
                x,y,w,h=node['rect'];members=[e for e in result.elements if runtime['element_nodes'].get(str(e.id))==node['id']]
                texts=[e for e in members if e.kind=='text'];pad=node['padding'] if node['binding']=='group' else 0;gap=node['gap']
                total=sum(heights[str(e.id)] for e in texts)+gap*max(0,len(texts)-1)
                if total>h-2*pad+.01:failed=True;break
                cy=y+pad if node['anchor']=='top_left' and node['flow']=='stack' else y+(h-total)/2 if node['anchor']=='center' else y+h-pad-total
                for e in members:
                    if e.kind=='text':
                        e.x=x+pad;e.y=cy;e.width=w-2*pad;e.height=heights[str(e.id)];cy+=e.height+gap
                        e.font_size=choices[str(e.id)][min(level,len(choices[str(e.id)])-1)]['size'];e.z_index=node['layer']
                    elif e.kind=='shape':e.x=x;e.y=y;e.width=w;e.height=h;e.z_index=0 if node['binding']=='group' else node['layer']
                    elif e.kind=='icon':e.x=x+pad;e.y=y+pad;e.width=e.height=min(32,h/4);e.z_index=node['layer']
                    elif e.kind=='image':e.x=x;e.y=y;e.width=w;e.height=h;e.z_index=node['layer']
            if failed:continue
            for e in result.elements:
                if e.kind=='connector':e.x=e.y=0;e.width=context.canvas.width;e.height=context.canvas.height
                elif e.kind=='image' and not (e.protection and e.protection.layout) and e.object_fit=='contain' and e.focal_x==e.focal_y==50:
                    from app.alpha_geometry import fit_visible
                    fit_visible(e,context.resources.image_loader,context.canvas)
                    e.width=min(e.width,context.canvas.width-e.x);e.height=min(e.height,context.canvas.height-e.y)
            return restore(context.source.copy(),result)
        raise ValueError('Declarative regions cannot fit complete content at readable minima')
    def select(self,context,batch,started,cpu,capture=None):
        from app.measured_composition import CORE_REVISION,CompositionFailure,measurement_facts
        reports=[];valid=[]
        for item in batch.candidates:
            report={'strategy':item.proposal.label,'valid':False,'critical':['geometry_validation'] if item.error else item.gate['critical'],'error':item.error,
                'plan_id':self.plan.id}
            if not item.error:
                original_violations=binding_violations(self.compiled.original,item.slide)
                original_violations+=accent_text_collisions(context.deck.copy(),item.slide)+connector_text_collisions(item.slide)
                critical=sorted(set(item.gate['critical']+original_violations));quality=_quality(context,item);quality['policy']=DECLARATIVE_QUALITY;score=quality['score']
                report.update(valid=not critical,critical=critical,score=score,quality=quality,warnings=item.gate['warnings'])
                if report['valid']:valid.append((score,item,report))
            reports.append(report)
        reports += [{'strategy':p.label,'valid':False,'critical':['geometry_validation'],'error':error,'plan_id':self.plan.id} for p,error in batch.failures]
        summary={'version':self.version,'slide_id':str(context.source.copy().id),'slide_position':context.position+1,'candidate_count':len(reports),'candidates':reports,
            'generative_layout_plan':self.plan.model_dump(mode='json'),'compiler_report':self.compiled.report,**batch.instrumentation,
            'seconds':round(time.perf_counter()-started,4),'cpu_seconds':round(time.process_time()-cpu,4),'model_calls':0,'gpu_calls':0,
            'shared_core':{'version':CORE_REVISION,'context':self.diagnostics(context),'measurements':measurement_facts(batch)}}
        if capture:capture(batch.optimized,reports,batch.measurements)
        if not valid:raise CompositionFailure('No declarative candidate passed native geometry, content and preservation gates',summary)
        selected=max(valid,key=lambda v:v[0]);original=next((v for v in valid if v[1].proposal.original),None);reason='highest_measured_declarative_plan_score'
        adapted=[v for v in valid if not v[1].proposal.original]
        if adapted:selected=max(adapted,key=lambda v:v[0]);reason='probe_adapted_plan_preferred_over_unadapted_compiled_draft'
        elif original:selected=original;reason='compiled_original_only_valid_plan'
        score,item,report=selected;retained=[selected]+[v for v in sorted(valid,key=lambda v:v[0],reverse=True) if v is not selected]
        summary.update(fallback=False,selected_strategy=item.proposal.label,score=score,quality=report['quality'],selection_reason=reason,
            original_comparison={'margin':0,'original_score':original[0] if original else None,'best_valid_score':max(v[0] for v in valid)},
            alternatives=[{'strategy':r['strategy'],'score':sc,'quality':r['quality'],'slide':it.slide.model_dump(mode='json')} for sc,it,r in retained[:3]])
        return Slide.model_validate(item.slide.model_dump(mode='json'),context={'canvas':context.canvas}),summary
