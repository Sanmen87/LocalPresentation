# Independent Rich Design Audit — Phase 4.9 experiment

Date: 2026-12-12. Branch: `experiment/kimi-rich-design-v1`.
Source: `dd91c74`, including accepted application `bc58191` and the two subsequent
review-metadata/workspace commits. This is an independent code and rendered-artifact
review, not a restatement of the Phase 4.8 report.

## Verified baseline

`freeze-universal-canvas-baseline.py --verify` verified 550 files, including 272
original artifacts and 45 accepted PNGs. `verify-universal-canvas.py` additionally
verified all six native decks, candidate decisions and 133 alternatives. The accepted
`pages-accepted/contact-sheet.png` was inspected directly. The binary evidence is in
the original local worktree; the new worktree contains its tracked manifests.

The source is Presentation IR 1.19, CanvasSpec 1.0, immutable CanvasContext and
CompositionContext. Classic and Editorial already pass through
`measured_composition.evaluate`: bounded proposals, two Chromium rounds, restoration
before measurement, final native validation, preservation and raster/font gates.
Rich must extend this path rather than create another renderer or geometry pipeline.

## Findings

### 1. The candidate vocabulary structurally prefers stacks

- **Cause:** `CanvasStrategy.propose` in `backend/app/page_composition.py` creates only
  stack/grid plus media-left/right. `prepare` reduces all non-media content to one
  or two equal columns. `adapt` then packs rows from the top content edge.
- **Visual effect:** the A4 text, groups, comparison and process pages have the same
  top-aligned rhythm. Three process nodes become full-width horizontal strips;
  comparison loses opposing visual weight; covers look like ordinary text pages.
- **Solutions:** a typed component registry with semantic eligibility and separate
  measured recipes for hero/cover, process, comparison, bento and side media; retain
  stack/grid as candidates where suitable. An alternative is a constraint solver over
  many small primitives, but that is disproportionate and harder to diagnose here.
- **Risks:** dense content may not fit expressive geometry; protected objects and
  connector routes can invalidate candidates. Every recipe therefore needs readable
  minima, measured retries and exact-original retention.

### 2. Quality arithmetic rewards conservation, not composition

- **Cause:** `CanvasStrategy.select`, `page-quality.v1`, computes 80% mean body size
  against preferred size and 20% text painted-area proximity to 18% of the canvas.
  It has no line-length, hierarchy, focal, balance, media-integration or component
  suitability term. `composition_qa.assess` has richer terms, but its score is not
  used by page selection.
- **Visual effect:** a valid stack with preferred body size is predictably favored;
  larger display type and intentional asymmetric whitespace receive no credit.
  Editorial preserves original after Classic because both run this same policy.
- **Solutions:** keep the production policy untouched and add a versioned Rich-only
  policy using measured line length, hierarchy, focal clarity, optical balance,
  organized density and image/group integration. A second alternative is one global
  normalized score across Classic/Editorial/Rich; reject it because their artistic
  objectives and accepted margins are not commensurable.
- **Risks:** optimizing new heuristics can produce another repetitive template. Scores
  are diagnostics, hard gates remain mandatory, and final acceptance requires visual
  inspection and reporting cases where Rich loses.

### 3. A4 cover geometry has no independent visual hierarchy

- **Cause:** `page_seed.seed` distinguishes cover only by text role/family;
  `page_composition.adapt` always places title at `y`, bodies immediately below and
  bottom media in the remaining slot. `page_policy` gives cover titles a larger role,
  but there is no cover-specific spatial composition.
- **Visual effect:** the accepted A4 cover has a conventional heading, small paragraphs
  and an isolated centered object in the lower half. Large areas are unorganized.
- **Solutions:** measured hero-title, editorial column and dominant-media recipes with
  physical print margins. Do not simply scale a 16:9 cover or inflate body copy.
- **Risks:** oversized headings can wrap excessively; transparent media can collide
  with text even when its rectangular frame does not. Use actual probes and alpha masks.

### 4. Media is allocated as a leftover slot

- **Cause:** `prepare` reserves 43% width or up to 42% height, while `adapt` places all
  images only after text/group packing. `fit_visible` safely enlarges a cutout inside
  that slot but cannot change the compositional relationship.
- **Visual effect:** Qwen objects appear detached below the text, with weak focal
  relationship and large unused surrounding areas.
- **Solutions:** side-media and hero-image recipes with title/body alignment to the
  media block, measured caption/body columns, contain/cover preservation and
  alpha-aware fitting. Full bleed should remain limited to explicitly authored
  background policy because the shared QA correctly treats other overlaps as critical.
- **Risks:** changing object-fit/focal/effects is forbidden media mutation. Rich only
  changes geometry and calls the existing fitter without modifying source pixels or
  media fields.

### 5. Semantic groups are containers, not visual components

- **Cause:** `groups_for` and `adapt` treat every group as a generic panel with common
  padding and intrinsic height. Process connectors attach to nodes, but node geometry
  is the same row recipe used for cards and comparisons.
- **Visual effect:** diagrams and comparisons are technically editable but visually
  weak; repeated pale strips do not communicate sequence or opposition.
