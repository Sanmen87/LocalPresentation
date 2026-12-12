"""A/B/C/D paired native visual experiment; production workflows are not routed here."""
from pathlib import Path
import argparse,importlib.util,io,json,sys,time
from uuid import UUID
from PIL import Image,ImageDraw
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'backend/tests'),str(ROOT/'scripts')]
spec=importlib.util.spec_from_file_location('rich_benchmark',ROOT/'scripts/check-rich-design.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from app.assets import AssetStore
from app.canvas import CanvasContext
from app.composition_context import build_context,digest,canonical
from app.composition_measurement import MeasurementSession
from app.db import Store,Project
from app.declarative_compiler import compile_plan,binding_violations,accent_text_collisions,connector_text_collisions
from app.declarative_plans import plan_for
from app.declarative_strategy import DeclarativeStrategy
from app.measured_composition import compose,CompositionFailure
from app.page_composition import page_policy
from app.renderers.engine import export_pdf,export_png
from app.schemas import Presentation
from app.typography_fonts import Registry,FontStore

FOCUSED=('a4-cover','a4-groups','a4-diagram','a4-comparison','dense-russian','landscape-media','commercial-a4','educational-16x9','qwen-12')


def compose_declarative(deck,images,fonts,target):
    result=deck.model_copy(deep=True);rules=page_policy(CanvasContext.from_presentation(deck));session=MeasurementSession();reports=[];checkpoints=[]
    started=time.perf_counter();cpu=time.process_time()
    for index,original in enumerate(deck.slides):
        canvas=CanvasContext.from_presentation(result);plan=plan_for(original,canvas,index,len(deck.slides));compiled=compile_plan(result,original,plan)
        context=build_context(compiled.deck,compiled.slide,policy=rules,position=index,image_loader=images,font_loader=fonts)
        selected,report=compose(context,DeclarativeStrategy(compiled,plan),session=session)
        assert not binding_violations(original,selected,images)
        assert not accent_text_collisions(deck,selected),'Declarative accent layer crosses approved text'
        assert not connector_text_collisions(selected),'Declarative connector crosses approved text'
        result.slides[index]=selected;reports.append(report)
        checkpoints.append({'source_sha256':digest(canonical(original.model_dump(mode='json'))),'plan':plan.model_dump(mode='json'),
          'compiled_slide':compiled.slide.model_dump(mode='json'),'selected_slide':selected.model_dump(mode='json'),'report':report,
          'binding_verified':True,'resume_contract':'Recompile only the missing suffix after exact source/plan/implementation verification'})
        base.save(target/'declarative-partial.json',checkpoints)
    result=Presentation.model_validate(result.model_dump(mode='json'));base.save(target/'declarative-checkpoints.json',checkpoints)
    return result,{'mode':'declarative','seconds':round(time.perf_counter()-started,4),'cpu_seconds':round(time.process_time()-cpu,4),
      'candidate_count':sum(r['candidate_count'] for r in reports),'chromium_sessions':sum(r['browser_sessions'] for r in reports),
      'measurement_rounds':sum(r['measurement_rounds'] for r in reports),'probe_cache_hits':sum(r['probe_cache_hits'] for r in reports),
      'probe_cache_misses':sum(r['probe_cache_misses'] for r in reports),'model_calls':0,'gpu_calls':0,'slides':reports}


def sheet(target,pages,modes):
    w,h=350,470;image=Image.new('RGB',(w*len(modes),h*len(pages)),'#DDE1E5');draw=ImageDraw.Draw(image)
    for row,page in enumerate(pages):
        for col,mode in enumerate(modes):
            path=target/f'{mode}-page-{page+1:02d}.png';x=col*w;y=row*h;draw.text((x+10,y+8),f'{mode} · {page+1:02d}',fill='#17221C')
            if path.exists():
                page_image=Image.open(path).convert('RGB');page_image.thumbnail((w-20,h-40));image.paste(page_image,(x+(w-page_image.width)//2,y+30))
            else:draw.text((x+20,y+90),'CONTROLLED REFUSAL',fill='#8A2633')
    image.save(target/'comparison-contact-sheet.png')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--baseline',type=Path,required=True);parser.add_argument('--only');args=parser.parse_args()
    assert not args.output.exists();args.output.mkdir(parents=True);store=Store(args.output/'owned-store');store.migrate();raw,size,asset_source=base.cutout(args.baseline)
    resources=base.Resources();resources.start();results=[]
    for case,brief,deck in base.make_cases():
        if case not in FOCUSED or args.only and args.only!=case:continue
        target=args.output/case;target.mkdir();pid=str(deck.project_id)
        with store.session.begin() as s:s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
        if any(e.kind=='image' for slide in deck.slides for e in slide.elements):
            with store.session.begin() as s:info=AssetStore(store).create(s,pid,'Preserved Qwen cutout',(raw,'image/png',*size))
            from app.image_contracts import ImageMedia
            for slide in deck.slides:
                for e in slide.elements:
                    if e.kind=='image':e.asset_id=UUID(info['id']);e.image_media=ImageMedia(kind='isolated_object',purpose='transparent_cutout',alpha=info['alpha'],asset_sha256=info['sha256'])
            (target/'source-image.png').write_bytes(raw)
        deck.generation['typography_profile']=brief.typography_profile
        rules=page_policy(CanvasContext.from_presentation(deck),brief.typography_profile);fonts_manifest=Registry(store,pid).bind(deck,rules,brief)
        images=AssetStore(store).loader(pid);fonts=FontStore(store).loader(pid);base.save(target/'source-ir.json',deck.model_dump(mode='json'));base.save(target/'physical-fonts.json',fonts_manifest)
        case_result={'case':case,'pages':len(deck.slides),'modes':{}}
        for mode in ('classic','editorial','rich','declarative'):
            try:
                if mode=='declarative':selected,report=compose_declarative(deck,images,fonts,target)
                else:selected,report=base.compose_deck(deck,mode,images,fonts)
                base.save(target/f'{mode}-ir.json',selected.model_dump(mode='json'));base.save(target/f'{mode}-candidate-reports.json',report)
                pdf=export_pdf(selected,images,fonts);(target/f'{mode}.pdf').write_bytes(pdf);reader=PdfReader(io.BytesIO(pdf));assert len(reader.pages)==len(deck.slides)
                for index in range(len(selected.slides)):(target/f'{mode}-page-{index+1:02d}.png').write_bytes(export_png(selected,index,images,fonts,dpi=96))
                case_result['modes'][mode]={'status':'passed','seconds':report['seconds'],'cpu_seconds':report['cpu_seconds'],'candidates':report['candidate_count'],
                  'chromium_sessions':report['chromium_sessions'],'rounds':report['measurement_rounds'],'cache_hits':report['probe_cache_hits'],'cache_misses':report['probe_cache_misses'],
                  'selected':[r['selected_strategy'] for r in report['slides']]}
            except (CompositionFailure,ValueError) as error:
                if hasattr(error,'report'):base.save(target/f'{mode}-failure-report.json',error.report)
                else:base.save(target/f'{mode}-failure-report.json',{'error':str(error)})
                raise RuntimeError(f'{case}/{mode}: {error}') from error
            print(json.dumps({'case':case,'mode':mode,'result':case_result['modes'][mode]},ensure_ascii=False),flush=True)
        base.save(target/'quality-report.json',case_result);base.save(target/'performance-report.json',case_result)
        sheet(target,list(range(len(deck.slides))),['classic','editorial','rich','declarative']);results.append(case_result)
    store.engine.dispose();resources.stop();base.save(args.output/'report.json',{'version':'declarative-abcd-acceptance.v1','cases':results,'resources':resources.report(),
      'model_calls':0,'gpu_calls':0,'image_generations':0,'plans':'Authored research intents, not Gemma output','native_ir':True})


if __name__=='__main__':main()
