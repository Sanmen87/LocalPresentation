"""Fail closed on accepted native and raster evidence. No model calls."""
import argparse
import json
from pathlib import Path
from statistics import median, mean
from app.composition_context import digest
from creative_atlas import module, OUT, PdfReader, collect, loaders, Store, Intent, Presentation
from app.creative_toolkit import render_intent, COMPONENTS
from app.creative_graphics import catalog

normalize = module('verify-universal-canvas').normalize_fixture


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def regression(previous):
    base = previous/'baseline'
    frozen = read(previous/'baseline-manifest.json')
    for name,row in frozen['files'].items():
        assert digest((base/name).read_bytes())==row['sha256'],name
    count = alternatives = 0
    for case in (base/'phase47-final').iterdir():
        if not case.is_dir():
            continue
        target = OUT/'parity'/case.name
        assert read(case/'candidate-ir.json')==read(target/'candidate-ir.json')
        old,new = [read(p/'layout-decisions.json')['slides'] for p in (case,target)]
        for a,b in zip(old,new,strict=True):
            for key in ('candidates','score','alternatives','selected_strategy','selection_reason'):
                assert a.get(key)==b.get(key),(case,key)
            alternatives += len(a.get('alternatives',[]))
        for path in (case/'individual-slide-renders').glob('*.png'):
            assert path.read_bytes()==(target/path.relative_to(case)).read_bytes(),path
            count += 1
    assert count==45
    extra = {}
    for case,files in [('frozen',['classic-ir.json','editorial-ir.json']),
                       ('additional',['dense-telemetry/candidate-ir.json','user-objects-qwen/candidate-ir.json'])]:
        before = base/('phase47-'+case)
        after = OUT/case
        for path in files:
            assert normalize(read(before/path))==normalize(read(after/path)),path
        pics = list(before.rglob('*.png'))
        for p in pics:
            assert p.read_bytes()==(after/p.relative_to(before)).read_bytes(),p
        extra[case]=len(pics)
    pages = read(OUT/'pages/report.json')['cases']
    assert len(pages)==12
    rendered = 0
    for item in pages:
        if item['case']=='unfit':
            assert item['status']=='expected-controlled-refusal'
            continue
        assert item['status']=='passed'
        for dpi in (96,192,300):
            name = Path(item['case'])/f'page-{dpi}dpi.png'
            assert (previous/'pages-accepted'/name).read_bytes()==(OUT/'pages'/name).read_bytes(),name
            rendered += 1
    return dict(baseline=len(frozen['files']),original=frozen['accepted_272'],legacy_png=count,
                alternatives=alternatives,extra_png=extra,canvas_png=rendered,
                note='Six main cases exact; frozen and additional native IDs normalized only for QA font rows by SHA and creation time.')


def summary(replay):
    plans,rows = [],[]
    atlas = OUT/'atlas-final'
    atlas.mkdir(exist_ok=True)
    for name,count in [('accepted',42),('graphs',4)]:
        batch = read(OUT/name/'plans.json')
        assert len(batch)==count and not any('error' in p for p in batch)
        store = Store(OUT/name/'owned-store') if replay else None
        for p in batch:
            folder = OUT/name/p['case']/str(p['index'])
            assert digest((folder/'page.png').read_bytes())==p['png_sha256']
            assert not read(folder/'checkpoint.json')['candidates'][0]['critical']
            intent = Intent.model_validate(p['plan'])
            if replay:
                deck = Presentation.model_validate_json((folder.parent/'source.json').read_bytes())
                result,_ = render_intent(deck,intent,*loaders(store,deck))
                assert result==Presentation.model_validate_json((folder/'native.json').read_bytes()),folder
            rows.append((p['case']+' / '+intent.topology+' / '+intent.motif,folder))
            plans.append(dict(p,folder=folder.relative_to(OUT).as_posix()))
        if store:
            store.engine.dispose()
    collect(atlas,rows)
    manifest = dict(version='creative.v1',components=COMPONENTS,primitives=['polyline','polygon'],
                    motifs=catalog(),plans=plans,contract=Intent.model_json_schema())
    (atlas/'vocabulary.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8',newline='\n')
    stats = {}
    for key in ('elements','vertices','text','ir_bytes','checkpoint_bytes','layout_seconds','export_seconds','probes'):
        values = [p[key] for p in plans]
        stats[key] = dict(min=min(values),median=median(values),max=max(values),total=round(sum(values),4))
    arms = {}
    for folder in ('gemma','alternatives'):
        samples = read(OUT/folder/'results.json')
        for arm in sorted(set(r['arm'] for r in samples)):
            rows = [r for r in samples if r['arm']==arm]
            metrics = [u for r in rows for u in r['usage']]
            arms[arm] = dict(accepted=sum(r['accepted'] for r in rows),rendered=sum('measured' in r for r in rows),
                count=len(rows),retries=sum(r['retries'] for r in rows),fallbacks=sum(r['fallback'] for r in rows),
                prompt_mean=round(mean(m['prompt_tokens'] for m in metrics),1),
                output_mean=round(mean(m['completion_tokens'] for m in metrics),1),
                http_seconds=round(sum(m['latency_seconds'] for m in metrics),3),
                unique_pairs=len({(r['plan']['topology'],r['plan']['motif']) for r in rows if r['accepted']}))
    decks = {p:len(PdfReader(OUT/p/'collection.pdf').pages) for p in
             ('accepted','graphs','atlas-final','comparison','comparison/ablation','gemma','alternatives')}
    assert decks['accepted']==42 and decks['comparison']==30
    return dict(authored=stats,resources=[read(OUT/p/'resources.json') for p in ('accepted','graphs')],
                native_replay=replay,
                editor=read(OUT/'editor/editor.json'),arms=arms,pdfs=decks)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('previous',type=Path)
    parser.add_argument('--replay',action='store_true')
    args = parser.parse_args()
    report = regression(args.previous)
    print(report)
    data = dict(regression=report,**summary(args.replay))
    (OUT/'evidence.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')
    print(data['authored'],data['arms'],data['pdfs'])
