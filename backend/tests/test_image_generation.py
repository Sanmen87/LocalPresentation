import asyncio
import json
import time
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core import Settings
from app.db import ImageTask, Project, Store
from app.image_schemas import ImageParameters
from app.image_workflows import budget, graph
from app.providers.comfyui import ComfyUI, safe_path
from app.resources import ResourceManager
from conftest import wait_run


def wait_image(client, pid):
    for _ in range(250):
        rows = client.get(f'/api/projects/{pid}/image-tasks').json()
        if rows and rows[0]['status'] not in ('running', 'queued'): return rows[0]
        time.sleep(.02)
    raise AssertionError('Image task did not finish')


def request(project):
    slide = project['presentation']['slides'][0]
    return {'revision': project['revision'], 'slide_id': slide['id'], 'element': {'id': str(uuid4()), 'kind': 'image', 'x': 900, 'y': 300, 'width': 300, 'height': 200, 'image_prompt': 'A locally generated illustration'}, 'parameters': {'checkpoint': 'MOCK.safetensors', 'family': 'sd15', 'width': 512, 'height': 320, 'prompt': 'A locally generated illustration', 'seed': 42}}


def test_image_proposal_preserves_deck_and_applies_with_revision(client, app, generated):
    pid = generated['id']; payload = request(generated)
    response = client.post(f'/api/projects/{pid}/image-tasks', json=payload)
    assert response.status_code == 202, response.text
    task = wait_image(client, pid)
    assert task['status'] == 'completed', task
    assert task['result']['mock'] and task['result']['patch']['image_generation']['seed'] == 42
    assert client.get(f'/api/projects/{pid}').json()['presentation'] == generated['presentation']
    image = task['result']['asset']
    assert client.get(f'/api/projects/{pid}/assets/images/{image["id"]}').status_code == 200
    assert client.post(f'/api/projects/{uuid4()}/image-tasks/{task["id"]}/resume').status_code == 404
    deck = generated['presentation']; deck['slides'][0]['elements'].append({**payload['element'], **task['result']['patch']})
    saved = client.put(f'/api/projects/{pid}/presentation', json={'revision': generated['revision'], 'presentation': deck})
    assert saved.status_code == 200, saved.text
    assert saved.json()['presentation']['slides'][0]['elements'][-1]['image_generation']['provider'] == 'mock'
    # Provenance and bytes survive the same export path as uploaded rasters.
    export = client.get(f'/api/projects/{pid}/export/json').json()
    assert export['slides'][0]['elements'][-1]['image_generation']['workflow'] == 'txt2img.v1'
    assert app.state.store.project_dir(pid).joinpath('image-tasks', task['id'] + '.json').exists()
    assert client.delete(f'/api/projects/{pid}?revision={saved.json()["revision"]}').status_code == 200
    trashed = client.get('/api/projects?trashed=true').json()[0]
    assert client.delete(f'/api/projects/{pid}/permanent?revision={trashed["revision"]}').status_code == 200


def test_image_tasks_block_edits_and_recover_with_saved_result(client, app, generated):
    pid = generated['id']; payload = request(generated)
    with app.state.store.session.begin() as session:
        task = ImageTask(project_id=pid, project_revision=generated['revision'], provider='mock', input=payload, status='running', artifacts={'seed': 42, 'prompt_id': str(uuid4())})
        session.add(task); session.flush(); tid = task.id
    assert client.delete(f'/api/projects/{pid}?revision={generated["revision"]}').status_code == 409
    assert client.post(f'/api/projects/{pid}/generate').status_code == 409
    assert client.post(f'/api/projects/{pid}/image-tasks', json=payload).status_code == 409
    app.state.store.recover()
    with app.state.store.session() as session: assert session.get(ImageTask, tid).status == 'interrupted'
    assert client.post(f'/api/projects/{pid}/image-tasks/{tid}/resume').status_code == 202
    assert wait_image(client, pid)['status'] == 'completed'
    assert client.post(f'/api/projects/{pid}/image-tasks', json={**payload, 'revision': generated['revision'] + 10}).status_code == 409


