"""Objective same-ID geometry deltas for the A/B/C/D research corpus."""
from pathlib import Path
import argparse,json,statistics


def load(path):return json.loads(path.read_text(encoding='utf-8'))
def maps(deck):return [{str(e['id']):e for e in slide['elements']} for slide in deck['slides']]
def distance(a,b,source):
    values=[];font=[]
    for sa,ma,mb in zip(source['slides'],maps(a),maps(b)):
        w,h=source['width'],source['height']
        for element in sa['elements']:
            identity=str(element['id'])
            if identity not in ma or identity not in mb:continue
            x,y=ma[identity],mb[identity]
            values.append((abs(x['x']-y['x'])/w+abs(x['y']-y['y'])/h+abs(x['width']-y['width'])/w+abs(x['height']-y['height'])/h)/4)
            if element['kind']=='text':font.append(abs(x['font_size']-y['font_size'])/100)
    return {'mean_normalized_frame_delta':round(statistics.mean(values),5) if values else 0,'max_normalized_frame_delta':round(max(values),5) if values else 0,
      'mean_font_size_delta_px':round(statistics.mean(font)*100,3) if font else 0,'changed_original_ids':sum(v>1e-6 for v in values)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--benchmark',type=Path,required=True);args=parser.parse_args();report=load(args.benchmark/'report.json');cases=[]
    for entry in report['cases']:
        root=args.benchmark/entry['case'];source=load(root/'source-ir.json');decks={mode:load(root/f'{mode}-ir.json') for mode in ('classic','editorial','rich','declarative')}
        comparisons={}
        for a,b in (('editorial','classic'),('rich','classic'),('declarative','classic'),('declarative','rich')):
            comparisons[f'{a}_vs_{b}']=distance(decks[a],decks[b],source)
        source_ids={str(e['id']) for slide in source['slides'] for e in slide['elements']}
        additions=[{'id':str(e['id']),'kind':e['kind'],'purpose':e.get('shape_purpose')} for slide in decks['declarative']['slides'] for e in slide['elements'] if str(e['id']) not in source_ids]
        cases.append({'case':entry['case'],'comparisons':comparisons,'declarative_added_elements':additions,'declarative_max_page_elements':max(len(s['elements']) for s in decks['declarative']['slides'])})
    aggregate={}
    for key in ('editorial_vs_classic','rich_vs_classic','declarative_vs_classic','declarative_vs_rich'):
        values=[c['comparisons'][key]['mean_normalized_frame_delta'] for c in cases]
        aggregate[key]={'mean_of_page_case_deltas':round(statistics.mean(values),5),'maximum_case_delta':max(values)}
    output={'version':'layout-geometry-analysis.v1','aggregate':aggregate,'cases':cases,'note':'Same approved source IDs only. Scores from different policies are intentionally not pooled.'}
    (args.benchmark/'geometry-analysis.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(aggregate,indent=2))


if __name__=='__main__':main()
