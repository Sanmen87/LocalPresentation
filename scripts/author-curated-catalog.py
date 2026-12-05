"""Author twenty original IR template families; no remote assets or model calls."""
import copy
import json
from uuid import UUID, uuid5

from app.core import ROOT
from app.schemas import TemplateSpec
from app.themes import PALETTES, COLOR_KEYS

NAMESPACE = UUID('441f06f1-dc99-4c7a-a6ed-a7a91f8eab38')

# key, name, topic, composition, colors (bg/surface/text/title/accent/muted/on-accent), fonts
DESIGNS = [
 ('swiss_grid', 'Швейцарская сетка', 'focus', 'swiss', ['#FBFAF6','#EDEBE4','#292927','#151513','#C43526','#64645E','#FFFFFF'], ['Arial','Verdana']),
 ('journal_columns', 'Журнал · Полоса', 'creative', 'journal', ['#F8F1E7','#E8DDCB','#40382F','#29231D','#9F462C','#766859','#FFFFFF'], ['Georgia','Arial']),
 ('venture_launch', 'Venture · Старт', 'business', 'venture', ['#132525','#243B38','#E3EEE6','#FFFFFF','#C3E67D','#A4BDAF','#172B25'], ['Trebuchet MS','Arial']),
 ('saas_product', 'SaaS · Продукт', 'technology', 'product', ['#F5F7FF','#E4EAF9','#303B58','#19274D','#3654C8','#68749A','#FFFFFF'], ['Trebuchet MS','Tahoma']),
 ('neural_spectrum', 'Нейро · Спектр', 'technology', 'spectrum', ['#191A31','#292B49','#E3E4F6','#FFFFFF','#BBA9FA','#A9AECF','#25213B'], ['Verdana','Arial']),
 ('research_evidence', 'Исследование · Доказательство', 'education', 'research', ['#FAF8F1','#E9E8DF','#323A42','#1C3047','#2A607D','#6A7478','#FFFFFF'], ['Georgia','Tahoma']),
 ('lesson_notes', 'Урок · Конспект', 'education', 'notes', ['#FFF9EE','#ECE7D8','#39434B','#263F57','#35658B','#717A7E','#FFFFFF'], ['Trebuchet MS','Arial']),
 ('practice_sticky', 'Практикум · Стикеры', 'education', 'sticky', ['#FFF8E8','#F1E1AF','#493D2D','#352C20','#946025','#84704D','#FFFFFF'], ['Verdana','Tahoma']),
 ('academy_chapter', 'Академия · Тезис', 'education', 'academy', ['#F2F4EC','#DDE5D2','#344535','#233A28','#426B46','#74816C','#FFFFFF'], ['Georgia','Verdana']),
 ('annual_balance', 'Годовой отчёт · Баланс', 'business', 'report', ['#F7F9FA','#E5EBEF','#344652','#152F43','#286A83','#71848D','#FFFFFF'], ['Tahoma','Arial']),
 ('strategy_route', 'Стратегия · Маршрут', 'business', 'route', ['#F6F8FD','#E2E9F5','#35425E','#203453','#385E9E','#737E9B','#FFFFFF'], ['Trebuchet MS','Verdana']),
 ('consulting_solution', 'Консалтинг · Решение', 'business', 'consulting', ['#F7F2EB','#E8DED2','#423B33','#302920','#8C5D38','#7C7062','#FFFFFF'], ['Georgia','Arial']),
 ('brand_accent', 'Бренд · Акцент', 'creative', 'brand', ['#F4EEFF','#E4D9F5','#3D3150','#24182F','#6C3D98','#81718E','#FFFFFF'], ['Verdana','Arial']),
 ('atelier_space', 'Ателье · Пространство', 'creative', 'atelier', ['#F4F2E9','#E5E3D8','#3B3D35','#22251F','#806346','#828477','#FFFFFF'], ['Arial','Georgia']),
 ('portfolio_frame', 'Портфолио · Кадр', 'creative', 'portfolio', ['#252727','#363A38','#E3E8E2','#FFFFFF','#F1B77F','#A9B2AA','#352A21'], ['Trebuchet MS','Tahoma']),
 ('data_signal', 'Данные · Сигнал', 'technology', 'data', ['#F4F8FB','#E0EBF3','#344D60','#143852','#246A96','#6C8597','#FFFFFF'], ['Courier New','Arial']),
 ('terminal_protocol', 'Терминал · Протокол', 'technology', 'terminal', ['#13221C','#20382B','#D9EFDC','#F0FFF1','#8FD49B','#A1B9A5','#14251A'], ['Courier New','Verdana']),
 ('manifest_contrast', 'Манифест · Контраст', 'focus', 'manifest', ['#FBF5EE','#EADFD5','#38302D','#201A18','#AE3B2E','#827068','#FFFFFF'], ['Tahoma','Arial']),
 ('balance_air', 'Баланс · Воздух', 'focus', 'balance', ['#FAF9F3','#E4ECE4','#3A4B43','#263D33','#4F7A65','#7B8C81','#FFFFFF'], ['Georgia','Tahoma']),
 ('event_pulse', 'Событие · Импульс', 'focus', 'event', ['#37295C','#4E3D77','#EAE2F7','#FFFFFF','#D6EE9A','#C0B0DA','#343D24'], ['Trebuchet MS','Arial']),
]
DESCRIPTIONS = {
 'swiss': 'Строгая модульная сетка, контрастный геометрический акцент и крупная типографика для ясных тезисов.',
 'journal': 'Журнальная колонка, книжный заголовок и широкие поля для историй, обзоров и интервью.',
 'venture': 'Тёмный инвестиционный питч с заметным акцентом, крупными тезисами и компактными карточками.',
 'product': 'Продуктовая подача: чистая сетка и абстрактный интерфейсный модуль для SaaS и запусков.',
 'spectrum': 'Тёмная основа, мягкое спектральное свечение и спокойные светлые панели для AI и инноваций.',
 'research': 'Редакционная научная подача с полями, правилами и структурой для аргументов и выводов.',
 'notes': 'Светлый учебный конспект с цветными закладками, крупными разделами и читаемыми тезисами.',
 'sticky': 'Тёплое рабочее полотно со стикерами для упражнений, обсуждений и групповой практики.',
 'academy': 'Книжная академическая композиция с боковым акцентом для курсов, лекций и исследований.',
 'report': 'Структурированный отчёт: широкие полосы, сдержанные поля и аккуратное деление на блоки.',
 'route': 'Последовательность и направление: модульные узлы и горизонтальный ритм для стратегии и планов.',
 'consulting': 'Консалтинговая вёрстка с боковой панелью, строгими линиями и ясной иерархией решений.',
 'brand': 'Выразительный брендовый язык: мягкие капсулы, контрастные панели и свободные поля.',
 'atelier': 'Архитектурная подача с тонкими рамками и пространственной сеткой для проектов и кейсов.',
 'portfolio': 'Тёмное портфолио с тёплым акцентом и крупным модулем для проектов и результатов.',
 'data': 'Моноширинные заголовки, точечная сетка и ритм диаграммы для аналитики и технических обзоров.',
 'terminal': 'Тёмный терминальный стиль с моноширинными заголовками для кода, API и протоколов.',
 'manifest': 'Смелая геометрия, масштабный заголовок и один сильный акцент для идей и манифестов.',
 'balance': 'Воздушная композиция с мягкими овальными свечениями для спокойного рассказа и выводов.',
 'event': 'Контрастная событийная подача с крупным шрифтом и ступенчатым ритмом для выступлений.',
}


