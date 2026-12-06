# Phase 4.6.2 — Independent Kimi Editorial v1.1 review

Historical review checkpoint. Follow-up fixes and final stabilization acceptance
are recorded in [Phase 4.6.3](INTEGRATION_STABILIZATION_REPORT.md).

Completed 2026-12-06. Recommendation: **accept with remarks as an experimental
opt-in integration**. Do not change the default or merge into main before user
acceptance. The original source has confirmed defects; this recommendation
applies to the corrected integration, not the unmodified experimental branch.

Source reviewed: `5791f9d` (`4d22fb7` plus v1.1), base `150294c`.
Integration branch: `integration/kimi-editorial-v1.1`.
Independent reproducibility fix: **`03fb1d3`**. Kimi imports: `4669544`, `a30edbf`.
Independent application fixes: **`26ba672`**. Recorded engine version:
`kimi-editorial-v1.1-review.1`; opt-in flag remains `kimi-editorial-v1`.
Main remains `150294c`; source worktree remains `5791f9d` and was not edited.

## Scope and actual execution

Read all five requested reports/contracts, their actual Git diff, benchmark IR,
scenes, fonts/assets, PDFs and contact sheets. Reviewed layout, ranking, shared
measurement/gates, pipeline/checkpoints, schemas and both connector renderers.
Prepared the plan before code changes; touched experimental_engine/layout/quality,
pipeline, schemas, the shared typography measurement hook, tests and documentation.
Imported additive connector/schema/API contracts from the reviewed branch.
No image-provider, authored image workflow or GPU-resource implementation changed.

Replayed six cases before fixes and after integration. Added adversarial native-IR
checks, two extra rendered acceptance cases, two actual installed-Gemma attempts,
real partial cancellation/resume, native editor/PNG/HTML/PDF checks and normal
legacy browser smoke. All project mutations used separate named QA fixtures.
No new weights/fonts/assets downloaded, image inference or cloud AI used.

## Findings, severity and disposition

Source references in the first column are to reviewed commit `5791f9d`. Current
fix locations refer to `26ba672`. P1 is an integration blocker; P2 is a material
limitation/defect; P3 is documentation/diagnostic inconsistency.