def test_img2img_and_workflow_bounds():
    params = ImageParameters(checkpoint='a.safetensors', family='sdxl', prompt='An illustration', width=1024, height=576)
    workflow = graph(params, 123, str(uuid4()))
    assert workflow['5']['inputs']['seed'] == 123 and workflow['5']['inputs']['denoise'] == 1
    with pytest.raises(ValueError): ImageParameters.model_validate({**params.model_dump(), 'width': 1000})
    with pytest.raises(ValueError): ImageParameters.model_validate({**params.model_dump(), 'profile': 'conservative'})
    with pytest.raises(ValueError): ImageParameters.model_validate({**params.model_dump(), 'mode': 'img2img'})
    image = ImageParameters.model_validate({**params.model_dump(), 'mode': 'img2img', 'source_asset_id': uuid4()})
    workflow = graph(image, 123, str(uuid4()), 'lps-input.png')
    assert workflow['9']['inputs']['width'] == 1024 and workflow['4']['class_type'] == 'VAEEncode'
    assert workflow['8']['inputs']['image'] == 'lps-input.png'
    with pytest.raises(ValueError): budget({'devices': [{'type': 'xpu', 'vram_free': 1024}]}, params)
    assert budget({'devices': [{'type': 'xpu', 'vram_free': 16 * 1024**3}]}, params)['estimate']


@pytest.mark.parametrize('name,folder', [('x.png', '../outside'), ('../x.png', ''), ('x.png', '/absolute'), ('x.png', 'C:\\private'), ('x.png', 'a/../b'), ('x\x00.png', '')])
def test_comfy_output_paths_are_bounded(name, folder):
    assert not safe_path(name, folder)


async def test_targeted_cancel_and_owned_release(monkeypatch, tmp_path):
    token = 'a' * 32
    provider = ComfyUI(Settings(data_dir=tmp_path, comfyui_owner_token=token), ResourceManager())
    calls = []
    async def transport(method, path, **kwargs):
        calls.append((method, path, kwargs))
        if path == '/system_stats':
            return json.dumps({'system': {'argv': ['main.py', '--user-directory', '/data/lps-owned-' + token]}, 'devices': [{'type': 'xpu', 'torch_vram_total': 0}]}).encode(), 'application/json'
        if path == '/queue' and method == 'GET': return b'{"queue_running":[],"queue_pending":[]}', 'application/json'
        return b'', ''
    monkeypatch.setattr(provider, 'request', transport)
    pid = str(uuid4()); await provider.cancel(pid)
    assert calls[0] == ('POST', '/queue', {'json': {'delete': [pid]}})
    assert calls[1] == ('POST', '/interrupt', {'json': {'prompt_id': pid}})
    await provider.release()
    assert provider.unload_verified and provider.release_report['requested']
    assert any(path == '/free' for _, path, _ in calls)
    calls.clear(); provider.settings.comfyui_owner_token = ''
    # A configured SecretStr is normally enforced by Settings construction.
    from pydantic import SecretStr
    provider.settings.comfyui_owner_token = SecretStr('')
    await provider.release()
    assert not provider.unload_verified and not any(path == '/free' for _, path, _ in calls)


async def test_gpu_queue_serializes_text_and_images():
    resources = ResourceManager(); events = []
    class Provider:
        def __init__(self, name): self.name = name
        async def release(self): events.append('release-' + self.name)
    async def work(name):
        async with resources.lease(Provider(name)):
            events.append('start-' + name); await asyncio.sleep(.01); events.append('end-' + name)
    await asyncio.gather(work('text'), work('image'))
    assert events == ['start-text', 'end-text', 'release-text', 'start-image', 'end-image', 'release-image']


def fake_comfy():
    from io import BytesIO
    from PIL import Image
    from app.providers.comfyui import ComfyError
    class Fake:
        name = 'comfyui'; unload_verified = True; release_report = None
        def __init__(self): self.submissions = []; self.adopted = None; self.fail_oom = False; self.waits = 0
        async def discover(self): return {'connected': True, 'checkpoints': ['MOCK.safetensors'], 'workflows': ['txt2img.v1'], 'missing_nodes': []}
        async def stats(self): return {'devices': [{'type': 'xpu', 'vram_free': 16 * 1024**3}]}
        async def state(self, pid): return ('finished', {}) if pid == self.adopted else ('absent', None)
        async def submit(self, pid, job_id, graph): self.submissions.append((pid, graph))
        async def wait(self, job_id, pid, callback):
            self.waits += 1
            if self.fail_oom and self.waits == 1: raise ComfyError('GPU_OUT_OF_MEMORY')
            return {}
        async def output(self, history):
            node = self.submissions[-1][1]['4']['inputs'] if self.submissions else {'width': 512, 'height': 320}
            value = BytesIO(); Image.new('RGB', (node['width'], node['height']), 'green').save(value, format='PNG'); return value.getvalue(), 'image/png'
        async def release(self): pass
        async def cancel(self, pid): pass
    return Fake()


