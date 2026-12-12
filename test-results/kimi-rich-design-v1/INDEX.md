# Kimi Rich Design v1 — local visual acceptance

Branch: `experiment/kimi-rich-design-v1`.
Final corpus: `accepted-final/` (authored fixtures, real Chromium, no image generation).

- [Independent design audit](../../docs/research/KIMI_RICH_DESIGN_AUDIT.md)
- [Implementation and acceptance report](../../docs/research/KIMI_RICH_DESIGN_REPORT.md)
- [Aggregate measurements](accepted-final/report.json)
- [A4 commercial comparison](accepted-final/commercial-a4/comparison-contact-sheet.png)
- [A4 commercial rich PDF](accepted-final/commercial-a4/rich.pdf)
- [12-page preserved-Qwen comparison](accepted-final/qwen-12/comparison-contact-sheet.png)
- [Held-out four-way comparison](accepted-final/heldout-a4/comparison-contact-sheet.png)
- [16:9 educational comparison](accepted-final/educational-16x9/comparison-contact-sheet.png)
- [16:9 technical comparison](accepted-final/technical-16x9/comparison-contact-sheet.png)
- [16:9 corporate comparison](accepted-final/corporate-16x9/comparison-contact-sheet.png)

Each successful case contains `classic.pdf`, `editorial.pdf`, `rich.pdf`, selected
native IR, individual page PNGs, candidate/quality/performance reports and a paired
contact sheet. Rich cases also contain component decisions and checkpoint identity.
The held-out case adds `rich-free` with a different local font pair/palette and the
same approved text. `unfit` is an expected controlled refusal in all three strategies.

The CRM amounts and schedule are fixed **demonstration** content. Authored visual
intents are not represented as Gemma output. All raster bytes come from the preserved
Qwen acceptance asset; no new pixels, fonts, models, LLM or GPU calls are used by the
composition benchmark. Large binary artifacts remain local and Git-ignored.
