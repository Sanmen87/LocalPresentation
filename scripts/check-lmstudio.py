"""Check local LM Studio; opt into real inference with --outline and --vision.

No model downloads. Uses the installed model from LPS_LMSTUDIO_MODEL and writes
only test artifacts. It does not create/change any presentation project.
"""
import argparse
import asyncio
import json
import time
from pathlib import Path
from uuid import uuid4

from app.core import ROOT, Settings, atomic_write, write_json
from app.presentation import compose
from app.providers.lmstudio import LMStudioProvider
from app.providers.text import MockProvider
from app.renderers.engine import export_pdf, export_png
from app.resources import ResourceManager
from app.schemas import Brief


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--outline", action="store_true", help="Generate three slides with the real local model")
    parser.add_argument("--vision", action="store_true", help="Analyze a locally rendered slide with the real local model")
    args = parser.parse_args()
    settings = Settings(provider="lmstudio")
    provider = LMStudioProvider(settings)
    resources = ResourceManager()
    status = await provider.status()
    print(json.dumps({"provider": "lmstudio", "model": settings.lmstudio_model, "status": status}, ensure_ascii=False), flush=True)
    if not status["connected"] or not status["model_available"]:
        raise RuntimeError(status.get("error") or "Configured LM Studio model is unavailable")
    if not (args.outline or args.vision):
        return
    output = ROOT / "test-results"
    output.mkdir(exist_ok=True)
    brief = Brief(name="Локальные AI-инструменты", topic="Зачем команде продукта локальный AI: приватность, возможности и ограничения", audience="Команда продукта", slide_count=3)
    report = {"provider": "lmstudio", "model": settings.lmstudio_model, "vision_advertised": status["vision"]}
    started = time.monotonic()
    async with resources.lease(provider):
        async with asyncio.timeout(settings.inference_timeout):
            if args.outline:
                print("Generating a real three-slide outline…", flush=True)
                outline = await provider.outline(brief)
                report["outline_slides"] = len(outline.slides)
                write_json(output / "lmstudio-outline.json", outline.model_dump(mode="json"))
            else:
                outline = await MockProvider().outline(brief)
            deck = compose(str(uuid4()), brief, outline, "lmstudio" if args.outline else "mock", settings.lmstudio_model if args.outline else "")
            if args.vision:
                print("Analyzing an actual rendered slide image…", flush=True)
                png = await asyncio.to_thread(export_png, deck, 0)
                atomic_write(output / "lmstudio-vision-input.png", png)
                analysis = await provider.analyze_image(png)
                write_json(output / "lmstudio-vision.json", analysis.model_dump(mode="json"))
                report["vision_analysis"] = analysis.model_dump(mode="json")
    if resources.release_warning:
        report["release_warning"] = resources.release_warning
    report["owned_instance_unloaded"] = provider.unload_verified
    report["seconds"] = round(time.monotonic() - started, 2)
    if args.outline:
        pdf = await asyncio.to_thread(export_pdf, deck)
        assert pdf.startswith(b"%PDF")
        atomic_write(output / "lmstudio-presentation.pdf", pdf)
        write_json(output / "lmstudio-presentation.json", deck.model_dump(mode="json"))
        report["pdf_export"] = "passed"
    write_json(output / "lmstudio-check.json", report)
    print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
