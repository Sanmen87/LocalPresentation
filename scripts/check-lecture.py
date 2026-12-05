"""Opt-in real inference of first/last lecture sections, without creating projects."""
import argparse
import asyncio
import json
import time
from pathlib import Path

from app.core import ROOT, Settings, write_json
from app.materials import SourceMaterial, input_tokens
from app.providers.lmstudio import LMStudioProvider
from app.providers.requests import outline_messages
from app.resources import ResourceManager
from app.schemas import Brief


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-file', type=Path, required=True)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    settings = Settings(provider='lmstudio'); provider = LMStudioProvider(settings)
    print(json.dumps(await provider.status()), flush=True)
    if not args.run: return
    source = args.source_file.read_text(encoding='utf-8-sig')
    brief = Brief(name='Lecture QA', topic='Подготовь учебные слайды по исходной лекции, сохраняя порядок и факты',
                  source_text=source, slide_count=24, include_images=True, audience='Участники курса')
    material = SourceMaterial(brief); assert material.aligned
    resources = ResourceManager(); results = []; started = time.monotonic()
    async with resources.lease(provider):
        for offset in (0, 23):
            batch = brief.model_copy(update={'slide_count': 1})
            messages = outline_messages(batch, offset, 24, context_length=settings.lmstudio_context_length,
                                        max_tokens=settings.lmstudio_max_tokens)
            sent = json.loads(messages[1]['content'])
            assert input_tokens(messages) + settings.lmstudio_max_tokens <= settings.lmstudio_context_length
            print(f'Generating real source section {offset + 1}/24', flush=True)
            async with asyncio.timeout(settings.inference_timeout):
                result = await provider.outline(batch, offset=offset, total=24)
            write_json(ROOT / f'test-results/lecture-live-section-{offset + 1}.json', result.model_dump(mode='json'))
            results.append({'slide': offset + 1, 'source_range': sent['source_range'], 'title': result.slides[0].title,
                            'image_prompt_present': bool(result.slides[0].image_prompt)})
    assert results[0]['source_range'][0] == 0 and results[-1]['source_range'][1] == len(source)
    report = {'model': settings.lmstudio_model, 'context_tokens': settings.lmstudio_context_length,
              'source_characters': len(source), 'sampled_sections': results, 'seconds': round(time.monotonic() - started, 2),
              'owned_instance_unloaded': provider.unload_verified, 'release_warning': resources.release_warning}
    write_json(ROOT / 'test-results/lecture-live-check.json', report)
    print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == '__main__': asyncio.run(main())