| Severity | Confirmed finding and source | Disposition / independent evidence |
| --- | --- | --- |
| P1 | Fresh clones lack four authored migration JSON because `.gitignore:23` ignores every `data/` directory | Fixed independently in `03fb1d3`. Actual clean main clone raises `FileNotFoundError: soft_corners.json`; fixed clean clone reaches migration 0020 and exact 40 template IDs. |
| P1 | `original` is modified by alpha fitting and may acquire a composition contract: `experimental_engine.py:28`, `experimental_layout.py:139` | Fixed at current `experimental_engine.py:67`, `experimental_layout.py:143`, `renderers/engine.py:124`. Original bypasses enlargement, typography probes/adaptation and contract insertion, but receives final actual measurement/gates. Adversarial real-Chromium test fails before and passes after. |
| P1 | A valid two-dimensional decorative user shape attached to a semantic group becomes a four-pixel rule: `experimental_layout.py:271` | Fixed conservatively in current `experimental_layout.py:12` and engine adaptation guard at `experimental_engine.py:81`. Preserve standalone/nontrivially effected shapes verbatim. Independent failing-before test plus actual orange user object/Qwen editor/export case. Ordinary semantic panels remain restylable; see limitation below. |
| P2 | Titleless native slide raises uncaught `StopIteration`: `experimental_layout.py:136` | Fixed with bounded rejection/fallback. Independent test confirms exact native source is retained. |
| P2 | Resume hashes a checkpoint input against itself rather than authoritative compose input: `pipeline.py:549` | Fixed in current `experimental_engine.py:28` and `pipeline.py:536`, before CPU work. Check source content/hash, prefix length, slide identity and engine version. Source/version tampering tests and real partial resume pass. |
| P2 | IR 1.17 with alpha but without a left anchor can be downgraded to 1.16: `schemas.py:383` | Fixed by monotonic version promotion at current `schemas.py:383`. Old IR remains readable; startup does not rewrite user rows/templates. |
| P2 | Original/editorial scores use different strategy-label-dependent optical, density, restraint and media rewards: `experimental_quality.py:65` and following scoring branches | Corrected to measured geometry, shared narrative/intent context and actual original alpha area. Current `experimental_quality.py:65`, `:115`; identical-geometry check passes. Rhythm remains an explicit neighbour-dependent preference, not a perceptual guarantee. |
| P2 | Keeping only the top Pareto options can omit the selected conservative original: `experimental_engine.py:97` | Current `experimental_engine.py:123` retains selected + valid original, then other highest-scored native options, at most three. Benchmark options increase from 102 to 133. |
| P2 | Cancelling `asyncio.to_thread` acknowledges cancellation while Chromium CPU work may still run: `pipeline.py:543` | Current `experimental_engine.py:40` shields/drains one bounded in-flight measurement before acknowledgement/resume. Event-based test and real interrupted web run pass. No DB writes occur in the worker. Cancellation acknowledgement can wait for that bounded slide operation. |
| P1 for broad rollout, inherited | A valid new technical Gemma run fails in Classic typography **before Editorial**: current `pipeline.py:419`, `:459`; `typography_engine.py:46` | Reproduced through the one live backend. All Classic candidates reject group/content/icon collisions on a process scene. Failed safely; approved storyboard and diagnostics retained. Editorial post-stage cannot rescue this upstream failure. Not hidden by changing approved content or weakening gates. Requires a separate Classic/preparation fix before general rollout. |
| P2, open | Semantic panels/plain lines have no explicit user-authorship/protection marker | Current preservation is conservative inference from purpose/effects/geometry. An ordinary manually styled semantic panel can still be restyled by opt-in design. Add explicit object protection/provenance before promising arbitrary manual-layout preservation. |
| P2, open | Full native alternatives amplify checkpoints/reports: current `experimental_engine.py:131`, `pipeline.py:547` | Measured 0.30–1.06 MB per deck report, maximum 70,379 bytes per compact slide report. Prefix mirrors repeatedly serialize accumulated data. No 100-slide interactive latency/storage claim; propose lazy manifests and byte budgets. |
| P3 | Prior v1.1 report's media row says 57 candidates, while actual artifacts contain 48 | Independent replay confirms total 147. Historical source report retained; this report uses measured artifact totals. |

Before-fix evidence: `test-results/kimi-independent-review/confirmed-defects-before.xml`
(three failing independent checks). Seven additional independent checks are now
part of the integrated backend suite. The inherited hard gate checks text as a
multiset; current authored strategies clone IDs/text and independently verified
ID-to-text equality passes all fixtures. A future alternative application API
must enforce ID-to-text association, not rely on that multiset alone.

## Fresh-clone reproducibility

`03fb1d3` contains only ignore/attribute rules, the four exact authored migration
inputs, their manifest/readme and a verification test. The broad runtime ignore
remains; only reviewed inputs are admitted. Explicit `-text` attributes preserve
original CRLF bytes despite global `text=auto eol=lf`.

| File | Bytes | SHA256 |
| --- | ---: | --- |
| soft_corners.json | 5,548 | `fcfbc07690a62be580090f341100e37e30d72e4bd5580c3222af149cad0bd05d` |
| template_catalog.json | 157,368 | `ee393b004bfa4c9616f5cbace17b8a1e84edca8f63d59fa60a5b824069489fe4` |
| template_catalog_curated.json | 1,051,069 | `86ca2a89c9d2326b14ceb9941679f658dd8e3e8d52555c5ed320652e7d965f56` |
| template_catalog_expansion.json | 241,140 | `ef403d0fb2d01588e4e86177b7e17ca6615a87b51d405b9a7236ced39583f406` |