@pytest.mark.parametrize('status', ['interrupted', 'failed'])
def test_remote_resume_adopts_history_and_committed_result_without_resubmitting(client, app, generated, status):
    pid = generated['id']; payload = request(generated); provider = fake_comfy(); provider.adopted = str(uuid4()); app.state.images.provider = provider
    with app.state.store.session.begin() as session:
        task = ImageTask(project_id=pid, project_revision=generated['revision'], provider='comfyui', input=payload, status=status, artifacts={'seed': 42, 'prompt_id': provider.adopted, 'remote_unconfirmed': True})
        session.add(task); session.flush(); tid = task.id
    assert client.post(f'/api/projects/{pid}/image-tasks/{tid}/resume').status_code == 202
    first = wait_image(client, pid); assert first['status'] == 'completed', first
    assert not provider.submissions and provider.waits == 1
    with app.state.store.session.begin() as session: session.get(ImageTask, tid).status = 'interrupted'
    assert client.post(f'/api/projects/{pid}/image-tasks/{tid}/resume').status_code == 202
    second = wait_image(client, pid)
    assert second['status'] == 'completed' and second['result']['asset']['id'] == first['result']['asset']['id']
    assert not provider.submissions and provider.waits == 1


def test_oom_retry_is_bounded_and_records_reduced_settings(client, app, generated):
    pid = generated['id']; provider = fake_comfy(); provider.fail_oom = True; app.state.images.provider = provider
    assert client.post(f'/api/projects/{pid}/image-tasks', json=request(generated)).status_code == 202
    task = wait_image(client, pid)
    assert task['status'] == 'completed', task
    assert len(provider.submissions) == 2
    first, second = [graph['5']['inputs'] for _, graph in provider.submissions]
    assert first['seed'] == second['seed'] == 42
    assert task['result']['patch']['image_generation']['width'] == 256
    assert task['result']['patch']['image_generation']['height'] == 256
    assert provider.submissions[0][0] != provider.submissions[1][0]


async def test_old_comfy_protocol_does_not_expose_unsafe_workflows(monkeypatch, tmp_path):
    provider = ComfyUI(Settings(data_dir=tmp_path), ResourceManager())
    async def transport(method, path, **kwargs):
        if path == '/system_stats': return {'system': {'comfyui_version': '0.3.0'}, 'devices': []}
        name = path.split('/')[-1]
        return {name: {'input': {'required': {'ckpt_name': [['a.safetensors', 'unsafe.ckpt']]}}}}
    monkeypatch.setattr(provider, 'json', transport)
    status = await provider.discover()
    assert status['connected'] and status['checkpoints'] == ['a.safetensors']
    assert not status['workflows'] and '0.47.0' in status['error']


def test_unconfirmed_remote_job_blocks_project_and_gpu_until_checked(client, app, generated):
    pid = generated['id']; payload = request(generated); provider = fake_comfy(); provider.adopted = None
    async def running(prompt_id): return 'running', None
    provider.state = running; app.state.images.provider = provider
    with app.state.store.session.begin() as session:
        task = ImageTask(project_id=pid, project_revision=generated['revision'], provider='comfyui', input=payload, status='interrupted', artifacts={'prompt_id': str(uuid4()), 'remote_unconfirmed': True})
        session.add(task); session.flush(); tid = task.id
    assert client.delete(f'/api/projects/{pid}?revision={generated["revision"]}').status_code == 409
    with pytest.raises(ValueError, match='GPU'): client.portal.call(app.state.images.guard, None)
    async def finished(prompt_id): return 'finished', {}
    provider.state = finished
    client.portal.call(app.state.images.guard, None)
    assert not app.state.images.get(tid).artifacts['remote_unconfirmed']