def build_row(index, design):
    key, name, category, style, values, fonts = design
    tid = uuid5(NAMESPACE, key); colors = dict(zip(COLOR_KEYS, values))
    serial = 0
    def element(slot, kind, x, y, w, h, color='foreground', fill='surface', **kwargs):
        nonlocal serial
        serial += 1
        e = {'id': str(uuid5(tid, f'block-{serial}')), 'kind': kind,
             'role': 'title' if slot == 'title' else 'footer' if slot == 'page' else 'decoration' if slot == 'decoration' else 'body',
             'x': x, 'y': y, 'width': w, 'height': h, 'color': colors[color], 'fill': colors[fill],
             'z_index': 0 if kind == 'shape' else 3, **kwargs}
        b = {'slot': slot, 'element': e}
        if kind == 'text':
            e.setdefault('text', 'Title' if slot == 'title' else '01 / 03' if slot == 'page' else 'Text')
            e.setdefault('weight', 700 if slot == 'title' else 400)
            b['color_token'] = color
            b['typography_role'] = 'caption' if slot == 'page' else 'title' if slot == 'title' else 'body'
        if kind == 'shape': b['fill_token'] = fill
        return b
    def shape(x,y,w,h,fill='surface',radius=0): return element('decoration','shape',x,y,w,h,fill=fill,radius=radius)
    def text(slot,x,y,w,h,color='foreground',**kw): return element(slot,'text',x,y,w,h,color=color,**kw)
    def panel_art(x=862,y=156,w=326,h=372):
        art = [shape(x,y,w,h,radius=24)]
        if style in ('swiss','manifest'):
            art = [shape(x,y,w,h,'accent',0 if style=='swiss' else 180),shape(x+34,y+44,w-68,12,'on_accent'),shape(x+34,y+h-56,w-68,12,'on_accent')]
        elif style in ('journal','research','atelier','academy'):
            art = [shape(x,y,w,2,'muted'),shape(x,y+h-2,w,2,'muted'),shape(x,y,2,h,'muted'),shape(x+w-2,y,2,h,'muted'),
                   shape(x+24,y+24,w-48,h-48),shape(x+48,y+48,5,h-96,'accent')]
        elif style in ('notes','sticky'):
            art = [shape(x,y+24,w-20,h-24,radius=10),shape(x+24,y,w-24,h-56,'accent',10),shape(x+48,y+56,w-80,8,'on_accent'),shape(x+48,y+80,w-120,8,'on_accent')]
        elif style in ('product','terminal'):
            art = [shape(x,y,w,h,radius=18),shape(x,y,w,48,'accent',18)]
            art += [shape(x+22+j*20,y+18,10,10,'on_accent',5) for j in range(3)]
            art += [shape(x+28,y+90+j*46,w-56-j*35,12,'accent',4) for j in range(4)]
        elif style in ('data','report','event'):
            art = [shape(x,y,w,h,radius=12)]
            art += [shape(x+22+j*(w-44)/4,y+h-36-(j+1)*54,(w-64)/4,(j+1)*54,'accent',6) for j in range(4)]
        elif style=='route':
            art=[shape(x+20,y+110,w-40,4,'accent')]
            art += [shape(x+20+j*(w-80)/2,y+78,56,68,'accent',12) for j in range(3)]
            art += [shape(x+20,y+210,w-40,12),shape(x+20,y+246,w-80,12)]
        elif style in ('venture','spectrum','brand','balance'):
            art = [shape(x,y,w,h,radius=60),shape(x+40,y+48,w-80,w-80,'accent',140),shape(x+72,y+80,w-144,w-144,'surface',120)]
        elif style in ('consulting','portfolio'):
            art=[shape(x,y,w,h,'accent',12),shape(x+28,y+32,w-56,h-64,'background',6),shape(x+52,y+56,w-104,8,'accent')]
        return art
    def layout(which):
        title_x = 88 if style in ('academy','consulting') else 64
        blocks=[]
        # A restrained shared rule differs from the original gradient-only catalog.
        if style in ('academy','consulting'): blocks += [shape(0,0,24,720,'accent')]
        elif style in ('notes','sticky'): blocks += [shape(64,28,144,12,'accent',6),shape(224,28,72,12)]
        elif style in ('research','atelier','journal'): blocks += [shape(64,32,1152,2,'muted')]
        elif style in ('venture','event'): blocks += [shape(64,40,80,10,'accent',5)]
        else: blocks += [shape(64,36,48,6,'accent',3)]
        if which in ('cover','closing'):
            tx,ty,tw,th=64,112,728,224
            bx,by,bw,bh=64,382,728,244
            align='left';title_color='heading'
            if style=='swiss':
                blocks += [shape(64,112,144,144,'accent'),shape(248,112,368,4,'muted')]
                tx,ty,tw,th=64,316,552,310;bx,by,bw,bh=704,144,512,472
            elif style=='journal':
                tx,ty,tw,th=64,100,1152,176;bx,by,bw,bh=64,336,744,304
                blocks += panel_art(928,336,240,272)
            elif style=='venture':
                tx,ty,tw,th=64,108,1152,200;bx,by,bw,bh=64,364,748,280
                blocks += panel_art(928,364,264,264)
            elif style=='product':
                tx,ty,tw,th=64,112,688,224;bx,by,bw,bh=64,376,688,272
                blocks += panel_art(816,112,400,504)
            elif style=='spectrum':
                tx,ty,tw,th=96,120,1088,200;bx,by,bw,bh=200,360,880,272;align='center'
                blocks += [shape(64,584,48,48,'accent',24),shape(1168,88,48,48,'accent',24)]
            elif style in ('research','academy'):
                tx,ty,tw,th=title_x,112,472,420;bx,by,bw,bh=656,192,536,432
                blocks += [shape(600,112,2,512,'muted')]
            elif style=='notes':
                tx,ty,tw,th=64,104,1152,176;bx,by,bw,bh=104,372,1072,244
                blocks += [shape(64,324,1152,316,radius=18),shape(96,308,144,32,'accent',8)]
            elif style=='sticky':
                tx,ty,tw,th=64,104,1152,176
                for j in range(3):
                    x=64+392*j
                    blocks += [shape(x,336,368,304,radius=16),shape(x+24,316,72,32,'accent',8),text('body',x+24,388,320,228,font_size=26)]
            elif style=='report':
                tx,ty,tw,th=64,104,1152,176;bx,by,bw,bh=104,360,1072,268
                blocks += [shape(64,320,1152,328,radius=10),shape(64,320,1152,8,'accent')]
            elif style=='route':
                tx,ty,tw,th=64,100,1152,176
                blocks += [shape(112,338,1056,4,'accent')]
                for j in range(3):
                    x=64+392*j
                    blocks += [shape(x+24,316,48,48,'accent',12),text('body',x+24,404,320,236,font_size=26)]
            elif style=='consulting':
                blocks += [shape(0,0,464,720,'accent')]
                tx,ty,tw,th=48,136,384,464;title_color='on_accent';bx,by,bw,bh=528,192,664,432
            elif style=='brand':
                blocks += [shape(64,96,1152,252,radius=64)]
                tx,ty,tw,th=112,132,1056,184;bx,by,bw,bh=160,412,960,232;align='center'
            elif style=='atelier':
                blocks += [shape(48,48,1184,2,'muted'),shape(48,650,1184,2,'muted'),shape(48,48,2,604,'muted'),shape(1230,48,2,604,'muted')]
                tx,ty,tw,th=80,160,1120,232;bx,by,bw,bh=80,448,1120,192
            elif style=='portfolio':
                blocks += [shape(840,0,440,720,'accent')]+panel_art(912,136,264,432)
                tx,ty,tw,th=64,112,712,224;bx,by,bw,bh=64,376,712,272
            elif style=='data':
                tx,ty,tw,th=64,104,1152,176;bx,by,bw,bh=64,320,688,328
                blocks += panel_art(816,320,400,328)
            elif style=='terminal':
                blocks += [shape(64,80,1152,568,radius=20),shape(64,80,1152,36,'accent',12)]
                tx,ty,tw,th=104,152,1072,200;bx,by,bw,bh=104,400,1072,224
            elif style=='manifest':
                blocks += [shape(64,112,240,240,'accent',120)]
                tx,ty,tw,th=376,112,824,240;bx,by,bw,bh=376,400,824,248
            elif style=='balance':
                tx,ty,tw,th=112,144,1056,224;bx,by,bw,bh=112,416,1056,224;align='center'
            elif style=='event':
                tx,ty,tw,th=64,104,1152,224;bx,by,bw,bh=64,396,760,252
                blocks += panel_art(920,396,296,252)
            title=text('title',tx,ty,tw,th,title_color,font_size=52,text_align=align)
            title['typography_role']='display';blocks.append(title)
            if style not in ('sticky','route'): blocks.append(text('body',bx,by,bw,bh,font_size=26,text_align=align))
        elif which in ('statement','section'):
            blocks += [shape(64,260,1152,340,radius=24)] if which=='statement' else [shape(64,220,10,384,'accent',5)]
            blocks += [text('title',96,92,1088,150,'heading',font_size=46),text('body',104,292,1072,270,font_size=28)]
        elif which=='cards':
            blocks += [text('title',title_x,68,1120,142,'heading',font_size=40)]
            for j in range(3):
                x=64+j*392
                blocks += [shape(x,248,368,356,radius=24 if style in ('brand','balance','spectrum') else 10),shape(x+24,272,48,6,'accent',3),text('body',x+24,312,320,268,font_size=25)]
        elif which=='columns':
            blocks += [text('title',title_x,68,1120,142,'heading',font_size=40),shape(632,250,2,348,'muted')]
            for j in range(2): blocks += [text('body',80+j*592,264,528,330,font_size=26)]
        elif which=='split_media':
            blocks += [text('title',title_x,68,1120,142,'heading',font_size=40),text('body',title_x,250,624 if title_x==64 else 600,350,font_size=26)]
            # Keep image last for the existing named-layout integration contract.
            blocks += [element('image','image',768,244,448,364,image_prompt='Optional editorial illustration',radius=18)]
        else:
            # Four structurally different content families, not twenty color swaps.
            if style in ('journal','research','academy','consulting'):
                blocks += [text('title',title_x,96,424,420,'heading',font_size=40),shape(560,96,2,504,'muted'),text('body',608,164,580,420,font_size=26)]
            elif style in ('venture','spectrum','terminal','portfolio','event'):
                blocks += [text('title',title_x,68,1120,142,'heading',font_size=40),shape(64,244,1152,372,radius=24),text('body',96,280,1088,304,font_size=28)]
            elif style in ('notes','sticky','brand','balance'):
                blocks += [text('title',title_x,68,1120,142,'heading',font_size=40)]
                for j in range(3): blocks += [shape(64,242+j*124,1152,104,radius=18),shape(80,264+j*124,6,56,'accent',3),text('body',112,264+j*124,1064,72,font_size=25)]
            else:
                blocks += [text('title',title_x,68,1120,142,'heading',font_size=40),text('body',title_x,264,860,340,font_size=28),shape(1048,264,168,340,'surface',16),shape(1096,312,72,244,'accent',8)]
        if which!='split_media': blocks.append(text('page',1104,668,112,24,'on_accent' if style=='portfolio' and which in ('cover','closing') else 'muted',font_size=16,text_align='right'))
        else: blocks.insert(len(blocks)-1,text('page',1104,668,112,24,'muted',font_size=16,text_align='right'))
        return {'elements':blocks}
    background=None
    if style in ('spectrum','balance'):
        background={'layers':[{'kind':'radial','shape':'ellipse','center_x':cx,'center_y':cy,'spread':50,
                    'stops':[{'color':colors['accent'],'opacity':.16,'offset':0},{'color':colors['background'],'opacity':0,'offset':100}]} for cx,cy in [(0,0),(100,100)]]}
    elif style in ('data','terminal','atelier'):
        background={'layers':[],'pattern':{'kind':'dots' if style=='data' else 'grid','color':colors['accent'],'opacity':.07,'spacing':32 if style=='data' else 56,'thickness':1}}
    theme={'name':'custom',**{k:colors[k] for k in ('background','surface','foreground','accent')},'font':fonts[1],'background_style':background}
    spec={'version':'2.0','tokens':{'colors':colors,'typography':{'heading_font':fonts[0],'body_font':fonts[1],'display':52,'title':40,'body':26,'caption':16,'heading_line_height':1.12,'body_line_height':1.24},'radius':18,'spacing':32},
          'theme':theme,'variants':[{'id':k,'name':v[0],'colors':dict(zip(COLOR_KEYS,v[1]))} for k,v in PALETTES.items()],
          **{which:layout(which) for which in ('cover','content','closing')},
          'layouts':{which:layout(which) for which in ('split_media','cards','columns','statement','section')},
          'source_provider':'manual','design_prompt':DESCRIPTIONS[style]}
    validated=TemplateSpec.model_validate(spec)
    return {'id':str(tid),'builtin_key':key,'category':category,'name':name,'description':DESCRIPTIONS[style], 'spec':validated.model_dump(mode='json',exclude_none=True)}


if __name__=='__main__':
    rows=[build_row(index,design) for index,design in enumerate(DESIGNS)]
    path=ROOT/'backend/app/migrations/data/template_catalog_curated.json'
    path.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Validated {len(rows)} curated families / {len(rows)*8} authored layouts')
