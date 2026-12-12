"""Real Chromium acceptance on isolated authored pages and archived Qwen pixels."""
from __future__ import annotations
import argparse, base64, hashlib, io, json, os, sys, threading, time
from pathlib import Path
from uuid import UUID, uuid5
import psutil
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'backend/tests')]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))
from canvas_acceptance_fixture import CASES,source
from app.db import Store,Project
from app.assets import AssetStore
from app.canvas import CanvasContext
from app.typography_fonts import Registry,FontStore
from app.page_composition import page_policy,CanvasStrategy
from app.composition_context import build_context
from app.composition_measurement import MeasurementSession
from app.measured_composition import compose,CompositionFailure
from app.composition_checkpoints import identity
from app.preservation import violations,raster_violations
from app.renderers.engine import export_pdf,export_png,measure_candidates
from app.schemas import Presentation
from app.image_contracts import ImageMedia
from pypdf import PdfReader


def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(raw):return hashlib.sha256(raw).hexdigest()


class Resources:
    def __init__(self):self.stop=threading.Event();self.samples=[]
    def __enter__(self):
        def watch():
            process=psutil.Process()
            while not self.stop.is_set():
                children=[]
                for p in process.children(recursive=True):
                    try:
                        if 'chrome' in p.name().lower():children.append(p.memory_info().rss)
                    except psutil.Error:pass
                self.samples.append((process.memory_info().rss,sum(children),psutil.virtual_memory().available))
                self.stop.wait(.1)
        self.worker=threading.Thread(target=watch,daemon=True);self.worker.start();return self
    def __exit__(self,*args):self.stop.set();self.worker.join()
    def report(self):return {'python_peak_rss_bytes':max(s[0] for s in self.samples),
        'chromium_process_tree_peak_rss_bytes':max(s[1] for s in self.samples),
        'minimum_available_host_ram_bytes':min(s[2] for s in self.samples),'sample_interval_ms':100,'samples':len(self.samples)}


