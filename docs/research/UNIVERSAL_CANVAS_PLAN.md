# Phase 4.8 — CanvasSpec Foundation implementation plan

Accepted review bundle: `906589d8938d5a7d40a3819bc4d70a3d51108e7c`;
application `633b6a0`. Branch `feature/universal-canvas-v1` starts at that bundle.
Main and source Kimi remain untouched; untracked user `.vscode/` is not part of
this work. No model/font/image downloads or provider/GPU changes are required.

## Audit and architecture decisions before application changes

Actual fixed-size dependencies extend beyond the initial file list:

| Area | Actual dependency | Treatment |
| --- | --- | --- |
| Native schemas | Element coordinates/fonts, connector full-frame, Presentation literals, DesignBox/template slots | Owning Presentation validates resolved bounds; old authored templates/LLM DesignPlan stay legacy contracts |
| Core | CanvasDimensions adapter, cache canvas signature, checkpoint implementation/context identity | One immutable resolved CanvasContext from a versioned CanvasSpec |
| Measurements/QA | Typography probes and minimum floors, QA fixed bounds/area, alpha world masks | Shared resolved dimensions; preserve legacy arithmetic/typography path |
| Geometry | Classic/Editorial headers, group grids, rows, media slots, icon offsets | New separately versioned format-aware base policy; no anisotropic slide scaling |
| Rendering | Chromium viewport, Jinja viewport/body/slide/@page, PNG clipping/device scale | One renderer, logical CSS geometry, independent raster density, physical PDF checks |
| Editor | SlideCanvas fit/drag/resize, geometry inspector, Connector SVG, new objects, CSS ratio, page thumbnails/covers | Existing editor consumes owning resolved dimensions; preserve focal/crop/effects/history |
| Generation | presentation/visual/template compilers, pipeline saved inputs, scoped tools, design previews | Explicit nonlegacy base-layout path and eligibility; no silent legacy-frame resize |
| Resource handling | Asset slot sizes versus diffusion sizes, reference preview frames | Decouple page geometry from existing bounded image-provider resolutions |
| Authored assets/tests | Catalog geometry, existing 16:9 thumbnails/references and raster workflow enums | Intentional legacy data or image-generation ratios, not a second universal canvas source |

The raw source scan is retained locally in `.cache/canvas-audit.txt`; final report
will classify remaining intentional legacy/template/reference constants. Audit
includes schema generation, import/export endpoints, previews and property tools.

Canonical native object coordinates remain logical CSS px for both old and new
IR. CanvasSpec source dimensions use px/mm/pt; CanvasContext converts once with
96 px/in, 72 pt/in and 25.4 mm/in. Preset/orientation and optional physical metadata
are checked conveniences, not competing size sources. Existing width/height
remain compatible resolved mirrors. Missing CanvasSpec remains exactly the old
1280×720 canvas and does not add a persisted field or rewrite stored projects.

CanvasSpec is additive IR 1.19. Owning page validation preserves legacy bounds,
font limits, IDs, endpoints/groups and rejects incompatible canvas changes on a
filled saved document. Standalone intermediate elements have universal absolute
safety caps; final native IR is always validated against its owning canvas.
Protected coordinates are never silently resized. No mass SQLite migration.

Proposed versioned safety caps: logical dimensions 240–4096 px, aspect 1:4–4:1,
at most 100 pages/30 elements each, at most 16 million raster pixels per page and
256 MiB estimated transient export memory (16 bytes/pixel), DPI 72–300. These
admit A4 at 300 DPI while bounding accidental huge browser bitmaps. Safe margins
must leave a usable content area. Exact limits/conversions will have boundary,
NaN/infinity, overflow and real export tests before acceptance.

## Ordered implementation gates

1. **4.8.1 Contract:** CanvasSpec/CanvasContext, units and caps, IR 1.18 adapter,
   owning validation, immutable CompositionContext and identity adapters. Freeze
   all 272 accepted hashes plus Phase 4.7 final/frozen/additional evidence first.
   Verify legacy PNG/native/candidate parity before renderer/editor changes.
2. **4.8.2 Renderer/editor:** dynamic page/viewport/PDF and raster output; existing
   React canvas, connectors, inspector/new objects/previews; minimal new-project
   format selection. Reject destructive format changes on filled documents.
   Check actual A4 portrait/landscape MediaBox and PNG DPI with selectable text.
3. **4.8.3 Composition:** explicit format-aware Classic/Editorial adapters on the
   existing shared measurement service; width-driven grids and portrait ordering,
   measured intrinsic groups/process rows, protected objects/media, physical type
   ranges. Keep legacy strategies byte-equivalent. Unsupported families/features
   have explicit eligibility diagnostics; no all-family support claim.
4. **Acceptance:** all legacy/frozen/dense/Qwen artifacts and candidate decisions,
   eleven authored new-format cases, actual editor/PNG/HTML/PDF, cache/identity
   invalidation, interruption/resume, full backend/frontend/build/schema/migration
   checks. Measure CPU/wall/RSS/host RAM/export pixels/bytes/cache/checkpoints.
   Heavy regression and actual AI do not run concurrently. No image generation.

## Expected files

New: `backend/app/canvas.py`, versioned page layout/typography strategy modules,
`frontend/src/features/canvas.ts`, format selection component, contract/editor/
export/geometry tests, frozen/new-format acceptance scripts and final report.

Adapt: schemas, CompositionContext/checkpoints/measurement/shared QA, alpha
geometry, typography contracts/entry points, presentation/visual/pipeline/tools
as needed; existing renderer/Jinja/main preview/export; frontend types, SlideCanvas,
Connector, editor/brief/design previews and CSS; schema exporter/examples and IR/
architecture/status documentation. No separate renderer/editor/scheduler.

## Risks and exclusions

Risks: changing legacy serialization/hashes or physical font metrics, premature
validation of provisional layouts, DPI changing layout/PDF geometry, oversized
bitmaps, stale canvas checkpoints, duplicate dimensions, protected objects moved
after measurement, template geometry accidentally reused as A4, editor coordinate
drift or image stretching. Stage gates, exact PNG/IR comparisons, real MediaBox/
pixel tests and owned QA projects address these risks.

Rich components, Document Flow/pagination, flowing/multipage tables, Auto Repair,
Alternatives API/UI and model-generated executable markup remain out of scope.
Physical-size support is page-level foundation, not a full A4 document generator.
