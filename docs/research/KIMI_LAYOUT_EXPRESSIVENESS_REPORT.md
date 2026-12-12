# Layout Expressiveness Bottleneck — independent A/B/C/D research

Date: 2026-12-12. Branch: `experiment/kimi-rich-design-v1`.
This document extends `KIMI_RICH_DESIGN_REPORT.md`; all declarative and HTML work is
isolated from production workflows.

## Executive answer

**The previous compositional contract was a fundamental constraint on the reachable
artistic design space, but the Shared Measured Composition Core and native renderer
are not that constraint.** The main bottleneck is the path from semantic scene to a
small set of prebuilt native objects and stack/grid/media proposals, reinforced by
page-quality.v1. Presentation IR limits advanced vector/mask/nested-table work, but
it did not prevent substantially richer asymmetric layouts in this experiment.

A typed GenerativeLayoutPlan plus native Visual Component Compiler materially expanded
same-content geometry without changing Presentation IR 1.19, CanvasSpec, renderer,
measurement service or production workflows. The resulting layouts are not uniformly
better: declarative freedom increases both the ceiling and the need for strong visual
QA and plan ranking.

## Confirmed bottlenecks in the previous path

### Seed and preservation source

`page_seed.seed` creates title, loose bullets, generic semantic panels, optional image
and footer before layout. Classic/Editorial then rearrange that fixed key set.
`preservation.violations` requires identical source/candidate element IDs. This is an
excellent safety invariant for in-place rearrangement, but it means a strategy cannot
add a native background, icon or component child inside the existing candidate loop.

The declarative experiment does not weaken that gate. It compiles an explicit native
draft first, verifies every approved source ID/text/media/connector binding, and then
uses that compiled draft as the authoritative source for the unchanged shared core.
Only bounded deterministic `background_panel` additions are allowed by the research
binding check. Existing ObjectProtection remains enforced by the shared restoration.

### Proposal and geometry vocabulary

`CanvasStrategy.propose` offers stack/grid and two side-media variants; Classic and
Editorial share prepare/adapt on new CanvasSpec. `composition_layouts.py` contains
fixed legacy zones such as title/content/media bands. `CompositionSpec` selects a
family and broad placement, but cannot express a spatial graph, relative region sizes,
anchors, arbitrary visual priority, nested visual groups or individual layers.

Rich Components improved this space while remaining recipe-driven. Declarative plans
instead bind source semantics to typed relative frames and relations. Exact CSS px,
text heights, overflow, media alpha and protection remain software responsibilities.

### Quality policy

`page-quality.v1` assigns 80% to mean body size against preferred and 20% to text ink
proximity to 18% of canvas area. It has no direct focal, line-length, hierarchy,
balance, connector or component-suitability measurement. This explains why two new
format strategies can select the same stack despite valid alternatives. Rich's
separate quality policy improves diagnostics, but scores cannot compensate for a
candidate set that was never generated.

### Free design and visual grammar

The existing `DesignLayout` is closer to declarative geometry, but only for legacy
1280×720 and exactly title/body/optional image plus up to eight decorations. Its
normalizer repairs collisions by reverting to title-above-body and is bypassed by
explicit CanvasSpec. It is not a universal semantic spatial graph.

`visual_grammar.py` has valuable closed native treatments but a small representation
catalog for process/comparison/statement/groups. It still delegates spatial placement
to the older composition recipes. Adding more family enum values would increase the
catalog without solving the underlying spatial expressiveness problem.

## Experimental architecture

Implemented modules:

- `declarative_contracts.py`: `generative-layout-plan.v1`, normalized frames, safe/canvas
  spaces, anchors, relative sizes, priority, layers, treatments, flows, nested visual
  groups and typed spatial relations. Cycles, unknown children and nesting >3 reject.
- `declarative_compiler.py`: `visual-component-compiler.v1`; binds every original
  non-connector element exactly once, adds at most bounded deterministic native
  background panels, respects the 30-element limit and emits a source-binding report.
- `declarative_strategy.py`: one experimental LayoutStrategy using the existing
  `compose/evaluate`, two Chromium rounds, font probes and hard gates. It interprets
  regions and measured text; it does not create a renderer or measurement core.
- `declarative_plans.py`: explicitly authored research intents. These are not Gemma
  output and no LLM/GPU calls were added.

Pipeline achieved in the experiment:

Approved Content → existing Semantic Scene → authored Design Intent →
GenerativeLayoutPlan → native Component Compiler → Shared Measured Composition Core →
editable Presentation IR 1.19 → existing native PNG/PDF QA/export.

The compiled-draft/adaptation choice has margin 0 because both are the same new plan;
the probe-adapted valid plan is preferred. This does not alter the exact-original
production/Rich margin 1.5. Approved-original traceability is checked independently.

## Objective geometry evidence

The final corpus compares 31 pages in nine cases: A4 cover/groups/process/comparison/
dense text/landscape media, eight commercial A4 pages, five 16:9 educational pages and
twelve preserved-Qwen pages. Every strategy uses the same approved source, fonts,
palette and raster bytes.

