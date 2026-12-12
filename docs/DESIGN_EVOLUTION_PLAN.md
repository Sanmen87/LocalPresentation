# Composition strategies, Design Alternatives and Universal Canvas

Phase 4.6.2 architectural proposal. This document does not authorize or implement
the future interfaces, UI, Rich Design or document pagination described below.

## Recommended composition architecture

Keep Editorial as an explicit post-composition experiment for this integration.
Do not make two independent end-to-end engines the long-term architecture. The
recommended destination is independent **Classic / Editorial / Rich strategies
over a shared measured composition core**.

The current implementation already shares native IR, font/media loaders,
Chromium measurement, hard gates, rendering/export and the GPU scheduler. It
duplicates orchestration of candidate preparation, typography adaptation,
group-derived geometry, soft quality and checkpoint assembly. A post-stage also
means Classic and Editorial each perform their bounded search: potentially
6+6 candidates and 2+2 measurement rounds. The existing per-engine bounds are
preserved; it must not be described as six candidates/two rounds for the whole
opt-in pipeline. There are no additional model/GPU calls in Editorial itself.

Small, separately reviewed future steps:

1. Define passive `CompositionContext` with canvas, immutable source slide,
   semantic groups, design/art/typography tokens, verified assets/fonts,
   preservation constraints and neighbouring narrative context.
2. Define `LayoutStrategy` hooks for eligibility, bounded candidate proposals,
   initial geometry and adaptation from shared measurements. Classic keeps its
   current frozen contract; Editorial contributes different spatial strategies.
3. Share identity/content/asset preservation, hard constraints and measured text
   facts. Keep quality policies versioned and explainable; a single universal
   artistic score is not required. Geometry-identical candidates must not gain
   points merely from their strategy name.
4. Once parity is demonstrated, select one bounded strategy set before measuring
   rather than always running both full searches. Preserve an exact native
   original, deterministic ties and the configurable/versioned original margin.
5. Centralize checkpoint envelopes and diagnostics only after tests cover the
   adapter. Do not mix this extraction with a wholesale renderer/IR rewrite.

The current 1.5-point margin is a conservative heuristic, not a calibrated
perceptual threshold. Retain the default in this pilot, record original/best
scores and inspect sensitivity at 0/1.5/3 without extra model calls. Changing
quality weights, margin or preservation rules requires a new recorded engine
revision; do not silently resume another implementation's partial results.

## Design Alternatives proposal

Saved native `Slide` options are suitable inputs; HTML/screenshots are derived
previews, not authoritative alternatives. No full alternatives UI or new apply
endpoint is implemented in Phase 4.6.2.

Proposed read contract:

- List a manifest scoped to project/run/slide, with stable alternative ID,
  engine/policy versions, native slide hash, source and selected-slide hashes,
  score/components, asset/font fingerprints and availability/staleness reason.
- Fetch native IR for one alternative only after revision/ownership checks.
  Do not download all full decks with every thumbnail or normal report refresh.
- Render a thumbnail with the existing isolated Chromium renderer and verified
  project loaders. Cache by native IR + canvas + assets/fonts + renderer version;
  bound pixel count, concurrency, cache size and time. No LLM/GPU inference.

Proposed first application flow reuses current scoped-proposal/editor semantics:

1. Read the current saved revision and current **draft slide** fingerprint.
   Preview an alternative without changing SQLite, the draft or approved text.
2. Validate content as an ID-to-text mapping, group membership, connector
   endpoints, protected objects, font/media IDs, actual owned asset hashes and
   effects/crop. Mere text multisets are insufficient to protect associations.
3. Before Apply, compare the live draft fingerprint again. Any user text, media,
   shape, crop, font, layer or geometry edit invalidates the old proposal.
4. Apply to the editor draft as one existing undo transaction. Undo restores the
   entire previous slide; redo restores the chosen native alternative.
5. Persist using normal optimistic `PUT presentation` with expected revision.
   A concurrent save or active run produces a conflict, not an automatic merge.
   Preserve the draft on rejection. No separate write path may bypass ownership
   validation, asset existence checks or normal revision/undo behavior.

An unrelated-slide save can permit an explicit refresh if the target slide and
resource fingerprints still match; it must not silently overwrite the current
draft. A changed target requires recomputing alternatives from that target.
For a later server-side Apply API, require expected revision, expected base-slide
hash and alternative ID together, and coordinate its history with editor undo.

