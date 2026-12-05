"""Opt-in real LM Studio gradient design check; never changes user projects."""
import argparse
import asyncio
import json
import time
from uuid import uuid4

from app.core import ROOT, Settings, write_json
from app.providers.lmstudio import LMStudioProvider
from app.resources import ResourceManager
from app.schemas import Brief, Outline, OutlineSlide
from app.presentation import compose
from app.renderers.engine import export_png, export_pdf


async def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--run', action='store_true'); args = parser.parse_args()
    settings = Settings(provider='lmstudio'); provider = LMStudioProvider(settings)
    print(json.dumps(await provider.status()), flush=True)
    if not args.run: return
    brief = Brief(name='Gradient QA', topic='Обучение работе с искусственным интеллектом', slide_count=3, style='custom',
                  design_prompt='Белый фон. Два мягких голубых радиальных градиента в левом верхнем и правом нижнем углах, исчезающие к центру. Используй palette.background_style с двумя radial слоями; центр первого 0,0, второго 100,100; opacity последнего stop=0. Без декоративных прямоугольников и фигур.', include_images=True)
    outline = Outline(slides=[OutlineSlide(title=title, purpose='Authored QA sample', bullets=['Определите задачу и оцените результат'], image_prompt='A calm blue editorial illustration of learning') for title in ('Первое знакомство', 'Практическое задание', 'Следующие шаги')])
    resources = ResourceManager(); started = time.monotonic()
    async with resources.lease(provider):
        async with asyncio.timeout(settings.inference_timeout):
            plan = await provider.design(brief, outline)
    assert plan.palette.background_style and len(plan.palette.background_style.layers) == 2
    assert all(layer.kind == 'radial' for layer in plan.palette.background_style.layers)
    assert {(layer.center_x, layer.center_y) for layer in plan.palette.background_style.layers} == {(0, 0), (100, 100)}
    assert all(layer.stops[-1].opacity == 0 for layer in plan.palette.background_style.layers)
    assert all(not layout.decorations for layout in (plan.cover, plan.content, plan.closing))
    deck = compose(str(uuid4()), brief, outline, 'lmstudio', settings.lmstudio_model, plan)
    write_json(ROOT / 'test-results/gradient-live-design.json', plan.model_dump(mode='json'))
    write_json(ROOT / 'test-results/gradient-live-presentation.json', deck.model_dump(mode='json'))
    (ROOT / 'test-results/gradient-live.png').write_bytes(await asyncio.to_thread(export_png, deck, 0))
    (ROOT / 'test-results/gradient-live.pdf').write_bytes(await asyncio.to_thread(export_pdf, deck))
    report = {'model': settings.lmstudio_model, 'radial_layers': 2, 'opaque_decorations': 0, 'seconds': round(time.monotonic() - started, 2),
              'owned_instance_unloaded': provider.unload_verified, 'release_warning': resources.release_warning}
    write_json(ROOT / 'test-results/gradient-live-check.json', report); print(json.dumps(report), flush=True)


if __name__ == '__main__': asyncio.run(main())
