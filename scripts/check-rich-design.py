"""Paired Classic/Editorial/Rich visual acceptance on isolated authored fixtures."""
from __future__ import annotations
import argparse,hashlib,io,json,sys,time,threading
import psutil
from pathlib import Path
from uuid import UUID,uuid4,uuid5
from collections import Counter
from PIL import Image,ImageDraw
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'backend/tests')]
from canvas_acceptance_fixture import CASES,source as single_source
from app.assets import AssetStore
from app.canvas import CanvasContext,CanvasSpec
from app.composition_context import build_context
from app.composition_measurement import MeasurementSession
from app.db import Store,Project
from app.design_system import profile_from_deck
from app.image_contracts import ImageMedia
from app.measured_composition import compose,CompositionFailure
from app.page_composition import CanvasStrategy,page_policy
from app.page_seed import seed
from app.preservation import violations,raster_violations
from app.renderers.engine import export_pdf,export_png
from app.rich_strategy import RichStrategy
from app.schemas import Brief,Outline,Presentation
from app.typography_fonts import Registry,FontStore


def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(raw):return hashlib.sha256(raw).hexdigest()


class Resources:
    def __init__(self):self.stop_event=threading.Event();self.samples=[]
    def start(self):
        def watch():
            process=psutil.Process()
            while not self.stop_event.is_set():
                children=[]
                for child in process.children(recursive=True):
                    try:
                        if 'chrome' in child.name().lower():children.append(child.memory_info().rss)
                    except psutil.Error:pass
                self.samples.append((process.memory_info().rss,sum(children),psutil.virtual_memory().available));self.stop_event.wait(.1)
        self.worker=threading.Thread(target=watch,daemon=True);self.worker.start()
    def stop(self):self.stop_event.set();self.worker.join()
    def report(self):return {'python_peak_rss_bytes':max(s[0] for s in self.samples),'chromium_process_tree_peak_rss_bytes':max(s[1] for s in self.samples),
        'minimum_available_host_ram_bytes':min(s[2] for s in self.samples),'sample_interval_ms':100,'samples':len(self.samples),
        'note':'Summed Chromium child RSS can double-count shared pages; sampled peaks are not allocator or leak accounting.'}


def cutout(baseline):
    root=baseline/'phase47-final/media/source';manifest=json.loads((root/'asset-manifest.json').read_text(encoding='utf-8'))
    for entry in manifest:
        raw=(root/entry['path']).read_bytes();assert sha(raw)==entry['sha256']
        image=Image.open(io.BytesIO(raw));alpha=image.convert('RGBA').getchannel('A').histogram()
        if sum(alpha[:9])/sum(alpha)>.1:return raw,image.size,entry
    raise ValueError('Preserved transparent Qwen asset not found')


def topical(topic,canvas,media=False,count=5):
    subjects={
      'educational':['Учиться проверять источники','Вопрос перед поиском','Три признака надёжного источника','Сопоставление и вывод','Проверка перед публикацией'],
      'technical':['Наблюдаемость платформы','Сигналы и контекст','Контур диагностики','Путь инцидента','Правила эксплуатации'],
      'corporate':['Единый клиентский сервис','Запрос клиента','Роли в новом процессе','Этапы изменения','Управление результатом'],
      'qwen':['Данные как продукт','Контекст решения','Источник и доверие','Проверка гипотезы','Архитектура потока','Роль команды','Три уровня контроля','Сравнение подходов','Этапы внедрения','Прозрачный результат','Ограничения решения','Следующий шаг'],
      'heldout':['Городской сад без лишних затрат','Условия участка','Сравнение решений','План сезона']}
    titles=subjects[topic][:count]
    bullets={i:[f'Зафиксируйте исходные условия и критерии результата для этапа {i+1}.',
        f'Сопоставьте наблюдения и обозначьте ограничения выбранного решения {i+1}.',
        f'Сохраните ответственность и порядок следующей проверки для этапа {i+1}.'] for i in range(len(titles))}
    slides=[{'title':title,'purpose':'Fixed authored benchmark content','bullets':bullets[i]} for i,title in enumerate(titles)]
    scenes=[]
    for i in range(len(titles)):
        if i==0 or i==len(titles)-1:scenes.append({'kind':'text','illustration':media})
        elif i%3==1:scenes.append({'kind':'cards','nodes':[{'label':'Наблюдение','bullet_indices':[0]},{'label':'Критерий','bullet_indices':[1]},{'label':'Решение','bullet_indices':[2]}],'shared_bullet_indices':[],'illustration':False})
        elif i%3==2:scenes.append({'kind':'comparison','nodes':[{'label':'Текущий подход','bullet_indices':[0,1]},{'label':'Новый подход','bullet_indices':[2]}],'shared_bullet_indices':[],'illustration':False})
        else:scenes.append({'kind':'process','nodes':[{'label':'Подготовка','bullet_indices':[]},{'label':'Действие','bullet_indices':[]},{'label':'Проверка','bullet_indices':[]}],'edges':[{'source':0,'target':1},{'source':1,'target':2}],'shared_bullet_indices':[0,1,2],'illustration':False})
    brief=Brief(name='QA Rich '+topic,topic='Fixed independent '+topic,canvas=canvas,include_images=media)
    return brief,seed(str(uuid4()),brief,Outline(slides=slides),'authored-fixture','none',scenes=scenes,created_at='2026-12-12T00:00:00Z')


