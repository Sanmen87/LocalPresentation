"""Opt-in vision style check using an authored bitmap; no user projects changed."""
import argparse
import asyncio
from io import BytesIO
import json

from PIL import Image, ImageDraw, ImageFont
from app.core import ROOT, Settings, write_json
from app.providers.lmstudio import LMStudioProvider
from app.resources import ResourceManager
from app.schemas import StyleObservation


def reference():
    image = Image.new('RGB', (1280, 720), '#132C46'); draw = ImageDraw.Draw(image)
    try: font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 54)
    except OSError: font = ImageFont.load_default(size=54)
    draw.text((80, 110), 'A calm technical presentation', fill='white', font=font)
    draw.rounded_rectangle((80, 270, 680, 570), 18, fill='#EAF2F8')
    draw.rectangle((115, 310, 460, 324), fill='#1E475E'); draw.rectangle((115, 354, 585, 367), fill='#68859A')
    draw.rectangle((115, 396, 530, 409), fill='#68859A')
    draw.ellipse((830, 285, 1120, 575), fill='#36BFC4'); draw.rectangle((80, 650, 200, 658), fill='#36BFC4')
    output = BytesIO(); image.save(output, 'PNG'); return output.getvalue()


async def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--run', action='store_true'); args = parser.parse_args()
    folder = ROOT / 'test-results'; folder.mkdir(exist_ok=True)
    content = reference(); (folder / 'reference-fixture.png').write_bytes(content)
    if not args.run: print('Reference fixture saved. Pass --run to call the installed local vision model.'); return
    provider = LMStudioProvider(Settings(provider='lmstudio')); resources = ResourceManager()
    async with resources.lease(provider):
        async with asyncio.timeout(provider.settings.inference_timeout):
            observation = StyleObservation.model_validate(await provider.analyze_reference(content, 'image/png'))
    write_json(folder / 'reference-live-observation.json', observation.model_dump(mode='json'))
    report = {'model': provider.settings.lmstudio_model, 'vision_style_schema_valid': True, 'font': observation.palette.font,
              'background': observation.palette.background, 'accent': observation.palette.accent, 'owned_instance_unloaded': provider.unload_verified,
              'release_warning': resources.release_warning}
    write_json(folder / 'reference-live-check.json', report); print(json.dumps(report), flush=True)


if __name__ == '__main__': asyncio.run(main())
