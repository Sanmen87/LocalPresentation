"""Approximate passive Office previews, never an Office process or lossless import."""
import base64
import html
from posixpath import normpath

from defusedxml.ElementTree import fromstring

from app.assets import normalize_image
from app.renderers.engine import rendered_page

NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
REL='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed'


def xml(data):return fromstring(data,forbid_dtd=True,forbid_entities=True,forbid_external=True)


def preview_pptx(archive,slides):
    names=set(archive.namelist());palette={};fonts=[]
    if 'ppt/theme/theme1.xml' in names:
        theme=xml(archive.read('ppt/theme/theme1.xml'))
        for node in theme.findall('.//a:clrScheme/*',NS):
            child=next(iter(node),None)
            if child is not None:
                color=child.get('val') if child.tag.endswith('srgbClr') else child.get('lastClr')
                if color and len(color)==6 and all(c in '0123456789abcdefABCDEF' for c in color):palette[node.tag.rsplit('}',1)[-1]]='#'+color
        fonts=list(dict.fromkeys(n.get('typeface') for n in theme.findall('.//a:fontScheme//a:latin',NS) if n.get('typeface')))
    presentation=xml(archive.read('ppt/presentation.xml')) if 'ppt/presentation.xml' in names else None
    dimensions=presentation.find('p:sldSz',NS) if presentation is not None else None
    cx=int(dimensions.get('cx',12192000)) if dimensions is not None else 12192000
    cy=int(dimensions.get('cy',6858000)) if dimensions is not None else 6858000
    if not 0<cx<100000000 or not 0<cy<100000000:raise ValueError('Некорректный размер слайда PPTX')
    scale=min(1280/cx,720/cy);ox=(1280-cx*scale)/2;oy=(720-cy*scale)/2
    def color(node,default):
        if node is None:return default
        direct=node.find('a:srgbClr',NS);scheme=node.find('a:schemeClr',NS)
        value=direct.get('val','') if direct is not None else ''
        if len(value)==6 and all(c in '0123456789abcdefABCDEF' for c in value):return '#'+value
        return palette.get(scheme.get('val'),default) if scheme is not None else default
    def box(node):
        transform=node.find('.//a:xfrm',NS)
        if transform is None:return None
        off=transform.find('a:off',NS);extent=transform.find('a:ext',NS)
        if off is None or extent is None:return None
        x=ox+int(off.get('x',0))*scale;y=oy+int(off.get('y',0))*scale
        w=int(extent.get('cx',0))*scale;h=int(extent.get('cy',0))*scale
        if w<=0 or h<=0:return None
        x=max(0,min(1279,x));y=max(0,min(719,y));return x,y,min(w,1280-x),min(h,720-y)
    sample={round(i*(len(slides)-1)/min(7,len(slides)-1)) for i in range(min(8,len(slides)))} if len(slides)>1 else {0}
    sections=[];unsupported=0;images=0;placeholders=0
    for index,name in enumerate(slides):
        if index not in sample:continue
        root=xml(archive.read(name));tree=root.find('p:cSld/p:spTree',NS);parts=[]
        bg=color(root.find('p:cSld/p:bg/p:bgPr/a:solidFill',NS),palette.get('lt1','#FFFFFF'))
        relationships={}
        relpath=name.rsplit('/',1)[0]+'/_rels/'+name.rsplit('/',1)[-1]+'.rels'
        if relpath in names:
            for relation in xml(archive.read(relpath)):
                if relation.get('TargetMode')!='External':relationships[relation.get('Id')]=normpath('ppt/slides/'+relation.get('Target',''))
        for node in list(tree) if tree is not None else []:
            kind=node.tag.rsplit('}',1)[-1]
            if kind not in ('sp','pic','graphicFrame','grpSp'):continue
            coords=box(node)
            if not coords:unsupported+=1;continue
            x,y,w,h=coords;style=f'position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;overflow:hidden;'
            if kind=='pic':
                blip=node.find('.//a:blip',NS);target=relationships.get(blip.get(REL)) if blip is not None else None
                suffix=target.rsplit('.',1)[-1].lower() if target else ''
                mime={'png':'image/png','jpg':'image/jpeg','jpeg':'image/jpeg','webp':'image/webp'}.get(suffix)
                if mime and target in names:
                    data,media,_,_=normalize_image(archive.read(target),mime);uri='data:'+media+';base64,'+base64.b64encode(data).decode()
                    parts.append(f'<img style="{style}object-fit:contain" src="{uri}">');images+=1
                else:unsupported+=1
                continue
            if kind!='sp':unsupported+=1;continue
            placeholders+=len(node.findall('.//p:ph',NS))
            fill=color(node.find('p:spPr/a:solidFill',NS),'transparent')
            preset=node.find('p:spPr/a:prstGeom',NS)
            radius='50%' if preset is not None and preset.get('prst')=='ellipse' else '16px' if preset is not None and preset.get('prst')=='roundRect' else '0'
            paragraphs=[]
            for paragraph in node.findall('.//a:p',NS):
                value=''.join(n.text or '' for n in paragraph.findall('.//a:t',NS))
                if value:paragraphs.append(html.escape(value))
            props=node.find('.//a:rPr',NS);pts=int(props.get('sz',2400))/100 if props is not None else 24
            size=max(8,min(140,pts*914400*scale/72))
            ink=color(props.find('a:solidFill',NS) if props is not None else None,palette.get('dk1','#202924'))
            weight='700' if props is not None and props.get('b')=='1' else '400'
            parts.append(f'<div style="{style}background:{fill};border-radius:{radius};font:{weight} {size}px Arial;color:{ink};white-space:pre-wrap;padding:4px">'+ '<br>'.join(paragraphs)+'</div>')
        sections.append(f'<section class="pptx-page" style="position:relative;width:1280px;height:720px;overflow:hidden;background:{bg}">'+''.join(parts)+'</section>')
    document='<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'; base-uri \'none\'"><style>*{box-sizing:border-box}html,body{margin:0}</style>'+''.join(sections)
    with rendered_page(document) as page:
        previews=[(index+1,page.locator('.pptx-page').nth(i).screenshot(type='png')) for i,index in enumerate(sorted(sample))]
    metadata={'preview_mode':'approximate_pptx','slide_size_emu':[cx,cy],'theme_colors':palette,'theme_fonts':fonts[:12],
              'layout_parts':len([n for n in names if n.startswith('ppt/slideLayouts/') and n.endswith('.xml')]),
              'master_parts':len([n for n in names if n.startswith('ppt/slideMasters/') and n.endswith('.xml')]),
              'sample_placeholders':placeholders,'sample_images':images,'sample_unsupported':unsupported}
    return previews,metadata