def commercial():
    canvas=CanvasSpec(width=210,height=297,unit='mm',preset='a4',raster_dpi=144)
    content=[
      ('Автоматизация клиентского сервиса',['Демонстрационное коммерческое предложение по внедрению CRM.','Срок пилота и стоимость зафиксированы только для этого тестового материала.','Цель: единый процесс обработки обращения без скрытых ручных передач.']),
      ('Понимание задачи',['Обращения поступают в несколько каналов и теряют контекст при передаче.','Руководителю нужна прозрачная загрузка команды и история решения клиента.','Пилот должен сохранить действующие каналы и понятные правила ответственности.']),
      ('Предлагаемое решение',['Единая карточка обращения связывает клиента, историю и следующее действие.','Маршрутизация распределяет задачи по правилам, согласованным с командой.','Панель руководителя показывает статусы без выгрузки в отдельные таблицы.']),
      ('Архитектура интеграции',['Каналы передают обращение в CRM через существующий защищённый интерфейс.','CRM хранит карточку и историю, а учётная система остаётся источником финансовых данных.','Журнал интеграции фиксирует ошибки обмена для повторной обработки.']),
      ('Этапы внедрения',['Обследование и прототип: недели 1–2.','Настройка и интеграция: недели 3–6.','Пилот, обучение и передача: недели 7–8.']),
      ('Состав работ',['Аналитика: карта процесса, роли, критерии приёмки и прототип.','Разработка: настройка CRM, два канала и интеграция с учётной системой.','Запуск: миграция тестового набора, обучение и сопровождение пилота.']),
      ('Демонстрационная стоимость',['Аналитика и проектирование: 420 000 ₽.','Настройка и интеграция: 1 180 000 ₽.','Запуск и обучение: 400 000 ₽; итого: 2 000 000 ₽.']),
      ('Ожидаемый результат',['Единая история обращения и явный владелец следующего действия.','Регламент передачи и измеримый статус каждого обращения.','Работающий пилот с обученной командой и планом дальнейшего развития.'])]
    slides=[{'title':t,'purpose':'DEMONSTRATION fixed commercial content','bullets':b} for t,b in content]
    scenes=[{'kind':'text','illustration':False},
      {'kind':'cards','nodes':[{'label':'Контекст','bullet_indices':[0]},{'label':'Управление','bullet_indices':[1]},{'label':'Ограничение','bullet_indices':[2]}],'shared_bullet_indices':[],'illustration':False},
      {'kind':'cards','nodes':[{'label':'Карточка','bullet_indices':[0]},{'label':'Маршрут','bullet_indices':[1]},{'label':'Контроль','bullet_indices':[2]}],'shared_bullet_indices':[],'illustration':False},
      {'kind':'process','nodes':[{'label':'Каналы','bullet_indices':[]},{'label':'CRM','bullet_indices':[]},{'label':'Учётная система','bullet_indices':[]}],'edges':[{'source':0,'target':1},{'source':1,'target':2}],'shared_bullet_indices':[0,1,2],'illustration':False},
      {'kind':'process','nodes':[{'label':'Прототип','bullet_indices':[]},{'label':'Настройка','bullet_indices':[]},{'label':'Пилот','bullet_indices':[]}],'edges':[{'source':0,'target':1},{'source':1,'target':2}],'shared_bullet_indices':[0,1,2],'illustration':False},
      {'kind':'cards','nodes':[{'label':'Аналитика','bullet_indices':[0]},{'label':'Разработка','bullet_indices':[1]},{'label':'Запуск','bullet_indices':[2]}],'shared_bullet_indices':[],'illustration':False},
      {'kind':'cards','nodes':[{'label':'Проектирование','bullet_indices':[0]},{'label':'Внедрение','bullet_indices':[1]},{'label':'Итог пилота','bullet_indices':[2]}],'shared_bullet_indices':[],'illustration':False},
      {'kind':'cards','nodes':[{'label':'Прозрачность','bullet_indices':[0]},{'label':'Регламент','bullet_indices':[1]},{'label':'Готовность','bullet_indices':[2]}],'shared_bullet_indices':[],'illustration':False}]
    brief=Brief(name='DEMO CRM proposal',topic='Demonstration only; fixed amounts, not business advice',canvas=canvas,typography_profile='corporate')
    return brief,seed(str(uuid4()),brief,Outline(slides=slides),'authored-fixture','none',scenes=scenes,created_at='2026-12-12T00:00:00Z')


