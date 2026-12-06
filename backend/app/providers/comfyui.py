"""Bounded local ComfyUI transport; owns individual prompt IDs, never the global queue."""
from __future__ import annotations

import asyncio
import json
import re
import time
from pathlib import PurePosixPath
from uuid import UUID

import httpx
import websockets

from app.image_workflows import REQUIRED


class ComfyError(ValueError):
    pass


class ComfyExecutionError(ComfyError):
    """The remote history explicitly reached a terminal execution error."""
    pass


class ComfyUI:
    name = 'comfyui'
    output_node='7'
    release_reserved_limit=0
    release_live_limit=0

    def __init__(self, settings, resources):
        self.settings, self.resources = settings, resources
        self.url = settings.comfyui_url
        self.cached = None
        self.cached_at = 0
        self.unload_verified = None
        self.release_report = None

    async def request(self, method, path, **kwargs):
        async with httpx.AsyncClient(base_url=self.url, timeout=getattr(self,'request_timeout',8), trust_env=False, follow_redirects=False) as client:
            async with client.stream(method, path, **kwargs) as response:
                data = bytearray()
                async for part in response.aiter_bytes():
                    data.extend(part)
                    if len(data) > 10 * 1024 * 1024: raise ComfyError('Ответ ComfyUI превышает 10 МиБ')
                if response.status_code >= 300:
                    # Do not expose server tracebacks, paths or prompts to unrelated clients.
                    raise ComfyError(f'ComfyUI вернул HTTP {response.status_code}; проверьте совместимость модели и журнал сервера')
                return bytes(data), response.headers.get('content-type', '')

    async def json(self, method, path, **kwargs):
        data, _ = await self.request(method, path, **kwargs)
        try: return json.loads(data)
        except (ValueError, RecursionError) as error: raise ComfyError('Некорректный JSON ComfyUI') from error

    async def stats(self):
        value = await self.json('GET', '/system_stats')
        if not isinstance(value, dict) or not isinstance(value.get('devices'), list): raise ComfyError('Некорректная телеметрия ComfyUI')
        self.resources.gpu = {'devices': value['devices'][:8], 'observed_at': time.time(), 'source': 'comfyui'}
        return value

    async def discover(self, refresh=False):
        try:
            stats = await self.stats()
            version = str(stats.get('system', {}).get('comfyui_version', 'unknown'))
            match = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)(?:[-+].*)?', version)
            protocol = bool(match and tuple(map(int, match.groups())) >= (0, 47, 0))
            if refresh or self.cached is None or time.monotonic() - self.cached_at > 60:
                nodes = {}
                for name in REQUIRED:
                    result = await self.json('GET', f'/object_info/{name}')
                    if isinstance(result, dict) and name in result: nodes[name] = result[name]
                checkpoints = nodes.get('CheckpointLoaderSimple', {}).get('input', {}).get('required', {}).get('ckpt_name', [[]])[0]
                if not isinstance(checkpoints, list): checkpoints = []
                self.cached = {'checkpoints': [item for item in checkpoints[:2000] if isinstance(item, str) and item.lower().endswith('.safetensors') and len(item) <= 255], 'missing_nodes': [name for name in REQUIRED if name not in nodes]}
                self.cached_at = time.monotonic()
            return {'provider': self.name, 'mock': False, 'connected': True, **self.cached, 'gpu': self.resources.gpu, 'version': version[:60], 'workflows': ['txt2img.v1', 'img2img.v1'] if protocol and not self.cached['missing_nodes'] else [], 'error': None if protocol else 'Требуется ComfyUI 0.47.0 или новее с адресной отменой задач'}
        except (httpx.HTTPError, ComfyError, KeyError, TypeError):
            return {'provider': self.name, 'mock': False, 'connected': False, 'checkpoints': [], 'workflows': [], 'gpu': self.resources.gpu, 'error': 'ComfyUI недоступен. Запустите локальный сервер и добавьте совместимую модель .safetensors'}

    async def state(self, prompt_id):
        UUID(prompt_id)
        history = await self.json('GET', f'/history/{prompt_id}')
        if prompt_id in history: return 'finished', history[prompt_id]
        queue = await self.json('GET', '/queue')
        for key in ('queue_running', 'queue_pending'):
            if any(isinstance(item, list) and len(item) > 1 and item[1] == prompt_id for item in queue.get(key, [])): return 'running', None
        # Completion can occur BETWEEN history and queue reads. A queue miss is
        # not proof of loss until history is checked again. Keep the same owned
        # prompt ID so resume can adopt finished pixels without resubmission.
        history = await self.json('GET', f'/history/{prompt_id}')
        if prompt_id in history:return 'finished',history[prompt_id]
        return 'absent', None

    async def upload(self, job_id, content, media_type):
        extension = 'png' if media_type == 'image/png' else 'jpg'
        result = await self.json('POST', '/upload/image', files={'image': (f'lps-{job_id}.{extension}', content, media_type)}, data={'overwrite': 'false', 'type': 'input'})
        name, subfolder = result.get('name', ''), result.get('subfolder', '')
        if not safe_path(name, subfolder): raise ComfyError('Недопустимый путь загруженного изображения ComfyUI')
        return f'{subfolder}/{name}' if subfolder else name

    async def submit(self, prompt_id, job_id, workflow):
        value = await self.json('POST', '/prompt', json={'prompt_id': prompt_id, 'client_id': job_id, 'prompt': workflow})
        if value.get('prompt_id') != prompt_id or value.get('node_errors'): raise ComfyError('ComfyUI не подтвердил идентификатор задачи или отклонил граф')

    async def progress(self, job_id, prompt_id, callback):
        try:
            async with websockets.connect(self.url.replace('http:', 'ws:', 1) + '/ws?clientId=' + job_id, open_timeout=5, max_size=1024 * 1024, proxy=None) as socket:
                async for message in socket:
                    if not isinstance(message, str): continue
                    value = json.loads(message); data = value.get('data', {})
                    if data.get('prompt_id') != prompt_id: continue
                    if value.get('type') == 'progress' and isinstance(data.get('value'), (int, float)) and 0 < data.get('max', 0) <= 10000:
                        callback(min(85, 15 + int(70 * data['value'] / data['max'])))
        except (OSError, ValueError, websockets.WebSocketException, TimeoutError):
            return  # History remains authoritative when WebSocket progress is unavailable.

    async def wait(self, job_id, prompt_id, callback):
        listener = asyncio.create_task(self.progress(job_id, prompt_id, callback))
        try:
            while True:
                state, history = await self.state(prompt_id)
                if state == 'finished':
                    status = history.get('status', {})
                    if status.get('status_str') != 'success' or not status.get('completed'):
                        messages = status.get('messages', [])
                        oom = any(isinstance(item, list) and len(item) == 2 and isinstance(item[1], dict) and 'OutOfMemory' in str(item[1].get('exception_type', '')) for item in messages)
                        raise ComfyExecutionError('GPU_OUT_OF_MEMORY' if oom else 'ComfyUI завершил задачу с ошибкой; исходный слайд сохранён')
                    return history
                if state == 'absent': raise ComfyError('Задача отсутствует на сервере. Возобновите её из сохранённого checkpoint')
                await asyncio.sleep(1)
        finally:
            listener.cancel(); await asyncio.gather(listener, return_exceptions=True)

    async def output(self, history):
        images = history.get('outputs', {}).get(self.output_node, {}).get('images', [])
        if len(images) != 1: raise ComfyError('Ожидалось одно изображение из узла SaveImage')
        item = images[0]
        if item.get('type') != 'output' or not safe_path(item.get('filename', ''), item.get('subfolder', '')): raise ComfyError('Недопустимый путь результата ComfyUI')
        data, mime = await self.request('GET', '/view', params={k: item[k] for k in ('filename', 'subfolder', 'type') if k in item})
        return data, mime.split(';')[0]

    async def cancel(self, prompt_id):
        UUID(prompt_id)
        await self.request('POST', '/queue', json={'delete': [prompt_id]})
        # v0.47 implements targeted interruption; never send an empty/global body.
        await self.request('POST', '/interrupt', json={'prompt_id': prompt_id})

    async def release(self):
        self.unload_verified = False
        try:
            stats = await self.stats()
            token = self.settings.comfyui_owner_token.get_secret_value()
            argv = stats.get('system', {}).get('argv', [])
            owned = len(token) == 32 and any(isinstance(arg, str) and arg.replace('\\', '/').rstrip('/').endswith('/lps-owned-' + token) for arg in argv)
            queue = await self.json('GET', '/queue')
            if not owned or queue.get('queue_running') or queue.get('queue_pending'):
                self.release_report = {'requested': False, 'verified': False, 'reason': 'Shared server or another queued/running job; models left untouched'}
                return
            before = stats['devices']
            await self.request('POST', '/free', json={'unload_models': True, 'free_memory': True})
            for _ in range(5):
                await asyncio.sleep(.5)
                after = (await self.stats())['devices']
                if after and all(0<=int(d.get('torch_vram_total',-1))<=self.release_reserved_limit and 0<=int(d.get('torch_vram_total',-1))-int(d.get('torch_vram_free',0))<=self.release_live_limit for d in after):
                    self.unload_verified = True; break
            self.release_report = {'requested': True, 'verified': self.unload_verified, 'before': before, 'after': after,
                'residency_interpretation':'PyTorch allocator/model residency only; not full device utilization or driver memory',
                'context_tolerance':{'reserved_bytes':self.release_reserved_limit,'live_bytes':self.release_live_limit}}
        except (httpx.HTTPError, ComfyError, TypeError, KeyError):
            self.release_report = {'requested': False, 'verified': False, 'reason': 'Telemetry or release request failed'}


def safe_path(name, subfolder):
    if not isinstance(name, str) or not isinstance(subfolder, str) or not name or len(name) + len(subfolder) > 512: return False
    if any(c in name + subfolder for c in ('\\', ':', '\x00')): return False
    return '/' not in name and not PurePosixPath(subfolder).is_absolute() and '..' not in PurePosixPath(subfolder).parts and name not in ('.', '..')
