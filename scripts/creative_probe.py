"""Stage B. Measure limits on the existing IR without extending it."""
import json
import math
import time
from pathlib import Path
from app.schemas import Presentation
from app.renderers.engine import export_png

OUT = Path("test-results/creative-v1/probe")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stats = []
    for count in (6, 15, 30, 31):
        elements = [dict(kind="text", role="title", text="Ритм", x=44, y=50, width=320,
                         height=98, font_size=72, weight=700, color="#18243D")]
        for i in range(count - 1):
            t = i / (count - 2)
            elements.append(dict(kind="shape", role="decoration", x=42 + 1150*t,
                                 y=370+166*math.sin(2*math.pi*t), width=34, height=34,
                                 radius=17, fill="#E84D25"))
        try:
            deck = Presentation.model_validate(dict(project_id="5672ff99-54e6-41f0-b417-d061ccac26e7",
                title="Native probe", language="ru", theme={}, slides=[
                dict(title="Ритм", layout="custom", elements=elements)]))
        except ValueError as exc:
            if count != 31 or "at most 30" not in str(exc):
                raise
            stats.append(dict(count=count, status="refused at 30"))
            continue
        assert count <= 30
        raw = deck.model_dump_json()
        (OUT/f"{count}.json").write_text(raw, encoding="utf-8")
        start = time.perf_counter()
        png = export_png(deck, 0)
        stats.append(dict(count=count, seconds=time.perf_counter()-start, bytes=len(raw.encode())))
        (OUT/f"{count}.png").write_bytes(png)
    (OUT/"stats.json").write_text(json.dumps(stats, indent=2))
    print(stats)


if __name__ == "__main__":
    main()
