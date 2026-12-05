"""Opt-in live local-model check of generated layouts and image prompts.

Writes only test-results; no project is created and no model is downloaded.
"""
import argparse
import asyncio
import json
import time
from uuid import uuid4

from app.core import ROOT, Settings, atomic_write, write_json
from app.presentation import compose
from app.providers.lmstudio import LMStudioProvider
from app.renderers.engine import export_pdf, export_png
from app.resources import ResourceManager
from app.schemas import Brief, ImagePromptRequest, Outline


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', action='store_true', help='Run real local inference')
    parser.add_argument('--reuse-outline', action='store_true', help='Resume with the previously saved real outline')
    args = parser.parse_args()
    settings = Settings(provider='lmstudio')
    provider = LMStudioProvider(settings)
    status = await provider.status()
    print(json.dumps({'model': settings.lmstudio_model, 'status': status}), flush=True)
    if not args.run:
        return
    if not status['connected'] or not status['model_available']:
        raise RuntimeError('Configured LM Studio model is unavailable')
    resources = ResourceManager()
    output = ROOT / 'test-results'; output.mkdir(exist_ok=True)
    brief = Brief(name='Дизайн по описанию · Gemma', topic='Локальный AI для команды продукта: приватность, возможности и ограничения',
                  audience='Команда продукта', slide_count=2, style='custom', include_images=True,
                  design_prompt='Тёмный тёплый фон, светлый кремовый текст, оранжевый акцент. Крупные заголовки сверху, краткие тезисы слева и крупная иллюстрация справа. Минимум декора, современный спокойный стиль.')
    started = time.monotonic()
    async with resources.lease(provider):
        async with asyncio.timeout(settings.inference_timeout):
            print('Generating slide content and image prompts…', flush=True)
            outline = Outline.model_validate_json((output / 'custom-live-outline.json').read_text(encoding='utf-8')) if args.reuse_outline else await provider.outline(brief)
            write_json(output / 'custom-live-outline.json', outline.model_dump(mode='json'))
        async with asyncio.timeout(settings.inference_timeout):
            print('Generating an original layout and palette…', flush=True)
            design = await provider.design(brief, outline)
            write_json(output / 'custom-live-design.json', design.model_dump(mode='json'))
        async with asyncio.timeout(settings.inference_timeout):
            print('Writing an individual image prompt…', flush=True)
            prompt = await provider.image_prompt(brief, ImagePromptRequest(revision=1, slide_title=outline.slides[0].title, slide_text='\n'.join(outline.slides[0].bullets)))
    deck = compose(str(uuid4()), brief, outline, 'lmstudio', settings.lmstudio_model, design)
    write_json(output / 'custom-live-presentation.json', deck.model_dump(mode='json'))
    atomic_write(output / 'custom-live.pdf', await asyncio.to_thread(export_pdf, deck))
    atomic_write(output / 'custom-live.png', await asyncio.to_thread(export_png, deck, 0))
    report = {'model': settings.lmstudio_model, 'slides': len(deck.slides), 'design': design.name,
              'outline_reused': args.reuse_outline,
              'image_prompts': len([el for slide in deck.slides for el in slide.elements if el.image_prompt]),
              'individual_prompt': prompt.prompt, 'seconds': round(time.monotonic() - started, 2),
              'owned_instance_unloaded': provider.unload_verified, 'release_warning': resources.release_warning}
    write_json(output / 'custom-live-check.json', report)
    print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    asyncio.run(main())