def make_cases():
    yield from ((case,*single_source(case,str(uuid5(UUID('b083c23a-944a-4129-86c6-04df21c22816'),case)))) for case in CASES)
    yield 'commercial-a4',*commercial()
    presentation=CanvasSpec(width=1280,height=720,preset='16:9',raster_dpi=96)
    for topic in ('educational','technical','corporate'):yield topic+'-16x9',*topical(topic,presentation)
    yield 'qwen-12',*topical('qwen',presentation,media=True,count=12)
    yield 'heldout-a4',*topical('heldout',CanvasSpec(width=210,height=297,unit='mm',preset='a4',raster_dpi=144),count=4)


def compose_deck(deck,mode,images,fonts):
    result=deck.model_copy(deep=True);canvas=CanvasContext.from_presentation(result);rules=page_policy(canvas,context_profile(deck,mode))
    session=MeasurementSession();reports=[];started=time.perf_counter();cpu=time.process_time()
    for index,source in enumerate(deck.slides):
        context=build_context(result,source,policy=rules,position=index,image_loader=images,font_loader=fonts)
        strategy=RichStrategy() if mode.startswith('rich') else CanvasStrategy(mode)
        selected,report=compose(context,strategy,session=session)
        assert not violations(source,selected) and not raster_violations(selected,images)
        assert Counter(e.text for e in source.elements if e.kind=='text')==Counter(e.text for e in selected.elements if e.kind=='text')
        result.slides[index]=selected;reports.append(report)
    result=Presentation.model_validate(result.model_dump(mode='json'))
    return result,{'mode':mode,'seconds':round(time.perf_counter()-started,4),'cpu_seconds':round(time.process_time()-cpu,4),
      'candidate_count':sum(r['candidate_count'] for r in reports),'chromium_sessions':sum(r.get('browser_sessions',0) for r in reports),
      'measurement_rounds':sum(r.get('measurement_rounds',0) for r in reports),'probe_cache_hits':sum(r.get('probe_cache_hits',0) for r in reports),
      'probe_cache_misses':sum(r.get('probe_cache_misses',0) for r in reports),'model_calls':0,'gpu_calls':0,'slides':reports}


def context_profile(deck,mode):return deck.generation.get('typography_profile','educational')