Inspected authored provenance (`source_provider=manual`), 40 unique built-in IDs
and absence of nonempty asset/font/project/image-generation/user provenance.
Migration readers 0006/0007/0012/0013 and template IDs are unchanged. No existing
user DB was migrated, repaired or reseeded as part of this fix.

Used `git clone --no-local`, first at isolated fix `03fb1d3`, then fast-forwarded
the clean checkout to application fixes `26ba672`. Asserted imported `app` resides
inside that clone. Reused installed dependencies/Chromium, **no copied JSON
workarounds**. New empty DB reaches 0020 with exact 40 catalog IDs.

- Fix-only clean-clone suite: **365 passed, 462.21 s**.
- Integrated clean-clone suite: **384 passed, 503.40 s**.
- Two existing warnings in both; no failing tests.
- Evidence: `fresh-clone-before.json`, `fresh-clone-baseline.xml`,
  `fresh-clone-integrated.xml` under the independent artifact root.

## Independent benchmark and performance

Artifact root: `test-results/kimi-independent-review/` (local, ignored by Git).
`unmodified-replay/` is the actual reviewed source replay; `integrated-replay/`
is the corrected implementation. Both: **45 slides, 147 candidates, 7 original
selections, zero reported text overflow/fallback**. Before: 102 native options;
after: **133**. All 45 original candidates passed actual hard gates after fixes.

| Case | Slides | Candidates | Editorial wall s | Full paired export s | Original | Native options | Report bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| educational | 7 | 21 | 4.516 | 7.545 | 0 | 21 | 481,183 |
| technical | 7 | 21 | 4.318 | 7.276 | 0 | 21 | 453,402 |
| corporate | 7 | 21 | 4.469 | 7.333 | 0 | 21 | 491,648 |
| media | 12 | 48 | 9.355 | 15.116 | 7 | 34 | 1,056,841 |
| artistic | 7 | 21 | 4.717 | 7.561 | 0 | 21 | 481,061 |
| heldout | 5 | 15 | 3.012 | 5.291 | 0 | 15 | 301,057 |

CPU process-time measurements for Editorial: 0.172–1.172 s/deck. These exclude
child Chromium CPU time and are not whole-machine CPU usage. Before/after free
host RAM samples span 16.20–16.60 GB; they are not peak process-memory or leak
measurements. Editorial itself makes **zero model/GPU calls**. It reuses existing
local font files verified by SHA; missing benchmark font copies were recovered
from existing archives by the same SHA, without font substitution/download.

At most six candidates/two measurement rounds **per engine**. Opt-in pipeline
still performs Classic then Editorial, potentially 6+6 / 2+2. No global six/two
claim. This duplicated work motivates a future shared strategy interface.

The 1.5-point original margin has no perceptual calibration. Frozen-score
sensitivity (not a rerun with changed neighbour history): margin 0 selects 4
originals; 1.5 selects 7; 3 selects 8. Three choices change at 0, one at 3 compared
with 1.5. Retain the conservative recorded default for the pilot, not as proof
that 1.5 equals a meaningful human quality difference.

Additional paired renders:

- `additional/dense-telemetry/`: new dense three-column technical slide,
  approximately 750 Cyrillic characters; measured `groups-open`, zero overflow.
- `additional/user-objects-qwen/`: real existing RGBA cutout plus manual orange
  rounded/shadowed shape; `media-stacked-left`. Shape IR remains exact; image
  provenance, alpha, effects, crop/focal values preserved. No regeneration.

## Actual Gemma, interruption, browser and export

Used installed **LM Studio / google/gemma-4-12b**, through HTTP to the one existing
backend. No mock provider or parallel app instance. No application stop during
generation. Preserved image providers, Qwen default/SDXL fallback, shared GPU
leases and research/commercial restrictions.

