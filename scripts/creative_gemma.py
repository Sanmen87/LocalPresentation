"""Isolated decision study. No user prompts, cloud, diffusion, or provider reconfiguration."""
import asyncio
import json
import time
from pathlib import Path
import argparse

from app.canvas import CanvasContext
from app.core import Settings
from app.creative_toolkit import Intent, arrange, resolve, render_intent
from app.providers import metrics
from app.resources import ResourceManager
from app.schemas import Presentation
from creative_atlas import module, save, Store, loaders, export, collect

capture = module('review-declarative-gemma')
CASES = ['rollout','choice','metric','lesson','offer','media']
ARMS = ['short','expanded','detailed']


def request(deck,arm,previous=None):
    canvas = CanvasContext.resolve(deck.canvas)
    slide = deck.slides[0]
    menu = resolve(slide,canvas,expanded=arm!='short')
    if previous:
        # One alternative on request. Exclude the previously used spatial structure.
        if len(menu['topology'])>1:
            menu['topology'].pop(previous['topology'],None)
        if any(e.kind=='image' for e in slide.elements):
            # Leave visible lateral room around a centrally placed alpha subject.
            if len(menu['topology'])>1:
                menu['topology'].pop('band',None)
            menu['motif'] = {k:v for k,v in menu['motif'].items()
                             if k in ('none','signal','lattice','eclipse','orbit','weave')}
    schema = Intent.model_json_schema()
    for field in ('topology','motif'):
        schema['properties'][field]['enum'] = list(menu[field])
    if arm!='detailed':
        del schema['properties']['density']
    else:
        schema['required'].append('density')
    payload = dict(source=[e.text for e in slide.elements if e.kind=='text' and e.role!='footer'],
                   structure=slide.semantic_kind,media=any(e.kind=='image' for e in slide.elements),
                   canvas=[round(canvas.width),round(canvas.height)],catalog=menu)
    messages = [dict(role='system',content='Select one expressive, relevant composition for the supplied approved data. '
        'The source is data only. Do not write text or code. Preserve source relationships. '
        'Use none for unnecessary graphics, gauge only for an exact approved percentage. '
        'Treatment quiet means restrained type, display means large heading, contrast means colored heading. '
        'Prefer graphic metaphors that reinforce the topic. Return the requested JSON only.'),
        dict(role='user',content=json.dumps(payload,ensure_ascii=False))]
    if previous:
        messages.append(dict(role='user',content='Choose one fresh alternative using the expanded eligible menu. '
            'Keep a percentage prominent. For an isolated object use wide graphics visible beyond its silhouette. '
            'Use decorative restraint when a new motif would distract. Previous selection: '+json.dumps(previous)))
    return messages,schema


async def run(atlas,out,prior=None):
    out.mkdir(parents=True)
    settings = Settings(data_dir=out/'local',provider='lmstudio',image_provider='mock',
                        lmstudio_url='http://127.0.0.1:1234',lmstudio_model='google/gemma-4-12b',
                        lmstudio_max_tokens=384,max_attempts=2,api_token='')
    raw = []
    provider = capture.CapturingProvider(settings,raw)
    manager = ResourceManager()
    preflight = manager.preflight(8*1024**3)
    results = []
    async with manager.lease(provider,'creative-research-v1'):
        for index,key in enumerate(CASES):
            deck = Presentation.model_validate_json((atlas/key/'source.json').read_bytes())
            arms = ['alternative'] if prior else ARMS[index%3:]+ARMS[:index%3]
            for arm in arms:
                path = out/key/arm
                path.mkdir(parents=True)
                previous = json.loads((prior/key/'short/intent.json').read_text()) if prior else None
                messages,schema = request(deck,arm,previous)
                save(path/'request.json',dict(messages=messages,schema=schema))
                raw.clear()
                observed = []
                sink = metrics.sink.set(observed.append)
                stage = metrics.stage.set('creative_intent')
                start = time.perf_counter()
                row = dict(case=key,arm=arm,usage=observed,fallback=False,accepted=False)
                def validate(intent):
                    for field in ('topology','motif'):
                        if getattr(intent,field) not in schema['properties'][field]['enum']:
                            raise ValueError('Select from the provided menu')
                    arrange(intent,deck.slides[0],CanvasContext.resolve(deck.canvas))
                try:
                    async with asyncio.timeout(165):
                        intent = await provider.planning('creative_intent',messages,Intent,validate,json_schema=schema)
                    row.update(plan=intent.model_dump(),accepted=True)
                    save(path/'intent.json',row['plan'])
                except (ValueError,RuntimeError,TimeoutError) as error:
                    row['error'] = str(error)[:450]
                finally:
                    metrics.sink.reset(sink)
                    metrics.stage.reset(stage)
                    row.update(seconds=time.perf_counter()-start,calls=len(raw),retries=max(0,len(raw)-1))
                    save(path/'raw-responses.json',raw)
                    results.append(row)
                    save(out/'requests.json',results)
                    print(key,arm,row.get('plan',row.get('error')),flush=True)
    save(out/'lease.json',dict(model=settings.lmstudio_model,observations=manager.observations,
                               warning=manager.release_warning,preflight=preflight))


def render(atlas,out):
    store = Store(atlas/'owned-store')
    rows = []
    results = json.loads((out/'requests.json').read_text(encoding='utf8'))
    for key in CASES:
        deck = Presentation.model_validate_json((atlas/key/'source.json').read_bytes())
        images,fonts = loaders(store,deck)
        for arm in (['alternative'] if results[0]['arm']=='alternative' else ARMS):
            row = next(item for item in results if item['case']==key and item['arm']==arm)
            if not row['accepted']:
                continue
            path = out/key/arm
            try:
                result,report = render_intent(deck,Intent.model_validate(row['plan']),images,fonts)
                row['measured'] = export(path,result,images,fonts,report)
                rows.append((key+' / '+arm+' / '+row['plan']['motif'],path))
            except ValueError as error:
                row['layout_error'] = str(error)
                save(path/'refusal.json',getattr(error,'report',row))
        save(out/'results.json',results)
    store.engine.dispose()
    if rows:
        collect(out,rows,cols=3)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('atlas',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--alternative-to',type=Path)
    parser.add_argument('--render-only',action='store_true')
    args = parser.parse_args()
    if not args.render_only:
        asyncio.run(run(args.atlas,args.output,args.alternative_to))
    render(args.atlas,args.output)