def contact_sheet(target,pages,modes):
    cell_w,cell_h=380,510;sheet=Image.new('RGB',(cell_w*len(modes),cell_h*len(pages)),'#DDE1E5');draw=ImageDraw.Draw(sheet)
    for row,page in enumerate(pages):
        for col,mode in enumerate(modes):
            path=target/f'{mode}-page-{page+1:02d}.png';x=col*cell_w;y=row*cell_h
            draw.text((x+10,y+8),f'{mode} · {page+1:02d}',fill='#17221C')
            if path.exists():
                image=Image.open(path).convert('RGB');image.thumbnail((cell_w-20,cell_h-40));sheet.paste(image,(x+(cell_w-image.width)//2,y+30))
            else:draw.text((x+20,y+90),'CONTROLLED REFUSAL\nComplete source retained',fill='#8A2633')
    sheet.save(target/'comparison-contact-sheet.png')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--baseline',type=Path,required=True);parser.add_argument('--only');args=parser.parse_args()
    assert not args.output.exists(),'Choose a fresh output directory';args.output.mkdir(parents=True)
    store=Store(args.output/'owned-store');store.migrate();raw,size,asset_source=cutout(args.baseline);all_results=[];resources=Resources();resources.start()
    for case,brief,deck in make_cases():
        if args.only and args.only!=case:continue
        target=args.output/case;target.mkdir();pid=str(deck.project_id)
        with store.session.begin() as s:s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
        provenance=[]
        if any(e.kind=='image' for slide in deck.slides for e in slide.elements):
            with store.session.begin() as s:info=AssetStore(store).create(s,pid,'Preserved Qwen cutout',(raw,'image/png',*size))
            for slide in deck.slides:
                for e in slide.elements:
                    if e.kind=='image':e.asset_id=UUID(info['id']);e.image_media=ImageMedia(kind='isolated_object',purpose='transparent_cutout',alpha=info['alpha'],asset_sha256=info['sha256'])
            (target/'source-image.png').write_bytes(raw);provenance.append({'source':asset_source,'owned_asset':info,'pixel_bytes_unchanged':sha(raw)==info['sha256']})
        deck.generation['typography_profile']=brief.typography_profile
        unbound=deck.model_copy(deep=True)
        rules=page_policy(CanvasContext.from_presentation(deck),brief.typography_profile);font_manifest=Registry(store,pid).bind(deck,rules,brief)
        images=AssetStore(store).loader(pid);fonts=FontStore(store).loader(pid);save(target/'source-ir.json',deck.model_dump(mode='json'));save(target/'physical-fonts.json',font_manifest);save(target/'asset-provenance.json',provenance)
        modes=['classic','editorial','rich']+(['rich-free'] if case=='heldout-a4' else []);case_result={'case':case,'pages':len(deck.slides),'modes':{}}
        for mode in modes:
            started=time.perf_counter();mode_deck=deck
            if mode=='rich-free':
                from app.presentation import THEMES
                mode_deck=unbound.model_copy(deep=True);mode_deck.theme=THEMES['midnight'].model_copy(deep=True);mode_deck.theme.font='Georgia';mode_deck.theme.font_asset_id=None
                for slide in mode_deck.slides:
                    for element in slide.elements:
                        if element.kind=='text':element.font_asset_id=None;element.font_family=None;element.color=mode_deck.theme.accent if element.role in ('footer','eyebrow') or element.group_id and element.weight>=600 else mode_deck.theme.foreground
                        elif element.kind=='shape':element.fill=mode_deck.theme.surface
                        elif element.kind in ('connector','icon'):element.color=mode_deck.theme.accent
                free_brief=brief.model_copy(update={'style':'midnight','heading_font':'Georgia','body_font':'Verdana'})
                free_manifest=Registry(store,pid).bind(mode_deck,rules,free_brief);save(target/'rich-free-physical-fonts.json',free_manifest)
            try:
                selected,report=compose_deck(mode_deck,mode,images,fonts);save(target/f'{mode}-ir.json',selected.model_dump(mode='json'));save(target/f'{mode}-candidate-reports.json',report)
                from app.composition_checkpoints import identity
                checkpoint=identity(selected,selected.slides[0],policy=rules,phase='rich' if mode.startswith('rich') else mode,position=0,image_loader=images,font_loader=fonts)
                save(target/f'{mode}-checkpoint.json',checkpoint)
                pdf=export_pdf(selected,images,fonts);(target/f'{mode}.pdf').write_bytes(pdf);reader=PdfReader(io.BytesIO(pdf));assert len(reader.pages)==len(deck.slides)
                canvas=CanvasContext.from_presentation(selected)
                for page in reader.pages:assert abs(float(page.mediabox.width)-canvas.pdf_points[0])<1e-5 and abs(float(page.mediabox.height)-canvas.pdf_points[1])<1e-5
                for index in range(len(selected.slides)):(target/f'{mode}-page-{index+1:02d}.png').write_bytes(export_png(selected,index,images,fonts,dpi=96))
                case_result['modes'][mode]={'status':'passed','seconds':report['seconds'],'cpu_seconds':report['cpu_seconds'],'candidates':report['candidate_count'],
                  'chromium_sessions':report['chromium_sessions'],'rounds':report['measurement_rounds'],'cache_hits':report['probe_cache_hits'],'cache_misses':report['probe_cache_misses'],
                  'selected':[r['selected_strategy'] for r in report['slides']],'scores':[r.get('score') for r in report['slides']],
                  'checkpoint_bytes':len(json.dumps(checkpoint,ensure_ascii=False,indent=2).encode('utf-8'))}
                if mode.startswith('rich'):
                    decisions=[{'page':i+1,'decisions':r['component_decisions'],'selected':r['selected_strategy'],'quality':r['quality']} for i,r in enumerate(report['slides'])]
                    save(target/('component-decisions.json' if mode=='rich' else f'{mode}-component-decisions.json'),decisions)
            except CompositionFailure as error:
                save(target/f'{mode}-failure-report.json',error.report)
                assert case=='unfit',f'{case}/{mode}: {error}'
                case_result['modes'][mode]={'status':'expected-controlled-refusal'}
            print(json.dumps({'case':case,'mode':mode,'result':case_result['modes'][mode]},ensure_ascii=False),flush=True)
        save(target/'quality-report.json',case_result);save(target/'performance-report.json',case_result)
        contact_sheet(target,list(range(len(deck.slides))),modes);all_results.append(case_result)
    store.engine.dispose();resources.stop();save(args.output/'report.json',{'version':'rich-visual-acceptance.v1','cases':all_results,'resources':resources.report(),'model_calls':0,'gpu_calls':0,'image_generations':0,
      'commercial_content':'DEMONSTRATION fixed authored values; not real business facts','source':'Authored fixtures and byte-identical archived Qwen cutout; no Gemma output is represented as authored design.'})


if __name__=='__main__':main()
