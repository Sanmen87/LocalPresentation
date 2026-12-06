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
