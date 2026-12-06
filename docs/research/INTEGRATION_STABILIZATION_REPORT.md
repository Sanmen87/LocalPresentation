# Phase 4.6.3 — Integration Stabilization & Final Acceptance

Completed 2026-12-06. Branch `integration/kimi-editorial-v1.1`, base review bundle
`6fcbba24cf69c1aea1491085bcead023e14a35b0`. Recommendation: **accept the stabilized
experimental checkpoint** for subsequent shared-core work. Legacy remains the
default; Editorial stays opt-in. No merge to main, provider replacement, scheduler
change or model/font/image download. No Gamma-level quality claim.

## Classic root cause and fix

The saved real Gemma first slide is a four-node process with one long explanation
attached to node g0 and a separate common explanation. Art grammar selects
`vertical_timeline`. Compiler preparation turns off the horizontal-process flag
and places groups into rows, but old typography adaptation divides remaining
height equally between rows. The minimum readable first row is taller than its
equal allocation; it is placed using the short row stride anyway. Natural-width
probes also center rows independently. All six spatial candidates share the same
grammar defect, so trying other layout families cannot resolve the collisions.

Actual deterministic reproduction from retained outline/scenes/specs/art policies
(no new Gemma calls), first selected/rejected geometry:

| Node | Before y / height | After y / height |
| --- | --- | --- |
| g0 | 203 / 133 | 203 / 125 |
| g1 | 284.250 / 64 | 343.312 / 56 |
| g2 | 365.500 / 64 | 415.312 / 56 |
| g3 | 446.750 / 64 | 487.312 / 56 |

Before: g0 ends at 336 and g1 begins at 284.25, overlapping by **51.75 px**.
Its explanatory text also intersects the next row/icon. These are real invalid
geometries, not false positives in the hard gate.

Fix in `backend/app/visual_grammar.py:98` and
`backend/app/typography_layout.py:109`: fixed available row width, actual measured
minimum content heights including label/body/padding/gaps, measured reservation
for common text, variable row budgets and cumulative row positions. Compact
density uses authored 12 px padding/16 px gaps instead of 16/24. This reduces
spacing, not minimum readable font sizes. Other grammars keep their prior path.
Reports record `layout_revision=measured-timeline-rows.v1`.

No topic/title/slide-ID special case, truncation, text rewrite or extra model
calls. Candidate/measurement bounds stay six/two per engine. No hard collision,
contrast, bounds, font-size or preservation criterion was weakened.

Evidence under `test-results/integration-stabilization/`:

- `classic-before.xml`: the regression fails against the old implementation.
- `frozen-before/failure.json`, rejected native candidates, PNG/PDF: deterministic
  six-candidate failure before the fix.
- `classic-after.xml`: same regression passes; it also exercises the Editorial
  handoff with actual Chromium.
- `frozen-final/`: all six retained slides now have valid Classic results
  (valid candidates **5/6/6/6/6/6**), then Editorial with zero fallback. Source IR,
  Classic/Editorial IR, reports, paired PDFs/PNGs/contact sheet retained.

Native input is reconstructed from frozen real provider evidence with stable QA
IDs in an isolated store because the failed production compose stage never
committed a completed native deck. Current local physical fonts are bound and
snapshotted. Windows offline and Linux web fixtures can resolve different local
faces; comparisons within each saved project use its verified embedded faces.

## Explicit object protection and stronger preservation

`backend/app/schemas.py:251` adds optional passive **IR 1.18**
`ObjectProtection` version 1.0: explicit provenance and independent
layout/style/content flags. No bulk authorship inference or SQL migration.
Legacy absence retains prior behavior; version promotion is monotonic. Old
readers need an upgrade; old projects are not rewritten at startup.

New manual editor objects carry user provenance and all three flags. A manual
edit on an existing object protects the edited category; property controls allow
independent changes. Human editing remains possible. All changes use existing
optimistic save and undo/redo history. Provenance describes the object creation
context, separately from image generation/source provenance.