`geometry-analysis.json` measures normalized x/y/width/height changes for identical
approved source IDs. It deliberately does not pool artistic scores.

| Comparison | Mean normalized frame delta | Maximum case delta |
|---|---:|---:|
| Editorial vs Classic | **0.00000** | **0.00000** |
| Rich vs Classic | **0.11599** | **0.20094** |
| Declarative vs Classic | **0.14535** | **0.20260** |
| Declarative vs Rich | **0.09137** | **0.15759** |

This is direct evidence that Classic/Editorial outputs were geometrically identical
on this new-format corpus and that D occupies additional layout space beyond Rich.

## Visual findings

All final contact sheets and representative full-size pages were inspected.

- Classic/Editorial retain readable but repetitive top-aligned bands.
- Rich improves regular process tracks, bento and side media.
- D adds staggered process nodes, asymmetric multi-region bento, separated accent axes,
  layered media fields and independent display/copy regions. Commercial cost and
  architecture pages demonstrate native editable constructions unavailable in A–C.
- D is sometimes worse. Early plain-group and large-background intents lost grouping;
  the second intent iteration restored visible panels. A staggered connector can look
  less direct than Rich's horizontal track. More freedom increases plan-quality risk.
- Dense A4 remains physical-size text with 12 mm margins. D does not paginate or
  truncate. Images retain asset identity, alpha, crop/focal/effects and approved text.

A full-size commercial cover exposed an accent panel crossing the first title letters.
The existing QA ignores text overlap for `background_panel`. The plan was corrected and
an additional experiment hard check rejects accent/text intersections. This is a real
newly demonstrated QA requirement for layered generative layouts.

## Offline HTML/CSS oracle

Three representative cases include a static oracle and five-way contact sheet.
`check-layout-oracle.py` uses Playwright with JavaScript disabled, offline context,
CSP `default-src 'none'`, and inline verified data-URI fonts/images. HTML contains no
script, HTTP(S), file URL or local user-file access. Oracle output is explicitly
`native_ir:false` and is not an editable-native claim.

The oracle's stronger display scale, circular outline, per-region gradients and free
layering show a higher visual ceiling. Most of its important composition—display
region, asymmetric cards, media field, arrows and whitespace—is already reproducible
in D native IR. The circular outline and per-shape gradient are genuine native gaps;
they are decorative refinements, not explanations for the old stack-only corpus.

## Presentation IR expressiveness

| Area | Current contract | Consequence and decision |
|---|---|---|
| Element budget | 30 elements/slide, 100 slides | Fine for D's 1–2 additions; restrictive for large tables/diagrams. Retain pending load analysis. |
| Groups | One flat `group_id` string | Original semantic groups preserve; nested visual groups must be flattened. Add editor semantics only when needed. |
| Shapes | Rectangle geometry, radius, solid fill, panel/plain, limited effects | No ellipse/free path/general border geometry. D proves rectangles suffice for major layout gains. |
| Vector paths | Closed local icon paths only | No arbitrary model SVG/path. Keep closed unless a bounded safe vector contract is justified. |
| Masks | Raster alpha and explicit image policies | No general native vector clipping/mask graph. Defer; not required by D. |
| Gradients | Typed slide/theme linear/radial backgrounds and patterns | No per-shape gradient fill. Explains part of oracle decoration gap. |
| Text spans | Up to 8 quoted spans; weight/color | No italic/underline/tracking spans. Current hierarchy can still be expressed by roles/size/weight/color. |
| Transforms | Geometry/z-order; limited image rotation | No general text/shape rotation, skew or arbitrary transform. Defer. |
| Connectors | Endpoint-attached orthogonal polyline, arrow, limited anchors | No custom waypoints/curves; QA does not reject connector/text crossing. Add QA/routing research before new path syntax. |
| Tables/charts | Compose native text/shapes/icons only | Complex tables quickly hit element budget; no semantic table/chart model. No multipage/table expansion justified here. |
| Layers | `z_index` 0–20 and background purposes | Sufficient for D; accent/background contrast and collision QA must become explicit. |

### Minimum additive contracts if future evidence requires them

No IR change is recommended from this experiment. The first justifiable additions are:

1. Optional versioned `Slide.visual_groups` with bounded IDs, parent IDs and member IDs,
   for editor grouping/ungrouping and nested transforms. It should not alter semantic
   `group_id` or renderer geometry by itself.
2. Optional bounded connector waypoints only after connector/text collision measurement;
   routing quality, not syntax, is the first demonstrated problem.
3. Optional per-shape gradient/geometry only for a repeated native visual deficit across
   decks. Each requires matching React/Chromium/export/preservation/checkpoint support.

A general path/mask/transform/table contract is not justified by the current evidence.
The 30-element limit remains unchanged; this study did not perform a 60/100-element
memory/load acceptance and therefore cannot justify raising it.

## Bottleneck assessment