Checkpoint reports currently embed up to three complete native options per
slide. They are bounded by slide/element/schema limits but still amplify storage
and repeated JSON mirroring. Prefer one immutable option payload plus a compact
manifest/hash reference in checkpoints and normal reports when building this
UI. Define byte budgets and pagination before a 100-slide interactive rollout;
do not remove reproducibility evidence merely to make a score response smaller.

## CanvasSpec proposal

Introduce a versioned canvas contract in a future IR revision, rather than
changing the meaning of existing pixel coordinates in place. Suggested fields:
`version`, `width`, `height`, `unit` (px/mm/pt), physical size when specified,
orientation/preset metadata, safe margins and explicit raster output density.
The dimensions are authoritative; preset names and orientation are conveniences.

One resolved `CanvasContext` converts document units to CSS and export units.
Legacy readers/writers keep the exact 1280×720 px contract through an adapter.
A4 portrait/landscape use physical dimensions; arbitrary canvases have explicit
limits on dimensions, raster pixel area and page count. Pixel density must not
change physical layout or aspect ratio implicitly.

Migration sequence, separately authorized later:

1. Add CanvasSpec/compatibility adapter and cross-element validation against the
   owning page. Global Element bounds cannot validate an arbitrary page alone.
2. Pass context to candidate geometry, typography measurement, alpha world masks,
   connector routing, hard gates, editor bounds/zoom and thumbnail generation.
   Remove duplicate viewport/@page/slide-size constants through that context.
3. Resolve spacing/grid/media constraints from tokens and available measure.
   Typography needs physical readable sizes and line-length/role policies;
   uniformly scaling a 16:9 slide is not portrait/document layout.
4. Render real A4 portrait, landscape and nonstandard sizes in React, PNG and
   PDF. Test units, margins, clipping, connections, alpha and export page size.
   Synthetic normalized-score checks alone do not establish format support.
5. Keep image-provider budgets independent: derive aspect requirements from the
   media slot, then validate supported image dimensions/limits. A larger canvas
   must not silently request larger Qwen/SDXL jobs or bypass GPU ownership.

Existing Presentation/Element limits, Chromium viewport, PDF @page, alpha mask
dimensions and most typography/geometry constants remain fixed today. This plan
does not claim that current Editorial supports A4 or arbitrary canvases.

## Shared Rich Visual Components and flow

Use a typed component catalog shared by strategies, with semantic input,
content slots, preservation constraints, design tokens, intrinsic measurements
and native-IR compilation. Initial candidates for later work: process/timeline,
comparison, metric group, quote, image/caption, labelled diagram and bento group.
Each compiles to editable text/shapes/icons/connectors/images with stable child
IDs and semantic groups. Strategies choose placement/treatment; they should not
maintain separate Classic/Editorial/Rich component libraries.

Brandbook tokens should version semantic colors, font roles, spacing, surfaces,
effects and approved resources independently of canvas geometry. Reuse immutable
project/template snapshots and owned local font/media contracts. No generated
executable HTML/CSS/JavaScript or automatic asset/font/model downloads.

A future Flow/Document contract separately describes ordered blocks, keep-with
relations, break policies, repeating headers/footers and continuation identity.
Pagination compiles it into explicit native pages under CanvasSpec. It is not a
loop that stretches existing Slide IR or silently truncates text. Rich Design,
Document Flow Engine and their editor controls remain outside this phase.

## Phase 4.6.3 ADR: boundaries, order and dependencies

Decision: retain the opt-in post-stage during stabilization. The measured
vertical-timeline fix and native object protection are small existing-path
changes, not implementation of the following future subsystems.