Shared `backend/app/preservation.py:22` restores protected fields on private
candidates before final actual measurement. `:40` validates per-ID invariants;
`:62` verifies recorded PNG digest/decoded alpha against actual loader bytes.
`backend/app/composition_qa.py:13` is used by Classic and Editorial. Checks cover:

- ID-to-text association, native identity and semantic membership/endpoints;
- approved title/notes/source traceability and semantic kind;
- protected layout, visual styling, content and protection metadata itself;
- media asset identity, alpha, fit/crop/focal position, effects, prompts/traces;
- per-element built-in/physical font identity and existing font audit.

Adversarial text swaps now fail even when the text multiset is identical.
Protected fields reach the final Chromium measurement, rather than being
restored after scoring. Explicit markers supersede legacy shape heuristics.
Layout/style locks are independent: a styled panel may move while keeping its
appearance; layout protection additionally freezes geometry/layer/anchor.

Scoped layout tools reuse the protection/identity checks. Intentional unprotected
frame edits remain allowed. Legacy reflow can still replace unclassified,
unprotected decoration under its existing contract, but retains semantic nodes/
containers and explicitly marked objects.

A final endpoint regression found a post-validation bypass: `main.py` assigned a
new per-object AITrace after a valid tool proposal, even on content-protected
objects. `9732c19` keeps their original trace; the slide-level proposal trace
still records the edit. `trace-before.xml` fails before and `trace-after.xml`
passes after the fix. This narrow fix does not change planning, layout, providers
or GPU code. The complete clean-clone suite is repeated on this final application
revision, not only on the earlier 399-test checkpoint.

Scope/limits are documented in [Presentation IR](../PRESENTATION_IR.md). Flags
constrain automatic composition, not all explicit content replacement, whole
theme/template transformations, manual deletion or third-party code. TextStyle
role/dominance may be inferred while visible size/font/quoted formatting stays
protected. Parent locks do not implicitly lock all children. Infeasible locked
geometry still rejects candidates; no automatic unlock or weakened QA.
Legacy rasters without recorded digests retain owned asset identity; no
retrospective hash/provenance is fabricated.

Editorial implementation is now **`kimi-editorial-v1.1-stable.1`**. Completed old
native IR stays readable; incompatible old partial Editorial versions require
their pinned implementation instead of silent policy mixing. Existing Classic
completed prefixes retain their stored native results; new measured rows carry
the new layout diagnostic revision.

## Final regression results

| Check | Actual result |
| --- | --- |
| New clean `git clone --no-local`, imported module asserted inside clone | Final application/test commit `9732c19`, no local migration workaround files |
| Fresh empty DB migrations | 0020, exact expected count 40 authored templates; seed byte hashes verified in suite |
| Full clean-clone backend | **400 passed, 508.36 s**, two existing warnings; preceding 399-test run also passed |
| Frontend | **65 passed / 24 files**, 8.14 s; TypeScript/Vite build passed |
| Exported schemas | **27 current** |
| Six benchmark cases | **45 slides / 147 candidates / 133 native options / 7 original selections**, zero overflow/fallback |
| Accepted visual regression | **45/45 candidate PNG files byte-identical** to accepted Phase 4.6.2 renders |
| Dense technical case | New three-column text case passes actual measurement/export, `groups-open`, zero overflow |
| Explicit user object + Qwen RGBA | Protected ordinary semantic panel (not inferred from a shadow) remains exact; existing pixels/alpha/prompt/crop/effects preserved, no regeneration |
| Actual new-topic Gemma | Four technical slides complete with clean QA and real partial cancel/resume |
| Retained approved telemetry, fresh Gemma scene/spec planning | Six slides complete with clean QA and real partial cancel/resume |
| Native browser/editor | Protection undo/redo, text edit/undo/redo, reload, React/Python/Chromium connectors, 390 px width, zero JS errors |
| Native export | Actual PNG, HTML and two-page PDF, IR 1.18 + real-alpha asset |
| Legacy full browser flow | Real text generation, design, manual save/reload, full text regeneration, theme/language/mobile and three-page PDF pass |

