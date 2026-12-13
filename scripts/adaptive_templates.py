"""Build, validate and measure Professional author packages without a project or a GPU."""
import argparse
import hashlib
import json
from pathlib import Path
from uuid import NAMESPACE_URL,uuid5

from PIL import Image,ImageDraw
from app.adaptive import prepare,bind,page,finish
from app.adaptive_director import authored
from app.core import write_json
from app.professional_collection import collection
from app.renderers.engine import export_pdf,inspect_layout,render_html,rendered_page
from app.schemas import Brief,Outline,Presentation
from app.template_packages import MAX_PACKAGE,TemplatePackage,validate_package


def load(path):
    if path.stat().st_size>MAX_PACKAGE:
        raise ValueError('Package exceeds 8 MiB')
    data=path.read_bytes()
    package=TemplatePackage.model_validate_json(data)
    validate_package(package)
    if not package.spec.professional:
        raise ValueError('Professional 2.0 required')
    print(path,hashlib.sha256(data).hexdigest())
    return package


def examples(folder):
    folder.mkdir(exist_ok=True,parents=True)
    schema=TemplatePackage.model_json_schema()
    schema['$schema']='https://json-schema.org/draft/2020-12/schema'
    schema['properties']['version']={'const':'2.0'}
    schema['required'].append('version')
    spec=schema['$defs']['TemplateSpec']
    spec['required']+=['version','tokens','professional']
    spec['properties'].update(version={'const':'2.0'},tokens={'$ref':'#/$defs/ThemeTokens'},
        professional={'$ref':'#/$defs/Professional'},style_profile={'type':'null'},design_prompt={'const':''})
    schema['properties']['fonts']['maxItems']=0
    write_json(folder/'schema.json',schema)
    packages=collection()
    minimal=packages[0].model_dump(mode='json',exclude_defaults=True)
    minimal.update(name='Лабораторный лист',description='Пример четырёх ролей')
    spec=minimal['spec']
    spec.pop('variants',None)
    pro=spec['professional']
    pro.update(key='lab-sheet',concept='Четыре роли на журнальной сетке',
               recipes=[r for r in pro['recipes'] if r['role'] in ('cover','closing','media','statement')])
    for name in ('cover','content','closing'):
        spec[name]={'elements':[next(e for e in spec[name]['elements'] if e['slot']==key) for key in ('title','body')]}
    examples={'minimal':minimal,**{p.spec.professional.key:p.model_dump(mode='json',exclude_defaults=True) for p in packages}}
    hashes={}
    for key,data in examples.items():
        path=folder/(key+'.lps-template.json')
        write_json(path,data)
        package=load(path)
        if key!='minimal':
            assert package==next(p for p in packages if p.spec.professional.key==key)
        hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    write_json(folder/'sha256.json',hashes)


def atlas(package,folder,variant=None,accept=False):
    folder.mkdir(exist_ok=True,parents=True)
    rows=[('Исследование среды','Наблюдения на границе воды и суши'),
          ('Раздел первый','Как меняется берег после дождя'),
          ('Вода оставляет след','Линия на камне показывает недавний уровень воды.'),
          ('Два подхода','Снимок фиксирует детали.','Дневник сохраняет ход наблюдения.'),
          ('Три этапа','Отметить место','Измерить глубину','Записать время'),
          ('В журнале','Погода','Состояние воды','Следы на берегу'),
          ('42%','Доля записей с фотографией в учебном примере.'),
          ('В полевых условиях','Прибор должен помещаться в карман куртки.'),
          ('Вернитесь через неделю','Сравните второй замер с первым.')]
    outline=Outline(slides=[dict(title=t,purpose=t,bullets=b,image_prompt='Portable water meter' if i==7 else '')
                            for i,(t,*b) in enumerate(rows)])
    system=package.spec.professional
    pid=uuid5(NAMESPACE_URL,system.key)
    b=Brief(name=package.name,topic=rows[0][1],slide_count=len(rows),template_id=pid,style='template',
            template_variant=variant,include_images=True,slide_image_policies={8:'required'})
    decisions=authored(package.spec,b,outline)
    deck,spec,plans=prepare(pid,b,outline,package.spec,decisions)
    fonts=bind(deck,spec,b)
    slides=[]
    reports=[]
    for i,d in enumerate(decisions):
        s,r=page(deck,spec,b,outline,i,d,fonts=fonts)
        if accept:
            other,_=page(deck,spec,b,outline,i,d,fonts=fonts)
            if s!=other:
                raise ValueError('Nondeterministic page '+str(i+1))
        slides.append(s)
        reports.append(dict(actual=r['actual'],fallback=r['fallback'],seconds=r['seconds']))
    deck=finish(deck,slides,reports)
    if inspect_layout(deck,None,fonts):
        raise ValueError('Text overflow')
    if Presentation.model_validate_json(deck.model_dump_json())!=deck:
        raise ValueError('IR round trip failed')
    (folder/'deck.json').write_text(deck.model_dump_json(),encoding='utf8')
    (folder/'preview.pdf').write_bytes(export_pdf(deck,None,fonts))
    write_json(folder/'qa.json',dict(plans=plans,reports=reports,duplicate_render=accept))
    sheet=Image.new('RGB',(1260,790),'#e2e4e6')
    draw=ImageDraw.Draw(sheet)
    with rendered_page(render_html(deck,None,fonts)) as browser:
        for i,r in enumerate(reports):
            src=folder/f'{i+1}.png'
            browser.locator('.slide').nth(i).screenshot(path=str(src))
            x,y=i%3*420+5,i//3*262+4
            draw.text((x,y),' / '.join(r['actual'].values()),fill='black')
            sheet.paste(Image.open(src).resize((410,231),Image.Resampling.LANCZOS),(x,y+18))
    sheet.save(folder/'atlas.png')
    if accept and any(r['fallback'] for r in reports):
        raise ValueError('Review fallback in '+str(folder))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['examples','validate','preview','accept'])
    parser.add_argument('path',type=Path)
    parser.add_argument('--out',type=Path,default=Path('test-results/adaptive-v2/components'))
    parser.add_argument('--variant')
    parser.add_argument('--sha256')
    args=parser.parse_args()
    if args.action=='examples':
        examples(args.path)
    else:
        p=load(args.path)
        if args.sha256 and hashlib.sha256(args.path.read_bytes()).hexdigest()!=args.sha256:
            raise ValueError('SHA-256 mismatch')
        if args.action=='preview':
            atlas(p,args.out/p.spec.professional.key,args.variant)
        elif args.action=='accept':
            for v in [None,*(v.id for v in p.spec.variants)]:
                atlas(p,args.out/p.spec.professional.key/(v or 'default'),v,True)
