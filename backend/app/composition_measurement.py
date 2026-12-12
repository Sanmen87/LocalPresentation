"""Shared Chromium measurement implementation; trusted static code only."""
from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import platform

from app.composition_context import canonical, digest, MEASUREMENT_REVISION


def implementation_signature():
    root=Path(__file__).parent
    files=(Path(__file__),*sorted((root/'renderers').glob('*.py')),*sorted((root/'renderers').glob('*.j2')),
           *(root/name for name in ('block_effects.py','backgrounds.py','visual.py','fonts.py','typography_fonts.py','typography_policy.py','icons.py','canvas.py')))
    value=b''.join(p.read_bytes() for p in files)
    return digest(value+platform.platform().encode())


class MeasurementSession:
    """Execution-scoped bounded intrinsic-facts cache, never a global user cache.

    Final geometry/overflow/painted rows are ALWAYS read from Chromium, including
    protected objects. Only matching intrinsic widths and auto-height size probes
    are reused. Position/allocated-height edits still receive fresh final QA.
    """
    def __init__(self,max_bytes=4*1024*1024):
        if not 0<=max_bytes<=8*1024*1024:raise ValueError('Measurement cache exceeds its bounded budget')
        self.max_bytes=max_bytes;self.entries=OrderedDict();self.bytes=0;self.peak_bytes=0;self.evictions=0

    def view(self,bases):
        return {key:deepcopy(value[0]) for key,value in self.entries.items() if key.split(':',2)[1] in bases}

    def merge(self,added,used):
        for key in used:
            if key in self.entries:self.entries.move_to_end(key)
        for key,value in added.items():
            size=len(key.encode())+len(canonical(value).encode())
            if size>self.max_bytes:continue
            old=self.entries.pop(key,None)
            if old:self.bytes-=old[1]
            while self.entries and self.bytes+size>self.max_bytes:
                _,(_,count)=self.entries.popitem(last=False);self.bytes-=count;self.evictions+=1
            self.entries[key]=(deepcopy(value),size);self.bytes+=size;self.peak_bytes=max(self.peak_bytes,self.bytes)

    def stats(self):
        return dict(cache_bytes=self.bytes,cache_peak_bytes=self.peak_bytes,cache_entries=len(self.entries),cache_evictions=self.evictions,cache_limit_bytes=self.max_bytes)


def resource_signature(deck,candidates,image_loader,font_loader,context):
    if context is not None:
        return context.resources.sha256,context.resources.embedded_faces_only
    from app.fonts import referenced_fonts
    temporary=deck.model_copy(update={'slides':candidates});resources=[]
    for kind,identities,loader in (
        ('font',referenced_fonts(temporary),font_loader),
        ('image',{str(e.asset_id) for s in candidates for e in s.elements if e.kind=='image' and e.asset_id},image_loader)):
        if identities and loader is None:raise ValueError('Measurement resources require their project-scoped loader')
        for identity in sorted(identities):resources.append((kind,identity,digest(loader(identity))))
    embedded=all(e.font_asset_id or deck.theme.font_asset_id and not e.font_family for s in candidates for e in s.elements if e.kind=='text')
    return digest(canonical(resources)),bool(embedded)


def probe_base(element,render_signature):
    # Auto-height probes reset these geometry fields. Actual width and size are
    # added to each key in Chromium. Final positions/clipping are never cached.
    value=element.model_dump(mode='json',exclude={'id','x','y','width','height','font_size'})
    return digest(canonical({'element':value,'render':render_signature}))