| Future boundary | Owns | Must not own | Depends on / migration order |
| --- | --- | --- | --- |
| CompositionContext | Resolved canvas, immutable source/semantic groups, verified resources, tokens, protection and neighbour facts | Mutable SQLite sessions, provider calls, global GPU ownership | First passive adapter around frozen legacy inputs; preserve old checkpoint readers |
| Shared Measured Composition Core | Bounded candidate set, common text/media facts, ID/content/protection gates, versioned diagnostics and selection | Authored artistic taste or provider-specific scheduling | Extract after context parity; compare same input/current Classic and Editorial, then remove duplicate measurement/search |
| LayoutStrategy | Eligibility, bounded native proposals and measurement-based adaptation; explainable strategy-specific quality | Rendering, persistence, independent resource queues | Classic/Editorial adapters first; preserve exact original and deterministic ties; Rich later |
| CanvasSpec | Authoritative logical dimensions/units, physical output size, margins/density and compatibility adapter | Semantic meaning, art direction, image-model resolution choices | Before claiming arbitrary formats; propagate through schemas, bounds, React, typography, alpha, SVG, Chromium/PDF and test real A4/nonstandard exports |
| Design Alternatives | Immutable manifests/native options, derived thumbnail cache, source/revision/resource fingerprints, preview/apply transaction | Text generation, bypassing normal save/history or automatic stale merges | After preservation contract; lazy payloads/byte budgets before interactive 100-page usage; existing editor undo/revision path |
| Rich Visual Component Registry | Versioned semantic slots, intrinsic measurement, token resolution and editable native compilation with stable child IDs | Fixed 1280x720 geometry, pagination, strategy-specific duplicate catalogs | After CanvasContext adapter and shared preservation; portable logical units/available measure; components reused by all strategies |
| Document Flow | Ordered blocks, break/keep rules, continuation identity, pagination into native pages | Resizing a slide until prose fits, rewriting/truncating approved text | After physical CanvasSpec and measurable component contracts; explicit overflow/break diagnostics and page-level checkpoints |

Native component builders must accept available width/height and resolved unit
metrics through context. Do not copy current 1280×720 constants into their public
contracts or store only rendered HTML. Intrinsic minimum/preferred dimensions
and content-sized text are separate from placement; export density is separate
from logical/physical size. A4/flow support requires real renders, not normalized
score tests or uniform scaling. No such format support is implemented here.

IR 1.18 adds a small element-level protection envelope now: explicit provenance
and separate layout/style/content flags. No bulk authorship inference or database
migration. Future context should add group/component locks and report impossible
constraints explicitly. Whole-theme transformations and content replacement need
separate caller intent/override rules; current flags are not global editor ACLs.
See [native protection scope](PRESENTATION_IR.md#ir-118-explicit-object-provenance-and-composition-protection).

Migration gates: source/ID/text/asset parity first; renderer/measurement parity
second; bounded shared search third; alternatives storage/UI fourth; Rich
components and CanvasSpec can proceed behind adapters after contracts stabilize;
Flow follows both. Every step records algorithm/preservation/canvas versions in
new checkpoints. Keep old completed native IR readable and reject incompatible
partial policies rather than silently mixing results.

## Phase 4.7 implementation boundary

The authorized feature branch now implements passive CompositionContext and
functional Classic/Editorial adapters over shared measured candidate mechanics.
It reuses the existing hard gates/renderers/resource ownership, introduces bounded
execution-scoped intrinsic probe reuse and additive checkpoint identities, and
retains independent quality policies and production Classic → optional Editorial.
The staged plan and current acceptance state are in
[Shared Composition Core plan](research/SHARED_COMPOSITION_CORE_PLAN.md) and
[implementation report](research/SHARED_COMPOSITION_CORE_REPORT.md).

The unified global score/budget selector remains deferred: Classic and Editorial
scores are not interchangeable, and reducing the accepted sequential 6+6/2+2
search has not been justified by visual evidence. No automatic independent
strategy fallback is enabled in production. Internal strict composition can
explore a strategy from complete immutable semantic/font/protection input and
must reject all-invalid results. New runs reject incompatible partial dependency
fingerprints; recorded legacy runs keep their previous resume contract.

## Phase 4.8 implementation boundary

Explicit CanvasSpec 1.0 / IR 1.19 now supplies owning geometry and unit conversion
to the existing renderer/editor and separate versioned base page strategies.
Absent CanvasSpec retains the exact legacy adapter, strategies and export path.
The audit/staged plan is in [Universal Canvas plan](research/UNIVERSAL_CANVAS_PLAN.md);
acceptance, measurements and remaining format restrictions are in
[Universal Canvas report](research/UNIVERSAL_CANVAS_REPORT.md).

This establishes A4/custom page geometry, physical typography, measured groups,
media/alpha bounds and checkpoint identities. It does not implement document
flow/pagination, rich components, format conversion of filled projects, global
page art direction, Alternatives UI/API or Auto Repair.
