"""Bounded passive markup previews. Original bytes are data, never executable code."""
import html
from html.parser import HTMLParser
import math
import re
from xml.etree import ElementTree as ET

from defusedxml.ElementTree import fromstring

CSS_PROPERTIES = set('color background background-color background-image display position top left right bottom width height min-width max-width min-height max-height padding padding-top padding-right padding-bottom padding-left margin margin-top margin-right margin-bottom margin-left gap row-gap column-gap grid-template-columns grid-template-rows align-items align-content justify-content flex flex-direction flex-wrap flex-grow flex-basis font-family font-size font-weight font-style line-height letter-spacing text-align text-transform text-decoration white-space overflow overflow-wrap border border-color border-width border-style border-radius border-top border-bottom border-left border-right box-sizing opacity box-shadow transform transform-origin z-index'.split())
TAG_NAMES=set('div section article main header footer aside p span h1 h2 h3 h4 h5 h6 strong b em i u small ul ol li table thead tbody tr th td blockquote br hr pre code'.split())
SVG_TAGS=set('svg g path rect circle ellipse line polyline polygon text tspan defs linearGradient radialGradient stop clipPath title desc'.split())
SVG_ATTRS=set('id class x y x1 y1 x2 y2 cx cy r rx ry width height d points fill stroke stroke-width stroke-linecap stroke-linejoin opacity fill-opacity stroke-opacity transform viewBox gradientUnits gradientTransform offset stop-color stop-opacity clip-path text-anchor font-family font-size font-weight dx dy preserveAspectRatio'.split())
FONTS={'arial','georgia','verdana','tahoma','trebuchet ms','courier new','sans-serif','serif','monospace'}


def declarations(source):
    values=[]
    for entry in source.split(';')[:256]:
        if ':' not in entry:continue
        key,value=entry.split(':',1);key=key.strip().lower();value=value.strip()
        if key not in CSS_PROPERTIES or len(value)>2048:continue
        if re.search(r'url\s*\(|expression|javascript|behavior|paint\s*\(|attr\s*\(|var\s*\(|[\\@<>{}]',value,re.I):continue
        if re.search(r'[^\w\s#.,()%+*/:\-"\']',value):continue
        if any(abs(float(n))>5000 for n in re.findall(r'(?<![\w#])[-+]?\d+(?:\.\d+)?',value)):continue
        if key=='font-family':
            faces=[f.strip().strip('"\'') for f in value.split(',')]
            if any(f.lower() not in FONTS for f in faces):value='Arial, sans-serif'
        values.append(key+':'+value)
    return ';'.join(values)


def stylesheet(source):
    if len(source)>128000:raise ValueError('CSS превышает лимит 128 000 символов')
    source=re.sub(r'/\*.*?\*/','',source,flags=re.S)
    rules=[]
    for selector,body in re.findall(r'([^{}]+)\{([^{}]*)\}',source)[:256]:
        selector=selector.strip()
        if len(selector)>200 or not re.fullmatch(r'[\w.#* ,>+\-]+',selector) or '@' in selector:continue
        safe=declarations(body)
        if safe:rules.append(selector+'{'+safe+'}')
    return '\n'.join(rules)


class PassiveHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.output=[];self.text=[];self.css=[];self.styles=[];self.blocked=[];self.nodes=0
    def handle_starttag(self,tag,attrs):
        self.nodes+=1
        if self.nodes>2000:raise ValueError('HTML содержит более 2000 элементов')
        if tag=='style':self.styles.append([]);return
        if self.blocked:
            self.blocked.append(tag);return
        if tag in ('script','iframe','object','embed','template','noscript','form','svg'):
            self.blocked.append(tag);return
        if tag not in TAG_NAMES:return
        allowed=[]
        for key,value in attrs:
            value=value or ''
            if key in ('id','class') and re.fullmatch(r'[\w \-]{1,200}',value):allowed.append((key,value))
            if key=='style':allowed.append((key,declarations(value)))
        self.output.append('<'+tag+''.join(f' {k}="{html.escape(v,quote=True)}"' for k,v in allowed)+'>')
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in ('br','hr','img','input','meta','link','embed'):self.handle_endtag(tag)
    def handle_endtag(self,tag):
        if tag=='style' and self.styles:
            self.css.append(stylesheet(''.join(self.styles.pop())));return
        if self.blocked:
            if tag in self.blocked:
                while self.blocked:
                    last=self.blocked.pop()
                    if last==tag:break
            return
        if tag in TAG_NAMES and tag not in ('br','hr'):self.output.append('</'+tag+'>')
    def handle_data(self,data):
        if self.styles:self.styles[-1].append(data)
        elif not self.blocked:
            self.output.append(html.escape(data));self.text.append(data)


