"""Offline authored experimental corpus. Run from repository root with PYTHONPATH=backend."""
from pathlib import Path
import argparse
import importlib.util
import json
import time
from uuid import UUID, uuid5, NAMESPACE_URL

from PIL import Image, ImageDraw
from pypdf import PdfWriter, PdfReader

from app.assets import AssetStore
from app.canvas import CanvasContext, CanvasSpec
from app.composition_context import digest
from app.creative_graphics import catalog
from app.creative_toolkit import Intent, render_intent, COMPONENTS
from app.db import Store, Project
from app.image_contracts import ImageMedia
from app.page_composition import page_policy
from app.page_seed import seed
from app.renderers.engine import export_png, export_pdf, render_html
from app.schemas import Brief, Outline, Theme, Presentation
from app.typography_fonts import Registry, FontStore

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'test-results/creative-v1'


def module(name):
    spec = importlib.util.spec_from_file_location(name,ROOT/'scripts'/f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bench = module('check-declarative-layout')
base = bench.base
save = base.save
WIDE = CanvasSpec(width=1280,height=720,preset='16:9',raster_dpi=96)
PAPER = CanvasSpec(width=210,height=297,preset='a4',unit='mm',raster_dpi=96)
LAND = CanvasSpec(width=297,height=210,preset='a4',unit='mm',raster_dpi=96)
SQUARE = CanvasSpec(width=900,height=900,preset='square',raster_dpi=96)
TALL = CanvasSpec(width=720,height=1100,raster_dpi=96)
PALETTES = [
    ('#F6F1E7','#191E2B','#AC3218','#E8E1D2'),
    ('#101E32','#F1F6FF','#76ECD8','#213953'),
    ('#F8F9FF','#131927','#303BC7','#E4E8FA'),
    ('#28172D','#FFF7ED','#FFAB8E','#44243D'),
    ('#F3F4DC','#122F29','#116054','#DDE5C4'),
]
# Synthetic approved data. No live customer or measured business claims.
CASES = {
 'rollout':(WIDE,0,'Запуск сервиса',['Переход к следующему этапу согласует заказчик.'],
            ['Прототип','Пилот','Внедрение'],'process'),
 'choice':(WIDE,2,'Где хранить данные',['Команда сама управляет доступом.','Доступом управляет провайдер.'],
           ['На своей площадке','В облаке'],'comparison'),
 'system':(LAND,1,'Путь события',['Каждое событие получает идентификатор при входе.'],
           ['Шлюз','Очередь','Обработчик','Архив'],'process'),
 'benefits':(PAPER,4,'Сервис для команды',['Менеджер видит историю запроса.','Клиент видит срок ответа.','Руководитель видит нагрузку.'],
             ['Контекст','Сроки','Нагрузка'],'cards'),
 'metric':(WIDE,3,'82%',['заявок получили ответ за один рабочий день.','Учебная выборка за март · 100 заявок'],[], 'text'),
 'risk':(SQUARE,0,'Проверьте адресата',['Перед отправкой отчёта сверьте список получателей с владельцем данных.'],[],'text'),
 'lesson':(WIDE,1,'Сигнал и шум',['Повторите измерение. Сравните результаты в одинаковых условиях.'],[],'text'),
 'offer':(PAPER,2,'Городской архив',['Предложение по оцифровке коллекции','Первый этап охватывает каталог и проверку качества сканов.','Срок пробной работы — три недели.'],[],'text'),
 'media':(WIDE,4,'Форма объекта',['Прозрачные участки иллюстрации открывают цвет и линии фона.'],[],'media'),
 'essay':(TALL,3,'Тишина в городе',['Звуковая карта района','Пройдите один маршрут утром и вечером. Отметьте места, где слышны шаги прохожих.'],[],'text'),
 'feedback':(WIDE,2,'Цикл наблюдения',['После проверки вернитесь к измерению.'],
              ['Измерить','Сопоставить','Уточнить','Проверить'],'process'),
 'routing':(LAND,1,'События заказа',['Шина передаёт событие каждой из четырёх служб.'],
             ['Шина','Склад','Касса','Почта','Архив'],'process'),
 'dense':(PAPER,1,'Контроль поставки',['Сверьте контрольную сумму каждого пакета с подписанным реестром и зафиксируйте версию схемы перед импортом.',
    'Сравните число записей источника и приёмника. Отдельно учтите повторно доставленные события с одинаковым идентификатором.',
    'При расхождении приостановите публикацию. Сохраните журнал отклонений и передайте его владельцу набора данных.'],
    ['Целостность','Полнота','Исключения'],'cards'),
}
PLANS = {
 'rollout':'columns/none/quiet steps/fold/display ledger/strata/contrast stack/none/quiet',
 'choice':'gallery/eclipse/display satellites/fold/contrast ledger/vault/quiet stack/weave/display',
 'system':'columns/lattice/display ledger/strata/contrast steps/pulse/quiet stack/weave/display',
 'benefits':'satellites/iris/quiet ledger/vault/display stack/signal/contrast gallery/fold/quiet',
 'metric':'poster/gauge/contrast margin/fold/display band/vault/contrast axis/none/quiet',
 'risk':'poster/fan/display margin/eclipse/contrast band/lattice/quiet axis/weave/display',
 'lesson':'poster/signal/display margin/orbit/contrast band/pulse/quiet axis/weave/contrast',
 'offer':'poster/vault/display margin/strata/quiet band/signal/contrast axis/fold/display',
 'media':'poster/none/display margin/orbit/contrast band/lattice/quiet poster/eclipse/contrast',
 'essay':'poster/iris/quiet margin/vault/display band/signal/contrast axis/pulse/display',
 'feedback':'circuit/iris/display circuit/weave/quiet',
 'routing':'hub/lattice/contrast hub/signal/quiet',
 'dense':'ledger/none/quiet stack/lattice/contrast',
}


def intents(key):
    for i,desc in enumerate(PLANS[key].split()):
        t,m,r = desc.split('/')
        yield Intent(topology=t,motif=m,treatment=r,density=(6,9,6,3)[i])


def source(key,store,baseline):
    spec,palette,title,copy,labels,kind = CASES[key]
    bg,fg,accent,surface = PALETTES[palette]
    theme = Theme(name='custom',background=bg,foreground=fg,accent=accent,surface=surface)
    pid = str(uuid5(NAMESPACE_URL,'localpresentation/creative-v1/'+key))
    brief = Brief(name='Atlas '+key,topic='Approved demonstration fixture',canvas=spec,include_images=kind=='media')
    scene = dict(kind='text' if kind=='media' else kind,illustration=kind=='media',
                 nodes=[dict(label=name,bullet_indices=[] if kind=='process' else [i]) for i,name in enumerate(labels)],
                 edges=[dict(source=i,target=i+1) for i in range(len(labels)-1)] if kind=='process' else [])
    if key=='feedback':
        scene['edges'].append(dict(source=3,target=0))
    if key=='routing':
        scene['edges']=[dict(source=0,target=i) for i in range(1,len(labels))]
    deck = seed(pid,brief,Outline(slides=[dict(title=title,purpose='Authored research',bullets=copy)]),
                'authored','none',theme=theme,scenes=[scene])
    with store.session.begin() as s:
        s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
    if kind=='media':
        raw,size,entry = base.cutout(baseline)
        assert digest(raw)=='84fc57172e778ba81bad3e2d6950e4318c9d53c25d9b3518843da15ce501488f'
        with store.session.begin() as s:
            info = AssetStore(store).create(s,pid,'Existing QA cutout',(raw,'image/png',*size))
        e = next(e for e in deck.slides[0].elements if e.kind=='image')
        e.asset_id = UUID(info['id'])
        e.image_media = ImageMedia(kind='isolated_object',purpose='transparent_cutout',
                                   alpha=info['alpha'],asset_sha256=info['sha256'])
    Registry(store,pid).bind(deck,page_policy(CanvasContext.resolve(spec)),brief)
    return deck


def loaders(store,deck):
    return AssetStore(store).loader(str(deck.project_id)),FontStore(store).loader(str(deck.project_id))


def export(path,deck,images,fonts,report):
    path.mkdir(exist_ok=True,parents=True)
    t = time.perf_counter()
    raw = deck.model_dump_json()
    assert Presentation.model_validate_json(raw)==deck
    (path/'native.json').write_text(raw,encoding='utf8')
    save(path/'checkpoint.json',report)
    (path/'page.html').write_text(render_html(deck,images,fonts),encoding='utf8')
    (path/'page.png').write_bytes(export_png(deck,0,images,fonts,dpi=96))
    (path/'page.pdf').write_bytes(export_pdf(deck,images,fonts))
    page = PdfReader(path/'page.pdf').pages[0]
    assert page.extract_text().strip()
    if deck.canvas.unit=='mm':
        assert abs(float(page.mediabox.width)-deck.width*.75)<.01
        assert abs(float(page.mediabox.height)-deck.height*.75)<.01
    elems = deck.slides[0].elements
    return dict(elements=len(elems),text=sum(e.kind=='text' for e in elems),
                vertices=sum(len(c) for e in elems if e.vector for c in e.vector.contours),
                ir_bytes=len(raw.encode()),checkpoint_bytes=(path/'checkpoint.json').stat().st_size,
                export_seconds=round(time.perf_counter()-t,4),layout_seconds=report.get('seconds'),
                probes=report.get('font_probes'),rounds=report.get('measurement_rounds'),
                png_sha256=digest((path/'page.png').read_bytes()))


def collect(folder,rows,cols=4,width=380,height=310):
    pdf = PdfWriter()
    image = Image.new('RGB',(cols*width,((len(rows)+cols-1)//cols)*height),'#D9DBDF')
    draw = ImageDraw.Draw(image)
    for index,(label,path) in enumerate(rows):
        pdf.append(str(path/'page.pdf'))
        thumb = Image.open(path/'page.png').convert('RGB')
        thumb.thumbnail((width-16,height-34))
        x,y = index%cols*width,index//cols*height
        image.paste(thumb,(x+(width-thumb.width)//2,y+25))
        draw.text((x+10,y+6),label,fill='#182131')
    image.save(folder/'contact.png')
    pdf.write(folder/'collection.pdf')
    pdf.close()


def run(output,baseline,only=None):
    output.mkdir(parents=True)
    store = Store(output/'owned-store')
    store.migrate()
    save(output/'vocabulary.json',dict(version='creative.v1',components=COMPONENTS,
         motifs=catalog(),primitives=['solid polygon','open polyline'],contract=Intent.model_json_schema()))
    resources = base.Resources()
    resources.start()
    results,rows = [],[]
    for key in CASES:
        if only and key not in only:
            continue
        target = output/key
        target.mkdir()
        deck = source(key,store,baseline)
        save(target/'source.json',deck.model_dump(mode='json'))
        images,fonts = loaders(store,deck)
        for i,intent in enumerate(intents(key)):
            item = dict(case=key,index=i,plan=intent.model_dump(),origin='authored')
            path = target/str(i)
            try:
                result,report = render_intent(deck,intent,images,fonts)
                item.update(export(path,result,images,fonts,report))
                rows.append((key+' / '+intent.topology+' / '+intent.motif,path))
            except ValueError as exc:
                item['error'] = str(exc)
                save(target/f'refusal-{i}.json',getattr(exc,'report',item))
            results.append(item)
            print(key,i,item.get('error','ok'),flush=True)
            save(output/'plans.json',results)
    resources.stop()
    store.engine.dispose()
    save(output/'resources.json',resources.report())
    if rows:
        collect(output,rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--only',nargs='+')
    args = parser.parse_args()
    run(args.output,args.baseline,args.only)
