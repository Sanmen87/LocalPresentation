# Composition Engine v2 — Phase 4.1

## Implementation plan (before runtime changes)

Work is isolated on `feature/composition-engine-v2`. The baseline uses a separate
SQLite store under ignored `test-results/composition-v2`; no user project or
template is rewritten. Baseline and after share the same frozen storyboard and
semantic scenes. Image placeholders/local fixture pixels do not trigger inference.

1. Freeze native IR, scenes, per-slide PNG, contact sheet, PDF, QA and timings.
2. Introduce a versioned typed CompositionSpec, semantic group/shape-purpose
   metadata and an additive IR migration. Preserve legacy workflow contracts.
3. Implement fourteen authored layout families and a maximum of six candidates
   per slide. Evaluate all candidates with measured browser text metrics and
   structural checks; reject critical failures before ranking.
4. Add explicit opt-in, per-slide checkpoints and draft-tool integration.
5. Test invariants, old workflows, resume and exports; run installed Gemma on
   isolated pilot data through the existing provider/resource interfaces. Inspect
   rendered baseline/after, record actual timings/resources and limitations.

Planned files: new `backend/app/composition.py`, `composition_layouts.py`,
`composition_qa.py`; `schemas.py`, `pipeline.py`, `slide_tools.py`,
`providers/text.py`, `renderers/engine.py`, migrations, frontend design selection
and types, schema snapshots, backend/frontend tests, pilot script, architecture
and implementation status docs.

## Observed baseline path

`PUT storyboard → approve → POST design` snapshots the exact approved Outline,
template and reference profile into a run. Semantic design currently records
`visual_version=3`. Optional custom DesignPlan precedes `visual`: a template/base
deck supplies palette/fonts and DesignProfile, then Gemma plans one VisualSceneV3
per approved slide. Successful scene calls checkpoint independently. No lecture
is resent at this stage.

`compose` builds a base native deck, calls `visual_design.compose_base` (which
delegates semantic geometry to `visual.compose_scenes`), then `compose_slide` for
each slide. Image scenes try `media_right`, then `media_bottom`, returning the
first candidate without measured text overflow. `slide_layouts.reflow` preserves
connected diagram nodes but removes every shape on non-diagram slides, losing
card containers. `hybrid_partial` saves successful slides for resume.

`qa` performs up to three measured text fitting passes (legacy floor 16px), solid
contrast/box-overlap checks and optional rendered-raster model review. `render`
uses escaped Jinja HTML/CSS and project-scoped local assets/fonts. Chromium has
JavaScript and external requests disabled. The same IR feeds React editing and
PDF/PNG exports. Only full success replaces the presentation in SQLite; an
atomic directory mirror follows. Model calls use the existing global resource
lease; the new composition stage must not acquire GPU resources itself.

## Implemented architecture

Enable **Semantic design → Composition Engine v2** on a new design run. Default
is `composition_engine=legacy`. Stored Visual v1/v2/v3 and their existing resume
contracts remain intact. A v2 run still uses VisualSceneV3 for semantics, and
records a separate `composition_version=2.0`.

```mermaid
flowchart LR
  A[Approved storyboard snapshot] --> B[VisualSceneV3: meaning and media policy]
  B --> C[CompositionSpec 2.0: spatial preferences]
  C --> D[Native IR with semantic groups]
  D --> E[Up to six authored candidates]
  E --> F[Chromium measurements and hard gates]
  F --> G[Highest scoring valid candidate]
  G --> H[Optional raster vision review]
  H --> I[SQLite commit and atomic mirror]
  I --> J[React editor and trusted PDF / PNG export]
```

CompositionSpec is a closed Pydantic contract: layout_family, visual_emphasis,
media_placement, media_aspect_ratio, content_density, alignment, spacing, grouping
and typography_variant. Version is mandatory on the model wire. The model sees
one approved slide/scene and the DesignProfile, never the lecture or candidate
coordinates. The wire schema limits family/media choices to the actual media
policy and slide position. Validation and the existing bounded provider repair
still apply; unsupported HTML/CSS/JavaScript fields fail validation.

Fourteen authored families are implemented: text-only, media-left, media-right,
media-bottom, full-bleed-left, full-bleed-right, asymmetric-split,
hero-statement, comparison, bento, process, editorial, cover, closing. They are
parameterized native geometries, not fourteen independent semantic types.
Structured content remains structured when placed inside another family.
Full-bleed variants keep text in a separate panel rather than on unknown pixels.
The legacy `background` media hint maps to side media, never automatic text on a
photograph. Aspect tokens fit media inside its allotted region; circle frames
remain square. Existing asset, prompt, frame and custom font references survive.

