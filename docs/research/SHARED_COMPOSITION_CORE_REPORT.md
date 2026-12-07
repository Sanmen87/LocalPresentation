# Phase 4.7 — Shared Measured Composition Core

Status: regression, clean-clone migration, paired visual/native, editor/export
and real installed-Gemma cancel/resume acceptance passed. Final review bundle is
ready for review; no main merge is authorized by this phase.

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
order. Final application checkpoint: **633b6a0**.

- Backend: **424 passed**, two existing dependency warnings, **520.41 s**.
- Frontend: **65 passed** in 24 files, **11.94 s**; production build passed in
  2.68 s, retaining the existing >500 kB JS chunk warning. **27 schemas** checked.
- Fresh clone of 633b6a0: actual app module resolves inside clone, all four
  authored migration files match byte lengths/SHA, migrations reach 0020 with
  40 templates and zero projects; repeat migration preserves all template rows.
  No workaround files or existing user database are used for that check.
- Final six-case replay: **45/45 PNG bytes**, all six complete canonical native
  decks, candidate reports/scores/selections and native alternatives identical.
  All **272 baseline files** still match the preserved manifest.
- Frozen actual-Gemma replay: six Classic + six Editorial PNGs exact. Dense
  technical and explicitly protected user objects/Qwen RGBA: both PNGs exact.
- Real native editor: existing alpha-channel pixels retained, React/Chromium
  connector points equal, protection toggles and text undo/redo/reload work,
  PNG/HTML/PDF export succeeds, two PDF pages, 390 px viewport, zero JS errors.
- Docker was already stopped before web acceptance. Started the existing
  installation, backed up SQLite to
  `/studio/data/backups/before-workflow-fd228e66167f47eca71cc63b8ce46cc3.sqlite3`,
  deployed one backend and verified all ten existing tables unchanged:
  ten projects, 40 templates, migration 0020. Providers/models/GPU policy unchanged.

Unit tests alone do not establish visual quality, latency improvement or leak
freedom. No Gamma-level quality claim is made by this architecture refactor.

### Real installed Gemma and visual review

Owned new project `QA Phase 4.7 heldout`, model **google/gemma-4-12b**, provider
LM Studio, actual approved four-slide educational topic about checking sources.
Text run **56.357642 s**, design run including real cancel/resume **121.915724 s**
(database creation/update timestamps). Ten actual provider requests: one text,
four semantic scenes, five spatial requests including **one existing bounded
schema retry**. Total 13,938 prompt / 2,211 completion tokens, 124.812 s summed
provider latency. Cached-token telemetry was unavailable, not inferred as zero.
The semantic/spatial call count is unrelated to candidate count; the shared core
adds no inference calls.

Classic measured 24 candidates in **3.9168 s**; Editorial measured 12 in **1.6672 s**
for the retained final reports. Cancellation occurred after a nonempty Editorial
prefix; resume reused that prefix with its exact report, source, resource/policy
envelope and native result. QA reports zero text overflows, contrast issues or
coverage repairs; approved title/bullet content remains unchanged. PNG/HTML/PDF
were actually exported. The application backend stayed running throughout.

All **130 health samples** returned 200. Fifty passive Docker memory samples,
zero sampler errors: peak backend memory **414,397,235 bytes**; minimum host
available memory **3,139,309,568 bytes**. Docker stats is container memory, not GPU
VRAM telemetry. No heavy regression ran alongside this actual AI study. Final
compact design artifacts: **345,742 bytes**. No new image generation; native
composers make zero direct GPU calls, while the actual provider requests use the
existing LM Studio/GPU ownership path. No long-duration leak claim is made.

Read-only verification confirms all eleven projects present before this run
(the original ten plus the owned native editor fixture) and the template library
unchanged. Only named owned Phase 4.7 QA records are created/edited. The final
independent comparison also confirms all original ten project hashes/template
hash unchanged. Both named QA projects remain for review. The separately owned
generic browser smoke project was archived to trash after its successful run.
No active runs remain; one healthy application backend remains available.

Generic `scripts/smoke.py` against the real web deployment also passed: three
slides, three-page PDF, 390 px viewport and zero JS errors. The fresh Gemma deck
separately verifies all approved titles/bullets verbatim, four PDF pages and all
PNG dimensions equal to the current legacy canvas.

Individually inspected all six final contact sheets, dense technical and protected
Qwen comparisons, and the four fresh Gemma slides. Existing dark/light palettes,
semantic groups, connector spines, alpha cutout and photographic treatments are
preserved. Dense technical prose remains visually dense; long technical headings
are smaller than sparse statement slides. These are retained baseline limits,
not new artistic improvements. The fresh Gemma deck is readable with no visible
clipping/critical overlaps, but all four scenes use two-column comparison groups:
its rhythm remains repetitive. No automatic taste/rhythm repair is introduced
under this refactor. The evidence supports preservation and working execution,
not a claim of commercial-generator design quality.

