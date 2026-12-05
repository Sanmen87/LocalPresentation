"""Authored native-node graphs. No imported or model-authored code is accepted."""
from app.image_schemas import ImageParameters

REQUIRED = ('CheckpointLoaderSimple', 'CLIPTextEncode', 'EmptyLatentImage', 'KSampler', 'VAEDecode', 'SaveImage', 'LoadImage', 'ImageScale', 'VAEEncode')


def graph(p: ImageParameters, seed: int, job_id: str, uploaded: str | None = None):
    result = {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': p.checkpoint}},
        '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': p.prompt, 'clip': ['1', 1]}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': p.negative_prompt, 'clip': ['1', 1]}},
        '4': {'class_type': 'EmptyLatentImage', 'inputs': {'width': p.width, 'height': p.height, 'batch_size': 1}},
        '5': {'class_type': 'KSampler', 'inputs': {'model': ['1', 0], 'positive': ['2', 0], 'negative': ['3', 0], 'latent_image': ['4', 0], 'seed': seed, 'steps': p.steps, 'cfg': p.cfg, 'sampler_name': p.sampler, 'scheduler': p.scheduler, 'denoise': 1.0 if p.mode == 'txt2img' else p.denoise}},
        '6': {'class_type': 'VAEDecode', 'inputs': {'samples': ['5', 0], 'vae': ['1', 2]}},
        '7': {'class_type': 'SaveImage', 'inputs': {'images': ['6', 0], 'filename_prefix': f'lps-{job_id}'}},
    }
    if p.mode == 'img2img':
        if not uploaded: raise ValueError('An uploaded project image is required')
        result['8'] = {'class_type': 'LoadImage', 'inputs': {'image': uploaded}}
        result['9'] = {'class_type': 'ImageScale', 'inputs': {'image': ['8', 0], 'upscale_method': 'lanczos', 'width': p.width, 'height': p.height, 'crop': 'disabled'}}
        result['4'] = {'class_type': 'VAEEncode', 'inputs': {'pixels': ['9', 0], 'vae': ['1', 2]}}
    return result


def budget(stats: dict, p: ImageParameters):
    devices = [d for d in stats.get('devices', []) if d.get('type') in ('cuda', 'xpu', 'mps', 'privateuseone')]
    if not devices: raise ValueError('ComfyUI не сообщил о доступном GPU; автоматический переход на CPU отключён')
    device = devices[0]
    # A conservative admission estimate, not a promise about peak driver allocation.
    required = int((3.2 if p.family == 'sd15' else 6.5) * 1024**3 + p.width * p.height * (1600 if p.family == 'sd15' else 2200))
    available = int(device.get('vram_free', 0))
    cached = int(device.get('torch_vram_total', 0)) - int(device.get('torch_vram_free', 0))
    if available + max(0, cached) < required:
        raise ValueError('Недостаточно свободной видеопамяти по оценке бюджета. Освободите память в других приложениях или уменьшите размер')
    return {'estimated_bytes': required, 'available_bytes': available, 'device': str(device.get('name', 'GPU'))[:200], 'estimate': True}
