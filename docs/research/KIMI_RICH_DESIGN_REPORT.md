# Kimi Rich Design v1 — implementation and visual acceptance

Date: 2026-12-12. Branch: `experiment/kimi-rich-design-v1`.
Baseline: saved `feature/universal-canvas-v1` `dd91c74` (application `bc58191`).
No main/source-branch merge, user-project migration, provider/GPU change, image
generation, font/model download or Document Flow implementation was performed.

## Delivered architecture

`backend/app/rich_components.py` publishes frozen `rich-components.v1` definitions.
Every entry declares semantic purpose, slots, shared intrinsic measurement, geometry
constraints, canvas eligibility, treatments, typography roles, preservation, native
IR compilation, stable source child IDs, group/connector behavior and resources.
The initial registry contains five components:

- `hero-statement.v1` — display cover/closing/text composition;
- `rich-process.v1` — ordered portrait/landscape nodes with existing connectors;
- `rich-comparison.v1` — opposing measured columns and shared statements;
- `adaptive-bento.v1` — lead span plus asymmetric measured rows;
- `image-and-caption.v1` — portrait hero or alternating landscape side media.

`backend/app/rich_strategy.py` implements `canvas-rich.v1` as a third LayoutStrategy
over the existing `measured_composition.compose/evaluate`. It reuses the immutable
CompositionContext, two Chromium rounds, six size probes, execution-scoped cache,
native validation, ObjectProtection restoration, alpha masks, contrast/group/media
hard gates, checkpoints, React/Chromium renderer and PNG/PDF exports. There is no
third end-to-end engine, scheduler, renderer, HTML/CSS/JS output or rasterized widget.

Components bind existing native text/shapes/icons/connectors/images. Presentation IR
stays **1.19**; no element-kind/effect/migration was added. The only public selection
addition is opt-in `experimental_design='kimi-rich-v1'` in Brief/DesignSelection and
the existing Canvas design step. Classic and Editorial remain available and retain
their policy/version/margin contracts.

## Geometry and art policies

Hero uses an offset display field and wide title. Bento gives the first semantic group
a lead span, uses weighted split rows and centers the measured native content within
larger panels. Process becomes a vertical sequence on portrait pages and a horizontal
track on landscape/presentation pages. Comparison gives opposing groups equal status.
Landscape media uses side composition rather than a detached bottom object; portrait
covers use a wide title and dominant hero asset. Side ordering is position-aware.

The second visual iteration increased semantic-group visual weight without increasing
body font size. It also removed landscape bottom-hero and narrow side-media portrait
covers after actual PNG inspection. Dense A4 body text remains at the physical policy
minimum/preferred sizes with 12 mm margins; content is never truncated or repaginated.

`rich-page-quality.v1` is separate from Classic/Editorial scores. It reports measured
readability, semantic hierarchy, line length, focal clarity, optical balance,
information density and image/group integration. Scores are not normalized or pooled
across strategies. Rich keeps the exact native original as a candidate, at most six
total candidates, up to three native alternatives and the existing **1.5 original
margin**. No candidate receives a score bonus merely for being Rich. All 52 final
checkpoint envelopes have one implementation SHA256
`03fad558ecdcb8058fca4e55f86279efd9c4004e60586c230b38e3e9b82b773b`.

ArtDirectionProfile/DeckVisualPlan remain frozen passive context data. The experiment
uses authored visual intents and saved resources; these are not presented as Gemma
design decisions. The compact registry IDs/treatments are suitable for a future local
Gemma planner, but Kimi and a new inference contract are not production dependencies.

## Native capabilities and preservation

New capabilities are geometric/component policies, not a new IR feature set:
asymmetric measured bento, semantic process tracks, comparison columns, display hero,
side/hero media, content-centered panels and explainable component decisions.
Existing font bytes/IDs, text/IDs, group IDs, connector endpoints, protected fields,
image asset identity, crop/focal/effects and alpha bytes are preserved.

The shared preservation rule requires exact element key sets. Consequently this
experiment does not silently insert decorative shapes or extra captions. That is a
real artistic limit and the correct place for a future separately versioned additive
native-decoration contract.

The API workflow, actual Rich cancellation/drain/resume, checkpoint identity and
save/reload serialization are covered. Undo/redo/editor behavior uses the unchanged
native editor and passed the full frontend suite. All accepted PDFs have exact owning
physical page dimensions and selectable native text.

## Paired visual corpus

`test-results/kimi-rich-design-v1/accepted-final/` contains 17 cases / 51 authored pages:
all 12 Phase 4.8 format cases, an 8-page A4 CRM proposal, three 5-page 16:9 decks
(educational, technical, corporate), a 12-page preserved-Qwen deck and a 4-page
held-out A4 topic. The unfit page is a controlled refusal in all three strategies.
Classic, Editorial and Rich each exported the other 50 pages independently from the
same source, palette and resources. Held-out `rich-free` adds four pages with the
same text, local Georgia/Verdana and the midnight palette.

Each case includes three named PDFs, native IR, individual PNGs, candidate reports,
quality/performance reports and comparison contact sheet. Rich includes component
decisions and checkpoint identity. Commercial amounts/schedule are explicitly fixed
**demonstration** values. No automatic business logic, multipage pricing table or
Document Flow is claimed.

The existing educational/technical/corporate legacy decks were preserved by the
550-file replay. Their new 16:9 comparisons use fixed authored CanvasSpec benchmark
content rather than silently converting user-owned projects. The Qwen deck reuses the
accepted transparent PNG byte-for-byte; no pixel-quality improvement is claimed.