### Actual work, timing and memory

The final 45-slide Editorial replay has **147 candidates**, **45 browser sessions**
and **90 rounds**, unchanged. Requested size probes remain 2,461; actual unique
probes are **2,025**, with **436 hits**. Intrinsic-width requests have **131 misses /
179 hits**, instead of 310 actual width calls before. Instrumented final geometry
rect reads remain **1,635**, uncached. Native options total 133, with seven original
selections. Frozen score sensitivity chooses originals 4/7/8 times at margins
0/1.5/3; that would alter 3/0/1 production decisions. Margin stays 1.5.

Across all six Editorial cases, measured algorithm time is **29.9808 → 30.1660 s**.
Individual case changes have both signs; there is no demonstrated end-to-end
latency improvement from that ordered replay. The first baseline export also
contains cold-start cost, so total export timings are not treated as speed proof.

Sequential frozen 6-slide Classic → Editorial study loaded the accepted app
9732c19 from its existing clean checkout, then the feature implementation, with
the same trusted fixture, physical faces and browser. No heavy tests/AI were
running and Docker was still stopped for both measurements.

| Metric | Accepted application | Shared core |
| --- | ---: | ---: |
| Classic candidates / browsers / rounds | 36 / 6 / 12 | 36 / 6 / 12 |
| Editorial candidates / browsers / rounds | 18 / 6 / 12 | 18 / 6 / 12 |
| Classic algorithm seconds / CPU seconds | 5.0334 / 1.0311 | 4.6114 / 0.9063 |
| Editorial algorithm seconds / CPU seconds | 4.2686 / 0.6096 | 4.2464 / 0.5001 |
| Total algorithm seconds | 9.3020 | 8.8578 |
| Entire study seconds, including fixture setup/serialization | 13.8897 | 13.5548 |
| Peak Python RSS, bytes | 141,910,016 | 142,295,040 |
| Peak summed child RSS, bytes | 367,988,736 | 374,005,760 |
| Minimum host available RAM, bytes | 17,276,391,424 | 17,384,906,752 |
| LLM / GPU calls | 0 / 0 | 0 / 0 |

Shared session retains 111,733 serialized bytes / 796 facts, zero evictions,
under its 4,194,304-byte cap. Classic requested 1,092 probes: 486 actual misses /
606 hits. Editorial requested 354: 282 misses / 72 hits. The old implementation
does not expose per-slide actual counters; its requested counts are labeled
as requests, not fabricated zeros. The independent instrumented 45-slide study
above measures actual calls for both versions.

This is one sequential study, not a significance or long-duration leak test.
Summed child RSS double-counts shared pages; it is not unique physical RAM.

### Checkpoint payload cost

An offline serialization study uses the **same 45 accepted source/selected native
slides**, actual old/new checkpoint envelope shapes, measured reports and real
font/raster fingerprints. Both partial readers and new dependency identities
validate. This is separate from the real web cancel/resume acceptance; it does
not pretend to be a database or model run.

| Case | Legacy checkpoint bytes | Shared checkpoint bytes |
| --- | ---: | ---: |
| Educational | 385,281 | 436,284 |
| Technical | 364,210 | 413,392 |
| Corporate | 392,582 | 443,596 |
| Media | 876,539 | 986,281 |
| Artistic | 385,162 | 436,222 |
| Held-out | 240,222 | 273,548 |
| Total | **2,643,996** | **2,989,323** |

Actual checkpoint serialization grows **13.06%** to retain measurement facts and
safe dependency envelopes. Compact report totals grow 1,735,849 → 2,001,241 bytes.
The existing source/selected/native-alternative copies remain; their removal or
lazy manifests are future storage work, not claimed optimization in this phase.

## CanvasSpec Foundation and next steps

Keep the future CanvasSpec as a separate versioned geometry contract: physical
or logical dimensions, units, orientation, safe area and export conversion.
Audit/migrate schemas/Element bounds, Chromium viewport/CSS/PDF page size, editor
canvas transform, alpha world masks and fit-visible bounds together. Existing
typography policies are in px and require an explicit scale/unit policy. Existing
legacy geometry remains fixed in composition/typography/editorial recipes;
normalizing every coordinate now would violate the accepted visual contract.

Concrete remaining sites: `schemas.Element` bounds and `Presentation` literal
dimensions; `composition_layouts.arrange` and `typography_layout` media/grid/row
recipes; `experimental_layout.prepare/adapt` and media hero slots;
`composition_qa.assess` bounds/area normalization; `alpha_geometry.world_mask`
and `fit_visible`; `renderers.engine.rendered_page` viewport; `deck.html.j2`
slide/CSS/@page sizes; `SlideCanvas.tsx` scale/drag/resize clamps; and
`typography_policy.BOUNDS` / `typography_layout.preferred_size` in px. Existing
normalized quality arithmetic alone does not provide A4 or physical-unit support.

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