| Owned case | Actual outcome | Requests: text + scene/spec | Summed model s | Prompt / completion tokens | Sampled design wall s | Minimum free host RAM |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| new telemetry topic, 6 slides | Failed Classic compose before Editorial; full evidence retained | 1 + 12 | 41.348 + 146.969 | 18,528 / 3,381 | 172.591 | 2,175,627,264 B |
| new park observation topic, 3 slides | Complete with real partial cancel/resume; PDF/HTML/PNG | 1 + 6 | 18.713 + 66.870 | 9,381 / 1,484 | 87.710 | 5,743,595,520 B |

Model seconds sum reported request latency; sampled wall starts with design and
excludes text generation. Park wall includes cancellation/resume. Completed
Editorial time 1.574 s / 9 candidates, zero fallback, clean actual QA. The saved
one-slide prefix is byte-equivalent as JSON after resume: completed slides were
not recomputed. Unfinished per-slide CPU work drains before acknowledgement.
Current reports measure completed work, not all discarded interruption cost.

All 265 retained health samples across the two design attempts return HTTP 200.
Provider UTF-8 diagnostics report no suspicious strings. Approved Park title and
bullets are present verbatim in native IR and in extracted PDF text ignoring
layout whitespace. No image inference requests occurred. VRAM/peak GPU memory
was not profiled in this review; host RAM samples must not be presented as VRAM.

Additional real web checks in `web-native/`: upload/reuse archived Qwen PNG and
physical fonts into an owned fixture, verify decoded/persisted alpha, two-slide
PDF/HTML/PNG, React/Python/Chromium connector-coordinate parity, editor
edit/undo/redo/undo/reload, 390 px mobile width and zero JS errors. Original
source IR is unchanged after undo. Asset upload creates an owned asset ID;
source pixels/alpha hash and trace are retained rather than fabricating a new
generation. Native image provenance remains in the IR.

Normal legacy `scripts/smoke.py` also passes real generation, editing/reload,
scoped regeneration, mobile checks and **3-page PDF**. Exact owned smoke fixture
was removed after the check; other QA projects/evidence remain inspectable.
All four original user projects and 40 templates match captured fingerprints.
Idle deployment of the integration preserved all ten existing SQLite tables;
backup path is recorded in local deployment evidence. Runtime providers/settings
were not switched by this review. Backend remains healthy on port 8080.

Frontend **62 tests / 23 files passed**, production TypeScript/Vite Docker build
passed (existing bundle-size warning), **27 exported schemas current**.

## Actual visual assessment

Independently inspected all six comparison contact sheets covering 45 paired
pages, both additional sheets, the real Park sheet and a full-size process page.
Targeted native editor screenshots and actual exported PDFs/PNGs are retained.
This is not a claim that every one of the 45 full-resolution pages received
individual detailed inspection.

- Educational: stronger title/statement scale and clearer process spine.
- Technical: more readable groups/comparison; some large empty regions and
  uneven title/body emphasis remain, especially the sparse technical fifth page.
- Corporate: native metric/content associations remain; open groups reduce
  unnecessary panels but do not solve every sparse composition.
- Media: seven originals correctly retained; cutout/media stack variants improve
  scale on selected pages, without discarding transparent rasters or prompt trace.
- Artistic: intentional palette/font changes precede Editorial in this inherited
  fixture. It is not a controlled layout-only comparison. Preservation is checked
  against its actual art-directed input, not the differently styled baseline.
- Held-out and new Park topic: no content-specific conditions found; real new-topic
  run is legible but has repetitive statement treatment. Passing this small case
  does not cancel the separate real technical failure.

No Gamma-equivalence claim. Score/overflow success does not establish artistic
quality; arbitrary diagrams, complex connector crossings and all manual styling
have not been certified by these fixtures.

## Integration and future architecture

Keep Editorial as a transitional opt-in post-stage. Long-term recommendation:
**Classic, Editorial and Rich layout strategies over a shared measured core**,
not two independent end-to-end engines. Share source/preservation constraints,
semantic groups, text/media measurements, gates, renderer and checkpoints;
version strategy-specific soft quality. No premature large refactor performed.

