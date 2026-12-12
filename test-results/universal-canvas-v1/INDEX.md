# Universal Canvas — Phase 4.8 acceptance bundle

Application: `bc58191562e8d5666a1a862a59a86c7e70af7c8f` (backend `b20a933`).
Branch: `feature/universal-canvas-v1`, base accepted review `906589d`.
No merge or push; main remains `f110c30`.

- [Architecture, acceptance and limitations](../../docs/research/UNIVERSAL_CANVAS_REPORT.md)
- [454-file SHA256 review index](review-bundle.json) — 57,313,508 bytes of local evidence.
- [Frozen 550-file / original 272 manifest](baseline-manifest.json)
- [Legacy PNG/native/candidate compatibility](compatibility.json)
- [Real Gemma runs and measured timings](real-provider.json)
- [Original user rows preserved](user-data-preservation.json)

## Review new formats

- [All 12 authored cases: contact sheet](pages-accepted/contact-sheet.png)
- [Authored cases: resource, density and checkpoint report](pages-accepted/report.json)
- [A4 Portrait text PDF](pages-accepted/a4-text/presentation.pdf)
- [A4 Portrait alpha PDF](pages-accepted/a4-alpha/presentation.pdf)
- [A4 Landscape process PDF](pages-accepted/a4-diagram/presentation.pdf)
- [Dense Russian text PDF](pages-accepted/dense-russian/presentation.pdf)
- [Controlled unfit refusal](pages-accepted/unfit/failure-report.json)
- [Real Gemma A4 PDF](web-a4-gemma/final-presentation.pdf)
- [Real Gemma A4 native IR](web-a4-gemma/final-ir.json)
- [Portrait browser acceptance](web-accepted/portrait/verification.json)
- [Landscape browser acceptance](web-accepted/landscape/verification.json)

Each successful authored case contains source/Classic/Editorial IR, physical
fonts/provenance, final geometry, measured candidate reports, checkpoint identity,
PDF, 96/192/300 DPI PNG. No new pixels were generated: the preserved Qwen cutout
is SHA `84fc57172e778ba81bad3e2d6950e4318c9d53c25d9b3518843da15ce501488f`.
The final Gemma slides retain illustration placeholders selected by the test;
this is not an image-generation acceptance claim.

## Checks

459 backend / 70 frontend passed; production build and 28 schemas passed.
45 legacy PNGs, six full native decks, scores/candidates and 133 alternatives
exact. All original 550 frozen files intact. Frozen/additional replays exact
with the documented owned-font-row/timestamp normalization for their native IR.
Both strategies have real Chromium cancellation/drain/resume regression tests.
Real Gemma: legacy + A4, two cycles each, 8 completed runs, 4 source LLM calls,
0 layout LLM calls, 0 image generation. Exact physical PDF MediaBox and actual
PNG dimensions verified. Only owned QA fixtures were changed.

Local review projects:

- Native Portrait: `d93a41b5-c7cb-42ad-9a72-11119def4f75`.
- Native Landscape: `314ec31f-e18b-45a4-9af5-0c2abc891e43`.
- Real Gemma A4: `8bcf211d-103e-44fb-8619-5420b8136dc6` (`Smoke · a3021f`).

The own legacy smoke is archived in Trash; there was no permanent deletion.
The local backend remains running. Large binary evidence is deliberately local
and Git-ignored; tracked manifests do not publish those files. Sparse-page
visual density and limited new page families remain documented limitations.
