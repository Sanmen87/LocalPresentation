"""Versioned global tokens, separate from actual native slide decisions."""
from app.typography_contracts import TypographyPolicy,RolePolicy

PAIRS={'corporate':('Arial','Arial'),'editorial':('Georgia','Arial'),'educational':('Trebuchet MS','Arial'),
       'technological':('Tahoma','Courier New'),'minimal':('Arial','Arial'),'marketing':('Georgia','Verdana')}
BOUNDS={
    'display':(64,84,100,700,1.05),'hero_statement':(44,72,96,700,1.10),'cover_title':(56,76,96,700,1.05),
    'slide_title':(40,48,64,700,1.12),'section_title':(30,36,42,700,1.15),'card_title':(26,32,38,700,1.14),
    'lead':(28,36,44,400,1.22),'body_large':(28,32,36,400,1.26),'body':(22,28,30,400,1.28),
    'supporting_text':(20,24,26,400,1.28),'caption':(16,18,20,400,1.25),'eyebrow':(16,18,20,700,1.15),
    'quote':(36,52,64,400,1.18),'metric':(64,96,100,700,1.0),'call_to_action':(40,60,76,700,1.12),'footer':(16,16,18,400,1.2)}


def minimum_readable_size(element, policy=None):
    if policy and element.text_style:return policy.roles[element.text_style.role].minimum
    return 16 if element.role in ('footer','eyebrow') else 32 if element.role=='title' else 22


def policy(profile='educational'):
    roles={}
    for name,(minimum,preferred,maximum,weight,line) in BOUNDS.items():
        if profile=='minimal' and name in ('display','cover_title','slide_title'):weight=400
        if profile=='marketing' and name in ('display','cover_title','hero_statement'):preferred=min(maximum,preferred+8)
        if profile=='corporate' and name in ('display','cover_title','hero_statement'):preferred=max(minimum,preferred-8)
        roles[name]=RolePolicy(minimum=minimum,preferred=preferred,maximum=maximum,weights=[400,600,700],preferred_weight=weight,line_height=line,
            minimum_line_height=max(1,round(line-.08,2)),maximum_line_height=min(1.6,round(line+.10,2)),alignments=['left','center','right'])
    return TypographyPolicy(profile=profile,roles=roles,container_mode='balanced' if profile=='corporate' else 'content')


def text_segments(element):
    """Plain strings plus typed marks. Never returns raw/marked-safe HTML."""
    result=[];cursor=0
    for span in element.text_style.spans if element.text_style else []:
        if span.start>cursor:result.append({'text':element.text[cursor:span.start],'weight':None,'color':None})
        result.append({'text':element.text[span.start:span.end],'weight':span.weight,'color':span.color});cursor=span.end
    if cursor<len(element.text):result.append({'text':element.text[cursor:],'weight':None,'color':None})
    return result
