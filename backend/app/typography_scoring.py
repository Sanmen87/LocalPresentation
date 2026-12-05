"""Measured typography heuristics, separate from hard IR/content gates."""
import math
from app.design_system import contrast
from app.typography_layout import preferred_size

WEIGHTS={
    'balanced':{'role_fit':.18,'dominance':.19,'levels':.13,'card_fill':.19,'balance':.08,'line_length':.10,'wrapping':.08,'profile':.05},
    'hierarchy':{'role_fit':.15,'dominance':.30,'levels':.20,'card_fill':.10,'balance':.05,'line_length':.08,'wrapping':.07,'profile':.05},
    'compact':{'role_fit':.15,'dominance':.12,'levels':.10,'card_fill':.28,'balance':.10,'line_length':.10,'wrapping':.10,'profile':.05},
}


def score(candidate,measurements,policy,deck,weight_set='balanced',preferred_family=None):
    rows={r['id']:r for r in measurements if r['kind']=='text' and not r['caption']};texts=[e for e in candidate.elements if e.kind=='text' and e.role not in ('footer','eyebrow')]
    fit=[];comfort=[];wrap=[];profile_scores=[];critical=[]
    for e in texts:
        r=rows[str(e.id)];rule=policy.roles[e.text_style.role];target=preferred_size(e,policy)
        fit.append(max(0,1-abs(e.font_size-target)/max(1,target-rule.minimum+4)))
        if e.font_size<rule.minimum or e.font_size>rule.maximum:critical.append('typography_role_size:'+str(e.id))
        if e.weight not in rule.weights or e.text_align not in rule.alignments or not rule.minimum_line_height<=(e.line_height or 1.22)<=rule.maximum_line_height:critical.append('typography_role_style:'+str(e.id))
        lines=max(1,r['line_count']);chars=r['characters']/lines
        if e.text_style.role in ('body','body_large','lead','supporting_text') and len(e.text)>50:comfort.append(max(0,1-abs(chars-44)/44))
        wrap.append(max(0,1-max(0,lines-(4 if e.role=='title' else 10))/8))
        profile_scores.append(1 if e.weight==rule.preferred_weight else .7)
        for span in e.text_style.spans:
            if not span.color:continue
            bg=candidate.background or deck.theme.background
            panels=[p for p in candidate.elements if p.kind=='shape' and p.container_style!='plain' and p.x<=e.x+e.width/2<=p.x+p.width and p.y<=e.y+e.height/2<=p.y+p.height and p.z_index<e.z_index]
            if panels:bg=max(panels,key=lambda p:p.z_index).fill
            if contrast(span.color,bg)<(3 if e.font_size>=24 or (span.weight or e.weight)>=600 else 4.5):critical.append('span_contrast:'+str(e.id))
    dominant=[e for e in texts if e.text_style.dominant];others=[e for e in texts if not e.text_style.dominant]
    if candidate.composition.visual_emphasis in ('media','diagram'):
        dominance=1 if any(e.kind=='image' for e in candidate.elements) or candidate.semantic_kind=='process' else .5
    elif dominant:
        ratio=max(e.font_size for e in dominant)/max(1,max((e.font_size for e in others),default=24));dominance=min(1,max(0,(ratio-.9)/.7))
    else:dominance=.4
    sizes=sorted({e.font_size for e in texts});levels=min(1,(max(sizes,default=0)-min(sizes,default=0))/28)
    fills=[];heights=[];painted=sum(r['painted_area'] for r in rows.values())
    for panel in candidate.elements:
        if panel.shape_purpose!='semantic_container':continue
        ink=sum(rows[str(e.id)]['painted_area'] for e in texts if e.group_id==panel.group_id)
        occupancy=ink/(panel.width*panel.height);fills.append(max(0,1-abs(occupancy-.5)/.5));heights.append(panel.height)
    mean=sum(heights)/len(heights) if heights else 0
    balance=max(0,1-(math.sqrt(sum((h-mean)**2 for h in heights)/len(heights))/mean if mean else 0))
    average=lambda values:sum(values)/len(values) if values else 1
    components=dict(role_fit=average(fit),dominance=dominance,levels=levels,card_fill=average(fills),balance=balance,line_length=average(comfort),wrapping=average(wrap),profile=.7*average(profile_scores)+.3*int(candidate.composition.layout_family==preferred_family))
    scores={name:round(100*sum(components[k]*w for k,w in weights.items()),3) for name,weights in WEIGHTS.items()}
    return dict(score=scores[weight_set],weight_set=weight_set,weight_comparison=scores,components=components,critical=critical,
        painted_text_area=round(painted,2),card_fill=round(average(fills),4),font_sizes=[e.font_size for e in texts],
        decisions=[dict(element_id=str(e.id),role=e.text_style.role,dominant=e.text_style.dominant,size=e.font_size,weight=e.weight,line_height=e.line_height,lines=rows[str(e.id)]['line_count'],painted_area=rows[str(e.id)]['painted_area']) for e in texts])