def measure(deck,candidates,plans,policy,adapt,image_loader=None,font_loader=None,*,session=None,context=None):
    """Six candidates, six size probes/text, two batched measurement rounds; one browser.

    Probe nodes are trusted clones of escaped text, removed before final QA.
    Font-face bytes are verified before rendering; CDP checks actual custom faces.
    """
    if not 1<=len(candidates)<=6:raise ValueError('Typography candidate budget exceeded')
    from app.renderers.engine import rendered_page, render_html
    from app.typography_layout import preferred_size
    session=session or MeasurementSession()
    resource_hash,cacheable=resource_signature(deck,candidates,image_loader,font_loader,context)
    cacheable=cacheable and session.max_bytes>0
    implementation=implementation_signature()
    render_inputs={'revision':MEASUREMENT_REVISION,'implementation':implementation,
        'resources':resource_hash,'theme':deck.theme.model_dump(mode='json'),'language':deck.language,'canvas':[deck.width,deck.height]}
    if deck.canvas:
        from app.canvas import CanvasContext
        render_inputs['canvas_identity']=CanvasContext.from_presentation(deck).identity()
    render_signature=digest(canonical(render_inputs))
    requests=[]
    for candidate, plan in zip(candidates, plans):
        entries={}
        if plan.get('original'):
            requests.append(entries)
            continue
        for e in candidate.elements:
            if e.kind!='text':continue
            r=policy.roles[e.text_style.role if e.text_style else e.role if e.role in ('footer','eyebrow') else 'body'];target=preferred_size(e,policy) if e.text_style else e.font_size
            if deck.canvas and e.protection and e.protection.style:target=e.font_size
            sizes=sorted({r.minimum,*[round(r.minimum+(target-r.minimum)*i/5) for i in range(1,6)]})
            entries[str(e.id)]={'sizes':sizes,'target':target,'cache_base':probe_base(e,render_signature),
                **({'fixed_width':e.width} if deck.canvas and e.protection and e.protection.layout else {})}
        requests.append(entries)
    with rendered_page(render_html(deck.model_copy(update={'slides':candidates}),image_loader,font_loader)) as page:
        bases={v['cache_base'] for request in requests for v in request.values()}
        view=session.view(bases) if cacheable else {}
        result=page.evaluate("""({requests,plans,cache,cacheable,browserVersion}) => {
          const facts={...cache},added={},used=[];
          const counts={probe_cache_hits:0,probe_cache_misses:0,intrinsic_cache_hits:0,intrinsic_cache_misses:0};
          function obtain(key,kind,measure){
            used.push(key);
            if(cacheable&&Object.hasOwn(facts,key)){counts[kind+'_cache_hits']++;return facts[key];}
            counts[kind+'_cache_misses']++;const value=measure();
            if(cacheable){facts[key]=value;added[key]=value;}return value;
          }
          const slides=[...document.querySelectorAll('.slide')];
          const probeRoot=document.createElement('div'); probeRoot.id='typography-probes';document.body.append(probeRoot);
          const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');const batches=[];
          for(let index=0;index<slides.length;index++) {
            const slide=slides[index],nodes=new Map([...slide.querySelectorAll('[data-kind=text]')].map(e=>[e.dataset.elementId,e]));
            const widths={},itemRequests=requests[index],groups=plans[index].groups;
            if(plans[index].original){batches.push({jobs:[],widths});continue;}
            for(const g of groups) {
              let natural=0;
              for(const [id,e] of nodes) if(e.dataset.groupId===g.id) {
                const css=getComputedStyle(e);ctx.font=`${css.fontWeight} ${itemRequests[id].target}px ${css.fontFamily}`;
                const request=itemRequests[id],key='intrinsic:'+request.cache_base+':'+browserVersion+':'+request.target;
                const width=obtain(key,'intrinsic',()=>Math.max(...e.textContent.split('\\n').map(s=>ctx.measureText(s).width)));
                natural=Math.max(natural,width);
              }
              widths[g.id]=plans[index].process||plans[index].fixed_group_widths?g.width:Math.min(g.width,Math.max(Math.min(220,g.width),Math.ceil(natural)+2*g.padding+(g.leading||0)+8));
            }
            const jobs=[];
            for(const [id,e] of nodes) for(const size of itemRequests[id].sizes) {
              const group=groups.find(g=>g.id===e.dataset.groupId);let width=e.clientWidth;
              if(group)width=widths[group.id]-2*group.padding-(group.leading||0);
              if(itemRequests[id].fixed_width!==undefined)width=itemRequests[id].fixed_width;
              const key='probe:'+itemRequests[id].cache_base+':'+browserVersion+':'+width+':'+size;
              jobs.push({id,size,key,e,width});
            }
            batches.push({jobs,widths});
          }
          // Build all misses before reading their layout, as in the original
          // single probe round. Duplicated jobs share the same actual probe.
          const pending=new Map();
          for(const batch of batches)for(const job of batch.jobs){
            if(cacheable&&Object.hasOwn(facts,job.key)||cacheable&&pending.has(job.key))continue;
            const copy=job.e.cloneNode(true);
            Object.assign(copy.style,{position:'absolute',left:'-20000px',top:'0px',height:'auto',maxHeight:'none',width:job.width+'px',fontSize:job.size+'px',overflow:'visible',transform:'none'});
            probeRoot.append(copy);job.copy=copy;
            if(cacheable)pending.set(job.key,copy);
          }
          const output=batches.map(batch=>{const values={group_widths:batch.widths};for(const job of batch.jobs){
            const measured=obtain(job.key,'probe',()=>{
              const e=cacheable?pending.get(job.key):job.copy,range=document.createRange();range.selectNodeContents(e);
              const rects=[...range.getClientRects()].filter(r=>r.width>0),height=Math.max(e.getBoundingClientRect().height,e.scrollHeight);
              return {size:job.size,height,line_count:Math.max(1,new Set(rects.map(r=>Math.round(r.y))).size),width:e.clientWidth};
            });
            (values[job.id] ||= {variants:[]}).variants.push({...measured});}return values;});
          probeRoot.remove();return {probes:output,added,used,counts};
        }""",{'requests':requests,'plans':plans,'cache':view,'cacheable':cacheable,'browserVersion':page.context.browser.version})
        probes=result['probes'];session.merge(result['added'],result['used'])
        optimized=[];adaptation_errors={}
        for index,(s,plan,probe) in enumerate(zip(candidates,plans,probes)):
            try:optimized.append(adapt(s,plan,probe,policy))
            except ValueError as error:
                if not deck.canvas:raise
                # This private failed draft is still measured for diagnostics,
                # but is explicitly invalidated; never promoted to an original.
                optimized.append(s.model_copy(deep=True));adaptation_errors[str(index)]=str(error)[:500]
        updates=[[dict(id=str(e.id),x=e.x,y=e.y,width=e.width,height=e.height,size=e.font_size) for e in s.elements if e.kind!='connector'] for s in optimized]
        page.evaluate("""updates=>{[...document.querySelectorAll('.slide')].forEach((slide,i)=>{for(const u of updates[i]){const e=slide.querySelector(`[data-element-id="${u.id}"]`);Object.assign(e.style,{left:u.x+'px',top:u.y+'px',width:u.width+'px',height:u.height+'px',fontSize:u.size+'px'});}})}""",updates)
        measured=page.locator('.slide').evaluate_all("""slides=>slides.map(slide=>{const outer=slide.getBoundingClientRect();return [...slide.querySelectorAll('.element,.effect-caption')].map(e=>{
          const r=e.getBoundingClientRect(),lines=new Map();if(e.dataset.kind==='text'){const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);while(walker.nextNode()){const range=document.createRange();range.selectNodeContents(walker.currentNode);for(const q of range.getClientRects()){if(q.width<=0)continue;const key=Math.round(q.y);const previous=lines.get(key);lines.set(key,previous?{x:Math.min(previous.x,q.x),right:Math.max(previous.right,q.right),height:Math.max(previous.height,q.height)}:{x:q.x,right:q.right,height:q.height});}}}
          return {id:e.dataset.elementId||e.closest('[data-element-id]').dataset.elementId,caption:e.classList.contains('effect-caption'),kind:e.dataset.kind||'caption',x:r.x-outer.x,y:r.y-outer.y,width:r.width,height:r.height,scroll_height:e.scrollHeight,scroll_width:e.scrollWidth,client_height:e.clientHeight,client_width:e.clientWidth,
            painted_area:[...lines.values()].reduce((s,l)=>s+(l.right-l.x)*l.height,0),line_count:lines.size,max_line_width:Math.max(0,...[...lines.values()].map(l=>l.right-l.x)),characters:Array.from(e.textContent||'').length};});})""")
        cdp=page.context.new_cdp_session(page);cdp.send('DOM.enable');cdp.send('CSS.enable');document=cdp.send('DOM.getDocument')['root']['nodeId'];audit={}
        for s in optimized:
            for e in s.elements:
                if e.kind!='text' or not e.font_asset_id or str(e.font_asset_id) in audit:continue
                node=cdp.send('DOM.querySelector',{'nodeId':document,'selector':f'.slide [data-element-id="{e.id}"]'})['nodeId']
                used=cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node})['fonts'];audit[str(e.font_asset_id)]=used
                if any(not f['isCustomFont'] and f['glyphCount'] for f in used):raise ValueError('Actual typography rendering used an unembedded fallback font')
        cdp.detach()
        return optimized,measured,probes,{'browser_sessions':1,'measurement_rounds':2,'font_probes':sum(len(v['variants']) for p in probes for k,v in p.items() if k!='group_widths'),'font_audit':audit,
            **result['counts'],**session.stats(),'actual_font_probes':result['counts']['probe_cache_misses'],
            'cacheable_embedded_faces':cacheable,'measurement_revision':MEASUREMENT_REVISION,'measurement_implementation_sha256':implementation,
            **({'adaptation_errors':adaptation_errors} if adaptation_errors else {})}
