# Phase 4.7 — Shared Measured Composition Core

Status: implementation acceptance in progress. This report does not yet claim
that the full clean-clone/editor/real-Gemma acceptance has passed.

Base review: `95d4e0ffc8bc9a6341c0470ecc6719ae1cba6e35`, application `9732c19`.
Branch: `feature/shared-composition-core-v1`. Main release `f110c30` and source
Kimi `5791f9d` are outside the change scope. Presentation IR stays **1.18**;
there is no SQLite, public schema, image provider or GPU scheduler migration.

## Architecture and migration

Before: Classic typography and Editorial each prepared candidates, restored
protected objects, invoked the same renderer's typography probes, validated
native IR, called common mandatory gates and assembled independent selections.
The opt-in production path was Classic → Editorial, up to 6+6 candidates and
2+2 measurement rounds. Both already shared preservation, raster alpha/font
verification, rendering/export and resource ownership.

After: immutable authoritative input views → functional strategy adapter →
shared `evaluate` → shared Chromium measurement service → shared native/hard
validation → strategy-specific quality/selection → native Slide and diagnostics.
The production ordering and per-strategy budgets remain unchanged. The shared
entry point is real execution, not a second geometry engine or a Rich placeholder.

Migration was sequential: `fdeec10` added passive context/adapters and verified
parity; `889d824` extracted measurements and Classic mechanics; `83f1d3f` routed
Editorial through those mechanics only after the Classic replay passed. Further
work adds checkpoint identities and acceptance. No concurrent rewrite of both
geometry/quality policies was performed.

### CompositionContext

`composition_context.py` contains frozen typed snapshots of source Slide,
Presentation, DesignProfile and TypographyPolicy; typed canvas dimensions,
semantic membership/container IDs, preferred composition and art views, explicit
ObjectProtection, actual verified font/raster byte identities, source visible
media fraction, compact neighboring context and bounded execution budgets.
Accessors return new private Pydantic values. There is no DB/provider/model,
mutable global cache or duplicate authoritative content store in the context.
The execution-scoped measurement service is supplied separately to `compose`.

Snapshots preserve authored dictionary order for legacy policy checkpoint
serialization. Their new fingerprints use canonical sorted JSON. Conflating
these caused a caught resume regression; they are now separate contracts.
Context resource loaders serve frozen immutable data URIs, not mutable paths.
Existing font manifest SHA checks and actual embedded-font audit still apply.

The canvas adapter reads existing Presentation dimensions. It does not migrate
the existing fixed-canvas IR/renderer or introduce new preset coordinates.

### LayoutStrategy and quality

Bounded hooks: eligibility, context policy normalization, candidate proposal,
initial geometry, adaptation from measured probes, diagnostics, independent
quality policy and selection. Classic delegates authored typography/grammar/
Director geometry. Editorial delegates its existing intent-aware geometry.
Both use common final native validation and `composition_qa.assess` without
relaxing any mandatory content, group, connector, media, font or protection gate.

Classic retains typography/art/Director scores. Editorial retains its own
intent-aware score, Pareto diagnostics, stable candidate-order ties, exact native
original and up to three valid native alternatives. Default original margin is
**1.5**, internally configurable for isolated research. Scores are not normalized
or pooled across policies. Existing Editorial rhythm heuristics are retained
as part of the accepted policy; they are not a new cross-strategy name preference.

Strict core composition rejects an ineligible strategy or all-invalid result.
New versioned pipeline runs use strict Editorial mode. Old recorded runs retain
the accepted post-Classic fallback behavior; no unvalidated failed Classic draft
is supplied as a new independent source. A fault-injection contract test checks
that Editorial can start from the same complete frozen native/semantic/font
context after Classic preparation fails, with real Chromium and unchanged text
IDs. This is not a real-model quality benchmark or automatic production fallback.

### Shared mechanics, retained specialization

Shared: verified immutable resource snapshots, source media facts, semantic
membership, minimum readable font floors, bounded candidate/measurement control,
restoration before probes and final QA, actual final geometry/font auditing,
preservation/hard gates, cache and diagnostic contracts. Existing font metrics,
alpha masks/bounding boxes, geometry box helpers and final rendering are reused.

Specific: Classic intrinsic row/grid/process recipes, measured-timeline-rows.v1,
Editorial intent/spatial recipes, grammar/art augmentation, quality components,
original-margin/alternatives policy and legacy report facades. Group intrinsic
allocation formulas differ intentionally. They are not falsely unified by
changing accepted geometry. Classic's provisional intrinsic drafts can extend
beyond the canvas before adaptation: final strict validation occurs after
measurement/packing. Such drafts never become trusted originals or outputs.

### Measurement cache

`composition_measurement.py` owns the actual trusted Chromium algorithm. One
browser and two batched rounds per strategy are retained. The renderer exposes
a backward-compatible delegating function. An execution-scoped LRU stores only
intrinsic width and auto-height/font-size probe facts. Default retained serialized
payload budget is 4 MiB, configurable 0–8 MiB. This bound is not a claim about
total Python/JS/browser RSS; transient clones/copies still allocate memory.

