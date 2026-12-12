"""Owned archive replay with actual Chromium counters; no AI/GPU calls."""
import argparse
from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',required=True)
    parser.add_argument('--output-root',type=Path,default=ROOT/'test-results/shared-composition-core-v1')
    parser.add_argument('--fixture-root',type=Path,help='Read-only accepted fixture repository; application code still resolves from this worktree')
    args=parser.parse_args();out=args.output_root/args.stage
    assert not out.exists(),'Archive an existing owned run before repeating it'
    spec=importlib.util.spec_from_file_location('paired',ROOT/'scripts/check-kimi-design.py')
    paired=importlib.util.module_from_spec(spec);spec.loader.exec_module(paired)
    if args.fixture_root:paired.ROOT=args.fixture_root.resolve()
    if args.stage != 'before':
        from app.measured_composition import editorial_deck
        paired.redesign=editorial_deck
    from app.renderers import engine
    original=engine.rendered_page;calls=[]
    @contextmanager
    def instrumented(html):
        with original(html) as page:
            page.evaluate("""()=>{
              window.__compositionCounts={canvas_text_width:0,probe_rect:0,final_element_rect:0};
              const rect=Element.prototype.getBoundingClientRect;
              Element.prototype.getBoundingClientRect=function(...args){
                if(this.closest('#typography-probes'))window.__compositionCounts.probe_rect++;
                else if(this.classList.contains('element')||this.classList.contains('effect-caption'))window.__compositionCounts.final_element_rect++;
                return rect.apply(this,args);
              };
              const width=CanvasRenderingContext2D.prototype.measureText;
              CanvasRenderingContext2D.prototype.measureText=function(...args){window.__compositionCounts.canvas_text_width++;return width.apply(this,args);};
            }""")
            try:yield page
            finally:calls.append(page.evaluate('window.__compositionCounts'))
    engine.rendered_page=instrumented
    saved=sys.argv;sys.argv=['check-kimi-design.py','--source-root',str(paired.ROOT/'test-results'),'--output',str(out)]
    try:paired.main()
    finally:sys.argv=saved;engine.rendered_page=original
    counters={'browser_sessions':len(calls),'calls':calls,
        'actual_chromium_measurements':{k:sum(c[k] for c in calls) for k in ('canvas_text_width','probe_rect','final_element_rect')},
        'note':'Instrumented real canvas.measureText and DOM getBoundingClientRect; these are not inferred from requested jobs. Exports use the uninstrumented renderer.'}
    (out/'chromium-counts.json').write_text(json.dumps(counters,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in counters.items() if k!='calls'}),flush=True)


if __name__=='__main__':main()
