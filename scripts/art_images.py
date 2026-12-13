"""Offline research run on the isolated owned runtime. No application server."""
import argparse
import asyncio
import io
import json
import socket
import time
from pathlib import Path
from uuid import uuid4

import httpx
from PIL import Image
from app.composition_context import digest
from app.core import Settings, write_json
from app.image_contracts import QwenImageParameters
from app.image_providers import ImageProviderRegistry, QwenAdapter
from app.resources import ResourceManager
from art_plan import ROOT, study
from creative_atlas import WIDE


def check_idle():
    for port in (8080,8188):
        with socket.socket() as sock:
            sock.settimeout(.35)
            if sock.connect_ex(('127.0.0.1',port))==0:
                raise RuntimeError('Offline study only. Another service is active')
    models = httpx.get('http://127.0.0.1:1234/api/v1/models',trust_env=False).raise_for_status().json()
    if any(m.get('loaded_instances') for m in models['models']):
        raise RuntimeError('LM Studio in use')


async def run(runtime,revised,scenery):
    check_idle()
    out = ROOT/('scenery' if scenery else 'revision' if revised else 'images')
    out.mkdir(exist_ok=True,parents=True)
    plan = study(revised,scenery)
    write_json(out/'plan.json',plan.model_dump(mode='json'))
    requests=[(n,plan.request(n,WIDE)) for n,page in enumerate(plan.pages,1)
              if page.plate and (not revised or n==2) and (not scenery or n==6)]
    await generate(runtime,out,requests)


async def generate(runtime,out,requests):
    check_idle()
    token = (runtime/'owner-token.txt').read_text().strip()
    settings = Settings(data_dir=out.parent/'qwen-local',experimental_images=True,qwen_owner_token=token,
                        qwen_comfyui_url='http://127.0.0.1:8189')
    resources = ResourceManager()
    remote = ImageProviderRegistry(settings,resources).qwen
    adapter = QwenAdapter()
    stats = await remote.stats()
    if not any(a.replace(chr(92),'/').endswith('/lps-owned-'+token) for a in stats['system']['argv']):
        raise RuntimeError('Unowned server')
    if not (await remote.discover())['workflows']:
        raise RuntimeError('Workflow unavailable')
    try:
        async with resources.lease(remote,'field-notes-v1'):
            for n,request in requests:
                p = QwenImageParameters(**request)
                adapter.authorize(p,settings)
                log = out/f'{n}.json'
                image = out/f'{n}.png'
                params = p.model_dump(mode='json')
                if log.exists():
                    row = json.loads(log.read_bytes())
                    if row['params']!=params:
                        raise ValueError('Different request. Use a new study directory')
                    if image.exists() and digest(image.read_bytes())==row.get('sha'):
                        continue
                else:
                    check_idle()
                    if any((await remote.json('GET','/queue')).values()):
                        raise RuntimeError('Occupied queue')
                    job = uuid4().hex
                    row = dict(job=job,prompt_id=str(uuid4()),params=params,measurements=[],
                               budget=adapter.budget(await remote.stats(),p),
                               graph=adapter.build(p,p.prompt,'',p.seed,job,None))
                    write_json(log,row)
                    await remote.submit(row['prompt_id'],job,row['graph'])
                print('running',n,flush=True)
                start = time.perf_counter()
                task = asyncio.create_task(remote.wait(row['job'],row['prompt_id'],lambda _:None))
                try:
                    async with asyncio.timeout(900):
                        while not task.done():
                            stats = await remote.stats()
                            row['measurements'].append(dict(t=time.perf_counter()-start,
                                ram_free=stats['system']['ram_free'],gpu=stats['devices'][0]))
                            await asyncio.wait([task],timeout=2)
                        data,mime = await remote.output(task.result())
                except TimeoutError:
                    await remote.cancel(row['prompt_id'])
                    raise
                finally:
                    task.cancel()
                    await asyncio.gather(task,return_exceptions=True)
                    row['seconds'] = time.perf_counter()-start
                    write_json(log,row)
                im = Image.open(io.BytesIO(data))
                if im.size!=(p.width,p.height) or mime!='image/png':
                    raise ValueError('Unexpected output')
                hist = im.convert('RGBA').getchannel('A').histogram()
                row.update(sha=digest(data),mode=im.mode,clear=hist[0]/sum(hist),opaque=hist[255]/sum(hist))
                image.write_bytes(data)
                write_json(log,row)
                print(n,im.size,im.mode,row['clear'],row['seconds'],flush=True)
    finally:
        write_json(out/'lease.json',resources.observations)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('runtime',type=Path)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument('--revised',action='store_true',help='Only the second plate, in its own directory')
    variants.add_argument('--scenery',action='store_true',help='Landscape-only cue on the fieldwork plate')
    args = parser.parse_args()
    asyncio.run(run(args.runtime,args.revised,args.scenery))