IR **1.13 / migration 0018** adds optional Slide.composition, Slide.semantic_kind,
Element.group_id and shape_purpose. Shape purposes distinguish decoration,
background_panel, semantic_container and diagram_node. Known authored Visual v3
geometry is classified once, on a private pre-layout copy; no user slide is
reclassified in place. Containers, labels and their text move as a group. Attached
connector endpoints retain UUIDs. Unknown shapes are retained, and an ambiguous
collision can reject the candidate rather than silently deleting the shape.
Old IR 1.0–1.12 upgrades on validation. The migration changes only existing
project/compose version headers; template snapshots, approved text and legacy
partial artifacts are not rewritten.

## Candidate budget, measurement and selection

Each slide gets at most **six** parameter combinations, including the model's
proposal and deterministic semantic/media alternatives. All generated candidates
are evaluated. One Chromium context measures the batch; at most one bounded text
size correction is followed by one remeasurement. No new candidates/model calls
are requested to hide failure. Browser access keeps the existing global lock;
GPU ownership is unaffected. Limits are six candidates × thirty IR elements,
two browser measurement passes and quadratic pair checks only within a slide.

Hard gates reject changed text/IDs/groups/shape purposes/links/media/font assets,
text or caption overflow, transformed bounds outside the canvas, text/media
overlap, escaping semantic groups, overlapping groups, containers covering text,
colliding decorations, insufficient solid-surface contrast and undersized media.
Body text floor is **22px**, titles **32px**, footer/eyebrow **16px**. The legacy
three-pass fitter does not run after v2 selection.

Valid candidates receive a documented 0–100 engineering score: readability 35,
space utilization 25, media proportion 15, model preference 5, semantic-family
match 10 and emphasis 10. This is a ranking heuristic, **not an aesthetic quality
percentage**. Ties are stable in generation order. Reports retain scores,
components, rejected candidates, reasons, browser passes and wall/process CPU
time. If none pass, the run fails explicitly with a diagnostic report; the saved
presentation is unchanged. Gradient contrast and aggressive image cropping still
need visual judgement.

Composition plans checkpoint per slide. Layout checkpoints keep the original
annotated input, its hash (including profile/spec/version), selected native slide
and complete report. Resume reuses those UUIDs and verifies the hash before
skipping work. Ordinary revision and active-run guards still apply. The existing
draft-only `set_layout` tool dispatches to v2 only for decks carrying the version
marker; preview/apply/undo remain the existing scoped workflow. The read-only
`GET /api/runs/{id}/visual` exposes composition plans/reports/failures. The UI shows
the extra pipeline stage and selected family/candidate count/score/time.

## Reproduction and artifacts

Run from the repository with the local virtual environment and installed
Chromium. The public authored fixture lives in
`backend/tests/composition_fixture.py`; no user lecture is needed.

```powershell
.venv/Scripts/python scripts/check-composition-pilot.py --mode baseline
.venv/Scripts/python scripts/check-composition-pilot.py --mode after
.venv/Scripts/python scripts/check-composition-pilot.py --mode atlas --image <existing-QA.jpg>
.venv/Scripts/python scripts/smoke-composition.py --image <existing-QA.jpg>
.venv/Scripts/python scripts/check-composition-pilot.py --mode real --output test-results/composition-v2/final --image <existing-QA.jpg>
.venv/Scripts/python scripts/check-composition-pilot.py --mode tools --output test-results/composition-v2/final
.venv/Scripts/python scripts/check-composition-pilot.py --mode real --output test-results/composition-v2/final --cleanup
```

`baseline` freezes the existing v3 path; `after` uses exactly the same approved
storyboard and authored scenes with v2 selection, in a separate SQLite store.
`atlas` exports all fourteen families. The real mode creates/resumes only its
named QA project through the running app/resource manager and installed Gemma.
It also renders the old path from the **same Gemma scenes and approved text** for
a fair pair. An optional existing local JPEG is reused identically in the pair;
there are no image-task calls or model downloads. Artifacts are ignored by Git:
IR, scenes, per-slide PNG, contact sheets, PDF, QA, telemetry and resource reports.
The script compares every existing active project, trash listing, template list
and loaded model instance set before/after. Cleanup removes only its owned QA
project. Database-level preservation is separately checked around deployment.
After cleanup, use a fresh output directory for another real pilot; the cleaned
state remains as evidence rather than being silently recreated.
Vision review sees the generated, intentional image slots. The optional existing
JPEG is injected into the comparison exports afterwards; its visual acceptance
is manual, not a claim that the earlier vision response reviewed those pixels.

Resource reports distinguish sampled Python/tree RSS, named LM Studio process
RSS and host available RAM. RSS can include shared pages; these figures are not
unique physical RAM. Python CPU excludes external browser/model processes. GPU
peak/utilization is **unmeasured**, not estimated from Comfy's idle allocator.
Provider telemetry reports HTTP inference latency/tokens separately from model
load/unload, browser work and gaps between manual resumes.

## Current limits

- Vision findings remain advisory and sometimes contradict measured contrast.
  No automatic acceptance or self-rewriting text follows a vision response.
