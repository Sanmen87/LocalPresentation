"""Sequential owned frozen Classic/Editorial resource study, real Chromium.

Can load the accepted application from an existing clean checkout; no app worker,
database/provider/GPU service is started. RSS sums include shared-page double
counting and must not be interpreted as physical unique RAM or a leak proof.
"""
import argparse
import json
import os
from pathlib import Path
import sys
from threading import Event,Thread
import time
import psutil

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--backend-root',type=Path,default=ROOT)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    assert not args.output.exists(),'Use a new owned output directory'
    args.output.mkdir(parents=True)
    sys.path[:0]=[str(args.backend_root/'backend'),str(args.backend_root/'backend/tests')]
    os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))
    import app.core
    assert Path(app.core.__file__).resolve().is_relative_to(args.backend_root.resolve())
    from stabilization_fixture import frozen_case
    from app.art_engine import choose
    from app.experimental_engine import choose_slide
    import inspect
    if 'measurement_session' in inspect.signature(choose).parameters:
        from app.composition_measurement import MeasurementSession
        session=MeasurementSession()
    else:session=None
    stop=Event();samples=[];process=psutil.Process()
    def sample():
        while not stop.is_set():
            rss=0;children=0
            for child in process.children(recursive=True):
                try:rss+=child.memory_info().rss;children+=1
                except psutil.Error:pass
            samples.append({'elapsed':round(time.perf_counter()-started,3),'python_rss':process.memory_info().rss,
                'children_rss_sum':rss,'child_processes':children,'host_available_bytes':psutil.virtual_memory().available})
            stop.wait(.2)
    started=time.perf_counter();thread=Thread(target=sample,daemon=True);thread.start()
    store,deck,specs,profile,policy,fonts=frozen_case(args.output/'store')
    classic=[];editorial=[]
    try:
        for i,source in enumerate(deck.slides):
            selected,report=choose(deck,source,specs[i],profile,font_loader=fonts,policy=policy,
                **({'measurement_session':session} if session else {}))
            deck.slides[i]=selected;classic.append(report)
        (args.output/'classic-ir.json').write_text(deck.model_dump_json(indent=2),encoding='utf-8')
        previous=None
        for i,source in enumerate(deck.slides):
            selected,report=choose_slide(deck,source,i,font_loader=fonts,policy=policy,previous=previous,
                **({'measurement_session':session,'strict_core':True} if session else {}))
            deck.slides[i]=selected;editorial.append(report)
            previous={'strategy':report['selected_strategy'],'intent':report.get('source_intent'),
                'icons':[e.icon_id for e in selected.elements if e.kind=='icon']}
        (args.output/'editorial-ir.json').write_text(deck.model_dump_json(indent=2),encoding='utf-8')
    finally:
        store.engine.dispose();stop.set();thread.join()
    reports={'classic':classic,'editorial':editorial}
    (args.output/'reports.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')
    (args.output/'samples.json').write_text(json.dumps(samples,indent=2),encoding='utf-8')
    summary={'backend_root':str(args.backend_root.resolve()),'actual_module':str(Path(app.core.__file__).resolve()),
        'seconds':round(time.perf_counter()-started,4),'samples':len(samples),
        'python_peak_rss_bytes':max(s['python_rss'] for s in samples),
        'children_peak_summed_rss_bytes':max(s['children_rss_sum'] for s in samples),
        'host_min_available_bytes':min(s['host_available_bytes'] for s in samples),'model_calls':0,'gpu_calls':0,
        'cache':session.stats() if session else None,
        'limitations':['Single sequential replay, not a long-duration leak test.','Child RSS sums double-count shared pages.']}
    for kind,values in reports.items():
        summary[kind]={'seconds':round(sum(v['seconds'] for v in values),4),'cpu_seconds':round(sum(v['cpu_seconds'] for v in values),4),
            'candidate_count':sum(v['candidate_count'] for v in values),'browser_sessions':sum(v['browser_sessions'] for v in values),
            'measurement_rounds':sum(v['measurement_rounds'] for v in values),'requested_font_probes':sum(v['font_probes'] for v in values),
            'actual_font_probes':sum(v['actual_font_probes'] for v in values) if all('actual_font_probes' in v for v in values) else None,
            'probe_cache_hits':sum(v.get('probe_cache_hits',0) for v in values),'reports_compact_bytes':len(json.dumps(values,ensure_ascii=False,separators=(',',':')).encode('utf-8'))}
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