### Visual findings

Rich is structurally distinguishable without palette changes. The clearest gains are:

- A4 technical request and commercial integration/stage pages have actual directed
  diagrams instead of repeated strips;
- three-group and commercial scope/cost/result pages have lead-plus-split bento;
- comparisons read as opposing ideas rather than unrelated vertical bands;
- landscape Qwen objects share a deliberate split composition with the text;
- the A4 commercial cover has an independent display-text field, and portrait media
  covers have a larger, related visual focal region.

All final contact sheets were inspected; dense Russian, commercial architecture/cost,
portrait media and real-Gemma outputs were also inspected at full page resolution.
No visible clipping, text loss, protected-object movement, connector detachment or
alpha corruption was found. The unfit fixture remains unpublished.

### Cases where Rich is weaker or neutral

- Sparse text-only A4 pages (`a4-text`, long portrait title and protected text) gain
  an offset title but still have substantial unused lower-page space. Classic can be
  preferable when a conventional top-aligned document is desired.
- Square side media narrows the title/body column; the result is more asymmetric but
  not unconditionally better than the Classic centered composition.
- Large bento/process panels can feel underfilled with very short source text. Their
  size establishes hierarchy; it is not evidence of more information.
- No-group 16:9 pages remain conservative. Rich does not yet provide the breadth of
  professional editorial cover constructions, native icon compositions or full-bleed
  photography needed for a Gamma-level claim.
- The 12-page deck improves component rhythm but does not guarantee alternating media
  sides when measurement/original gates prefer another valid option.

In the separate real-Gemma smoke, all three selected results were the exact original
under the 1.5 margin. Rich alternatives passed gates but did not earn replacement.
This is an explicit example of preserving a reasonable composition rather than
forcing a Rich result.

## A4 commercial assessment

The eight fixed pages cover task understanding, solution, integration architecture,
implementation stages, scope, demonstration cost and expected result. The cost page
uses generic adaptive bento with source-provided values only; it is not registered as
a full Commercial Pricing Table component. The architecture and stages use native
connected process nodes. Body copy remains print-sized and line lengths are measured.
The large lower-page whitespace is intentional but still a known refinement area.

## Performance and resources

Measured on the final visual corpus (composition algorithm time excludes repeated
PDF/PNG export and fixture setup):

| Policy | Pages | Candidates | Composition s | Chromium sessions / rounds | Probe cache hit / miss |
|---|---:|---:|---:|---:|---:|
| Classic | 50 | 112 | 26.986 | 50 / 100 | 1030 / 1788 |
| Editorial | 50 | 162 | 27.370 | 50 / 100 | 1030 / 1788 |
| Rich | 50 | 104 | 26.599 | 50 / 100 | 180 / 1201 |
| Rich free art | 4 | 8 | 1.688 | 4 / 8 | 0 / 79 |

These are one Windows sequential study, not a statistically significant speed claim.
Rich checkpoint identity envelopes measured **2,730–2,954 bytes**. Sampled peaks over
1,784 100-ms samples were Python RSS **193,744,896 B**, Chromium process-tree RSS
**257,126,400 B**, minimum host available RAM **13,446,250,496 B**. Summed child RSS
may double-count shared pages. Benchmark layout added **0 LLM / 0 GPU / 0 image
generation** calls. Export-heavy wall time and algorithm time are separate.

## Real installed Gemma smoke

`scripts/check-rich-gemma.py` ran an isolated owned project with installed
`google/gemma-4-12b` through LM Studio. Text generation completed in 27.84 s and the
three-page design workflow in 47.13 s; entire checked smoke was 78.22 s. Four actual
provider calls (one outline, three scenes) completed without schema retry: 4,646 prompt
+ 1,059 completion tokens, 52.017 s summed provider latency; cached-token telemetry was
unavailable. Gemma produced the outline and semantic scenes; Rich selection/geometry
added zero model/GPU calls.
Approved title/bullets were verified verbatim, three A4 PNG/PDF pages exported and all
three images inspected. Original was retained on all three pages by the unchanged
margin. No image generation or live user project was touched.

## Checks and regressions

- Baseline/final frozen verification: 550 files, original 272 hashes, **45/45 PNG**,
  six native decks, scores/candidates and **133 alternatives** exact.
- Rich targeted real-Chromium/API/cancel-resume checks: **8 passed**.
- Full backend: **467 passed** in 460.58 s, 13 existing dependency/serializer warnings.
- Frontend: **70 passed**; production build passed; **28 schemas** current.
- No critical visual or preservation regression is known in the owned corpus.

## Integration recommendations

1. Independently review the five recipes and visual artifacts before considering any
   production default; keep Rich opt-in through that review.
2. Add source-semantics coverage before metric/pricing/icon/architecture specializations;
   never infer numbers, prices, dates or system relationships.
3. Improve sparse text-only and short-group compositions on a broader real deck corpus;
   avoid optimizing only the current score.
4. If decorative native children are needed, design an additive stable-ID preservation
   contract with editor/undo/export/checkpoint support first.
5. Integrate a compact Gemma visual-intent selector only as a validated registry choice,
   retaining the same measurements, hard gates, original margin and zero cloud calls.
6. Keep Document Flow, pagination, multipage tables, Auto Repair and provider/GPU work
   outside this experiment.

No Gamma-level quality or unconditional superiority is claimed. The evidence supports
an editable, measured, visibly distinct experimental Rich strategy with clear remaining
artistic limits.
