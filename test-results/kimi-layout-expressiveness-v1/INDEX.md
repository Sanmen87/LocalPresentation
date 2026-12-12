# Layout Expressiveness — A/B/C/D local evidence

Branch: `experiment/kimi-rich-design-v1`.
Research report: `docs/research/KIMI_LAYOUT_EXPRESSIVENESS_REPORT.md`.

Final native corpus: `accepted/` — 31 pages for each Classic, Editorial, Rich and
Declarative strategy, with identical approved content, fonts, palette and resources.

- [Aggregate performance and RSS](accepted/report.json)
- [Same-ID geometry analysis](accepted/geometry-analysis.json)
- [Commercial A4 four-way comparison](accepted/commercial-a4/comparison-contact-sheet.png)
- [12-page Qwen four-way comparison](accepted/qwen-12/comparison-contact-sheet.png)
- [16:9 educational comparison](accepted/educational-16x9/comparison-contact-sheet.png)
- [A4 cover with HTML oracle](accepted/a4-cover/comparison-with-oracle.png)
- [A4 process with HTML oracle](accepted/a4-diagram/comparison-with-oracle.png)
- [Landscape media with HTML oracle](accepted/landscape-media/comparison-with-oracle.png)
- [Real Gemma plan smoke](gemma-plan-smoke-6/report.json)
- [Real Gemma plan native PNG](gemma-plan-smoke-6/declarative-page-01.png)

Each case contains source/native IR, four PDFs, individual page PNGs, candidate and
quality/performance reports. D also stores GenerativeLayoutPlan, compiler bindings and
suffix checkpoints. The three static HTML oracle cases run with JavaScript disabled,
offline context, CSP and inline data resources. Oracle is non-native research output,
not editable Presentation IR and not a production workflow.

Plans are authored research intents, not Gemma output. No new images, models, fonts,
LLM or GPU calls were used. Large binary artifacts remain local and Git-ignored.