Unit tests use isolated mock dependencies where appropriate; the two Gemma pilots
and legacy browser flow above used the installed real model through the live
backend. Offline archive replay is explicitly not described as new AI output.

The legacy run was slow: one Outline response reached 4096 completion tokens;
normal bounded provider processing continued and the complete smoke passed.
No provider parameters, model weights, user-owned instance or scheduler changed
to make it pass. `legacy-edited-presentation.pdf` is the tested export after the
manual title edit; `legacy-final-project.json` is after subsequent regeneration,
so these intentionally represent different checkpoints of that browser flow.

## Actual performance and resources

Six-case offline replay, before heavy real-model tests:

| Case | Slides | Editorial seconds | Paired rendering/total seconds |
| --- | ---: | ---: | ---: |
| educational | 7 | 4.171 | 7.132 |
| technical | 7 | 4.462 | 7.299 |
| corporate | 7 | 4.363 | 7.166 |
| media | 12 | 10.141 | 15.688 |
| artistic | 7 | 5.046 | 7.884 |
| heldout | 5 | 3.416 | 5.844 |

Before/after free host RAM samples for these decks span **16.14–16.57 GB**.
Editorial itself makes zero model/GPU calls. The post-stage still means bounded
Classic plus bounded Editorial search, potentially 6+6 candidates / 2+2 rounds;
this phase did not implement Shared Core or eliminate duplicate measurement.

Real model: **LM Studio / google/gemma-4-12b**, existing installation, single
running backend. No mock and no image inference:

| Pilot | Design requests | Summed model seconds | Prompt / completion tokens | Sampled design wall seconds | Editorial seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| approved telemetry replay | 12 | 150.310 | 17,428 / 2,344 | 204.822 | 2.921 |
| new technical held-out | 8 | 93.171 | 11,299 / 1,488 | 115.110 | 2.193 |

Held-out text generation is separate: one actual Outline request, **26.737 s**,
1,092 prompt / 627 completion tokens. Telemetry source is the identical approved
six-slide outline, not regenerated text. Design timing includes real cancellation/
resume and export-recovery bookkeeping; model sums are request latencies, not
whole-pipeline wall. Both saved completed prefixes match after resume. Current
Editorial timing reports completed work, not every discarded interruption cost.

All **316** retained pilot health polls return HTTP 200. Minimum sampled Windows
available RAM: telemetry **49,147,904 B**, held-out **3,081,207,808 B**. Telemetry
had 31 samples below 1 GiB during visual planning while full regression and other
QA work were also active. This is a material resource observation, not a memory
stability pass. Its cause is not established by these samples. Do not run heavy
acceptance tasks concurrently when checking production memory headroom. Docker
backend RAM observations describe its environment, not all Windows-host model
memory. No VRAM/peak process-memory profile or leak certification is claimed.
Existing GPU ownership/admission limits were preserved, not reimplemented.

## Visual result and user-data preservation

Inspected the new frozen six-slide Classic/Editorial sheet, both actual Gemma
sheets, explicit panel/Qwen comparison and native editor/export screenshots.
The former collision is gone. New technical output is legible; sparse layouts,
centered arrows on a retained original and small/repeated semantic icons remain
stylistic limitations. The held-out deck has a clear closing statement but some
large blank regions. Its generated engineering assertions still require normal
text review; layout acceptance is not factual certification of that text.

All 45 archived final PNGs match the previously inspected/accepted renders byte
for byte, confirming retained visual advantages without relying on unit scores.
The artistic fixture still deliberately changes style before Editorial; it is
not a pure layout-only comparison. Qwen asset reuse certifies preservation and
composition here, not new image-prompt quality.