- **Solutions:** component definitions declare slots, group membership, connectors,
  intrinsic measurement, treatments and canvas eligibility. Process gets ordered
  tracks/nodes, comparison opposing columns, and bento asymmetric group spans. All
  compile to the existing text/shape/icon/connector IDs.
- **Risks:** group escaping and cross-group collisions are hard failures. Layout must
  retain IDs, roles, group IDs, endpoint IDs and protected fields exactly.

### 6. Text measurement is sound but underused artistically

- **Cause:** `page_policy` supplies physical minima and role ranges, while `adapt`
  chooses one global size level for every text element. This is safe but homogenizes
  editorial hierarchy and line-length decisions.
- **Visual effect:** body copy remains readable, but title/body relationships and long
  lines do not adapt to the intended page role.
- **Solutions:** retain shared probe generation and global bounded fitting initially;
  use component-specific column widths and a Rich quality policy that reads actual
  measured line widths. Later per-role fitting can be added only with the same probe
  budget and no extra inference.
- **Risks:** width-specific intrinsic-cache entries are essential; final positions and
  overflow must always be measured again, as the shared core already does.

### 7. Existing art/director data are passive inputs, not available planners

- **Cause:** `build_context` snapshots ArtDirectionProfile and optional preferred/
  neighbor data. The CanvasSpec pipeline rejects enabled reference adaptation, global
  director and asset orchestration in `pipeline.py`; `page_seed` uses native palettes
  and optional existing scene data only.
- **Visual effect:** no global rhythm or art planner is responsible for new pages.
- **Solutions:** Rich consumes frozen design/art/canvas facts when present and authored
  semantic fixtures for this experiment. It introduces no competing art contract and
  no Gemma dependency. Future integration can map a compact typed visual intent to
  registry component IDs and validated treatments.
- **Risks:** treating stored plans as executable geometry would bypass gates. Plans may
  select eligible components only; the shared measured core remains authoritative.

### 8. Preservation rules prohibit shortcut components

- **Cause:** `preservation.violations` requires exact element key sets, structure,
  approved text, media and fonts. `composition_qa.assess` checks bounds, overflow,
  text/media collisions, group containment, decoration, contrast and protected fields.
- **Visual effect:** decorative overlays or rasterized component shortcuts would either
  fail or weaken editing/preservation.
- **Solutions:** compile Rich recipes by arranging/restyling existing native elements;
  use existing shapes and connectors as component parts. If future decorations are
  needed, they require a separately versioned additive preservation contract and
  stable child IDs, not silent insertion in this experiment.
- **Risks:** restoration after final QA is forbidden by the architecture. All adapters
  restore before probe/final measurement and return fully validated native IR.

## Architectural alternatives

**A. Typed recipes on the shared measured core (selected).** Add a Rich LayoutStrategy,
a frozen component registry and component-specific prepare/adapt/quality functions.
Reuse all resources, Chromium measurement, hard gates, native IR, checkpoints, editor
and exports. This gives visible improvement with bounded complexity and clear reports.

**B. General constraint/optimization solver.** Express every text/group/media item as
variables and optimize weighted layout constraints. It could generalize further, but
would require a substantial new solver, more measurement iterations and difficult
artistic diagnostics. It also risks becoming the prohibited third composition engine.

**C. Static template geometry per canvas.** Author fixed A4/16:9 templates and scale
coordinates. Rejected: content-dependent text height, arbitrary canvas, physical type,
alpha media and protection cannot be handled safely by coordinate scaling.

## Initial Rich Visual Component Registry contract

Version `rich-components.v1` defines frozen typed entries with: semantic purpose,
content slots, intrinsic measurement policy, geometry constraints, eligible canvas
kinds, visual treatments, typography roles, preservation requirements, native IR
compilation kind, stable source-child binding, group and connector relationships,
and resource requirements. Initial entries:

1. `hero-statement.v1`: cover/title/loose text, optional dominant media.
2. `rich-process.v1`: ordered semantic groups and existing attached connectors.
3. `rich-comparison.v1`: two opposing semantic groups plus shared statements.
4. `adaptive-bento.v1`: two or more groups with asymmetric measured row spans.
5. `image-and-caption.v1`: side/hero media with aligned native title/body/footer.

Metric, pricing and feature groups remain registry extensions until source semantics
can identify them without inventing numbers or claims. The commercial fixture may
use the generic bento/comparison/process components for fixed, explicitly demo data.
No component emits HTML/CSS/JS, rasterizes a whole composition or adds LLM/GPU calls.

## Acceptance design

Rich is opt-in `kimi-rich-v1`, only for explicit CanvasSpec. Classic and Editorial
versions, scores, default original margin 1.5 and legacy branches remain unchanged.
Rich evaluates an exact native original plus at most five semantic candidates through
the same two-round shared core. Its separate `rich-page-quality.v1` is explainable and
keeps the same original margin; scores are never pooled with other strategies.

Acceptance compares each strategy from the same source, resources and palette. It
includes the existing 12 authored canvas cases, a fixed 8-page demonstration A4 CRM
proposal and a held-out topic. Additional legacy educational/technical/corporate/Qwen
decks are replayed where their preserved loaders and fixtures permit; they are not
silently converted to CanvasSpec. Reports distinguish geometry, components and art
changes, retain native IR/candidates/performance, and visually inspect every page.