def test_four_image_choices_have_distinct_seeds_and_do_not_change_the_deck(client, app, generated):
    pid=generated['id'];payload=request(generated);payload['parameters']['variant_count']=4
    provider=fake_comfy();app.state.images.provider=provider
    assert client.post(f'/api/projects/{pid}/image-tasks',json=payload).status_code==202
    task=wait_image(client,pid);assert task['status']=='completed',task
    variants=task['result']['variants']
    assert task['completed_variants']==task['requested_variants']==4
    assert [v['patch']['image_generation']['seed'] for v in variants]==[42,43,44,45]
    assert [v['patch']['image_generation']['variant_index'] for v in variants]==[1,2,3,4]
    assert len({v['asset']['id'] for v in variants})==4
    assert all(v['patch']['image_generation']['variant_count']==4 for v in variants)
    assert all(graph['4']['inputs']['batch_size']==1 for _,graph in provider.submissions)
    assert client.get(f'/api/projects/{pid}').json()['presentation']==generated['presentation']
    for variant in variants:assert client.get(f'/api/projects/{pid}/assets/images/{variant["asset"]["id"]}').status_code==200
    deck=generated['presentation'];deck['slides'][0]['elements'].append({**payload['element'],**variants[2]['patch'],'effects':{'frame':'polaroid','shadow':'soft'}})
    saved=client.put(f'/api/projects/{pid}/presentation',json={'revision':generated['revision'],'presentation':deck})
    assert saved.status_code==200,saved.text
    selected=saved.json()['presentation']['slides'][0]['elements'][-1]
    assert selected['asset_id']==variants[2]['asset']['id'] and selected['effects']['frame']=='polaroid'
    style=client.post(f'/api/projects/{pid}/templates',json={'revision':saved.json()['revision'],'presentation':saved.json()['presentation'],'name':'Framed style','content_slide_id':deck['slides'][1]['id']})
    assert style.status_code==201,style.text
    package=client.get(f'/api/templates/{style.json()["id"]}/package').json()
    image_block=next(block for block in package['spec']['cover']['elements'] if block['element']['kind']=='image')
    assert image_block['element']['effects']['frame']=='polaroid'
    assert image_block['element']['asset_id'] is None and image_block['element']['image_generation'] is None
    assert client.post('/api/templates/import',json=package).status_code==201


def test_partial_variant_failure_resumes_only_missing_images(client, app, generated):
    from app.providers.comfyui import ComfyExecutionError
    pid=generated['id'];payload=request(generated);payload['parameters']['variant_count']=4
    provider=fake_comfy();base_wait=provider.wait
    async def fail_second(job_id,remote_id,callback):
        if provider.waits==1:
            provider.waits+=1;raise ComfyExecutionError('Known remote failure')
        return await base_wait(job_id,remote_id,callback)
    provider.wait=fail_second;app.state.images.provider=provider
    assert client.post(f'/api/projects/{pid}/image-tasks',json=payload).status_code==202
    failed=wait_image(client,pid);assert failed['status']=='failed' and failed['completed_variants']==1,failed
    first_asset=failed['result']['variants'][0]['asset']['id']
    assert not failed['remote_unconfirmed']
    provider.wait=base_wait
    assert client.post(f'/api/projects/{pid}/image-tasks/{failed["id"]}/resume').status_code==202
    task=wait_image(client,pid);assert task['status']=='completed',task
    assert task['result']['variants'][0]['asset']['id']==first_asset
    assert [graph['5']['inputs']['seed'] for _,graph in provider.submissions]==[42,43,43,44,45]
    assert task['completed_variants']==4


def test_cancelled_partial_variants_can_resume_without_losing_choices(client, app, generated):
    pid=generated['id'];payload=request(generated);payload['parameters']['variant_count']=3
    provider=fake_comfy();base_wait=provider.wait
    async def block_second(job_id,remote_id,callback):
        if provider.waits==1:await asyncio.Event().wait()
        return await base_wait(job_id,remote_id,callback)
    provider.wait=block_second;app.state.images.provider=provider
    started=client.post(f'/api/projects/{pid}/image-tasks',json=payload).json()
    for _ in range(100):
        rows=client.get(f'/api/projects/{pid}/image-tasks').json()
        if rows[0]['completed_variants']==1:break
        time.sleep(.02)
    assert client.post(f'/api/projects/{pid}/image-tasks/{started["id"]}/cancel').status_code==202
    cancelled=wait_image(client,pid);assert cancelled['status']=='cancelled' and cancelled['completed_variants']==1,cancelled
    provider.wait=base_wait
    assert client.post(f'/api/projects/{pid}/image-tasks/{started["id"]}/resume').status_code==202
    task=wait_image(client,pid);assert task['status']=='completed' and task['completed_variants']==3,task
    assert task['result']['variants'][0]['asset']['id']==cancelled['result']['variants'][0]['asset']['id']
