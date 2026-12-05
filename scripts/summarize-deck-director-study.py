"""Read retained evidence only; never invoke providers or change projects."""
import json
from collections import Counter
from pathlib import Path
from pypdf import PdfReader

ROOT=Path('test-results/deck-director-v1')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    state=read(ROOT/'real-state.json');cases={};all_calls=[]
    for key,entry in state['cases'].items():
        folder=ROOT/key;r=read(folder/'performance-report.json');calls=r['metrics']['calls'];all_calls.extend(calls)
        deck=read(folder/'presentation-ir.json');source=read(folder.parent/'approved-storyboard.json')
        assert len(PdfReader(folder/'presentation.pdf').pages)==len(source['slides'])
        for slide,item in zip(deck['slides'],source['slides']):
            text='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text')
            assert item['title'] in text and all(b in text for b in item['bullets'])
        calls_by_stage=Counter(c['stage'] for c in calls)
        cases[key]=dict(status='failed_unpublished_baseline' if entry.get('failed_baseline') else 'completed',
            responses=len(calls),repair_responses=sum(c['retry'] for c in calls),responses_by_stage=dict(calls_by_stage),
            prompt_tokens=sum(c.get('prompt_tokens') or 0 for c in calls),completion_tokens=sum(c.get('completion_tokens') or 0 for c in calls),
            provider_seconds=round(sum(c['latency_seconds'] for c in calls),3),
            active_observation_seconds=round(sum(v['seconds'] for v in entry['attempt_resources']),3),
            composition_seconds=r['composition_seconds'],resource_observations=entry['attempt_resources'],
            successful_global_planning=r.get('global_planning'),approved_text_verbatim=True,pdf_pages=len(source['slides']))
    enc=[c.get('encoding',{}) for c in all_calls]
    encoding=dict(responses=len(enc),wire_utf8_matches_decoder=all(v.get('wire_utf8_matches_decoder') is True for v in enc),
        suspicious_strings=sum(v.get('suspicious_strings',0) for v in enc),action='Diagnostics only; no automatic recoding. Windows CP1251 console diagnostics can distort valid UTF-8 evidence.')
    write(ROOT/'encoding-report.json',encoding)
    summary=dict(model='google/gemma-4-12b',quantization='Q4_K_M',context_tokens=16384,output_tokens=4096,temperature=.3,reasoning=False,
        completed_candidate_decks=5,completed_candidate_slides=31,baseline_completed_decks=1,baseline_failed_decks=2,
        responses=len(all_calls),repair_responses=sum(c['retry'] for c in all_calls),
        prompt_tokens=sum(c.get('prompt_tokens') or 0 for c in all_calls),completion_tokens=sum(c.get('completion_tokens') or 0 for c in all_calls),
        provider_seconds=round(sum(c['latency_seconds'] for c in all_calls),3),cases=cases,encoding=encoding,
        limitations=['Includes rejected responses and failed baseline attempts; repair count is attempts, not successful repairs.',
            'Observation times exclude development interruptions. No speed/quality equivalence to Gamma is claimed.',
            'Strong host RAM pressure; named-process RSS may double-count shared pages. QA client RSS excludes backend container.',
            'GPU peak/utilization and cached token counts unknown, not zero. No per-candidate/size calls or ComfyUI generation.',
            'Hierarchical 19-slide planning/resume tested with labelled mock only; real tests are five/seven-slide decks.',
            'Held-out failures informed only feasibility validation, not content-specific artistic rules. Fresh rules were not authored from their storyboards.'])
    write(ROOT/'study-summary.json',summary)
    print(json.dumps({k:summary[k] for k in ('responses','repair_responses','prompt_tokens','completion_tokens','provider_seconds')},indent=2))
    for k,v in cases.items():print(k,v['responses'],v['active_observation_seconds'],v['composition_seconds'])

if __name__=='__main__':main()