def safe_svg(data):
    root=fromstring(data,forbid_dtd=True,forbid_entities=True,forbid_external=True)
    if root.tag.rsplit('}',1)[-1]!='svg':raise ValueError('В файле нет корневого SVG')
    count=0
    def clean(node):
        nonlocal count
        count+=1
        if count>2000:raise ValueError('SVG содержит более 2000 элементов')
        node.tag=node.tag.rsplit('}',1)[-1]
        for key,value in list(node.attrib.items()):
            name=key.rsplit('}',1)[-1]
            if name=='style':
                node.attrib[key]=declarations(value);continue
            allowed=name in SVG_ATTRS and len(value)<=64000 and not re.search(r'[<>\\]|javascript|https?:|file:|data:|expression',value,re.I)
            if 'url' in value.lower() and not re.fullmatch(r'url\(#[A-Za-z][\w-]{0,80}\)',value):allowed=False
            if not allowed:del node.attrib[key]
        if 'font-family' in node.attrib and node.attrib['font-family'].lower() not in FONTS:node.attrib['font-family']='Arial'
        for child in list(node):
            if child.tag.rsplit('}',1)[-1] not in SVG_TAGS:node.remove(child)
            else:clean(child)
    clean(root)
    if 'viewBox' not in root.attrib:
        def dimension(key,default):
            raw=root.attrib.get(key,str(default));match=re.fullmatch(r'([\d.]+)(?:px)?',raw)
            value=float(match[1]) if match else default
            if not math.isfinite(value) or not 0<value<=100000:raise ValueError('Некорректный размер SVG')
            return value
        root.attrib['viewBox']=f'0 0 {dimension("width",1280)} {dimension("height",720)}'
    view=[float(v) for v in re.split(r'[ ,]+',root.attrib['viewBox'].strip())]
    if len(view)!=4 or not all(math.isfinite(v) and abs(v)<=100000 for v in view) or min(view[2:])<=0:raise ValueError('Некорректный viewBox SVG')
    root.attrib.update(xmlns='http://www.w3.org/2000/svg',width='1280',height='720')
    text='\n'.join(''.join(n.itertext()) for n in root.iter() if n.tag=='text')
    return ET.tostring(root,encoding='unicode'),text


def render_markup(data,extension):
    from app.renderers.engine import rendered_page
    if len(data)>1024*1024:raise ValueError('Разметка референса должна быть не больше 1 МиБ')
    source=data.decode('utf-8-sig');css='';warnings=[]
    if extension=='.svg':
        content,text=safe_svg(source)
        warnings.append('Пассивный SVG: скрипты, анимация, внешние ресурсы и неподдержанные элементы исключены')
    elif extension=='.css':
        css=stylesheet(source);text=''
        if not css.strip():raise ValueError('В файле нет поддерживаемых CSS-правил')
        content='<main class="slide"><h1>Образец оформления</h1><section class="card"><h2>Главная мысль</h2><p>Демонстрационный текст для просмотра цвета, типографики и композиции.</p></section></main>'
        warnings.append('CSS показан на демонстрационном слайде; это образец стиля, не исходное содержимое')
    else:
        parser=PassiveHTML();parser.feed(source);parser.close()
        if parser.styles:raise ValueError('В HTML не закрыт блок style')
        content=''.join(parser.output);text='\n'.join(t.strip() for t in parser.text if t.strip());css='\n'.join(parser.css)
        if not content.strip():raise ValueError('В файле нет поддерживаемого пассивного содержимого')
        warnings.append('Пассивный HTML: скрипты, формы, внешние изображения, шрифты и ресурсы исключены; поддержан ограниченный CSS')
    document='<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'"><style>*{box-sizing:border-box}html,body{margin:0;width:1280px;min-height:720px;background:white;font:28px Arial;color:#20354A}.slide{width:1280px;min-height:720px;padding:64px}.card{padding:32px;background:#E7EEF6;border-radius:20px}'+css+'</style><body>'+content+'</body>'
    with rendered_page(document) as page:
        if page.evaluate('document.documentElement.scrollHeight>720 || document.documentElement.scrollWidth>1280'):
            warnings.append('Превью ограничено первым кадром 1280×720; исходный файл и извлечённый текст сохранены полностью')
        image=page.screenshot(type='png')
    return image,text,warnings