- Connected graphs retain editable nodes/arrows, but this phase does not solve
  arbitrary graph routing or bind each sentence of a shared explanation to a
  node. Dense diagrams can need manual editing.
- A native text element retains its exact string. This phase does not split a
  pre-existing long text block, rewrite text or bypass the thirty-element limit.
  A very dense slide can fail even with a valid semantic scene.
- Image proportion scoring uses a declared ratio or recorded generation size;
  it does not recognize subjects or promise lossless focal cropping. Palette
  analysis, new image generation and a global Art Director are outside scope.
- Gradient/pattern contrast, shadows, connector crossings and decorative frame
  protrusions are not fully certified by numeric box checks. Visual inspection
  is still necessary. The current bounded layout library does not establish
  parity with commercial generators.

## Visual assessment and real pilot — 2026-12-05

The seven-slide authored baseline was frozen **before runtime changes** with
IR/scenes/PNG/contact/PDF/QA and a separate SQLite store. It had zero detected
text overflows, yet comparison/cards lost their panels after media placement.
The paired after retains those panels and exact native text inventory. This is
an observable structural improvement; zero overflow alone did not expose the
original weakness.

Two real seven-slide pilots used installed **google/gemma-4-12b, Q4_K_M**, local
LM Studio, 16,384-token context, reasoning off and the existing Arc A770. The
first pilot exposed a real model failure: media placement `none` on a required
image slide, even after repair. It stopped without replacing the saved deck.
Per-slide enum constraints fixed this, and an explicit resume reused seven
scenes and three successful composition plans. Later, cover was restricted to
the first position and closing to the last. No weights or user-owned instances
were changed.

The final independent pilot ran without parallel heavy tests:

| Observation | Actual result |
| --- | --- |
| End-to-end observed run | 226.646 s |
| Provider HTTP inference | 198.159 s; 21 responses, zero repairs |
| Reported usage | 27,066 prompt + 2,969 completion = 30,035 tokens |
| Cached tokens | Not reported by LM Studio |
| Layout evaluation | 42 candidates; 4.9953 s total; all seven selected slides valid |
| Selected families | cover, comparison, process, process, bento, bento, hero-statement |
| Native approved text | Identical baseline/after; no rewriting |
| Numeric QA | Zero text overflows, text/media overlaps or failed solid contrast checks |
| Vision review | Three warnings on two slides; no error-severity findings |
| Sampling client/tree peak RSS | 81,285,120 bytes |
| Named LM Studio processes peak RSS | 16,640,323,584 bytes (shared pages may be counted repeatedly) |
| Minimum available host RAM | 2,438,078,464 bytes |
| GPU peak/utilization | Not measured |

The same real semantic scenes rendered through the old layout path in 4.630 s
(layout plus its legacy fitting, excluding original model planning). These are
different operation boundaries from the new candidate-only 4.9953 s; no speedup
is claimed. New composition planning adds seven local requests. The final model
state matched the initial unloaded state; the model instance lifecycle used the
ordinary app lease, not an independent model client.

A separate actual Gemma draft edit took **19.317 s**, completing get_slide,
add_image_block, set_layout, render_preview and finish_proposal with no tool
errors. It added only an image prompt/placeholder, kept all original containers
and text, and left the saved project unchanged.

Manual inspection covered both contact sheets, the fourteen-family atlas and
editor screenshots, plus individual rendered slides. Comparison and cards now
keep visible grouping; left/right media and full-bleed variants render in both
editor and PDF. Covers/statements use more deliberate positioning. The result
still has substantial whitespace on short slides, narrow body columns in some
media comparisons and shared diagram explanations below the node band. The
vision warnings concern comparison balance and card hierarchy/perceived
contrast. Numeric solid contrast passed, so the perceived-contrast warning is
retained as advisory rather than treated as a measured failure. No commercial
quality parity is asserted.

Final local artifacts: `test-results/composition-v2/final/real/{baseline,after}`,
`comparison.jpg`, `visual-report.json`, `token-metrics.json`, resource observations
and the real tool proposal. `test-results/composition-v2/atlas` contains the
fourteen-family PDF/PNGs; `editor` contains all fourteen editor screenshots and
a fourteen-page export. These directories remain excluded from Git.

Final verification: **280 Windows backend tests**, **279 Linux backend tests +
one platform skip**, **46 frontend tests**, successful TypeScript/Vite builds and
seven checked JSON schemas. The all-family browser scenario passed native
edit/undo/redo/save/reload, group/connection retention, fourteen-page PDF and
390px width. The standard real-provider three-slide browser smoke also passed
with a 360-second generation wait and no console errors. An earlier 180-second
wait expired while an unrelated legacy outline response hit the output cap and
repaired; that run subsequently completed, and its owned project was removed.
Final data comparison matched all ten application tables against the initial
backup (only IR version headers normalized): three user projects and forty
templates. No own pilot/browser projects remain in the application.
