"""Real installed-Gemma text/scene smoke followed by zero-LLM Rich composition."""
from pathlib import Path
import io,json,sys,time
from fastapi.testclient import TestClient
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'backend/tests')]
from app.core import Settings
from app.main import create_app
from app.assets import AssetStore
from app.typography_fonts import FontStore
from app.renderers.engine import export_pdf,export_png
from app.schemas import Presentation


def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def wait(client,pid,timeout=240):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        runs=client.get(f'/api/projects/{pid}/runs').json()
        if runs and runs[0]['status'] not in ('queued','running'):return runs[0]
        time.sleep(.1)
    raise TimeoutError('Owned real-provider run did not finish')


def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    assert not args.output.exists();args.output.mkdir(parents=True)
    settings=Settings(data_dir=args.output/'data',provider='lmstudio',lmstudio_model='google/gemma-4-12b',image_provider='mock',api_token='')
    app=create_app(settings);started=time.perf_counter()
    with TestClient(app) as client:
        brief={'name':'QA Rich Gemma','topic':'Как команде проверять результаты локального ИИ перед использованием в работе','audience':'Проектная команда','slide_count':3,'language':'ru','style':'editorial',
          'canvas':{'version':'1.0','width':210,'height':297,'unit':'mm','preset':'a4','raster_dpi':96,'limits':'bounded-v1'}}
        response=client.post('/api/projects',json=brief);assert response.status_code==201,response.text;project=response.json();pid=project['id']
        response=client.post(f'/api/projects/{pid}/storyboard/generate',json={'revision':project['revision']});assert response.status_code==202,response.text
        text_run=wait(client,pid);assert text_run['status']=='completed',text_run
        project=client.get(f'/api/projects/{pid}').json();outline=project['storyboard']['outline']
        response=client.post(f'/api/projects/{pid}/storyboard/approve',json={'revision':project['revision'],'outline':outline});assert response.status_code==200,response.text;project=response.json()
        design={'style':'editorial','include_images':False,'experimental_design':'kimi-rich-v1','semantic_design':True,'composition_engine':'v2','typography_engine':'v2','art_direction_engine':'legacy','deck_director':'legacy'}
        response=client.post(f'/api/projects/{pid}/design',json={'revision':project['revision'],'design':design});assert response.status_code==202,response.text
        design_run=wait(client,pid);assert design_run['status']=='completed',design_run
        final=client.get(f'/api/projects/{pid}').json();deck=Presentation.model_validate(final['presentation']);assert deck.generation['experimental_design_version']=='canvas-rich.v1'
        approved=final['storyboard']['outline']
        for slide,item in zip(deck.slides,approved['slides']):
            texts=[e.text for e in slide.elements if e.kind=='text'];assert texts.count(item['title'])==1
            for bullet in item['bullets']:assert '\n'.join(texts).count(bullet)==1
        visual=client.get(f"/api/runs/{design_run['id']}/visual").json();images=AssetStore(app.state.store).loader(pid);fonts=FontStore(app.state.store).loader(pid)
        pdf=export_pdf(deck,images,fonts);(args.output/'rich.pdf').write_bytes(pdf);assert len(PdfReader(io.BytesIO(pdf)).pages)==3
        for index in range(3):(args.output/f'rich-page-{index+1:02d}.png').write_bytes(export_png(deck,index,images,fonts,dpi=96))
        save(args.output/'source-outline.json',approved);save(args.output/'rich-ir.json',deck.model_dump(mode='json'));save(args.output/'visual-report.json',visual)
        runs=client.get(f'/api/projects/{pid}/runs').json();save(args.output/'runs.json',runs)
        from app.db import Run
        from sqlalchemy import select
        with app.state.store.session() as session:
            stored=session.scalars(select(Run)).all();metrics=[{'workflow':r.artifacts.get('workflow'),'metrics':r.artifacts.get('metrics',[])} for r in stored]
        save(args.output/'provider-metrics.json',metrics);flat=[m for r in metrics for m in r['metrics']]
        save(args.output/'report.json',{'model':settings.lmstudio_model,'provider':'lmstudio','text_run':text_run,'design_run':design_run,
          'approved_text_verbatim':True,'rich_layout_llm_calls':0,'image_generations':0,'seconds':round(time.perf_counter()-started,3),
          'actual_llm_calls':len(flat),'prompt_tokens':sum(m['prompt_tokens'] for m in flat),'completion_tokens':sum(m['completion_tokens'] for m in flat),
          'provider_latency_seconds':round(sum(m['latency_seconds'] for m in flat),3),'schema_retries':sum(m['retry'] for m in flat),'cached_token_telemetry':'unavailable',
          'note':'Real local Gemma produced text and semantic scenes; Rich component selection/geometry used zero additional model or GPU calls.'})
    app.state.store.engine.dispose()


if __name__=='__main__':main()
