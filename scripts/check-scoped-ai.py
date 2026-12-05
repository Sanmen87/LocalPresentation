"""Opt-in real LM Studio block/slide proposal check, without changing user projects."""
import argparse
import asyncio
import json
import time

from app.core import ROOT, Settings, write_json
from app.providers.lmstudio import LMStudioProvider
from app.regeneration import context, proposal
from app.resources import ResourceManager
from app.schemas import AITrace, Brief, ElementPatch, Presentation, SlideRewrite
from app.db import now


async def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--run', action='store_true'); args = parser.parse_args()
    settings = Settings(provider='lmstudio'); provider = LMStudioProvider(settings)
    print(json.dumps(await provider.status()), flush=True)
    if not args.run: return
    deck = Presentation.model_validate_json((ROOT / 'test-results/custom-live-presentation.json').read_text(encoding='utf-8'))
    brief = Brief(name=deck.title, topic='Локальный AI для команды продукта', slide_count=len(deck.slides), style='custom',
                  design_prompt=deck.generation['design_prompt'], include_images=True)
    slide = deck.slides[0]; target = next(el for el in slide.elements if el.kind == 'text' and el.role == 'title')
    resources = ResourceManager(); started = time.monotonic()
    async with resources.lease(provider):
        async with asyncio.timeout(settings.inference_timeout):
            print('Generating a scoped heading edit…', flush=True)
            instruction = 'Сократи заголовок до четырёх слов. Сохрани размер, цвет и положение.'
            patch = await provider.regenerate(context(brief, deck, slide, target.id), instruction, ElementPatch, lambda result: proposal(slide, result, target.id))
            changed = proposal(slide, patch, target.id, AITrace(provider='lmstudio', model=settings.lmstudio_model, instruction=instruction, created_at=now()))
            assert all(el == slide.elements[i] for i, el in enumerate(changed.elements) if el.id != target.id)
            write_json(ROOT / 'test-results/scoped-live-block.json', changed.model_dump(mode='json'))
        async with asyncio.timeout(settings.inference_timeout):
            print('Generating a scoped slide edit…', flush=True)
            instruction = 'Сократи тезисы. Убери безусловные гарантии безопасности, добавь оговорку о необходимости настройки окружения. Сохрани цвета и изображения.'
            rewrite = await provider.regenerate(context(brief, deck, slide), instruction, SlideRewrite, lambda result: proposal(slide, result))
            changed_slide = proposal(slide, rewrite, trace=AITrace(provider='lmstudio', model=settings.lmstudio_model, instruction=instruction, created_at=now()))
            write_json(ROOT / 'test-results/scoped-live-slide.json', changed_slide.model_dump(mode='json'))
    report = {'model': settings.lmstudio_model, 'block_changed': changed != slide, 'slide_changed': changed_slide != slide,
              'other_blocks_preserved': True, 'seconds': round(time.monotonic() - started, 2), 'owned_instance_unloaded': provider.unload_verified, 'release_warning': resources.release_warning}
    write_json(ROOT / 'test-results/scoped-live-check.json', report); print(json.dumps(report), flush=True)


if __name__ == '__main__': asyncio.run(main())