Detailed proposal: [Design evolution plan](../DESIGN_EVOLUTION_PLAN.md). It covers:

- Native alternatives manifest/lazy IR/thumbnail cache; draft + revision + content
  and resource fingerprints, stale rejection, one undo transaction and normal
  optimistic save. Full alternatives UI/apply endpoints are **not implemented**.
- Versioned CanvasSpec with physical units, dimensions, density and legacy
  1280×720 adapter; shared context through schemas, bounds, React, typography,
  alpha, Chromium and PDF. Current IR/viewport/PDF/bounds still fixed. A4 and
  arbitrary canvases have **not** been implemented or rendered here.
- Shared typed editable Rich Visual Components with stable child IDs and design
  tokens; a separate future Flow/pagination contract. No Rich/Flow rollout.

IR 1.17 is additive, with `connector_anchor=auto|left|center`; legacy remains
auto, center uses the existing centered vertical path, left affects unrotated
vertical routing. Horizontal and rotated-endpoint behavior retains the existing
algorithm. No SQL migration; old readers require upgrade for 1.17 rather than a
promise of reverse compatibility. No generated executable HTML/CSS/JS accepted.

Completed native IR remains readable across engine revisions. Old partial
experimental checkpoints require their pinned implementation; the new engine
rejects an old version explicitly rather than mixing policies on resume.
Conservative fallback retains source when no candidate passes; infrastructure
or invalid font/renderer failures are not disguised as successful quality checks.

## Evidence and reproduction

Local artifact root: `D:/projects/prezentations/test-results/kimi-independent-review`.
Each replay case has baseline/candidate IR, semantic source, physical font/asset
snapshots, individual PNGs, paired contact sheet, PDFs, decisions, quality and
performance JSON. `evidence-summary.json` verifies ID-to-text/group/endpoints,
fonts and image metadata, counts options, evaluates frozen margin sensitivity
and records actual request/host-memory data.

Application fixes checked at `26ba672`; final review-bundle SHA is supplied in
the handoff. Separate reproducibility patch and integration patch are saved
locally as `reproducibility.patch` / `integration.patch`. Integration patch base
is `03fb1d3`, so authored migration recovery is independently reviewable.

Reproduction commands (Windows, repository root):

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH="$PWD/.cache/ms-playwright"
.venv/Scripts/python -m pytest backend/tests
.venv/Scripts/python scripts/export-schemas.py --check
.venv/Scripts/python scripts/check-kimi-design.py --source-root test-results --output test-results/kimi-independent-review/replay-new
.venv/Scripts/python scripts/check-kimi-review-extras.py
.venv/Scripts/python scripts/kimi-review/summarize.py
```

Fresh-clone checks must explicitly set PYTHONPATH to that clone's backend and
assert `app.__file__`; do not accidentally test the editable-installed root.
The benchmark needs retained owned input/font/asset archives; a source-only Git
clone does not include ignored benchmark binaries. Migration/backend tests do
not require those local benchmark archives. Backend dependencies and installed
Chromium are prerequisites, not migration workaround files.

Real web reproduction uses `scripts/check-kimi-integration-web.py --case park`
or `--case telemetry`, the single running app and installed Gemma. First copy
`scripts/kimi-review/read-owned-run.py` to backend `/tmp/read-owned-run.py` for
strictly read-only, owned-run evidence inspection. Helpers persist their fixture
state: reusing retained completed state verifies/reuses it, not a fresh model
run. Archive the state/output first when deliberately starting a new pilot.
`scripts/smoke-kimi-native.py` checks existing assets through the live editor.
These are real environment acceptance tools, not replacements for unit tests.

Remaining rollout conditions: diagnose upstream technical Classic failure,
agree manual-object protection policy, review actual visuals and decide whether
to authorize a later integration/default change. No merge to main performed.