Idle deployment created SQLite backup
`/studio/data/backups/before-workflow-7b754809de8f41dbb17af0d7be6afb60.sqlite3`.
All **10 existing tables / 7 existing projects / 40 templates** matched after
deployment. Final API fingerprints of all seven pre-phase projects (including
the four user projects) and templates match again. All writes targeted new QA
projects. Exact owned legacy smoke fixture was archived and removed; new
telemetry/held-out/native QA projects remain inspectable. Backend stayed running
during every generation and is healthy after acceptance.

Final provenance-fix deployment was also idle and guarded: backup
`/studio/data/backups/before-workflow-ccadbdd242b04812b1c174dc3c5c31ae.sqlite3`,
all ten existing tables / ten projects including new QA fixtures / 40 templates
unchanged. Native editor/protection/alpha/PNG/HTML/PDF checks passed again on
`9732c19`. There are no active queued/running runs at handoff.

## Commit separation and integration recommendation

| Group | Commit(s) |
| --- | --- |
| Standalone authored migration reproducibility | `03fb1d3` |
| Imported Editorial v1 / v1.1 | `4669544`, `a30edbf` |
| Independent review application fixes / review bundle | `26ba672`, `6fcbba2` |
| Classic blocker fix + actual failing regression | `5584f52` |
| Explicit protection + shared hard gates / IR 1.18 / controls | `38aba4b` |
| Adversarial and editor protection regression tests | `73715f0` |
| Protected provenance after scoped endpoint validation | `9732c19` |
| Final evidence helpers/documentation | Final handoff commit, SHA in artifact index and user response |

Real Gemma/legacy pilots ran on `73715f0`; final application revision `9732c19`
adds only the scoped-proposal provenance fix above. Final clean-clone regression
and native editor/export checks cover that revision; later changes extend only
acceptance helpers/documents. Provider/workflow/GPU-resource diff against the
review base is empty. Main remains `150294c`; source Kimi worktree unchanged.

Accept this experimental checkpoint for further development: the confirmed
Classic rollout blocker is fixed with unchanged strict gates and no archived
visual regression. Keep legacy default and obtain the separate user decision
before any main/default change. Remaining limits: resource headroom above,
heuristic 1.5-point margin, large native alternative/checkpoint payloads, bounded
manual-protection scope and fixed existing canvas contracts.

Future responsibilities/order/dependencies are in
[Design evolution ADR](../DESIGN_EVOLUTION_PLAN.md#phase-463-adr-boundaries-order-and-dependencies):
CompositionContext → measured-core/strategy adapters → bounded shared selection;
preservation → lazy alternatives; canvas context/physical units plus common
component measurement → Rich registry; CanvasSpec + measurable Rich blocks →
Document Flow. These subsystems were not implemented in this stabilization.

## Evidence and reproduction

Local ignored artifact root:
`D:/projects/prezentations/test-results/integration-stabilization/INDEX.md`.
Contains before/after native IR, actual failing/passing JUnit, six paired PDF/PNG
collections, frozen replay, actual Gemma checkpoints/token/RAM/health evidence,
native browser/alpha verification and legacy flow evidence. Binary assets stay
local; source-only clones do not contain benchmark font/image archives.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH="$PWD/.cache/ms-playwright"
.venv/Scripts/python -m pytest backend/tests
.venv/Scripts/python scripts/export-schemas.py --check
.venv/Scripts/python scripts/check-integration-stabilization.py --phase after --output test-results/another-owned-frozen-replay
.venv/Scripts/python scripts/check-kimi-review-extras.py --phase463
.venv/Scripts/python scripts/check-stabilization-evidence.py
```

Real web helpers: `check-stabilization-web.py --case telemetry|heldout`,
`smoke-kimi-native.py --phase463`, and standard `scripts/smoke.py`. They need
the installed model, running application and read-only owned-run helper copied
to backend `/tmp/read-owned-run.py`. Persistent QA state prevents accidental
extra model calls; archive that state/output before deliberately starting a
fresh pilot. Never point helper mutations at user project IDs. Clean-clone
verification must assert `app.__file__` and use the clone's backend on PYTHONPATH.