| Layer | Severity | Evidence |
|---|---|---|
| LLM | Medium | Gemma can produce sparse/two-group scenes, but deterministic layouts repeated even available richer scenes. |
| Semantic contracts | High | Scene kind/nodes do not describe design intent, spatial relations or component expression. |
| Visual component vocabulary | High | Rich improves it; fixed recipes still bound reachable constructions. |
| Layout generation | **Very high / primary** | Zero Classic↔Editorial delta; declarative plans create new native geometry without IR changes. |
| Candidate selection | High | page-quality.v1 favors safe body size/ink; compiled-draft margin also initially hid adaptation in D pilot. |
| Presentation IR | Medium for advanced graphics, low for current uniformity | D native staggered/layered pages pass; vectors/masks/nested tables remain limited. |
| Renderer | Low for current uniformity | Existing renderer displayed D backgrounds, z-order, connectors, alpha and text. Plain-vs-panel semantics need explicit compiler testing. |
| Shared measured core | Enabler | Reused unchanged with two rounds and preservation; no third engine was needed. |

## Performance and persistence

D uses one browser and two rounds per page, exactly as the other strategies in this
corpus. It adds deterministic plan compilation but no model/GPU/image calls. D suffix
checkpoints contain source hash, plan, compiled slide, selected native IR, report and
binding verification; deterministic recompilation is covered by contract tests.
Production checkpoint/cancel/resume code was not changed and remains covered by its
existing full suite. D is not exposed as a resumable production run.

| Policy | Pages | Candidates | Composition s | Chromium sessions / rounds | Probe hit / miss |
|---|---:|---:|---:|---:|---:|
| Classic | 31 | 70 | 16.827 | 31 / 62 | 707 / 1155 |
| Editorial | 31 | 101 | 17.171 | 31 / 62 | 707 / 1155 |
| Rich | 31 | 65 | 15.985 | 31 / 62 | 159 / 758 |
| Declarative | 31 | 62 | 16.628 | 31 / 62 | 103 / 758 |

Final sampled peaks over 1,426 100-ms samples: Python RSS **196,317,184 B**, Chromium
process-tree RSS **254,185,472 B**, minimum host available RAM **13,991,399,424 B**.
Nine D suffix-checkpoint files total **3,264,385 B**, ranging **90,176–1,277,424 B**
(the largest contains twelve slides and full reports). These are sampled Windows
figures, not leak or significance claims.

## Real Gemma GenerativeLayoutPlan smoke

After the authored corpus, `check-declarative-gemma.py` exercised the proposed planner
contract with installed `google/gemma-4-12b`. The successful isolated run used one actual
provider call: 28.52 s, 284 prompt + 768 completion tokens, no schema retry. Compiler,
Shared Core, adaptation and export added zero model calls. Existing model lease/load/
unload accounting reported one load and one verified unload; no provider/model switch or
image generation occurred.

The real attempts exposed a contract-ergonomics defect: omitted layer inherited the
content default 5 even for decorations. Two bounded attempts retained that invalid layer.
`LayoutNode` now resolves an omitted layer by binding: 0 for decoration, 5 for content;
an explicitly nonzero decoration layer still rejects. A subsequent model plan placed an
accent region over text twice. The successful first planner smoke therefore restricted
model decorations to `surface` only, without weakening the accent QA.

The accepted model plan compiled and exported native PNG/PDF with all approved bindings.
Its unadapted compiled draft failed actual text overflow; the probe-adapted plan passed.
Visually it is readable and asymmetric, but weaker than authored D/Rich: one group is
too narrow and the full-page surface is too uniform. Thus the contract is accessible to
Gemma, while model plan quality remains a separate constraint rather than something the
architecture automatically solves.

Connector segment/text-box intersection checks were added to the D harness. All 31
accepted authored D pages pass the retrospective check, and a pure routing test confirms
that an intentional crossing is detected. This is additional experimental QA, not a
change to production gates.

## Verification

- Full backend: **475 passed** in 455.35 s; final declarative clean-clone/alpha/connector/
  protection module: **8 passed**. Frontend: **70 passed**; production build passed; **29 schemas** current.
- Frozen compatibility: 550 files / 272 original hashes, 45/45 legacy PNG, six native
  decks, decisions and 133 alternatives exact.
- No production pipeline, renderer, editor, provider, GPU or Presentation IR change.

## Recommendation

Proceed with a separately reviewed **Design Intent + Generative Layout Plan + Native
Component Compiler** stage. Start with authored/local-model plans for a small bounded
region vocabulary and reuse the shared core. Add layer/connector visual QA before
broadening model freedom. Keep Rich recipes as high-quality authored plan templates
and fallback candidates. Do not replace the renderer, editor, measurement service,
native IR or existing production strategies.

The evidence rejects two extremes: the current quality problem is not solved merely by
more LLM calls or more `layout_family` values, and it does not require abandoning the
existing native architecture. The primary change is the declarative spatial contract
and compiler before measurement.