def archived_assets():
    root=ROOT/'test-results/universal-canvas-v1/baseline/phase47-final/media/source'
    values=[]
    for entry in json.loads((root/'asset-manifest.json').read_text(encoding='utf-8')):
        raw=(root/entry['path']).read_bytes();assert sha(raw)==entry['sha256']
        image=Image.open(io.BytesIO(raw));histogram=image.convert('RGBA').getchannel('A').histogram()
        alpha=sum(histogram[:9])/sum(histogram)>.1
        values.append((alpha,entry,raw,image.size))
    return values


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    out=args.output;assert not out.exists(),'Preserve prior runs; select a fresh output directory'
    out.mkdir(parents=True);store=Store(out/'owned-store');store.migrate();assets=archived_assets();results=[]
    with Resources() as resources:
        for case in CASES:
            target=out/case;target.mkdir();pid=str(uuid5(UUID('4171e27b-5348-49ca-b548-7bb947185288'),case))
            brief,deck=source(case,pid);canvas=CanvasContext.from_presentation(deck);rules=page_policy(canvas)
            with store.session.begin() as s:s.add(Project(id=pid,brief=brief.model_dump(mode='json')))
            provenance=[]
            for element in deck.slides[0].elements:
                if element.kind!='image':continue
                # Use the same verified cutout on portrait and square; no generation.
                alpha,original,raw,size=next(v for v in assets if v[0])
                with store.session.begin() as s:info=AssetStore(store).create(s,pid,'Preserved Qwen cutout',(raw,'image/png',*size))
                element.asset_id=UUID(info['id']);element.image_media=ImageMedia(kind='isolated_object',purpose='transparent_cutout',alpha=info['alpha'],asset_sha256=info['sha256'])
                (target/'source-image.png').write_bytes(raw)
                provenance.append({'original':original,'owned_asset':info,'pixel_bytes_unchanged':sha(raw)==info['sha256']})
            manifest=Registry(store,pid).bind(deck,rules,brief)
            images=AssetStore(store).loader(pid);fonts=FontStore(store).loader(pid)
            save(target/'source-ir.json',deck.model_dump(mode='json'));save(target/'physical-fonts.json',manifest);save(target/'asset-provenance.json',provenance)
            before=deck.model_dump_json();session=MeasurementSession();reports=[];started=time.perf_counter()
            try:
                for mode in ('classic','editorial'):
                    context=build_context(deck,deck.slides[0],policy=rules,image_loader=images,font_loader=fonts)
                    chosen,report=compose(context,CanvasStrategy(mode),session=session)
                    assert not violations(deck.slides[0],chosen) and not raster_violations(chosen,images)
                    assert len(report['candidates'])<=6 and report['measurement_rounds']==2
                    reports.append(report);deck.slides[0]=chosen
                    save(target/(mode+'-ir.json'),deck.model_dump(mode='json'))
                assert case!='unfit','Unfit source was incorrectly published'
                deck=Presentation.model_validate(deck.model_dump(mode='json'))
                save(target/'geometry.json',measure_candidates(deck,deck.slides,images,fonts)[0])
                save(target/'canvas.json',canvas.identity())
                pdf=export_pdf(deck,images,fonts);(target/'presentation.pdf').write_bytes(pdf)
                reader=PdfReader(io.BytesIO(pdf));page=reader.pages[0]
                box=[float(page.mediabox.width),float(page.mediabox.height)]
                assert all(abs(a-b)<1e-5 for a,b in zip(box,canvas.pdf_points))
                assert page.extract_text().strip() and '/StructTreeRoot' in reader.trailer['/Root']
                raster=[]
                for dpi in (96,192,300):
                    raw=export_png(deck,0,images,fonts,dpi=dpi);size=Image.open(io.BytesIO(raw)).size
                    assert size==canvas.raster(dpi)
                    (target/f'page-{dpi}dpi.png').write_bytes(raw)
                    raster.append({'dpi':dpi,'pixels':size,'encoded_bytes':len(raw),'estimated_surface_bytes':size[0]*size[1]*16})
                checkpoint=identity(deck,deck.slides[0],policy=rules,phase='editorial',position=0,image_loader=images,font_loader=fonts)
                save(target/'checkpoint.json',checkpoint)
                result={'case':case,'status':'passed','pdf_points':box,'raster':raster,'checkpoint_bytes':len(json.dumps(checkpoint).encode()),'seconds':round(time.perf_counter()-started,3),'cache':session.stats()}
            except CompositionFailure as error:
                save(target/'failure-report.json',error.report)
                assert case=='unfit',f'{case}: {error}'
                assert deck.model_dump_json()==before,'Failed composition mutated its authoritative source'
                result={'case':case,'status':'expected-controlled-refusal','seconds':round(time.perf_counter()-started,3),'message':str(error),'cache':session.stats()}
            save(target/'measurement-reports.json',reports);save(target/'result.json',result)
            results.append(result);print(json.dumps(result),flush=True)
    store.engine.dispose()
    thumbs=[]
    for result in results:
        case=result['case'];path=out/case/'page-96dpi.png'
        thumb=Image.new('RGB',(430,620),'#e7e9ed');draw=ImageDraw.Draw(thumb);draw.text((10,8),case,fill='#111111')
        if path.exists():
            page=Image.open(path).convert('RGB');page.thumbnail((410,580));thumb.paste(page,((430-page.width)//2,30))
        else:draw.text((15,100),'CONTROLLED REFUSAL\nNo content discarded',fill='#991111')
        thumbs.append(thumb)
    sheet=Image.new('RGB',(430*4,620*3),'#e7e9ed')
    for i,thumb in enumerate(thumbs):sheet.paste(thumb,((i%4)*430,(i//4)*620))
    sheet.save(out/'contact-sheet.png')
    save(out/'report.json',{'version':'canvas-acceptance.v1','cases':results,'resources':resources.report(),'model_calls':0,'gpu_calls':0,'image_generations':0,
        'note':'Authored content, real Chromium measurements/PNG/PDF, byte-identical archived Qwen cutout. Resource peaks are sampled, not allocator accounting.'})


if __name__=='__main__':main()