Keys cover text/spans and native style, actual resource bytes/IDs, inherited
theme/language/canvas, effective width/size, browser version, measurement revision
and hashes of trusted renderer/template/style/font implementation files. Unverified
system fallback fonts disable reuse. Matching probes are reused within batches
and, with a supplied session, across strategies/slides. Text/style/width/theme,
same-ID changed font bytes and revision invalidation have actual Chromium tests.
Final positions, allocated heights, clipping, overlap and physical font use are
**always measured again**, including protected objects. Position/height changes
may reuse intrinsic facts while receiving fresh final overflow evidence.

### Checkpoints, cancellation and artifact size

New typography/art design runs record `shared-composition-run.v1`, engine revision
and actual implementation fingerprint. Each saved Classic/Editorial slide adds
an input envelope with source/policy/design/art/preferred/neighbor/resource hashes,
canvas/budgets, policy/strategy revisions, theme and relevant Classic prefix.
Resume compares these before skipping saved work. A different implementation,
font/raster or source cannot silently mix with the prefix. Host/browser-specific
measurement identity conservatively restricts cross-environment resume; restore
the recorded implementation/environment or start an explicit new design run.
Legacy runs without the additive contract keep previous hashes/resume semantics.

New runs share one bounded MeasurementSession through the existing pipeline;
cache facts are transient and may be rebuilt after resume. This is neither a
second scheduler nor persistent cross-project state. Both new Classic CPU calls
and existing Editorial calls drain the one bounded in-flight browser worker
before acknowledging cancellation. No worker writes user content itself.

Reports store compact columnar `final-geometry-facts.v1` measurements once per
candidate plus independent decisions and a hash/resource manifest. They do not
duplicate the full source snapshot in the new namespace. Existing checkpoint
input/output and up to three native alternatives are retained for exact resume
and future safe application; removing them would be a separate contract change.
Payload amplification is measured in the acceptance evidence, not assumed free.

## Stage 4.7.3 decision

Common mechanical orchestration is implemented. A global mixed-score selector,
global six-candidate budget and automatic cross-strategy production fallback are
**deferred**. The policies measure different artistic objectives and there is no
validated normalization that preserves all accepted choices. Compressing 6+6
into six would also discard accepted candidates. Independent complete-source
experiments are possible through the strict interface; they do not justify
changing default production ordering. A future planner must supply explicit
strategy eligibility, comparable ranking policy and a separately accepted budget.

## Evidence and acceptance

Owned artifacts: `test-results/shared-composition-core-v1/`. `baseline-manifest.json`
retains SHA/bytes of 272 accepted files, including all 45 PNGs/native decks,
source scenes, fonts/rasters, contact sheets/PDF and frozen/additional fixtures.
Baseline data are not edited. No new Qwen pixels, model weights, fonts or external
assets are generated/downloaded. GPU/LM Studio/providers stay unchanged.

Adapter, measurement-only and shared-mechanics replays each preserve **45/45 PNG
bytes and all six canonical native decks**. Classic-only extraction also preserves
six frozen Classic and six Editorial PNGs. Intermediate actual counters: 310 →
131 canvas width calls, 2,461 → 2,025 probe rect reads, final rect reads unchanged
at 1,635, still 45 browser sessions. Final after-counters and full checks are
recorded separately after execution-scoped caching/checkpoint integration.

The targeted context/cache/Editorial suite passed 24 tests; source/checkpoint/
strict failure/worker-drain tests and immutable context passed 14. The legacy
Classic/Editorial resume regression passed after preserving token dictionary
order. Full backend/clean clone, frontend/build/schema, final paired replay,
native editor/export and real Gemma acceptance are pending at this checkpoint.
Unit tests alone do not establish visual quality, latency improvement or leak
freedom. No Gamma-level quality claim is made by this architecture refactor.

## CanvasSpec Foundation and next steps

Keep the future CanvasSpec as a separate versioned geometry contract: physical
or logical dimensions, units, orientation, safe area and export conversion.
Audit/migrate schemas/Element bounds, Chromium viewport/CSS/PDF page size, editor
canvas transform, alpha world masks and fit-visible bounds together. Existing
typography policies are in px and require an explicit scale/unit policy. Existing
legacy geometry remains fixed in composition/typography/editorial recipes;
normalizing every coordinate now would violate the accepted visual contract.

Separate immutable semantic membership and content, design/art tokens, canvas
geometry, measured facts and placement policy. Future Rich components should
produce native IR plus intrinsic measure/fit/hard-constraint hooks shared by
strategies. Do not fork renderer, fonts, media/provider handling or preservation.
Document Flow needs a distinct pagination/continuation contract, not one huge
slide or content truncation. These are proposals only; Rich/Flow/Auto Repair and
full CanvasSpec migration are not implemented here.

Native Alternatives already contain editable Slide IR. A future API should expose
bounded metadata/thumbnails and an immutable source/revision/resource/policy
identity, revalidate current project revision and protection before preview/apply,
reject stale alternatives and use existing transactional revision/undo handling.
New internal envelopes can inform that manifest; they are not a published stable
Alternatives API and no unfinished UI is exposed.
