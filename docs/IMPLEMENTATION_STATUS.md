# Implementation status

## Adaptive Templates 2.0 · experimental worktree · 2026-12-13

Branch `experiment/adaptive-templates-v2` from `027d0c3`.
[Audit of 40 families](research/ADAPTIVE_V2_AUDIT.md) ·
[Authoring guide and schema](ADAPTIVE_TEMPLATE_AUTHORING_GUIDE.md) ·
[Visual review, performance, limitations and reproduction](research/ADAPTIVE_V2_ACCEPTANCE.md).

Five opt-in Professional families use the existing template library, frozen
snapshots, Creative/Rich operators and measured native IR 1.20. Use a new
standard landscape project after text approval. Existing presentations,
A4 and redesign stay outside this pilot. The UI offers an authored pass or
a bounded local model choice. Web image creation remains manual.

Three real Gemma plans and 15 Vision reviews were recorded. Vision did
not modify the pages. Three sequential research-only Qwen trials confirmed
release, only the last satisfied both subject count and lettering criteria.
The original 120-page catalog, 90 double-rendered component cases, 95
verified comparison pages including C/D duplicates, five separate dense
examples and three browser runs are documented in the review. Some editorial
comparisons still work better in Legacy. No production default, model,
scheduler or user project was changed.

Final backend suite passed 519 tests in 671.27 s with 13 warnings.
Frontend passed 73 tests across 26 files. The build passed with a chunk
size warning. The final browser run checked the gallery filter, saved
edit, reload and text on all five PDF pages. LM Studio was empty after
the verified unload.

## Composition-aware art direction · isolated research · 2026-12-13

See [paired visual audit, findings, measurements and reproduction](research/COMPOSITION_AWARE_ART.md).
Branch `experiment/composition-aware-art-v1` from `6a1d577`. Two eight-page
native IR 1.20 decks use one authored art plan and the existing measured core.
Four original JPEGs versus four selected Qwen XPU outputs from six local jobs.
All 68 text regions matched pixel-for-pixel, four controls were identical,
and 16 SQLite reloads reproduced the page pixels. Both exports recovered all
approved text. Real Gemma reviewed 20 unique images. All five provider leases
reported verified unload. 78 targeted tests passed with two warnings. Full
regression and browser editor acceptance were outside this run. Low host RAM,
unreliable Vision classifications and subject-count deviations remain open.
No production registration, model, scheduler, renderer or main-branch change.

## Creative Visual Toolkit v1 · experimental worktree · 2026-12-13

From ddbec52, offline only. See [visual review and reproduction](research/CREATIVE_VISUAL_TOOLKIT_REPORT.md).
Experimental Canvas IR 1.20 supports bounded numeric graphic layers. The shared
measured engine compiled 46 authored variants, with exact native replay. Separate
local Gemma study produced 18 initial and six alternative intents. Five sources
were compared across A–F, plus eight ablations. The editor used the built React app
with isolated FastAPI TestClient transport. 487 existing backend tests plus 17
new tests in a separate run, 70 frontend tests, build and 29 schema checks passed.
All 45 accepted legacy PNGs, six native decks, 133 alternatives and 33 page PNGs
matched. The default generation path does not select Creative. No deployment.

## Main consolidation v1 - independent acceptance - 2026-12-13

- Integration source: main `f110c30`, Kimi `eedb33e`; Editorial `2315b5a` was already
  integrated. Merge `69a1095` and hardening `a1b4337` are reviewed without merging
  unrelated provider/Qwen branches. Stable default and existing providers are unchanged.
- Backend **487 passed** (480.24 s); frontend **70 passed**, production build passed;
  **29 schemas** current. Clean clone reaches migration 0020 / 40 templates / zero
  projects and idempotent repeat. Frozen replay retains 45/45 PNG, six native decks,
  scores/candidates and 133 alternatives exactly, with unchanged Chromium counters.
- Contract hardening covers unknown/missing/reused bindings, media refs, physical safe
  space, treatment implementation, generated-ID collisions, original-source binding,
  layer safety and connector/text intersections. Failing/passing evidence is preserved.
- Final Rich and A/B/C/D visual replays passed after hardening, including A4 commercial,
  custom canvas, dense text, protected Qwen RGBA and offline no-JS oracle. Declarative
  production resume is not claimed. Real unfamiliar Gemma plans correctly refused after
  bounded retries; earlier successful measured plan remains experimental evidence.
- User brief/presentation/template/asset content is preserved. Prior QA archive metadata
  and additions are separately identified in `user-data-preservation.json`; integration
  made no live database writes and left the existing backend running.
- Full independent report: `docs/research/MAIN_CONSOLIDATION_V1.md`; visual index:
  `test-results/main-consolidation-v1/INDEX.md`. Final main/tag SHAs are recorded after merge.

## Stable source release v0.1.0 — user acceptance — 2026-12-06

- User accepted Phase 4.6.3 and explicitly authorized merging the integration
  into main and publishing a stable source release. Accepted review bundle:
  `95d4e0f`; application code tested at `9732c19`. Release preparation changes
  documentation only; existing package/API/UI version stays 0.1.0.
- Legacy default, Editorial opt-in, Qwen experimental/license controls and GPU
  ownership remain unchanged. Models, user databases, local QA archives and
  configuration secrets are not part of the source release.
- [Release notes](releases/v0.1.0.md) record checks and remaining limitations.

## Additional layout-expressiveness research - 2026-12-12

- Isolated `generative-layout-plan.v1`, native `visual-component-compiler.v1` and
  `declarative-generative.v1` implemented without production pipeline or IR 1.19 changes.
  Plans cover relative frames/anchors/priority/layers/nested visual groups/relations;
  exact geometry, typography, alpha and mandatory gates remain in the shared core.
- Final A/B/C/D corpus: **31 pages per strategy** across nine A4/16:9/Qwen/commercial
  cases. Same-ID normalized frame delta: Editorial/Classic **0**, Rich/Classic **0.11599**,
  Declarative/Classic **0.14535**, Declarative/Rich **0.09137**. D adds native editable
  geometry, not only new scores or layout-family labels.
- Offline static HTML oracle passed three cases with JavaScript disabled, offline CSP
  and data resources only. It is explicitly non-native and outside production.
- Full-page review found and fixed an accent-panel/text collision; experiment now adds
  an accent/text hard check. D preserves approved IDs/text/media/connectors/protection,
  physical A4 readability and the 30-element limit. No IR expansion is currently justified.
- D: 62 candidates, 31 browser sessions, 62 rounds, **16.628 s**, zero LLM/GPU/image
  calls. Python/Chromium sampled peaks **196,317,184 / 254,185,472 B**. Nine suffix
  checkpoint files total **3,264,385 B**; D remains an isolated harness, not a production run.
- Real `google/gemma-4-12b` plan smoke passed one surface-only A4 page: 28.52 s provider
  latency, 1,052 tokens, one verified load/unload and zero post-plan model calls. Its
  unadapted draft overflowed; measured adaptation passed. Visual quality remains weaker
  than authored D/Rich. Real attempts justified binding-aware omitted-layer defaults;
  explicit unsafe decoration layers and accent/text intersections still reject.
- Full backend **475 passed** (455.35 s), 13 existing warnings. Final declarative module
  with clean-clone authored alpha, connector QA and ObjectProtection: **8 passed**. Frontend **70 passed**,
  build passed, **29 schemas** current. Legacy replay retains
  550 files / 272 original hashes, 45/45 PNG and 133 alternatives exactly.
- Evidence: `test-results/kimi-layout-expressiveness-v1/accepted`; report:
  `docs/research/KIMI_LAYOUT_EXPRESSIVENESS_REPORT.md`.

## Phase 4.9 - Rich Design experiment - 2026-12-12

- Branch `experiment/kimi-rich-design-v1` from saved `dd91c74`; main and source
  branches untouched. Independent audit: `docs/research/KIMI_RICH_DESIGN_AUDIT.md`.
- Added frozen `rich-components.v1` (hero, process, comparison, bento, image/caption)
  and opt-in `canvas-rich.v1` over the existing shared measured core. Presentation IR
  remains 1.19; no new renderer, scheduler, inference dependency or DB migration.
- **467 backend passed** (460.58 s), **70 frontend passed**, production build and
  **28 schemas** passed. Rich targeted real-Chromium/API/cancel-resume: **8 passed**.
- Frozen verification retains 550 files / 272 original hashes, **45/45 PNG**, six native
  decks, decisions/candidates and **133 alternatives** exactly. Margin remains 1.5.
- Paired authored corpus: 50 valid pages for each Classic/Editorial/Rich plus one
  three-way controlled unfit refusal and four held-out free-art pages. Native IR,
  individual PNG/PDF, component/candidate/quality/performance reports and contact sheets
  are in `test-results/kimi-rich-design-v1/accepted-final`; all pages visually reviewed.
- Rich measured 50 pages / 104 candidates / 50 browser sessions / 100 rounds with zero
  LLM/GPU/image calls. Commercial values are explicitly demonstration fixtures. Sparse
  text-only pages and underfilled short-content panels remain documented art limits.
- Real installed `google/gemma-4-12b` smoke passed three A4 pages with verbatim approved
  text: four actual outline/scene calls, no retries, 5,705 total tokens and 52.017 s
  provider latency. Rich added zero layout calls and retained original on all three.
- See `docs/research/KIMI_RICH_DESIGN_REPORT.md` for measurements, weaker cases and
  integration recommendations. No Gamma-level quality or Document Flow is claimed.

## Phase 4.8 - final verification - 2026-12-12

- Application `bc58191` (`b20a933` backend + fractional-input frontend fix),
  `feature/universal-canvas-v1`; main untouched, no merge/push.
- **459 backend passed** (611.25 s), **70 frontend passed**, production build
  passed, **28 schemas** current. Fresh final-backend clone: migration 0020,
  40 templates / zero projects / four exact authored inputs / idempotent.
- **45/45 accepted PNG bytes**, six full native decks, scores/candidates and
  alternatives exact; original 550 frozen files / 272 baseline hashes intact.
  Frozen Classic/Editorial and dense/protected-Qwen additional cases also retain
  PNG/native parity (new owned font row IDs normalized to verified SHA only there).
- Eleven required authored new-format cases plus the same Qwen asset on A4
  Landscape pass real Chromium/PNG/PDF, including controlled unfit refusal.
  Live A4 Portrait/Landscape editor/export, fractional geometry, drag at two zooms,
  resize, crop undo, explicit provenance, save/reload and 390 px mobile pass.
- Initial legacy Editorial resume regression and process-citation text-loss edge
  case fixed and covered. Original user records in all ten tables preserved.
- Real Gemma legacy and A4 browser workflows both passed, including repeated text
  generation, approval/design, manual edits, reload/mobile and selectable PDF.
  Four actual source-text LLM calls across both projects; zero layout LLM calls.
  This is page geometry/basic measured composition,
  not Rich Design/Flow, arbitrary legacy-template conversion or Gamma-level quality.
- [Architecture and evidence report](research/UNIVERSAL_CANVAS_REPORT.md).

## Phase 4.8.3 - measured page composition checkpoint - 2026-12-12

- Explicit CanvasSpec routes to `canvas-classic.v1` / opt-in
  `canvas-editorial.v1`, `canvas-base.v1` geometry and `page-typography.v1`.
  Both use the existing shared bounded measurement service and preservation
  gates. Legacy strategies/scores and original margin 1.5 are unchanged.
- Width-driven groups, portrait stacking, intrinsic process rows, media slots,
  physical text roles, owning alpha masks and contextual image targets implemented.
  No text truncation/repagination or added model/GPU calls. Unsupported template,
  reference layout, global orchestration and scoped AI edit paths reject explicitly.
- Eleven required authored cases plus a same-asset A4 Landscape check pass real
  Chromium/PNG/PDF. Preserved Qwen cutout has 68.2% transparent pixels and exact
  archived bytes. Full source/output IR, measurements, geometry, 96/192/300 DPI
  PNGs, selectable PDF and contact sheet: `test-results/universal-canvas-v1/pages-final`.
  Unfit content refuses publication and leaves its authoritative source intact.
- Actual cancellation/drain/resume for both page strategies, warm cache/DPI
  invalidation and API workflow: **10 tests passed**. Frontend **70 passed**;
  build and 28 schema checks pass. Full backend and live browser acceptance pending.
- Final composition replay: **45/45 PNG bytes**, six complete native decks,
  candidates/alternatives/decisions exact. Original 550 archived files including
  all 272 accepted hashes intact. Frozen/additional replays underway.
- Sampled authored-page run peaks: Python 168,710,144 B, Chromium tree
  399,556,608 B, minimum available host RAM 12,095,172,608 B. These are sampled
  process figures, not a memory-leak or full document support claim.

## Phase 4.8.2 - renderer/editor foundation checkpoint - 2026-12-12

- One existing Chromium renderer now resolves dynamic CSS/page/viewport geometry.
  New PNG exports use exact CDP clip dimensions at 96/192/300 DPI; PDF MediaBox
  is exact A4 points with native selectable text and structure tags retained.
  DPI changes do not change PDF geometry. Legacy export path remains separate
  only as a compatibility branch of the same renderer, not a second renderer.
- Existing React canvas/connector SVG, inspector limits, new manual blocks/images,
  fit/zoom, thumbnail ratio and preview callers use owning dimensions. Format
  picker is creation-only; filled format updates return conflict without revision
  change. Actual integrated browser acceptance follows composition integration.
- Real export/contract checks **23 passed**; renderer/API/legacy checks **23 passed**.
  Frontend **69 passed**, production build passes. Full six-case renderer replay
  again preserves **45/45 PNG bytes**, six canonical native decks, candidate
  scores/decisions and native alternatives. No known stage regression remains.
- New-format semantic composition/generation integration and eleven authored
  acceptance cases are next; this is not a full A4 document/flow implementation.

## Phase 4.8.1 - Canvas Contract checkpoint - 2026-12-12

- Branch `feature/universal-canvas-v1` from accepted review `906589d` / app
  `633b6a0`; main and source Kimi untouched, user `.vscode/` untracked/unmodified.
- Frozen 550 evidence files: all original 272 hashes, 45 accepted PNG/native
  cases plus Phase 4.7 final/frozen/additional artifacts. Manifest verifies.
- Added immutable CanvasSpec 1.0 and CanvasContext, px/mm/pt conversion, physical
  PDF/logical/raster dimensions, safe margins and fixed versioned resource caps.
  Additive IR 1.19 uses explicit spec; legacy has no new serialized field.
- Owning Presentation validates resolved dimensions and contextual Element bounds,
  fonts/connectors/rotation. Standalone legacy validation remains intact. No DB
  rewrite, template/provider/GPU/model changes or new format UI exposure yet.
- Stage 4.8.1 real replay: **45/45 PNG bytes**, six canonical native decks and
  all candidate scores/decisions/alternatives exact. Real Chromium calls still
  131 width / 2,025 probe / 1,635 final rects. Context/schema tests **34 passed**;
  final contract-only tests **20 passed**. Exported **28 schemas**.
- Renderer/editor, canvas-aware layout and complete final acceptance are pending.
  [Plan and audited boundaries](research/UNIVERSAL_CANVAS_PLAN.md).

## Phase 4.7 - shared measured core final acceptance - 2026-12-07

- Application checkpoint **633b6a0**, branch `feature/shared-composition-core-v1`
  from accepted **95d4e0f**. Main `f110c30` and source Kimi `5791f9d` unchanged.
  Classic remains default; Editorial opt-in; production original margin 1.5.
- Shared immutable context, functional strategies, measured candidate mechanics,
  minimum-font floors, bounded execution cache, protected final measurements and
  versioned run/checkpoint/resource identities implemented. Independent quality
  policies retained; global mixed-score/budget selector and automatic fallback
  deferred with reasons. No Rich/Flow/CanvasSpec migration or Alternatives UI.
- **424 backend passed** (520.41 s); **65 frontend passed**; build passed;
  **27 schemas** checked. Fresh-clone migrations: four authored inputs match SHA,
  0020 / 40 templates / zero projects, idempotent and no workaround files.
- **45/45 PNG bytes**, six complete native decks, scores/decisions/alternatives
  exact. All 272 baseline files preserved. Six frozen Classic + six Editorial
  PNGs exact; dense technical and protected user/Qwen RGBA PNGs exact.
- Native editor/protection/undo/redo/reload, alpha and React/Chromium connectors,
  PNG/HTML/PDF/mobile pass. Generic browser smoke passes with three-page PDF and
  zero JS errors. One backend stays running after guarded backup/deployment;
  existing ten tables, ten projects and 40 templates preserved before QA.
- Actual installed **Gemma 4 12B**: new four-slide topic, text 56.36 s / design
  121.92 s including actual partial cancellation/resume without prefix rebuild.
  Ten provider calls, one bounded schema retry, no extra composition inference
  or image generation. 130 health samples all 200; container peak 414,397,235 B,
  host minimum available 3,139,309,568 B. No heavy tests ran alongside this AI study.
- Actual 45-slide work: 147 candidates / 45 browsers / 90 rounds unchanged;
  canvas widths 310 -> 131; probe rects 2,461 -> 2,025; final rects 1,635 unchanged.
  Six-case Editorial time 29.9808 -> 30.1660 s: no demonstrated latency gain.
  Separate frozen Classic/Editorial timings, CPU/RSS and cache bytes are reported.
- Same-input checkpoint payload study: 2,643,996 -> 2,989,323 bytes (+13.06%).
  Visual inspection confirms preservation; fresh Gemma still repeats two-column
  scenes. No commercial-generator quality, statistically proven acceleration or
  long-duration leak-free claim. Models/fonts/providers/GPU policies unchanged.
- Full architecture, actual metrics, scope/limits and CanvasSpec recommendations:
  [Shared Core report](research/SHARED_COMPOSITION_CORE_REPORT.md). Local evidence:
  `test-results/shared-composition-core-v1/`. No automatic merge to main.

## Phase 4.7 - versioned run/checkpoint acceptance checkpoint - 2026-12-07

- Both adapters use the shared measured core. New design runs freeze engine,
  implementation, policy, source, resource and relevant neighbor identities;
  mismatched partial results are rejected. Legacy run hashes remain readable.
- Strict new-run Editorial composition reports all-invalid failure explicitly;
  recorded legacy fallback remains compatible. New Classic browser workers drain
  before cancellation acknowledgement. Cache stays execution-scoped and bounded.
- Final actual measurement facts use a compact columnar report without another
  source/native-IR copy. No global mixed-score ranker or automatic independent
  production fallback; production original margin remains 1.5.
- Full backend: **424 passed, 2 warnings, 520.41 s**. Targeted legacy Classic and
  Editorial resume: **2 passed**; new context/checkpoint/strict-failure/worker-drain
  checks: **14 passed**. Full final visual/native, frontend/build/schema, clean-
  clone migrations, editor/export and actual Gemma acceptance still pending.
- Frozen sensitivity: original selected 4/7/8 slides at 0/1.5/3 points; changing
  from production would alter 3/0/1 selections. No production margin change.
- Docker was found stopped before web acceptance. LM Studio listens on 1234;
  no providers, model instances, weights or GPU policies have been changed.

## Phase 4.7.2 — both strategies share measured mechanics — 2026-12-07

- Editorial now uses the same preparation/measurement/native-validation/hard-QA
  service as Classic. Strategies own geometry/adaptation and independent quality/
  selection policies; common source-media facts and minimum-font floors reused.
- Full six-case replay after extraction: **45/45 PNG bytes and all six canonical
  native decks exact**, no fallback/overflow. Actual work remains 45 browsers,
  131 canvas widths, 2,025 probe rects and 1,635 uncached final element rects.
- Targeted context/cache/Editorial suite: **24 passed**, actual Chromium.
  Existing original-margin/tie/alternatives/async cancellation behavior retained.
- Run/checkpoint fingerprints, strict independent failure handling and final
  full/clean-clone/editor/real-Gemma acceptance remain pending. No global mixed
  score ranker or global six-candidate budget introduced.

## Phase 4.7.2 — measurement / Classic mechanics checkpoint — 2026-12-07

- Extracted the actual Chromium probe implementation into a shared service with
  an execution-scoped, bounded intrinsic-facts cache. Final geometry, overflow
  and physical-font audit remain real and uncached. Same-ID changed font bytes,
  text/style/width/theme/revision invalidation and fresh final clipping tested.
- Measurement-only replay: 45 PNGs and all six canonical native decks exactly
  match acceptance. Actual calls: canvas widths 310 → 131; probe rects 2,461 →
  2,025; final element rects unchanged at 1,635; still 45 browser sessions.
- Classic now uses shared preparation/measurement/hard-validation mechanics,
  retaining its own quality policy. Frozen real-Gemma replay preserves all six
  Classic and six Editorial PNG bytes. Provisional Classic drafts must remain
  measurable before final geometry validation; this ordering was regression
  checked. Editorial mechanics extraction and full acceptance are still pending.
- Targeted suite: 32 passed initially; a preserved monkeypatch hook regression
  was corrected and its test passed. Cache invalidation tests passed (the LRU
  test budget was corrected to force eviction and now passes). Full suite pending.
- No production deployment, provider/model/GPU changes or main merge.

## Phase 4.7.1 — context/adapter parity checkpoint — 2026-12-07

- Branch `feature/shared-composition-core-v1` starts exactly at accepted `95d4e0f`;
  main remains release merge `f110c30`, source Kimi worktree untouched.
- Added frozen canonical CompositionContext, existing-canvas adapter, semantic/
  protection views, verified font/image snapshots, bounded budgets/revisions and
  functional Classic/Editorial LayoutStrategy adapters. Existing execution and
  scoring/selection mechanics are still delegated unchanged in this checkpoint.
- Preserved 272 baseline files. Actual instrumented replay: **45/45 accepted PNG
  files and all six canonical native decks identical** through Editorial adapter.
  Frozen telemetry Classic + Editorial: **12/12 PNG files identical**. Two
  context/Classic exact-native parity tests pass with actual Chromium.
- Before and adapters both use 45 measured browser sessions; actual instrumented
  counts match: 310 canvas widths, 2,461 probe rect reads, 1,635 final element rect
  reads. No load-reduction claim yet. Evidence: local ignored
  `test-results/shared-composition-core-v1/`. Shared measurement extraction follows
  only after this parity checkpoint; no providers/models/GPU/runtime changes.

## Phase 4.6.3 — stabilized experimental integration — 2026-12-06

- The actual Gemma Classic blocker is fixed: vertical timeline rows now reserve
  measured label/explanation/common-text heights, use variable row budgets and
  compact authored spacing. No weaker hard gates or topic-specific rules.
  Failing-before regression and all six frozen provider slides now pass.
- Optional **IR 1.18** explicit provenance/layout/style/content protection,
  independent editor controls/manual markers/undo, shared per-ID text/group/
  endpoint/font/media/alpha/crop/effects gates. No SQL or bulk data migration.
  Engine revision `kimi-editorial-v1.1-stable.1`; legacy default unchanged.
- New clean clone: migrations 0020 / 40 authored templates; full backend
  final **400 passed / 508.36 s**, frontend **65 passed**, build, **27 schemas** current.
  Six benchmark decks: 45 slides / 147 candidates / 133 options / zero overflow/
  fallback; **45/45 final PNGs byte-identical** to accepted review renders.
- Real Gemma telemetry six slides and new technical held-out four slides complete,
  both with actual partial cancel/resume and clean QA. Native user-panel/Qwen
  RGBA/editor protection undo/reload/connectors/PNG/HTML/PDF and legacy full
  browser generation/edit/regeneration/PDF pass. No image regeneration.
- All seven existing projects (four user projects) / 40 templates preserved.
  Providers/GPU leases unchanged, backend healthy, no main merge. A low host-RAM
  observation during concurrent QA is disclosed; no resource/leak/Gamma claim.
- Commits: Classic `5584f52`, protection `38aba4b`, regression `73715f0`.
  Final provenance follow-up `9732c19` prevents post-validation trace overwrites
  on content-protected objects; failing-before/passing-after endpoint evidence
  and repeated clean-clone full regression retained.
  [Final report](research/INTEGRATION_STABILIZATION_REPORT.md) records actual
  timings, limitations and local artifacts. [Future ADR](DESIGN_EVOLUTION_PLAN.md)
  defines shared core/canvas/components/alternatives/flow without implementing them.

## Phase 4.6.2 — independent Editorial review/integration — 2026-12-06

- Recommendation: **accept with remarks, experimental opt-in only**. Branch
  `integration/kimi-editorial-v1.1`; main remains `150294c`, no merge. Independent
  migration-input repair `03fb1d3` is separate from Kimi; application fixes
  `26ba672` record `kimi-editorial-v1.1-review.1`. Source worktree unchanged.
- Confirmed/fixed original alpha/contract mutation, decorated user-shape collapse,
  titleless crash, self-referential resume validation, IR 1.17 downgrade, scoring
  bias and omitted selected alternatives. Cancellation drains bounded CPU work.
- Real clean-clone failure reproduced on main; fixed clone seeds exact 40 IDs.
  Fix-only suite **365 passed / 462.21 s**; integrated clean-clone **384 passed /
  503.40 s**. Frontend **62 passed**, production build and **27 schemas** pass.
- Independent before/after replay: **45 slides, 147 candidates, 7 original
  selections, 0 overflow/fallback**; after fixes **133 native options**. Paired
  PDFs/contact sheets plus dense technical and protected user-object/Qwen cases.
  Visual gains and remaining sparse/repetitive cases assessed separately.
- Actual installed Gemma new-topic 3-slide E2E, real partial cancel/resume,
  editor undo/redo/reload, React/Chromium anchor parity, alpha reuse, PDF/HTML/PNG,
  mobile and legacy browser smoke pass. A separate actual 6-slide technical
  attempt fails **upstream Classic compose before Editorial**; recorded as a
  rollout blocker, approved source preserved. No mock or image regeneration.
- Providers/GPU leases/default Qwen/manual SDXL unchanged; backend stays running.
  User projects/templates preserved. No full alternatives UI, CanvasSpec/Rich/Flow
  implementation or main merge. Source reports below are historical evidence.
- Full findings, measurements, limitations and artifact index:
  [Independent review](research/KIMI_INDEPENDENT_REVIEW.md). Architecture proposal:
  [Design evolution](DESIGN_EVOLUTION_PLAN.md). Artifacts under local ignored
  `test-results/kimi-independent-review/`.

## Kimi Editorial v1.1 — visual acceptance/integration candidate — 2026-12-06

- Same isolated branch/worktree. Original is now measured under the same probes/gates,
  wins or remains within a 1.5-point margin; up to three native alternatives are stored.
  Title/statement/media/metric/diagram intent is explicit. No universal layout winner.
- Left-aligned process connectors use additive IR 1.17 with React/Chromium parity;
  no SQLite migration. Closing/media/grouped stacking and repeated-icon dominance were
  corrected without topic/slide-specific conditions. Qwen pixels were not regenerated.
- Six final side-by-side benchmarks under `test-results/kimi-design-review-v1.1/`:
  **45 pages, 147 candidates, 7 original selections, 102 saved alternatives, 0 overflow,
  0 fallback**. Every final page and side-by-side sheet inspected. See
  `docs/research/KIMI_DESIGN_V1_1_INTEGRATION.md` for evidence and worse/remaining cases.
- Checks: focused **12 passed**, full backend **376 passed in 360.90s**, frontend
  **62 passed**, production build, **27 schemas**. No GPU/model calls. Production-browser
  smoke/fresh Gemma/A4 renders were not performed and are listed as open acceptance work.
- Canvas normalization and remaining fixed-coordinate/A4 work are documented. Separate
  `KIMI_REPRODUCIBILITY.md` records the four authored migration JSON missing from Git,
  exact hashes and fresh-clone recommendations. Local ignored copies remain necessary
  until the main team fixes tracking.

## Independent design review / experimental editorial composition — 2026-12-06

- Branch `experiment/kimi-design-review-v1` from `150294c`, isolated worktree. Added
  opt-in `experimental_design='kimi-editorial-v1'` on Composition v2/Typography v2/
  Art v1. Separate checkpointed stage before QA; production defaults and providers
  are unchanged. No IR/SQLite migration, model calls, GPU scheduler or new UI control.
- Content-aware native cover/statement/group/process/comparison/media candidates use
  existing Chromium probes and hard gates, measured peer parity, larger semantic icons,
  explicit metric roles, explainable quality components and safe per-slide fallback.
  Approved text, stable IDs, connectors, assets/alpha, fonts and effects survive.
- Audit/alternatives: `docs/research/KIMI_DESIGN_AUDIT.md`. Implementation/reproduction:
  `docs/KIMI_EXPERIMENTAL_COMPOSITION.md`. Full comparison and worse cases:
  `docs/research/KIMI_DESIGN_REPORT.md`.
- Six offline owned archives: educational/technical/corporate, 12-slide existing-media/
  alpha, free art and held-out backup verification. **45 final slides/98 candidates,
  0 overflow, 0 fallback**; every final page and every contact sheet visually reviewed.
  Two visual iterations fixed singleton grouping/open borders and metric shrinkage.
  No Gamma-level claim, no fresh Gemma or image generation.
- Checks: **372 backend passed in 373.45s**, **61 frontend passed**, production build,
  **27 schemas**, compileall. Experimental focused **8 passed**. Existing warnings only.
  The general production-browser smoke was not run against another team's backend/DB;
  isolated API resume/reload and real PDF/PNG exports passed. Base commit lacks tracked
  migration JSON fixtures; unchanged local copies were used as ignored test inputs.
- Evidence under ignored `test-results/kimi-design-review-v1/`; generated files are not
  committed. Vertical connector alignment, repeated icons, title-first alternatives and
  the smaller media closing remain open and are explicitly listed in the report.

## Phase 4.5.2 — technical checkpoint; stability/visual acceptance remains open

- Latest user steering is deployed: **Qwen is the local web default**, SDXL is
  an explicit fallback. The web backend stays running during generation;
  Gemma/Qwen serialize through the existing GPU queue. The original maintenance
  window was closed and all four user projects/40 templates matched their
  captured fingerprints. A subsequent guarded deployment preserved all ten
  existing SQLite tables (migration remains 0020).
- First real running-web Qwen task completed, applied and reloaded through the
  normal API: **49/49 backend-health polls returned HTTP 200**. The initial
  security-vault control prompt was transmitted unchanged. Minimum sampled host
  available RAM was **3,836,633,088 bytes**; this is a measured free-memory sample,
  not a promised minimum or a total VRAM measurement. The 24-image web-queue
  series completed after one native ComfyUI crash/resume; it is not an
  uninterrupted stability pass. All 1,175 retained single/series health samples
  returned HTTP 200. No backend stop or second scheduler was used.
- Actual browser checks passed for Qwen default selection, visible research
  license, absence of incompatible SDXL controls, rendered image preview,
  390px mobile layout and no JavaScript errors. The exact owned browser fixture
  was removed; all live QA projects are separate from user projects. The final
  browser recheck also confirms an existing cutout retains its transparent purpose.
- The real educational deck has **12 slides/six Qwen images/one native-alpha
  object**. All final measured QA/render checkpoints and the full source text
  survived, but Windows refused one atomic JSON mirror replacement before
  ordinary publication. Offline export from authoritative QA SQLite produced
  PDF/HTML/IR/individual PNG/contact sheet/originals without another backend.
  The exact owned final checkpoint has since been published by a guarded offline
  recovery with a full QA database backup; original failure/QA are retained in
  `publication-recovery.json`. No model was rerun and no application backend was
  started or stopped by this recovery. The shared final design checker/scoped
  preview now also use actual alpha masks, eliminating two rectangular-field
  false-positive overlap warnings without changing pixels or text.
- The same-pixel alpha comparison measured **42,696 → 85,065 visible pixels**
  after bounded alpha-aware composition, with identical source pixels/text.
  All 12 exported pages have been visually inspected. Some layouts remain too
  sparse, the intended slide-7 thesis is underemphasized and the safe has a
  rectangular door rather than the requested circular door. No commercial-tier
  quality or perfect prompt fidelity is claimed.
- Checks: complete Windows backend run **364 passed** in 500.80 seconds;
  subsequent final provider/alpha checks **18 passed**. All **61 frontend tests**,
  production build and **27 schema snapshots** passed. One focused orchestration
  render timed out under simultaneous resource stress; its isolated rerun passed.
  The hidden reviewed study adapter on a separate Comfy server uses the same
  running web queue, keeping the primary Qwen workflow/configuration unchanged.
  CPU-full/CPU-encoder completed in 108.43 seconds, XPU-full/CPU-encoder in 94.30,
  XPU-tiled/CPU-encoder in 172.77. Encoder-loader crashes and a CPU-tiled WanVAE
  failure remain recorded. During CPU-tiled testing/concurrent image building,
  Docker restarted and the web port temporarily failed; only frontend recreation
  restored the port, and all original project/template fingerprints still match.
  No claim of uninterrupted availability across that failed resource experiment.
- Live native-alpha insertion/reload/PDF, native reference editing and a separate
  explicit transparent reference edit all completed. Scene-mode reference editing
  lost alpha; retaining transparent purpose produced genuine alpha with the
  requested amber accent/key. The editor now preserves that purpose by default.
  Gemma handoff completed in a 51.04-second observation window. Full browser smoke
  with actual Gemma passed editing/reload/regeneration and a three-page PDF,
  390px mobile layout, no JavaScript errors; its exact owned fixture was removed.
- Final architecture/limitations and actual per-slide/resource inspection:
  [IMAGE_ENGINE_V2_REVIEW.md](IMAGE_ENGINE_V2_REVIEW.md). Local evidence lives in
  `test-results/image-engine-v2/` (12-page PDF/contact/originals/IR/plans/QA,
  24-variant contact, actual prompt/workflow traces and web/resource measurements).
  Qwen remains experimental: native runtime stability and human visual acceptance
  are open; passing unit tests or completed resumed images do not close them.

- Working branch: `feature/image-provider-engine-v1`, retaining the accepted
  Phase 4.5 checkpoint and later Qwen pilot/image-library fixes. Implementation
  plan and actual pipeline map: [IMAGE_ENGINE_V2.md](IMAGE_ENGINE_V2.md).
- Added opt-in provider registry, separate SDXL/Qwen parameter contracts, frozen
  provider/model/workflow endpoints, Qwen Research License gates and the proven
  fixed eight-step Turbo graph. Legacy/default configuration remains compatible;
  this workstation explicitly uses Qwen as its web default. No new downloads.
- Added evidence-bound prompt compilation, original output/workflow provenance,
  native-alpha validation, lossless transparent normalization, optional IR 1.16
  media roles/alpha metadata, actual-pixel collision checks and bounded visible
  silhouette sizing. Legacy IR remains 1.15 unless the new fields are used.
- New asset workflow v2 freezes semantic assignments and Fast/Quality/Hybrid
  routing, then executes provider groups under the existing GPU lease. Existing
  v1 runs keep their recorded contract. UI separates native reference editing
  from SDXL denoise, exposes research acknowledgement and transparent purposes.
- The initial owned-deck pilot used a recorded maintenance window before the
  latest steering; that window is closed. Every subsequent web image/resource
  test keeps the backend running. Final acceptance must consider actual pixels
  and native-runtime failures as well as passing automated checks.

## Existing image reuse and manual prompt context — 2026-12-06

- Image-library and generation buttons now share a wrapping toolbar row, with the
  changed-prompt notice below. Five existing panel/picker tests and frontend builds
  passed; read-only browser check confirms desktop alignment and no mobile overflow.

- Branch `fix/image-reuse-and-semantic-prompts`. Inspected all sixteen existing
  SDXL images in the contract-interaction project read-only. Generic screens,
  gates, machinery and buildings follow weak prompts rather than explaining the
  approved software-contract claims. This is not a Qwen production run.
- Fixed pending image application after unrelated saves: current-target baseline
  remains authoritative, optimistic server save checks remain, and the migrated
  absent/false `icon_badge` default no longer causes false stale detection. Changed
  targets still require explicit library reuse instead of implicit replacement.
- Added project-scoped read-only raster library with all saved variants/partial
  results/uploads and source provenance, independent of generator availability or
  recent-job limits. Compact scrollable thumbnails, source-title/prompt search,
  current-slide preview, explicit insert, preserved geometry/frame/prompt and normal
  undo/redo/reload/export. No IR migration or new inference scheduler.
- Manual image prompts use versioned v2 guidance and distinguish historical
  `previous_prompt` from a new optional user purpose. Automatic/resumable visual
  contracts are unchanged. Actual Gemma proposals on an owned copy were measured:
  the initial request still repeated gears; separating old context produced a
  concrete final-state analogy, but it remains an indirect industrial metaphor.
  **No improved generated-pixel quality is claimed**: no new diffusion call was
  made. Native labeled diagrams remain preferable for exact technical relations.
- Final checks: **45 backend tests passed in 40.18s**, **59 frontend tests passed
  in 7.37s**, TypeScript/Vite and Docker builds passed. Browser checks passed on
  an owned six-slide copy with sixteen copied existing images: older-revision
  pending application (explicit recorded-response fixture), manual gallery reuse,
  preview/undo/redo/save/reload/PDF, unchanged text/geometry/frame/prompt, 390px mobile
  width and no console errors. Actual original library returns sixteen saved
  variants. No new image generation is implied by browser fixtures.
- User saves in the original project during work (revision 6 -> 9, three image
  applications) were preserved. All browser writes were scoped to disposable QA
  copies, deleted after tests. Deployment backup comparisons passed all ten tables,
  four user projects / 40 templates / migration 0020. Evidence retained under
  ignored `test-results/contract-images-review`. See [IMAGE_LIBRARY.md](IMAGE_LIBRARY.md).

## Qwen-Image-2.1-Turbo XPU research pilot — 2026-12-06

- Separate `experiment/qwen-image21-xpu-pilot` branch from `2025c99`; no production
  provider replacement. The three explicitly approved weights completed after
  resumable DNS-outage recovery and passed all pinned SHA256 checks (14.226 GB).
- Copied/pinned XPU runtime on loopback 8189, isolated dependencies and authored
  eight-step Euler/CFG1 graph using official Turbo sigmas; five graph-contract
  checks pass. Existing SDXL runtime and user model instances remain unchanged.
- **17 actual Qwen runs / 10 SDXL controls** completed; Qwen execution errors zero.
  First unchanged control 71.857s, two repeats 70.424/62.766s; 768-square median
  70.305s, 1024-square 95.378s, portrait 76.586s, landscape 79.685s; total Qwen
  execution 1266.743s. Qwen uses CPU VAE; SDXL warm controls take 10.417–10.930s
  with XPU VAE, so these are configuration timings rather than intrinsic speed.
- Sampled peak PyTorch reservation **11,217,666,048 bytes**, process-tree RSS
  **14,351,106,048 bytes**, private commit **26,017,443,840 bytes**; minimum host
  available RAM **3,917,176,832 bytes**. Private commit is not physical RAM and
  polled peaks are lower bounds. Windows Compute engine reached 97% in a short
  owned-process sample. GPU inference uses XPU; no CUDA optimization was added.
- Native-alpha prompt produced **97,213 fully transparent pixels**, no background
  removal; inspected over three backgrounds. Existing raster normalization keeps
  alpha byte-for-byte without a DB write. Reference editing retained vault geometry,
  changed teal to amber and added a key (96.128s). All 27 images were inspected by
  the assistant; user visual acceptance remains pending. Most object/relationship
  binding improves, but smartphone becomes a second laptop and other details fail.
- Repetition peaks plateau in this finite series; a leak-free long-term guarantee
  is not established. After unload, GPU retains only 2 MiB reserved / 0.25 MiB live
  context; host private commit remains about 5.54 GB (retention not fully diagnosed).
  Actual Gemma text generation then passed in 44.203s with normal app ownership.
  The idle owned Qwen process was stopped to return remaining resources; SDXL stays
  available, backend restored, original model instances unchanged. Strict all-ten-
  table comparison confirms four user projects / 40 templates / migration 0020.
- Authored versioned workflow and typed future-registry research adapter prepared,
  intentionally unregistered in production. Images/contact sheet/comparison HTML,
  exact histories/params/resources/license/pins are in ignored
  `test-results/qwen-image21-xpu`; source/weights stay separate.
- Qwen Research License allows research/evaluation; commercial use requires a
  separate license. Details, pinned files, reproduction and honest limitations:
  [QWEN_IMAGE21_XPU_PILOT.md](QWEN_IMAGE21_XPU_PILOT.md).

## Visual Asset Orchestration / Phase 4.5 — 2026-12-06 (technical checkpoint)

- Branch `feature/visual-asset-orchestration-v1` from accepted `4cd813d`.
  Architecture plan/alternatives/risks/files recorded before implementation in
  VISUAL_ASSET_ORCHESTRATION_V1.md. Frozen 68 files from the three completed
  Phase 4.4 Director candidate decks; failed Phase 4.3 drafts are excluded.
- Added opt-in settings, execution extension of VisualResource, frozen imagery
  style, preliminary/resource/final composition stages, existing ImageJobs parent
  ownership, automatic/assisted modes, persisted selection checkpoints, resource
  retry and report controls. No model/font download or second GPU scheduler.
- Final Windows backend: **345 passed in 457.61s**; Linux backend:
  **344 passed, 1 skipped in 350.19s** (existing frontend-source parity skip).
  Frontend **56 passed in 8.99s**; TypeScript/Vite and Docker builds passed;
  nineteen schemas checked. Standard browser smoke passed editing/regeneration,
  reload and three-page PDF. Dedicated read-only browser check passed all 21
  completed slides with embedded fonts, images, icons, no text overflow and
  390px mobile width. Portable seven-slide IR/font/raster replay passed.
- Actual Gemma/SDXL completed three paired seven-slide decks plus an initial
  seven-slide pilot: **62 model responses, 2 repairs, 134,203 prompt / 21,510
  completion tokens, 1318.785s provider time and 10 completed image jobs**.
  Totals exclude the cancelled held-out run. Wall intervals per final deck:
  education 424.028s, technical 470.038s (failed attempt plus resume), corporate
  593.229s. Technical resume reused both completed remote jobs without new model
  or image submissions after a queue/history race; the race is fixed.
- Reviewed all 28 pages individually; paired storyboards, PNG/contact sheets,
  IR, fonts, media, PDF and measured reports retained under ignored
  `test-results/visual-assets-v1`. Approved text and semantic groups survive.
  SDXL semantic quality is **not accepted**: unrelated interiors, weak metaphors,
  unwanted lettering and awkward wraps remain. GPU peak/cached tokens unknown;
  host RAM pressure observed. No Gamma-level quality claim.
- User requested stopping further SDXL acceptance and prioritizing an isolated
  Qwen XPU pilot. Held-out five-slide assisted/partial-variant/selection/Vision
  acceptance remains incomplete. Owned job cancelled, empty remote queue verified,
  cache release verified at **0 bytes PyTorch VRAM**, no production model switch.
- All five owned QA projects and the exact smoke project were removed after
  archiving. Strict comparison against pre-phase backup
  `before-workflow-d8f7924fa0a94e718c7b68af3b3177d6.sqlite3` passed for all ten
  tables, four user projects and forty templates; migration remains 0020.

## Deck Visual Director / Phase 4.4 — 2026-12-05

- Branch `feature/deck-visual-director-v1` from accepted `3eda4ae`. Architecture,
  alternatives, risks and affected files were recorded before implementation in
  [DECK_VISUAL_DIRECTOR_V1.md](DECK_VISUAL_DIRECTOR_V1.md). Frozen 221 Phase 4.3
  artifact files under `test-results/deck-director-v1/phase43` have SHA manifests.
- Added typed global strategy/roles/resources and compact/hierarchical planning,
  immutable run snapshots, opt-in design/report UI and family locks. Integration
  reuses existing local semantic/composition/art/typography engines, six spatial
  candidates / two rounds and GPU ownership. No image batch or model download.
  IR stays 1.15 / migration 0020. Existing images/assets are frozen and retained;
  new optional illustrations can be omitted without deleting semantic shapes.
- Actual installed Gemma completed five Director decks (31 slides): three
  seven-slide stories plus two fresh held-out five-slide stories. Reviewed all
  52 pages (42 paired pages and ten unseen) individually and whole-deck contact
  sheets. All approved text survives native IR and extracted PDF text. Actual
  model choices include correctly ordered target/document/check card icons,
  native connected processes, comparison groups and exact numeric emphasis.
  Visual limits remain: sparse covers, repeated small symbols/panels, oversized
  whitespace between some warning bullets and occasionally wrapped/ragged groups.
  One held-out deck remains monotonous. This is not a claim of Gamma-level quality.
- **Two legacy baselines failed composition** (technical slide 4, corporate slide
  3). Their PDFs are explicitly stamped unpublished pre-layout diagnostic drafts,
  retaining only three/two measured prefix slides respectively. Only education
  has a completed legacy baseline. Three fully successful before/after pairs are
  not established, and failed drafts are not used for full-deck speed/quality
  claims. Baseline failures and all model rejections are retained in the report.
- Eight actual runs: **119 completed responses**, five repair attempts,
  **235,205 prompt + 37,906 completion tokens**, **2345.143s summed provider
  latency**. Five accepted compact global plans, no per-candidate inference.
  Context 16,384 / output 4096 / reasoning off. All response UTF-8 diagnostics
  matched; no automatic recoding. Resource intervals show severe host RAM
  pressure; GPU peak/cached tokens remain unknown. Full timings and caveats are
  in [DECK_VISUAL_DIRECTOR_V1.md](DECK_VISUAL_DIRECTOR_V1.md).
- Final deployed Linux backend: **335 passed, 1 skipped in 261.53s**; existing
  frontend-source check is skipped outside that image. Final focused Windows:
  **18 passed in 31.89s**; final full Windows suite: **336 passed in 331.23s**.
  Frontend **54 passed in 10.78s**, TypeScript/Vite build
  passed; all sixteen schemas checked. Standard browser smoke passed native
  editing/reload/regeneration/three-page PDF. Dedicated browser check passed all
  31 Director slides with actual embedded fonts, native icons, no text overflow,
  scenario/options restoration and 390px mobile width; no console errors.
  Portable archive replay passed seven slides without DB/models. Hierarchical
  nineteen-slide planning/resume has mock coverage only, not a real 100-slide test.
- Owned QA and smoke projects were deleted by recorded exact IDs/names/revisions.
  Strict comparison against pre-phase backup
  `before-workflow-cd55c17057c44189b95c5260140334a8.sqlite3` passed for **all ten
  tables, four user projects and forty templates**; migration 0020 unchanged.
  localhost:8080 is healthy; no active GPU provider or release warning. All 221
  frozen Phase 4.3 artifact hashes still match. Evidence, PDFs, contact sheets,
  physical font archives, decisions and resource reports are retained locally
  under `test-results/deck-director-v1` and intentionally excluded from Git.

## Art Direction / Phase 4.3 — 2026-12-05

- Branch `feature/art-direction-v1` starts at accepted `6164da6`; the architectural
  plan/alternatives/risks were recorded before implementation in ART_DIRECTION_V1.md.
  The nineteen-slide Typography v2 baseline was frozen with hashes and unchanged
  native text/assets. New opt-in composition 2.2 / art direction 1.0 uses IR 1.15
  (migration 0020, existing project/run headers only).
- Added six artistic profiles linked to DesignProfile; typed reference art
  observations with separate versioned cache, priorities/scopes and portable
  evidence; native visual grammar and sixteen original local vector icon IDs.
  Same catalog renders in React and SVG export; no downloaded icon/font/model
  assets. Existing typography measurements/candidate engine is extended rather
  than duplicated; budgets remain six candidates/two rounds and one existing
  per-slide composition inference call.
- Three nineteen-slide styles and a ten-slide grammar atlas render on identical
  content/fonts/images. All original native IDs and text survive. New regression
  checks cover four process forms, comparison parity, explicit-only process
  attachment, icon safety/parity, cached references, image canonical/effective
  provenance and resume. Final Linux image: **317 passed, 1 skipped in 235.77s**;
  the skip is an existing frontend-source parity check outside the backend image.
  Windows full suite before the last two regression cases: **316 passed in
  428.80s**; the final focused art suite including those cases: **14 passed in
  36.68s**. Frontend: **52 passed in 8.87s**; TypeScript/Vite and both Docker
  builds passed. All thirteen published schemas and `git diff --check` passed.
- User activity continued during acceptance: a fourth user project and new image
  jobs exist. A strict deployment comparison detected a newly created image-task
  row, not a change to previous rows; no rollback or user-job cancellation was
  performed. Real QA calls use the existing shared GPU queue. Data verification
  accounts explicitly for concurrent user changes, not erasing them. The final
  guarded deployment used `/studio/data/backups/before-workflow-0d5a2dabbb3742e1919e3e71828698c1.sqlite3`.
  Exact read-only comparison after all owned QA cleanup passed for **all ten
  application tables, four user projects and forty templates**. Migration 0020
  is deployed; both services are healthy at localhost:8080.
- Individually inspected **57 style pages, ten atlas examples and six actual
  Gemma pages**. All three nineteen-slide decks preserve 82 original text
  elements verbatim, all original native IDs, four image blocks/canonical
  prompts/effects, theme/physical faces and connections. Baseline manifest hashes
  match. No hard overflow/overlap/solid-contrast violations in selected layouts.
  Semantic variety is visible in processes, comparison panels/open groups and
  icons, but not every result improves: technical slide 6 wraps dense text too
  much beside media; editorial quotation ornaments are redundant on some
  covers/questions/numbers. Real pilot slide 5 over-wraps a long side heading.
- Installed **Gemma 4 12B** completed six real slides: **18 responses, zero
  repairs, 25,900 tokens, 413.412s summed provider latency**. One additional real
  Gamma page-10 art observation was cached and reused without another call.
  Vision reported one card-hierarchy warning, retained without automatic repair.
  The process correctly attached original bullets using explicit source IDs.
  Pilot icon requests had empty IDs; meaningful glyph selection is demonstrated
  by clearly authored CPU fixtures, not claimed as a successful model choice.
- Actual pilot observation totals **593.202s across two attempts**, excluding
  the interruption gap; it resumed existing semantic checkpoints. Concurrent
  user Gemma/Comfy activity caused severe RAM pressure (minimum available
  78,954,496 bytes), so this is not a clean speed/overhead comparison. Named
  LM Studio processes reached 17,446,035,456 bytes RSS; shared pages may be
  counted repeatedly. GPU utilization/peak VRAM were not measured. User-owned
  model instances match before/after.
- Clean sequential CPU layout measurement on nineteen identical frozen slides:
  baseline **16.1846s**, corporate **13.5232s**, editorial **13.2365s**, technical
  **14.3027s**, zero model calls. Art decks use nineteen browser contexts and
  thirty-eight measurement rounds each; observed Python-plus-children peak RSS
  is about 473–476 MB. This single ordered run does not establish a general
  speed advantage.
- Production nineteen-slide browser check passed native icon editing,
  highlights/undo/redo/save/reload, embedded physical fonts, nineteen-page PDF,
  390px mobile and no JS errors. Required standard generation/edit/reload/
  redesign/export smoke passed separately with three PDF pages and no JS errors.
  Only exact owned fixtures were removed afterward. Image direction/provenance
  is unit/integration tested with labelled mocks; no automatic or real image
  generation was initiated for Phase 4.3.
- Corrected the Phase 4.2 mojibake diagnosis: saved UTF-8 provider summaries are
  valid Russian. A Windows diagnostic reader omitted `encoding='utf-8'` and
  decoded them as CP1251. All eighteen current wire responses match UTF-8/HTTPX
  and show no suspicious strings; content is never automatically recoded.
  Artifacts and individual review/resource/encoding reports are under ignored
  `test-results/art-direction-v1`. See [ART_DIRECTION_V1.md](ART_DIRECTION_V1.md)
  for architecture, reproduction and remaining visual limitations. No claim of
  commercial-generator quality is made from passing tests.

## Adaptive Typography / Phase 4.2 — 2026-12-05

- Branch `feature/adaptive-typography-v2` starts at accepted `18d683b`. The plan,
  alternatives and affected files were recorded before runtime changes in
  [ADAPTIVE_TYPOGRAPHY_V2.md](ADAPTIVE_TYPOGRAPHY_V2.md). IR 1.14 / migration 0019
  adds optional native roles/spans/plain containers; old composition 2.0 and
  Visual v1/v2/v3 keep their paths. New opt-in composition 2.1 / typography 2.0
  uses at most six candidates, six probes per text and two measured rounds.
- Nineteen before/after slides (accepted seven plus twelve authored required
  cases) retain identical native text and assets. Embedded physical local faces,
  Cyrillic/glyph/weight validation, exact quoted marks, editor properties,
  undo/save/reload and PDF are implemented. No weights/fonts were downloaded and
  no image generation started. A paired same-font benchmark and all artifacts
  are under ignored `test-results/typography-v2`.
- Final Windows full suite: **304 passed in 314.95s**; Linux runtime:
  **303 passed, 1 skipped in 230.11s** (frontend-source parity is not packaged
  in the backend image). Frontend: **50 passed in 9.47s**, production build
  passed; ten exported schemas checked. The nineteen-slide browser test passed all custom native text faces,
  highlight undo/redo/save/reload, nineteen-page PDF, 390px mobile and no JS
  errors. New regression tests cover individual invalid candidate rejection and
  focus selection for parallel/dense cards.
- The actual six-slide Gemma pilot completed: **18 responses / zero repairs /
  20,606 tokens / 138.291s reported provider latency**. Selected layout evaluation
  took **5.4492s for 36 candidates**, with six contexts/twelve rounds. The run
  exposed candidate-level geometry rejection and dense grouped-focus defects;
  both were fixed, tested and resumed using six saved scenes/specs and two saved
  layouts. Sampled attempts total **176.906s**, excluding maintenance gaps and
  separate export; this is a resumed diagnostic run, not a clean speed test.
- A separate same-font/asset nineteen-slide pair, with no simultaneous heavy
  checks, measured legacy **16.0871s** versus adaptive **14.9197s** candidate
  evaluation. Browser contexts: **23→19**, rounds **23→38**, extra model calls
  **zero**. Observed Python/Chromium tree RSS peaks: **439,951,360→469,999,616
  bytes**. This single ordered run does not establish a general speedup.
- Actual real-pilot named LM Studio RSS peak: **15,189,348,352 bytes**; sampling
  client peak **81,117,184 bytes**, host available RAM minimum **1,590,124,544
  bytes**. These RSS figures can double-count shared pages, and client RSS does
  not include the Docker backend. VRAM/utilization was not reliably measured.
- Every nineteen-slide PNG and all six real-pilot PDF pages were inspected
  individually. Question **52→84px**, thesis **31→72px**, metric **28→96px**;
  dense grouped body **24→22px** preserves all text. All selected candidates
  pass numeric bounds/overflow/contrast/group/link/asset checks. Three weight
  sets change winners on seven slides; formulas and sensitivity are documented.
  Some repeated accent/editorial treatments and intentional outer whitespace
  remain. Phase 4.3 corrected the earlier mojibake attribution: a diagnostic probe
  read valid UTF-8 JSON using the Windows CP1251 default. Stored summaries and
  native text/PDF are correct; no provider-side corruption was established.
  Commercial visual quality is not claimed.
- Standard real browser smoke also passed generation/edit/reload/redesign,
  three-page PDF and mobile width 390px. Owned QA projects were removed; a final
  comparison against the pre-phase backup preserved **all ten application
  tables / three user projects / forty templates**, except version headers
  deliberately upgraded by migration 0019. User-owned model instances match
  before/after; one backend process remains healthy at localhost:8080.
- Evidence: `test-results/typography-v2/{baseline.pdf,typography-v2.pdf,
  comparison-contact-sheet.png}`, old/new IR and per-slide PNG under
  `baseline`, `matched-baseline`, `matched-after`; typography decisions,
  composition/quality/performance/font/weight reports, `editor` browser evidence
  and `real` actual model-call/resource/individual-page evidence. Artifacts and
  local font binaries stay outside Git. Existing Vite chunk and dependency
  deprecation warnings remain nonblocking.

## Composition Engine v2 / Phase 4.1 — 2026-12-05

- Work is on `feature/composition-engine-v2`; the implementation plan and observed
  storyboard-to-render path were written before runtime changes. A seven-slide
  baseline was frozen in its own SQLite store with IR, semantic scenes, per-slide
  PNG, contact sheet, PDF and measured QA. User projects/templates were not test
  fixtures.
- Added opt-in `composition_engine=v2` / recorded composition contract 2.0,
  separate from existing Visual v1/v2/v3. CompositionSpec describes fourteen
  authored spatial families and bounded design tokens. IR 1.13 / migration 0018
  adds native groups, shape purposes and per-slide composition metadata; old
  documents/runs retain their content and execution contracts.
- At most six candidates per slide are measured together in Chromium, fitted
  once within readable floors, remeasured if needed, rejected for critical
  content/structure/bounds/overlap/contrast failures and ranked across all valid
  choices. Containers and connector UUIDs survive media placement. Per-slide
  spec/layout checkpoints, diagnostic reports, UI opt-in/progress/reporting and
  v2 draft-tool dispatch are implemented. The ordinary legacy fitter is skipped
  after v2 selection.
- Real installed Gemma was tested twice on seven owned QA slides. An initial
  required-media schema failure was reproduced and fixed with per-slide enums;
  explicit resume reused successful scenes/specs. The final clean run took
  **226.646 s**, **21 responses / zero repairs**, **30,035 tokens**. Layout
  evaluation covered **42 candidates in 4.9953 s**. Approved native text was
  identical in the before/after pair; numeric QA found zero text overflows,
  overlaps or failed solid contrast checks. Actual vision review retained three
  warnings on two slides. A real five-tool image-placeholder/layout proposal
  took **19.317 s**, kept containers/text and left the saved deck unchanged.
- Observed peak named LM Studio RSS was **16,640,323,584 bytes**; sampling-client
  peak RSS **81,285,120 bytes**, minimum host available RAM **2,438,078,464 bytes**.
  RSS can count shared pages repeatedly. GPU peak/utilization was not measured.
  No new weights or fonts were downloaded; no image-generation tasks were
  started. One existing owned JPEG was reused in comparison exports after the
  model's placeholder-layout review.
- Actual checks so far: **280 backend tests on Windows**, **46 frontend tests**,
  TypeScript/Vite builds, seven published schema checks, fourteen-family native
  atlas, editor screenshots and fourteen-page PDF. Browser checks cover native
  edit/undo/redo/save/reload, exact text/groups/connections and 390px width. The
  standard real-provider three-slide smoke passed with a 360-second generation
  wait; a first 180-second browser wait was too short for a legacy outline reply
  that reached the output cap and repaired successfully in 203.019 HTTP seconds.
  The final Linux full run passed **279 tests + one platform skip** in 189.82 s;
  the final Windows full run passed in 245.27 s. New composition tests cover all
  fourteen families, best-candidate ranking, media/group invariants, failure
  diagnostics, model wire constraints and both plan/layout resume paths.
- All owned pilot/browser projects were permanently removed after artifact
  capture. Deployment uses guarded online SQLite backups and comparison of all
  ten application tables. The current final backup is
  `/studio/data/backups/before-workflow-466b6b1ca0804aa8a94a9f7a2926e08c.sqlite3`
  with **3 user projects / 40 templates**. The final database matched all ten
  application tables against the original pre-work backup
  `/studio/data/backups/before-workflow-b604eb6254b044f69757269607c399b5.sqlite3`,
  allowing only version-header upgrades. Both services are healthy on 8080;
  active_provider/release_warning are null, loaded model instances match the
  initial state and Comfy reports no reserved torch memory.
- Visual assessment: panels/grouping and media placement improve over baseline;
  short-slide whitespace, narrow comparison columns and diagram explanation
  association still need judgement. Passing tests is not commercial quality
  parity. Full architecture, reproduction, metrics and limits:
  [COMPOSITION_ENGINE_V2.md](COMPOSITION_ENGINE_V2.md). Local deliverables are in
  ignored `test-results/composition-v2`, including the final paired contact sheet
  and real tool proposal.

## Git source packaging — 2026-12-05

Prepared the source repository at [Sanmen87/LocalPresentation](https://github.com/Sanmen87/LocalPresentation) as private. Git excludes local configuration/secrets, project databases/assets, model weights, caches, virtual environments, node_modules, builds and QA exports. README now describes the current design/image workflow. Pilot scripts accept explicit source/reference parameters instead of a personal machine path. All six published JSON schemas were regenerated from current Pydantic contracts and `scripts/export-schemas.py --check` passed; script compilation and both updated CLI help checks passed. A pre-publication scan found no known credential patterns or actual nonempty local secret values in candidate source files. Runtime/model settings and user presentations were not changed by packaging.

## Shared design profiles, hybrid media and slide tools — 2026-12-05

- Deployed template-derived color/typography profiles shared by semantic v3 planning, composition, image prompt generation and phase-aware vision review. Auto/required/off policies can be set globally or per slide. Photos can accompany cards, comparisons, diagrams and callouts. Measured authored layouts retain approved text; connected diagrams stay full-width above explanation and a normally proportioned photo. Shared examples/qualifications can appear below groups; omitted source bullets are retained in a reported shared block rather than dropped. **Migration 0017 / IR 1.12** is additive; prior v1/v2 semantic and legacy image jobs retain their recorded contracts.
- Palette-conditioned image jobs snapshot current IR colors, preserve the canonical prompt and record actual `effective_prompt` plus profile SHA-256. The Comfy graph uses that exact effective input. Natural object/skin/plant colors remain allowed; palette direction controls surroundings, lighting and accents. The image dialog exposes template matching or the user's prompt only. No new model weights/fonts/cloud providers.
- Whole-slide editing now offers a bounded internal tool mode (seven turns/fourteen calls) with scoped handles, one image addition, authored layouts, frames, actual preview/feedback and finish. All operations stay in a private IR draft and preserve current text, existing pixels/prompts and uploaded fonts. Unknown tools/handles/arguments are rejected; captions must quote supplied material or the explicit instruction. The existing content-rewrite mode and ordinary revision-checked preview/apply/undo/save remain available. No external MCP server was required. See [DESIGN_SYSTEM_TOOLS.md](DESIGN_SYSTEM_TOOLS.md).
- **Full checks: 261 Windows backend tests; 260 Linux tests plus one frontend-source parity skip passed.** Subsequent shared-content/phase-aware-review/diagram-aspect regressions passed **39 focused Windows tests and 38 Linux tests plus the same skip** in the final image. **45 frontend tests**, TypeScript/Vite/Docker builds, the standard three-slide browser smoke and the new MOCK browser workflow passed. Browser checks cover hybrid policies, preview without saving, apply/undo/reload, effective prompt metadata, unchanged text, PDF and 390px without page JavaScript errors.
- **Real local pilot on five copies of source slides 1/3/9/15/25 passed.** Gemma chose process+image, cards+image, comparison+image, process+image and a text comparison without image. Three images were explicitly required; one optional image was selected by the model. A failed third-scene request resumed from its two completed checkpoints. Source title/bullets/notes stayed exact. Native tool calls executed get_slide → add_image_block → set_layout → render_preview → finish_proposal, preserving all current text; preview/apply/restore passed. A real SDXL 768×448/16-step/seed 22005 image used the indigo/violet template direction, was visually inspected and exported in a five-page PDF. The process/photo layout was additionally checked/exported with its original diagram links/text and a normal photo aspect. Artifacts: `design-tools-pilot.pdf`, `design-tools-pilot-page-1.png`, `design-tools-palette-image.jpg`, `design-tools-pilot-scenes.json`, `design-tools-pilot-proposal.json`, `design-tools-tool-proposal.pdf`, `design-tools-palette-task.json`, `design-tools-browser.json`.
- Limits observed: pre-raster vision review produced aesthetic warnings and false errors about intentional image slots, despite zero measured overflow/solid-surface contrast/box-overlap errors. Final v3 review now receives the shared profile, measured checks and explicit expected-placeholder status; a focused regression verifies this phase-specific contract. Vision opinions remain advisory rather than an automatic certificate of quality. The pilot PDF contains one real generated image and three intentional slots/prompts; raster generation remains explicit.
- Initial backup `/studio/data/backups/before-workflow-9f5d8743bc094a9887627fa264538f34.sqlite3`; final guarded backup `/studio/data/backups/before-workflow-e34a93f991d74dfa90d70fac7f742056.sqlite3`. After owned QA cleanup, exact comparison against the initial backup preserved **all ten application tables, 3 user projects and 40 templates**, allowing only the declared IR header upgrade. Original source was unchanged during the pilot; loaded LM Studio instances matched before/after. Both production containers are healthy on localhost:8080, ComfyUI is connected on loopback 8188, `active_provider=null`, `release_warning=null`, and measured PyTorch reserved VRAM is zero. Native QA servers were stopped.

## Photo-frame library and semantic use — 2026-12-04

- Expanded the six image-effect presets to **17**: captioned/tilted Polaroid, matte, offset backing, gradient, inset line, true circular portrait, browser chrome, focus corners, cut corners, tape, asymmetric leaf and stacked prints, alongside the existing basic styles. Compact rendered previews are grouped by category; colors, padding, stroke, angle and applicable parameters remain editable. Decorations belong to one image block, so layers, crop, image replacement and undo keep working. Photo captions are content and are cleared from reusable template layouts.
- **Migration 0016 / IR 1.11** upgrades only deck/compose version headers. Existing templates, snapshots, images and image-job inputs/results retain their data. Authored typed CSS is rendered by matching React/export policies; supplied HTML/CSS is not executed. New semantic runs use visual contract v2 with frame IDs and optional source-quoted Polaroid captions; legacy visual v1 runs retain their wire contract. Scoped regeneration receives the catalog and changes framing through validated `photo_*` proposal fields while preserving image assets. No model training or new downloads.
- **253 Windows backend tests**, followed by **52 focused Windows tests** after final provider/scope changes; the **final Linux image passed 254 tests with one frontend-source parity skip**. **43 frontend tests** and TypeScript/Vite/Docker builds passed. All 17 styles rendered on three backgrounds into a nine-page PDF with no detected text/caption overflow. Native MOCK and production browser acceptance passed all 17 editor/export style comparisons, caption reload/undo, true-circle numeric/keyboard/pointer resizing, template caption removal, three-page PDF and 390px without page JavaScript errors. Standard three-slide native smoke and four-image-choice MOCK regression also passed. Real scoped checks exposed optional-field skipping and unrelated crop/layer defaults; selected-kind nullable schemas and an independently validated explicit appearance-only scope now protect those requests. See [PHOTO_FRAMES.md](PHOTO_FRAMES.md).
- **Real local Gemma acceptance passed through the production shared resource manager**: a four-slide reviewed-text design chose browser chrome for the interface slide and no images/frames for the other three slides. The scoped request «измени только оформление … паспарту … #223344» returned a white matte with the requested border, preserving raster asset, prompt, position, size, crop and layer. Preview left the saved deck unchanged; apply and restoring the original passed revision-checked saves. Approved text remained exact, four-page PDF exported, measured QA had no overflows/adjustments and loaded LM Studio instances matched before/after. This demonstrates catalog use without promising a photograph on every slide or real-model selection of every preset. Evidence: `photo-frames-llm.json`, `photo-frames-llm-proposal.json`, `photo-frames-llm.pdf`, `photo-frames-browser.json`, `photo-frames-catalog.pdf`.
- Initial migration backup: `/studio/data/backups/before-workflow-e08fdeb40ad14beb9ddd8f0511d22c8a.sqlite3`. Fresh guarded backups accompanied later provider fixes and captured intervening project revision changes. Final backup `/studio/data/backups/before-workflow-b2c25ae356204c46ae7a5592353c9515.sqlite3` matched **all ten application tables, 3 current projects and 40 templates exactly after QA cleanup**. No earlier content was restored over later revisions. Own QA projects/templates were removed and native QA servers stopped. Both production containers remain healthy on localhost:8080; ComfyUI is connected on loopback 8188, `active_provider=null`, `release_warning=null`. No new model weights/fonts/external assets were downloaded.

## Image choices and block effects — 2026-12-04

- Added 1–4 sequential image choices with distinct reproducible seeds, a 2×2 gallery, larger selected-image preview and explicit apply. Each completed raster/proposal commits separately; failures/cancellation preserve earlier choices and resume only missing variants. One GPU lease covers the group and every native graph still has batch_size=1. Legacy single-result jobs remain readable/resumable. Accepted choices can be switched after save while retaining manual framing/geometry, provided the block still belongs to that generation and its prompt is unchanged.
- Added typed image/shape effects: soft/floating shadows, thin borders, photograph/Polaroid frames, local frame colors/widths and rounded corners. Six compact visual presets are available for images; shapes expose the applicable four. Effects are ordinary IR properties retained in saved/portable templates and matched by React and trusted HTML/PDF/PNG. Existing images without effects retain prior appearance. **Migration 0015 / IR 1.10** changes only prior deck/compose version headers; existing snapshots and image job inputs/results are not rewritten.
- **231 backend tests passed on Windows and again in the final Linux image; 41 frontend tests and TypeScript/Vite/Docker builds passed.** Regressions include resuming after the second variant fails, cancelling/resuming a partial group, distinct seeds/assets with batch_size=1, unchanged deck until apply, typed effects and actual Polaroid/shadow pixels in HTML and PDF. Native MOCK and **production real ComfyUI/SDXL on Arc A770** browser acceptance passed four seeds/assets, progress between variants, preview without applying, gallery persistence across reload, choosing variants 3/4, undo/redo, switching after save without losing frame/rounding, identical editor/export computed styles, portable-template effects, unchanged approved text, three-page PDF and 390px without page JavaScript errors. The required standard three-slide browser smoke also passed. All four real images were visually inspected in the gallery. Evidence: `image-choices-browser.json`, `image-choices-last-task.json`, `image-choices-gallery.png`, `image-choices-mobile.png`, `image-choices-export.png`, `image-choices-effects.pdf`. See [IMAGE_CHOICES_EFFECTS.md](IMAGE_CHOICES_EFFECTS.md).
- Deployed after fresh online backup `/studio/data/backups/before-workflow-ca3f554d7b2145dca296a0e7eb11c93c.sqlite3`. Strict comparison before and after production QA cleanup preserved **all ten application tables, 3 current user projects and 40 templates**, allowing only the declared IR header upgrade. User changes made since the earlier baseline were included in this fresh backup. Own QA projects/templates were removed and native QA servers stopped. Both production containers remain healthy; ComfyUI is ready, `active_provider=null`, `release_warning=null`, and final telemetry reports zero PyTorch reserved VRAM. No additional models or external assets were downloaded.

## Earlier Phase 3 baseline acceptance

Current phase transition (2026-12-04): Phase 2 accepted; see [acceptance evidence and limits](PHASE2_ACCEPTANCE.md). The working Phase 3 baseline is deployed and verified with **real SDXL on Intel Arc**: ComfyUI v0.47.0 / Intel XPU, checkpointed txt2img/img2img proposals and editor preview/apply/undo. The explicitly approved SDXL download recovered after a power outage; all **6,938,078,334 bytes** passed the official SHA-256 before activation. See [image workflow and model details](PHASE3_IMAGES.md). Advanced image adapters remain separate follow-up work; no inactive controls were added.

Latest checks: **221 Windows backend tests**, then **16 focused image tests** after final recovery/provenance changes; the fresh Linux image passed **222 backend tests**. Frontend **37 tests** and TypeScript/Vite/Docker builds passed. Native MOCK image browser, the full Phase 2 reference/template regression and standard three-slide generation/edit/export smoke passed. **The production Chromium image workflow passed with real ComfyUI/SDXL (mock=false)**: txt2img at 768×448/16 steps/seed 12345, persistent proposal across reload before apply, single-block apply/undo/redo/save/reload, stale-prompt indicator, unchanged approved text, three-page PDF, img2img from the generated project asset, and 390px without page JavaScript errors. ComfyUI reported **18.34 s / 17.38 s** for the two executions; neither needed OOM fallback. The generated raster was visually inspected (plant/notebook, no blank/black output). Evidence: `images-browser.json`, `image-last-task.json`, `image-generated-comfyui.jpg`, `image-proposal.png`, `image-generation-mobile.png`, `image-generation.pdf`.

Deployment backup: `/studio/data/backups/before-workflow-44f42bbcc355473ca30f8ad9ba28b11e.sqlite3`. Exact comparison after real QA cleanup preserved **all ten current application tables, 3 user projects and 40 templates**. An additional comparison against the pre-0014 Phase 2 backup preserved all nine old tables with only allowed IR version headers changed. Both production containers are healthy on localhost:8080; ComfyUI remains ready on loopback 8188. Own native QA servers and fixtures were removed/stopped. After real inference, `active_provider=null`, `release_warning=null`, ComfyUI measured `torch_vram_total=0` and full device memory free. This verifies the reported PyTorch cache transition; it is not a complete driver-memory audit.

## Implemented — Phase 0/1

- FastAPI modular backend, Pydantic schemas, SQLAlchemy/SQLite, automatic Alembic migration, YAML/.env configuration and JSON application logs.
- Persistent projects and briefs, optimistic revisions, stable slide/element IDs and IR 1.0 JSON Schema.
- Deterministic, visibly marked mock and LM Studio/Ollama text providers with installed-model checks, schema validation/repair, bounded timeout, serialized provider lease and unload residency verification.
- Three-stage persisted pipeline, per-stage artifacts/attempts, cancel/resume, startup recovery and SSE with client polling fallback. Previous successful presentation survives failed regeneration.
- React/TypeScript/Vite, Tailwind, Radix dialogs, Zustand and TanStack Query. Russian/English UI, light/dark themes, responsive dashboard, creation/brief forms, three-pane slide workspace, text/notes editor and real export controls.
- Jinja autoescaped HTML, live IR preview, isolated Chromium PDF/PNG, basic text-overflow inspection. HTML/JSON/PDF downloads are saved to disk too.
- Local demo brief, vector reference, authored style profile, seed script, development scripts, Dockerfiles and Compose health checks/persistent volume.
- Documentation: architecture, roadmap, API, IR, pipeline, security and hardware boundaries.

## Verification actually run — 2026-12-03

- Backend: **31 passed**, including API/integration, revision conflicts, restart/mirror recovery, stage resumption, cancellation, provider failures, resource serialization, schema/security cases (including chunked-body limits) and mocked Ollama repair/unload.
- Real Chromium rendering: all three styles, no default text overflow, six PDF pages with 960×540 pt geometry (1280×720 CSS px); API PNG and PDF checks included above.
- Frontend: **3 component tests passed**. Production `tsc -b && vite build` passed.
- Browser smoke on local Vite/FastAPI: **passed**, create → generate → edit → save → reload → PDF download → regenerate. PDF contained six pages and edited text. Unsaved-navigation protection, dark/light themes, Russian/English and 390px dashboard and editor without horizontal overflow verified; no page JavaScript errors.
- Docker Compose: **both final images built**, frontend/backend health checks passed. The full browser smoke also passed through nginx/Compose, including real PDF generation in Linux Chromium. **31 backend tests passed again inside the Linux container**. After `docker compose restart`, the stored project and IR matched the pre-restart snapshot exactly and PDF remained available. An initial minimal Linux image needed `libatomic1` for the Node runtime bundled with Playwright; the final Dockerfile includes it.
- One dependency deprecation warning remains: current Starlette TestClient supports installed httpx but recommends its newer httpx2 integration. No runtime test failure resulted.

## LM Studio update — 2026-12-03

- Discovered the already running LM Studio server on loopback port 1234 and installed `google/gemma-4-12b`, Q4_K_M, 12B, with `vision: true` reported by native API v1. The local ignored `.env` now selects this provider/model, context 8192, output limit 4096 and total inference timeout 300 seconds. Portable defaults remain mock; Ollama remains an optional backward-compatible adapter.
- Added native discovery/loading/unloading and OpenAI-compatible JSON Schema chat completions. User-owned loaded instances are reused and preserved; only instance IDs returned by this app's own load calls are unloaded. Another resident LLM blocks a new load rather than being silently evicted. No downloads or LM Studio/host configuration changes.
- Added internal vision analysis for bounded inline PNG/JPEG/WebP, with capability checks and validated description/palette/text language. Reference-upload/gallery and applying reference styles in the UI are still Phase 2.
- `/api/system` discovers connection/model/vision without loading the model. The frontend correctly labels LM Studio and shows the configured model and discovered image capability. Docker uses host.docker.internal:1234; reachability to this installed server was verified from a container.
- **46 backend tests passed in the final Linux image**; the Windows suite and targeted LM Studio/pipeline checks also passed. **3 component tests passed**, production build passed. LM Studio HTTP mocks cover structured repair, ownership, installed-model detection, memory conflicts, discovery, URL restrictions, API-token errors, interrupted-load warnings, pipeline model provenance and vision messages. Both updated images were built; test services were stopped after verification, leaving LM Studio itself running.
- **Live Gemma 4 verification passed**: three-slide outline → IR → real PDF, and actual rendered-slide image → structured vision analysis. Both operations ran within one serialized provider lease; the API confirmed this app's loaded instance was absent afterward. The live text+vision group took about 103 seconds on this computer. Reproduce with `scripts/check-lmstudio.py --outline --vision`; artifacts are under `test-results/lmstudio-*`.
- **Full browser flow with real LM Studio/Gemma through Docker passed**: generate three slides → edit/save → reload → real PDF containing edited text → regenerate with Gemma. Russian/English, light/dark and 390px mobile checks passed without page JavaScript errors. Run `scripts/smoke.py --url http://127.0.0.1:8080 --slides 3 --generation-timeout-ms 300000` to reproduce. The generated project was retained as “Gemma 4 · локальный AI” in the Docker data volume.

Reports/screenshots/PDF are local under ignored `test-results/`; the reproducible browser test is `scripts/smoke.py`. Dependencies are pinned by frontend/package-lock.json and backend/requirements.lock.

A six-slide mock demo was seeded into the local data directory and Docker volume. Test services are stopped after verification; use the README commands to start them again. No AI models were downloaded or host system settings changed.

## Not implemented / limits

Phases 2–6 remain mostly planned: document imports, vision/reference workflows, user templates, image providers/ComfyUI, GPU telemetry/budgets, OOM strategies, agent chat, storyboard approval/reordering, Monaco, full QA, PPTX and ZIP import/export. The user-authorized text/image editor, raster uploads, geometry controls and session undo/redo are now implemented as an early subset.

IR 1.6 supports text/shapes/local raster images, project fonts and typed gradient/pattern backgrounds in 16:9, with explicit legacy 1.0–1.5 migration. Edits can overflow fixed text boxes; basic layout-check detects text overflow but there is no automatic fitting or complete QA yet. System fonts can render differently across OSes. Generation history is diagnostic, not full version restoration. SSE delivers snapshots, not replayable logs. One backend worker is mandatory. Physical VRAM release is unknown. A live Ollama model/GPU was not used for verification; its adapter was tested with an HTTP mock. Default exposure is loopback only; complete LAN/multiuser hardening is deferred.

## Manual text/image editor update — 2026-12-03

- Added canvas element selection, drag with 8px snap (Alt bypass), corner resize, precise geometry fields and keyboard movement/resizing. Text can be added/removed and edited with typography/color/weight controls; double-click focuses its text field. Manual image upload/replace retains element identity/geometry and supports cover/contain, crop focus and alt text. Layer controls and 40-step session undo/redo are included. Saves use existing revision and active-task protections.
- Added project-scoped immutable raster assets, SQLite migration 0002 and explicit IR 1.0→1.1 compatibility for existing projects and compose checkpoints. Image upload validates MIME/content/bytes/pixels, rejects SVG and animations, fixes EXIF orientation, strips metadata, downsizes without upscaling and reencodes PNG/JPEG. Assets are integrity-checked and embedded into HTML/PDF/PNG. Blob-based previews use authenticated requests, including when API tokens are enabled.
- Created an online SQLite backup of the existing Docker project data before migration, under `/studio/data/backups/before-ir-1.1-*.sqlite3`. Existing projects are preserved; the new tests use a separate native test data directory or explicitly marked fixture projects.
- **58 backend tests passed on Windows and again in the final Linux image**, **6 frontend component tests passed**, production build passed. Coverage includes actual image pixels in Chromium PNG and embedded image objects in PDF, malformed/MIME-mismatched uploads, alpha/EXIF/metadata normalization, size/pixel/animation limits, cross-project access, authenticated upload/fetch, restart/integrity errors and upgrading a database created at Alembic 0001.
- **Actual browser editor flow passed** on local Vite/FastAPI: change title/font → add text → drag → undo/redo → upload image → replace image preserving frame/ID → resize → delete/undo → save/reload → PDF with image and edited text → standalone HTML with loaded embedded image. Mobile 390px had no horizontal overflow; no page JavaScript errors. Reproduce with `scripts/smoke-editor.py`. The existing generation browser smoke also passed after the editor integration.
- **Both final Docker images built and health checks passed. The same full browser editor test passed through nginx/Compose**, including actual image uploads, blob previews, image replacement, geometry/undo, mobile layout and offline HTML/PDF with images. A read-only comparison with the pre-update database confirmed that all three existing presentations retained their text/elements/geometry and upgraded to IR 1.1. Generated reports/screenshots/PDF are under `test-results/editor-*`. The updated application is available on localhost:8080; native preview services are stopped after QA.

Limits: image editing means placement, crop focus, size and replacement, not retouching or AI inpainting. Reference analysis/gallery, ComfyUI generation and slide reordering remain deferred. Undo/redo is local to the unsaved editing session. Unused uploaded assets remain in the project for undo/replacement, and JSON exports reference them; back up the entire project or use self-contained HTML. Full regeneration replaces manual edits after the existing confirmation.

## Block sidebar, fonts and project trash — 2026-12-03

- Reviewed the ten repositories supplied by the user against pinned commits and actual license/manifests/selected source files. Eight research documents and ADR 0001 record the evidence and choice to retain the current local IR application. No source from those presentation applications is copied. Radix Tabs 1.2.1 and FontTools 4.69.1/Brotli 1.2.1/Zopfli 0.4.3 are integrated as dependencies; their notices are included in THIRD_PARTY_NOTICES.md and the frontend public notices file. Whole external applications and PPTX round-trip POCs were not run.
- Added project deletion with a named confirmation, a trash view and restoration. Delete/restore increment revision; stale revisions and active generation are rejected. Trash hides projects and blocks reads, edits, asset access, export, generation and resume. Database rows, images/fonts and output files are retained. Permanent purge was deferred at this checkpoint and is added in the later custom-design update below.
- Added an accessible contextual sidebar with Blocks, Properties and Fonts tabs. A typed catalog inserts heading, paragraph, list, quote, statistic, two-column, three-card, divider and rectangle presets, plus image upload. Presets become ordinary editable IR elements and are one undo action. The 30-element limit includes every element in a composite preset. Canvas selection opens Properties; the Add Block button opens the catalog. Added font selection, alignment, line spacing, shape fill and presentation background controls alongside existing text size/color/weight, geometry, image replacement/crop and layers.
- Added project font upload (TTF/OTF/WOFF/WOFF2, 5 MiB), parsed and normalized to WOFF2 without installing OS fonts. Decode budgets inspect compressed/uncompressed directories and metadata; font complexity, embedding restrictions and file integrity are checked. Font names remain display data; fixed UUID aliases enter CSS. Same-project references and aggregate font budgets are checked before save. Authenticated FontFace preview and embedded data fonts in HTML/PDF/PNG share the saved IR; Chromium waits for font readiness. Fonts can apply to the selected text or reset per-element font choices throughout the deck.
- Migration 0003 adds font metadata/trash and upgrades saved presentations and compose checkpoints from IR 1.0/1.1 to 1.2. Before deployment an online SQLite backup was created at `/studio/data/backups/before-ir-1.2-33248b31c39945799912301dfba90554.sqlite3`. Read-only comparison before and after deployment verified that all **three existing projects** retained their briefs, revisions, text, IDs, images and geometry; only their IR version header changed. Docker and the already installed LM Studio server were recovered after the user's power interruption; Gemma remains installed, with no inference/download needed for this change.
- **74 backend tests passed on Windows and again in the final Linux image. Seven frontend tests passed**, and the final TypeScript/Vite production build passed. npm reported zero vulnerabilities after updating the test runner to Vitest 5.1.2. Existing TestClient/httpx deprecation and Linux read-only pytest cache warnings do not affect runtime behavior.
- **Native browser checks passed:** generation/save/export regression smoke, the existing text/image editor flow, and new sidebar/font/trash flow. **Both final Docker images built and health checks passed. Both editor browser flows also passed through nginx at localhost:8080**, including actual fonts embedded in PDF, standalone file-based HTML loading the font, six-element preset undo/redo, save/reload, trash/restore, image upload/replacement and 390px mobile. The new sidebar flow additionally checked 1366px and 1024px widths. No horizontal overflow or page JavaScript errors were observed. Reproduce with scripts/smoke-sidebar.py and scripts/smoke-editor.py; reports, screenshots and export samples are under ignored test-results/.

Limits: blocks are inserted at fixed initial positions and may overlap existing content; arrange them on the canvas. Built-in fonts can fall back differently by OS; uploaded fonts keep their own embedding constraints. Font uploads remain in their project when unused so undo/drafts are safe. JSON exports reference local image/font assets; use HTML for a self-contained export and include the full data directory in backups. This is a focused sidebar/editor extension, not full Gamma parity or native PPTX editing.

## Permanent deletion, custom LLM design and image prompts — verified 2026-12-04

- Added a separate **Delete permanently** action in trash with a named confirmation and cancellation. The API requires a trashed project, the current revision and no active generation. It atomically deletes project/assets/runs from SQLite and records pending filesystem cleanup. The canonical project directory is removed afterward; locked/interrupted cleanup retries on startup. Resolved path and symlink checks protect adjacent directories. Existing backups are kept separately. Exports recheck project existence after asynchronous rendering so a finishing export cannot recreate a purged directory.
- Expanded briefs, IR and the form from 3–12 to **1–100 slides**. Content is generated in batches of at most six, with previous titles as continuation context, per-batch timeouts, persisted progress and completed-batch checkpoints. Resume keeps completed slides and requests the remaining range. Presentation PUT accepts 8 MiB while other JSON endpoints retain 1 MiB. Tests cover 1, 13 and 100 slides, continuation after a second-batch failure and a valid presentation save exceeding the former 1 MiB body limit. Live generation of all 100 slides was not run; this bound is verified with the explicit mock provider.
- Added **Design from description** alongside existing styles. The local model creates an original palette, cover/content/closing text/image regions and bounded rectangular decorations from the description. Results become editable IR, with the description/name and design checkpoint retained. Arbitrary generated HTML/CSS/scripts are not executed. Invalid bounds go through bounded provider repair; colliding regions are reflowed without replacing the model's colors, typography or decorations. Large background shapes render behind smaller accents. Fixed text frames can still need manual adjustment for unusually long content; this is not complete layout QA.
- Added image blocks with an optional owned raster asset and a saved `image_prompt`. New UI briefs enable image frames/prompts by default; legacy briefs retain false for compatibility. The outline model writes a prompt for every enabled slide. The editor can add a prompt-only image frame, edit/copy its prompt, request an individual prompt from the current local model, and upload/replace the finished image while keeping the prompt. Individual requests use the serialized provider lease and revision checks before and after inference; saving the slide persists the returned draft. Empty frames are labelled in preview/HTML/PDF. **Actual image generation remains unimplemented**; no image-provider download or cloud call was introduced.
- Migration **0004 / IR 1.3** adds durable deletion cleanup and upgrades existing presentation/compose version headers without changing text, IDs, images or geometry. Before deployment the existing Docker database was backed up to `/studio/data/backups/before-ir-1.3-2275126039014402987ecba38a127877.sqlite3`. After deployment and after final browser cleanup, comparison with that backup confirmed all **three original projects** retained their briefs, revisions and complete presentation contents apart from the IR version header.
- **88 backend tests passed in the final Linux image; nine frontend tests and the TypeScript/Vite production build passed.** The Windows full suite passed 87 tests before the final background-order check, and that additional pixel-rendering test passed separately on Windows. Tests include permanent row/file deletion, preservation of adjacent projects, locked-file cleanup on restart, late-export deletion races, stale prompt revisions, batching/resume, design repair/reflow and actual accent pixels under an LLM-supplied background. The remaining TestClient/httpx deprecation warning does not affect runtime checks.
- **Live installed Gemma 4 verification passed:** actual slide text and per-slide image prompts, an original dark/cream/orange design, an independent image prompt, and rendered PNG/PDF. An initial live design exposed overlapping frames despite JSON repair; the final implementation normalized those regions and succeeded. The saved real outline was reused for that follow-up, and the final design/prompt group took 107.64 seconds. The app-owned model instance was verified unloaded afterward. Reproduce with `scripts/check-custom-design.py --run`; `--reuse-outline` resumes from the saved test outline. Reports and real-model artifacts are under ignored `test-results/custom-live-*`.
- **Browser checks passed** for creating a 13-slide custom brief, mock generation, prompt editing/request, upload while retaining the prompt, save/reload, 13-page PDF, 390px layout and confirmed permanent deletion. The prior generation/editor smoke also passed on isolated native mock storage. The final **Docker/nginx browser flow passed at localhost:8080**, using a marked 13-slide mock-content fixture with the already generated real Gemma layout; its individual prompt button invoked the real installed Gemma. Cancellation and confirmation of permanent deletion were exercised, and only that exact QA fixture was deleted. No page JavaScript errors were observed. Reproduce via `scripts/smoke-custom.py`; the final report is `test-results/custom-smoke.json`. Both application containers are healthy and remain running.

Limits: the selected custom design currently supplies three generated layouts per presentation, rather than a separate newly designed layout for every slide. Canvas text, shapes and owned images remain the supported editable primitives. Actual image generation, arbitrary HTML, native PPTX editing and full visual QA remain deferred.

## Reusable styles and scoped LLM regeneration — verified 2026-12-04

- Added **Save style as template** in the editor and a global **Templates** library with use/delete controls. A style stores the current palette, cover, chosen content layout and closing layout, including typography/geometry and independent copies of referenced uploaded fonts. Source text, notes, photographs, alt text and previous AI instructions are stripped. Placeholders replace content. The library is limited to 100 styles; each selected layout needs title/body text slots. Styles from mock output remain labelled mock when reused/resaved.
- Selecting a style uses Brief `style: template` and `template_id`. Creation/brief updates copy its sanitized layout and font bytes into an immutable project snapshot with fresh owned font UUIDs; each full run also snapshots the template before inference. Generation fills the stored slots and skips the design-model stage. Source-project or library deletion cannot invalidate the new project; existing snapshots remain available for regeneration and brief edits after deletion. Missing-image-slot templates require image prompts to be disabled, with the form enforcing that selection.
- Added **Regenerate slide** and **Regenerate block** with an instruction field, side-by-side source/proposal preview, explicit apply/discard and existing undo/redo. Proposals operate on the current draft and do not autosave or alter unrelated slides. Block mode merges only the selected block (and its title metadata if applicable); image pixels and ownership stay intact. The model may adjust text/style/geometry, or current-slide operations with bounded additions/removals. It cannot change IDs, kinds, asset/font UUIDs or another slide. Revision/run/ownership checks bracket the provider lease; invalid structured output is repaired within the configured attempt limit.
- Apply is one local history action; normal Save persists it. Draft/revision comparison rejects stale proposals. Closing the preview aborts its request and ignores late results; the server watches disconnects and cancels the provider task when detected. Model-context size is bounded with an actionable error to select one block for oversized slides. This is a draft-proposal workflow, not an additional durable generation-job history.
- Added **IR 1.4 / migration 0005**, style/font storage and cleanup tombstones, project template snapshots, optional per-slide background and per-target AI provenance. Mock provenance remains visible in preview, saved HTML/PDF and reloads. Before migration, all existing Docker data was backed up at `/studio/data/backups/before-ir-1.4-97a862e949e74ec681ab70e4a9eabf49.sqlite3`. The application container was absent at backup time, so the existing named volume was backed up through a one-shot helper before starting the new image. No old project was deleted or regenerated.
- **97 backend tests passed on Windows and again in the final Linux image; 11 frontend tests passed**, and final TypeScript/Vite and Docker builds passed. Added checks cover font portability after source/library deletion, sanitization, immutable project regeneration, stale revisions, source/target scope, asset injection, malformed geometry, real-provider structured repair, cancellation cleanup, preview/apply/undo and saved-style selection. The existing TestClient/httpx deprecation warning remains nonblocking.
- **Live installed Gemma checks passed** for one selected heading and one whole slide, preserving all other blocks for the heading edit. The grouped calls took 107.27 seconds; the app-owned instance was verified unloaded afterward. This direct check creates no user project. Reproduce with `scripts/check-scoped-ai.py --run`; outputs are under ignored `test-results/scoped-live-*`.
- **Browser workflow passed on isolated native mock storage and through final Docker/nginx with real LM Studio/Gemma**: scoped proposal → preview without saving → apply → undo/redo → Save; a whole-slide proposal was discarded without changing saved IR; style save → library use → three-slide generation from the saved style → library deletion → project reload retaining its own snapshot. Other blocks/slides were compared with the source, 390px layout had no horizontal overflow, and no page JavaScript errors occurred. The script deleted only its exact two marked projects and style. Reproduce with `scripts/smoke-style-ai.py`; the final report is `test-results/style-ai-smoke.json`.

Limits: templates reuse three sanitized layouts, not arbitrary HTML or PPTX masters. New bullet groups fill body slots; unused text slots can be omitted. Multiple image frames start with a shared slide prompt and can be refined individually. Actual image generation, consultant chat, rich text and full visual QA remain deferred. Uploaded images are preserved during scoped image edits; only their prompt/crop/frame can change.

## Long lecture input and per-project context — verified 2026-12-04

- Expanded topic from 2000 to 200000 characters and added a separate exact-preserved source_text field (200000 characters). The form supports pasted lectures, local TXT/MD selection up to 2 MiB with UTF-8/Windows-1251 decoding, character counts and sequential slide-heading detection with an explicit use-count button. Too-long files/requests fail without silently cutting the source. Full source remains in SQLite and mirrored project/run JSON; dashboard summaries omit it. New Brief fields use compatible defaults; database migration/IR version change is unnecessary (IR remains 1.4).
- Added per-project context_tokens selection including **81920 / 80k**, bounded by model discovery and the app maximum of 262144. Native LM Studio loads and Ollama options receive the selected window; global defaults remain 8192. Discovery distinguishes advertised maximum from loaded context. Adequate user-owned instances are reused, undersized ones produce an explicit reload message, and unsupported windows are rejected. No user-owned instance settings are changed. Scoped regeneration and individual image-prompt calls also honor this selection.
- Source-aware generation maps sequential slide sections to matching output numbers, retaining original heading titles, intermediate demonstrations and trailing homework. Other source text is sent whole when it fits, or losslessly partitioned between output ranges. Batches reduce from at most three slides with image prompts/four without until estimated input plus output reserve fits. A single oversized section fails explicitly; source is preserved. Source SHA-256, full length, selected context and completed ranges accompany resumable checkpoints. Design/image/scoped calls use the selected slide/compact brief instead of repeating the full lecture. Structured repair retains the original input and bounds added response/error text; token estimation is explicitly heuristic.
- **107 backend tests passed on Windows and again in the final Linux image; 12 frontend tests passed**, and TypeScript/Vite/Docker builds passed. New coverage checks lossless full-source ranges and final markers, large brief storage and lightweight summaries, resume from completed source batches, 81920 load payload without changing defaults, unsupported/user-owned windows, compact downstream calls and bounded repair. Existing TestClient/httpx deprecation remains; Linux pytest additionally reports an unwritable optional cache, with no failed checks.
- **User-supplied lecture browser checks passed** on isolated native MOCK and the final Docker/nginx LM Studio app: all **18302 characters**, **24 detected slides**, selected **81920** context and exact source after reload; 390px form had no horizontal overflow and no page JavaScript errors. All 24 slides were generated on MOCK storage, explicitly marked as such. Production check saved/reopened the source/context without allocating an 80k model cache. Each successful lecture check removed only its own marked fixture. Reproduce with `scripts/smoke-lecture.py --source-file <lecture.txt>` (`--generate` is restricted to MOCK). Reports contain metrics, not a copied lecture.
- **Live installed Gemma inference passed on the first and last lecture sections at 8192 context**, with real image prompts; the last response incorporated the homework. The two sampled calls took **97.83 seconds**, and the app-owned instance was verified unloaded. This is a sampled real-provider check, not a full real 24-slide generation or a physical 80k memory test. Reproduce with `scripts/check-lecture.py --source-file <lecture.txt> --run`; outputs are under ignored `test-results/lecture-live-*`.
- The required standard browser/export smoke also passed on isolated native storage: create/generate/edit/save/reload/regenerate, six-page PDF with edited text, English/Russian, themes and 390px views without page errors. Both final Compose services are healthy on localhost:8080. An online SQLite backup was created at `/studio/data/backups/before-long-material-722c15f69b44496a9e949262d899d94a.sqlite3` before deployment. Post-deployment comparison confirmed **all three user projects retain exactly their brief, presentation and revision**; no old project was regenerated or deleted.

Limits: TXT/MD is plain-text ingestion; PDF/DOCX extraction and semantic document retrieval remain deferred. Context estimates are not exact tokenization; very large sections can require a larger selected window or more output slides. An 80k setting does not establish available RAM/VRAM, and loaded undersized user instances require manual reload in LM Studio. No actual image generation was added.

## Generation timeout recovery — 2026-12-04

- Diagnosed the actual failed user run: 26 requested slides, 24 source sections, 18302 source characters and selected 81920 context. Three slides were checkpointed; the next outline call exceeded the configured 300-second deadline. Full lecture was supplied in whole-source mode because source/output counts differed. Runtime diagnostics confirmed successful loading/inference, with a 4096-token completion and subsequent repair rather than a model-download/connectivity failure.
- Outline timeouts now strictly decrease the batch size at the same offset and persist the limit. Completed slides remain untouched; a one-slide timeout reports the number, timeout and saved count. Resuming the old generic TimeoutError starts with single-slide requests. Cancellation continues to stop without entering the timeout-retry branch.
- LM Studio structured requests use reasoning_effort:none only when model capabilities advertise off; LPS_LMSTUDIO_REASONING=auto retains model defaults. Installed Gemma accepted the override and returned a minimal JSON probe in 0.89 seconds with zero reasoning tokens. Only request parameters change; global model settings and user-owned instance lifetime remain untouched. Metrics log only finish reasons/token counts, not content.
- Both local adapters now constrain outline schema minItems/maxItems to the current batch count, alongside existing Pydantic/count validation. Whole-lecture payloads retain the entire source as a stable prefix and add a focused source slice/current output scope. Focus slices cover every source character across output ranges. A real problematic full-lecture request at 81920 context returned exactly one validated slide for the intended section in **35.36 seconds**, with the app-owned instance verified unloaded.
- **112 backend tests passed on Windows and again in the final Linux image; 12 frontend tests passed**, and frontend/TypeScript and Docker backend builds passed. Added checks cover strict schema counts, capability-gated request reasoning, whole-source focus coverage, timeout batch reduction, bounded single-slide failure, preserved offsets and legacy timeout resume. Existing TestClient/httpx deprecation remains nonblocking. Required native isolated MOCK browser smoke passed create/generate/edit/save/reload/regenerate and six-page PDF, including 390px views with no page errors; its exact fixture was removed and native preview processes stopped.
- Before deployment, created `/studio/data/backups/before-timeout-fix-eae4fa00d24646cbbe333482930c1d1c.sqlite3` for all four projects and verified exact brief/presentation/revision preservation before recovery. No database or IR migration was required.
- Full recovery exposed a separate design failure after all 26 outlines were checkpointed: model-generated corner decorations used x/y=-50 and failed both structured repair attempts. DesignShape now clips finite, size-bounded, partially visible decoration rectangles to the canvas before normal geometry validation. Legal decorations are unchanged; wholly invisible/oversized/nonfinite decorations, text/image frames and authored IR still reject invalid geometry. The prompt explicitly requests on-canvas decorations. Regression coverage verifies corner clipping and strict content/IR rejection; only the design stage needs to resume.
- Design JSON Schema now also reflects include_images: each layout requires a non-null DesignImageFrame with width/height minimum 150 when enabled, or explicit null when disabled. This fixes a subsequent real-provider failure where a nullable schema allowed omitted image frames despite the brief/check requiring them. Repair errors identify the affected layout and actual dimensions. Conditional schemas apply to both local adapters and have regression coverage.
- Minimum readable text-frame dimensions are now explicit in the design response schema as well. Generated undersized title/body/image regions expand on canvas before existing overlap reflow, preserving model palette/typography/decorations. Persisted IR geometry is not relaxed. Regression coverage uses undersized regions at the lower-right corner and verifies readable dimensions and canvas containment.
- **Final verification: 116 backend tests passed on Windows and again in the final Linux image; 12 frontend tests and TypeScript/Vite build passed.** The original user run completed successfully at 100%: **26 real Gemma slides, custom design, revision 2, original Brief unchanged and context 81920**. Read-only SQLite comparison with the backup confirmed the original three checkpoint slides are identical in the completed outline and all three other projects retain exactly their brief/presentation/revision.
- **Final Docker browser/PDF check passed on the actual recovered project**: 26 visible slide thumbnails, completed status, last-slide selection and a real **26-page PDF**; the 390px editor had no horizontal overflow or page JavaScript errors. Browser/PDF verification did not change saved brief/IR/revision. Artifacts: `test-results/lecture-resumed-run.json`, `lecture-resumed-presentation.json`, `lecture-recovered-browser.json`, `lecture-recovered.pdf` and `lecture-recovered-last-slide.png`. Both Compose services remain healthy on localhost:8080; native QA previews are stopped.
- Visual inspection plus the existing layout-check reports **two text-overflow blocks** in the recovered presentation (`test-results/lecture-recovered-layout.json`). Generation/export completion does not imply full visual QA; automatic text fitting remains deferred. The saved user presentation was left intact after the read-only verification.
- During final checks the user saved manual changes (revision 3, additional text blocks). A proposed one-off typography adjustment was rejected by its preconditions before any PUT because the observed overflow set had changed; no automated presentation edits were applied. The final browser/PDF check passed again on that user-edited revision, preserving its brief/IR/revision. The current layout-check has one remaining original body overflow on slide 1, communicated to the user for manual adjustment; the earlier two-issue report describes the initial generated revision. All three other projects and the original outline checkpoint remain preserved.


## Gradient backgrounds and selectable template colors — verified 2026-12-04

- Added **IR 1.5 / migration 0006** with optional typed background_style on themes/slides and template layouts. Up to four linear/radial layers carry bounded centers, angle, spread and 2–8 ordered hex-color/opacity stops. Colors remain the base; gradients are backgrounds, not slide elements. Shared semantics drive React previews and server HTML/PDF/PNG. A local solid-color override suppresses theme-gradient inheritance; clearing both local overrides restores the theme. Legacy decks/compose checkpoints upgrade by version only, preserving existing text, IDs, geometry, edits and solid backgrounds.
- Added the authored **«Мягкие углы»** library template with the exact two radial corner layers/colors/stops from the user's CSS reference. It is seeded once when the library has room, is deletable and is not recreated at startup. Library cards and the creation form preview a selected tint. Brief template_tint recolors a copy of the instantiated gradient stops while preserving alpha, positions and immutable library/project source snapshots; clearing it restores the original colors. Saving an edited style preserves theme and cover/content/closing background overrides, including after source/library deletion.
- Added the **«Фон»** editor tab: theme/current-slide scope, solid/soft-corner/linear presets, base color, up to four editable layers, centers/angle/spread, per-stop colors/opacity/positions and add/remove controls. Changes use the existing undo/redo and revision/active-run save guards. Per-slide overrides can inherit the theme again. Gradient layers do not consume the 30-element allowance. No bitmap generator, cloud service or new dependency was introduced.
- Extended the design/scoped-generation contracts to typed gradients. Explicit gradient requests require nonempty layers; provider schemas require explicit center coordinates and opacity to avoid silently using centered/opaque editor defaults. A compact typed corner reference is supplied for gradient design requests. Generated CSS is never accepted from the model. All stop colors/numbers are validated; malformed CSS/URL values, nonfinite/out-of-range values, unordered stops and oversized layer lists are rejected.
- **123 backend tests passed on Windows and again in the final Linux image; 14 frontend tests passed**, and TypeScript/Vite/Docker builds passed. New coverage checks genuine corner/center PNG pixels and PDF pages, typed/injection bounds, inheritance, old IR compatibility, immutable tint/reset behavior, local override persistence and library snapshot reuse after deletion. The standard isolated MOCK browser smoke passed again, including six-page PDF/edit/save/reload/regenerate and 390px views. The existing TestClient/httpx deprecation remains nonblocking.
- **Real installed Gemma design verification passed** with exactly two radial layers centered at **(0,0)/(100,100)**, transparent final stops, no opaque decorations and real PNG/PDF export. The final strict check took **102.64 seconds**, with the app-owned instance verified unloaded. It uses authored sample outline content and creates no user project. Reproduce with `scripts/check-gradient-design.py --run`; outputs are under ignored `test-results/gradient-live-*`.
- **Browser workflow passed on isolated native MOCK and working Docker/nginx with real LM Studio**: library tint → new project → generation → individual stop edit → undo/redo → current-slide override → save/reload → save style → library preview → snapshot reuse after library deletion. Three-page PDF and six radial layers in standalone HTML were checked; 390px had no horizontal overflow or page JavaScript errors. Each successful run removed only its two marked projects and style. Reproduce with `scripts/smoke-gradients.py`; artifacts include `gradient-browser-check.json`, `gradient-editor-desktop.png`, `gradient-editor-mobile.png`, `gradient-editor.pdf`. Remaining earlier native test fixtures were removed, and owned native preview processes were stopped.
- A fresh online backup before migration is `/studio/data/backups/before-ir-1.5-39a253c209a146ac9dd61c5de9fa5af2.sqlite3`. Read-only comparison immediately after migration confirmed **all four then-current user projects** retained their complete Brief, revision and deck content, with only schema_version upgraded to 1.5. Two of those projects were subsequently deleted during ongoing user activity; their IDs differ from every owned QA fixture. No restoration or overwrite was attempted. The two remaining baseline projects retain their Brief/revision; no active/interrupted generation was left by deployment. Existing figures are retained rather than automatically converted. Both Compose services remain available on localhost:8080.

Limits: backgrounds support bounded CSS linear/radial layers only; mesh/conic gradients, textures and arbitrary HTML/CSS remain outside this change. A library tint changes gradient colors for a new project, not the original shared library item; save a variant through the editor to retain a separately named style. Semantic source planning and automatic slide-count selection remain discussion-only. Actual image generation remains deferred.


## Themed base-template catalog — verified 2026-12-04

- Read both user-provided design references and authored a reproducible **15-style catalog**, represented as typed IR/template data rather than executable HTML/CSS. The five content topics contain education (3), business (3), technology/AI (4), creative (2) and key-points/conclusions (3). A sixth **«Мои стили»** topic holds uncategorized saved styles. Each preset has cover/content/closing layouts, palette, typography and background; some intentionally omit illustration slots, reflected in the existing include-images control. Dark AI uses dark cover/closing and light content. Soft waves/aurora use elliptical gradients; mesh uses layered radial gradients. Paper is a warm minimal background, not imported raster/SVG texture.
- Added topic cards with counts/previews, drill-down and back navigation, cross-topic search, all-template view, original/custom badges and existing color selection. Library cards can move a style between topics with optimistic revision checks. Save-style dialog accepts a topic. Brief template choices use topic optgroups. **«Свой дизайн с LLM»** opens the existing independent custom-design form; free parameter generation is not restricted to catalog preset IDs. The previously discussed semantic source planning/automatic slide counts remain unimplemented.
- Added **IR 1.6 / migration 0007**: optional circle/ellipse radial shape and bounded grid/dot pattern data (color, opacity, spacing, thickness). Both React and server exporters generate the same fixed CSS grammar. Editor controls change/remove patterns and ellipse shape; adding/removing gradient layers preserves pattern data. Background tint preserves opaque white/dark bases while recoloring gradient accents and pattern ink. No arbitrary CSS/HTML, SVG/filter execution, image-generation provider or new dependency was introduced.
- Migration adds library category/builtin_key metadata, categorizes the existing authored soft-corner preset without rewriting its spec/fonts/revision, and inserts 14 additional authored styles once. Earlier soft-corner deletion is respected. User styles default to personal. Base styles no longer consume the limit of 100 user styles; deleting a base style is persistent. Existing project/run template snapshots remain independent of metadata moves/deletion. Existing deck/compose schema versions upgrade to 1.6 without text/ID/geometry changes.
- **131 backend tests passed on Windows and again in the final Linux image; 16 frontend tests passed**, and final TypeScript/Vite/Docker builds passed. New coverage checks every authored spec/instantiation, topic revision/enum guards, style snapshot survival after move/delete, per-topic saves, one-time seeding and independent user quota, preserved white/navy tint bases, real grid/dot pixels and PDF, invalid pattern bounds, and the independent free-design path. Frontend tests exercise topic drill-down, cross-topic search, tint selection and LLM creation handoff. Existing TestClient/httpx deprecation remains nonblocking.
- **All 15 authored styles rendered successfully as 45 sample slides** (cover/content/closing) with zero text-overflow findings for the authored sample content and a real **45-page PDF**. This is sample validation, not a guarantee of fitting every possible long title/body. Reproduce with `scripts/check-template-catalog.py`; ignored artifacts: `catalog-previews.png/html`, `catalog-samples.pdf`, `catalog-render-check.json`.
- **Native isolated MOCK browser checks passed** for topic navigation/search, pattern template generation/edit/save, selecting a topic when saving, moving a saved style, PDF, 390px views and independent LLM creation. The existing gradient smoke passed through the topic navigation, including undo/redo, per-slide override, style reuse after library deletion and HTML/PDF. The required standard generation/edit/export smoke passed again with a six-page PDF. Successful scripts removed only their own exact fixture IDs; earlier owned native fixtures were cleaned.
- **Real installed Gemma free-design check passed**, independently of the catalog: two radial layers at (0,0)/(100,100), transparent final stops, no decorative shapes when explicitly prohibited, and real PNG/PDF export. The final check took **56.69 seconds**, with the app-owned instance verified unloaded. An explicit no-shapes request now constrains decorations maxItems=0 with validation; this keeps the request contract aligned instead of silently accepting unwanted accent shapes. Outputs are under ignored `test-results/gradient-live-*`.
- **Working Docker/nginx browser catalog flow passed with real LM Studio**: six topics → technical-grid template → three generated text slides → pattern spacing edit → save style in education → move to business → three-page PDF → independent custom-design form. No page JavaScript errors or horizontal overflow at 390px. Its marked project/style were removed. Report/screenshots/PDF are under `test-results/catalog-browser.json`, `catalog-topics.png`, `catalog-technology.png`, `catalog-mobile.png`, `catalog-grid.pdf`.
- A fresh pre-deployment online SQLite backup is `/studio/data/backups/before-ir-1.6-3cb1702ea362454cb25d20d530808c89.sqlite3`. Read-only comparison immediately after migration confirmed **both current user projects, the existing library style and project template snapshots retain their contents/revisions**, with only deck schema_version upgraded. Both Compose services remain available on localhost:8080.

Limits: blur/glass shaders, SVG noise/grain, irregular blob masks, arbitrary imported HTML/CSS and image generation are outside this catalog. There is no automatic Visual Director selecting per-slide preset families; preset selection is explicit and each selected style instantiates its three layouts. Free LLM design remains available alongside the catalog. Undo/redo remains session-local; automatic general text fitting/full visual QA remain deferred.

## Semantic lecture planning — verified 2026-12-04

- New lecture/source runs now use `plan → outline → [design] → compose → render`. Code assigns stable, lossless source chunk IDs/ranges independently of requested slide count. Validated semantic maps retain ordered topics, examples, demonstrations, exercises/homework, categorical importance and must_keep facts. Analysis groups budget both input context and structured output; a large context window does not imply an unlimited response. Oversized maps use checkpointed reduction of summaries, with code expanding references back to original source IDs.
- Brief/UI now offer **exact N**, **target N ± tolerance**, and **auto within min/max** (all bounded to 1–100). The actual count is fixed and saved before slide writing; the original requested count stays unchanged. Semantic events receive ordered slots using importance, rather than raw text lengths. Adjacent events can share a slot; important events can span several slots. The model writes each slot's title/message/purpose, while code attaches its references. Matching exact-N numbered source headings retain their titles and source scopes directly. This avoids relying on the last plan batch to notice every missing event.
- Content receives assigned plan slots, linked raw passages, must_keep facts, two preceding title/summary pairs and the next planned slide. Raw batches shrink before falling back to explicitly labelled semantic summaries for a single oversized slide. New source runs never enter the legacy whole-lecture path. Old runs without planning_version keep their previous checkpoint/transport contract. Model/context/input snapshots, successful analysis/reduction groups, count decisions, partial plans and completed content survive explicit continuation. Progress also advances during planning. Failed planning preserves the previous deck.
- The expandable **«План и источники»** panel survives reload, shows actual count/reason, messages and coverage, and opens individual original passages from the immutable run input. Coverage is provenance, not proof of factual completeness. Manual/scoped edits retain the original plan. Read-only APIs: `/runs/{id}/plan` and `/runs/{id}/source/{p0001}`. Provider telemetry records reported prompt/completion/total/cached tokens, request latency/throughput, stage and retry flag. Unsupported/cache values stay null; MOCK does not invent usage. Full prompts/source/reasoning are not stored in telemetry.
- **IR 1.7 / migration 0008** adds bounded `source_chunk_ids`; existing UUID source_ids retain their meaning. Source hash and plan_run_id scope these references. Existing decks/compose checkpoints upgrade without content, geometry, IDs, revisions or template snapshot changes. Updated JSON Schema, API/IR/pipeline docs and authorization scope.
- **159 backend tests passed on Windows and in the final Linux image; 17 frontend tests passed**. Final TypeScript/Vite/Docker builds passed. Coverage includes lossless stable chunking, every semantic event assigned across 1–100 slots, count bounds, invalid references, missing-evidence repair, analysis/content checkpoint continuation, source APIs, IR compatibility and failed-planner preservation. The existing Starlette TestClient/httpx deprecation remains nonblocking.
- **Final isolated MOCK browser checks passed** for target count, persisted plan/source links, reload, six-page PDF and 390px layout without JavaScript errors. The required standard creation/edit/save/reload/export/regenerate smoke passed with six PDF pages. Its exact marked projects and an earlier owned failed-QA fixture were removed; native test servers were stopped.
- **Real installed Gemma completed the user's 18,302-character / 24-section lecture as 26 slides.** The final contract reused all saved analysis without repeating it; 28 extracted semantic events were assigned before slide writing. Seven content batches used semantic_plan with raw linked passages, sending **19,251 source characters in total**, rather than a whole lecture in each batch. The PDF has **26 pages**, no detected text-overflow findings for this sample, and homework appears in content/notes. This is not a before/after speed benchmark or semantic quality score. The final continuation took 354.12 seconds after analysis had already been saved.
- Real-model trials exposed output truncation, missing source references and an incomplete final plan batch. Fixes include output-aware transport grouping, categorical importance, missing-evidence-only analysis repair and assigning slot references in code. The revised contract succeeded without a MOCK fallback. Ignored evidence: `test-results/semantic-live-artifacts.json`, `semantic-live-check.json`, `semantic-live-render-check.json`, `semantic-live.pdf`. Fresh checks can use `scripts/check-semantic-plan.py --run --source <lecture.txt> --slides 26 --context 16384`.
- **Working Docker/nginx browser flow passed with real LM Studio**: a compact source in target mode → six slides → persisted plan → opening an original fragment → reload → six-page PDF → 390px view, no JavaScript errors. The exact marked project was permanently removed. Evidence: `semantic-browser-check.json`, `semantic-browser.png`, `semantic-mobile.png`, `semantic-browser.pdf`.
- Deployment took a fresh online SQLite backup: `/studio/data/backups/before-ir-1.7-35f7cd828cf94757968c4bf74ce17dbe.sqlite3`. Strict read-only comparison of **all seven application tables** passed immediately after migration and again after production QA cleanup, with only the documented IR changes: **all 3 current projects and 15 current templates preserved**. Both Compose services are healthy on localhost:8080.

Still separate phases: manual plan approval/editing, a per-slide Visual Director, independent image-prompt generation, actual generated images, SVG/charts and PPTX. Existing manual editing, template selection, free LLM design and image-prompt placeholders remain available.

## Phase 2 baseline — 2026-12-04

- Implemented the first complete document/reference/style vertical slice: source uploads **TXT/MD/PDF/DOCX/PPTX**, visual references **PNG/JPEG/WebP/PDF**, multi-file selection/drop, gallery/previews, tags/comments/type/priority, project/slide/block scopes and per-property influence. PDFs retain up to eight sampled pages from at most 200; analysis explicitly targets one selected sample. Source text enters the lecture only through **«Добавить в материал лекции»**. No silent source truncation, automatic OCR or reference-content copying.
- Migration **0009** adds database-owned original blobs, extracted text/previews, reference settings/analyses, pending file cleanup and a nullable project style profile. Originals commit to SQLite before atomic UUID-based mirrors. Downloads/preview work from authoritative database bytes; startup restores missing mirrors. Ordinary generation checkpoints do not reload/copy document blobs. Original downloads are attachments; only normalized JPEG previews are embedded.
- Parsing uses a fixed resource-bounded subprocess: 35-second wall deadline, Unix CPU/address-space bounds and Windows RSS monitoring, text/page/ZIP/member/expansion limits, path/encryption/macro/entity rejection. PDF form/JavaScript actions are never initialized; Office is never launched. No uploaded script is executed and no remote resources/models are fetched. Supported parser dependencies are pinned (`pypdfium2 5.15.2`, `defusedxml 0.7.1`). This is process isolation, not a general OS sandbox.
- LM Studio Vision produces validated palette/background/typography/composition/imagery/density observations. MOCK results remain explicitly labelled; Ollama reference analysis is unavailable. Analysis is cached by immutable original SHA/page/provider/model/version; force reanalysis is explicit. Schema repair does not resend image bytes. Revision/run checks bracket inference; stale or failed results preserve the earlier analysis. Cached observation reuse does not increment revision or load a model.
- Users derive, review and manually edit a versioned profile before saving. Per-property priority resolution is deterministic; negative references are avoidance guidance, scoped styles preserve their targets/masks. Enabled profiles are immutable run snapshots, feed compact relevant design guidance and apply actual colors/backgrounds/fonts in IR. Layout descriptions guide existing custom-design generation; selected ordinary/template geometry remains intact. Invalid new-layout element targets fail without replacing the old deck. The original reference can be deleted without invalidating the saved profile/deck.
- Saved templates carry historical profile provenance from the generation snapshot, including across chained template reuse; later profile edits do not relabel old outputs. Template manifests expose layouts, canvas/tokens/limits/fonts and provenance. Mock reference styling retains visible MOCK traces even if content is later generated by a real provider. IR remains **1.7**, with ordinary visual properties plus run/hash provenance metadata. New JSON Schemas: `examples/style-profile.schema.json`, `reference-settings.schema.json`.
- **178 backend checks passed on Windows and again in the final Linux image; 19 frontend checks and TypeScript/Vite/Docker builds passed.** Coverage includes document signatures/limits, passive PDF actions, unsafe archives/XML, explicit imports/ownership, cached/failed/stale inference, profile/priority/scope application, independent template provenance, mirror recovery, deletion and active-run guards. Existing TestClient/httpx and the test fixture's pypdf add_js deprecations are nonblocking; the unprivileged Linux test container also reports an unwritable pytest cache, without affecting results.
- **Native isolated MOCK browser flow passed**: upload/import a lecture → upload PNG/PDF samples → choose PDF page → save tags/priority/property masks → cached vision observation → derive/edit/save profile → reload → generate three styled slides → three-page PDF → save template with original-reference provenance. 390px view had no horizontal overflow/JavaScript errors. Required standard edit/save/reload/export/regenerate smoke also passed with six pages. Evidence: `references-browser.json`, `references-gallery.png`, `references-profile.png`, `references-mobile.png`, `references-deck.pdf`.
- **Real installed Gemma Vision check passed** on an authored raster: valid style schema, estimated navy/teal palette and supported font, app-owned instance verified unloaded, no release warning. Evidence: `reference-live-check.json`, `reference-live-observation.json`, `reference-fixture.png`. Actual extracted colors/fonts are estimates and remain editable.
- **Production browser flow passed with real LM Studio/Gemma on localhost:8080**, including explicit lecture import, PNG/PDF preview, cached vision analysis, edited/saved/reloaded profile, three styled slides, three-page PDF and saved template with original-reference provenance. The 390px view had no horizontal overflow or JavaScript errors. `references-browser.json` records provider `lmstudio`; browser/PDF artifacts above now describe this real run. Only the script's exact marked test project and template were removed afterward.
- The first real browser attempt exposed an existing semantic-planner conflict: Gemma both linked and omitted the same source ID. The validated semantic map now conservatively retains linked evidence, removes the conflicting omission and records `retained_conflicting_ids` in plan coverage/UI. Missing/unknown references still fail. The regression and both full backend suites passed; the subsequent real browser run completed successfully.
- **Migration 0009 and the final patch are deployed; both Compose services are healthy.** Initial migration backup: `/studio/data/backups/before-phase2-1d98fcfe68e04f1db69c343a46012370.sqlite3`. Fresh final-patch backup: `/studio/data/backups/before-phase2-fa0e9a9b33c8441881ad89c3010e3087.sqlite3`. Strict read-only comparison immediately after deployment and again after real browser cleanup confirmed all nine existing application tables unchanged, including **3 user projects and 15 templates**. No inference remains active, and owned native preview servers are stopped.

Phase 2 follow-up adapters remain: SVG/HTML/CSS, PPTX as a visual reference, OCR and full-fidelity Office/template import. Image generation remains Phase 3.

## Text review before design and TemplateSpec v2 — 2026-12-04

- The initial UI brief now contains content, audience, language, length and model context. The workspace has **«Текст слайдов» → «Дизайн» → «Презентация»**. A checkpointed text run stops after semantic planning/content and saves a typed storyboard; it never replaces the previous deck. Users edit titles, points, purpose, notes and illustration prompts, save/reload their text, and explicitly approve it before designing.
- Single-slide text regeneration returns a proposal before apply/save. Only the selected draft slide, neighboring titles and linked immutable source passages are sent; oversized local evidence falls back explicitly to saved semantic summaries. The full lecture is not repeated. Other slides remain unchanged; provider/MOCK traces are retained. The existing bounded Outline contract remains: 1–3 points of up to 160 characters, with detailed notes up to 2000 characters.
- Design is a separate persistent run snapshotting the exact approved outline, selected template and profile. It does not rerun planning/content. Templates compose deterministically; the existing free LLM custom-design path remains available after text approval. Successful design publishes ordinary IR; a failure/cancellation keeps the previous deck. Reopening/re-saving reviewed text clears approval. Legacy generate clients and saved checkpoints retain their uninterrupted execution contract.
- Migration **0010** adds nullable Project.storyboard, with SQLite-first atomic mirroring. Existing projects, decks and attached template snapshots are not automatically converted. **IR remains 1.7.** New schemas: `examples/storyboard.schema.json`, `design-selection.schema.json`, `template-spec-v2.schema.json`.
- Catalog families use a deterministic **TemplateSpec v2** adapter with semantic theme colors, separate heading/body font families, typography scales, four coordinated palette variants plus original colors, and eight named layouts: cover/content/closing/split_media/cards/columns/statement/section. Selection is deterministic or explicit per slide; no Visual Director was added. Moving a library category does not change its design. Old saved specs remain compatible. Saving a new v2 design retains its source family's extra layouts/palettes from the historical design run, including after source-library deletion.
- Library/design previews render five authored demonstration slides through the actual template compiler and SlideCanvas, including verified embedded template fonts. They are not LLM responses and do not load a model. Palette/font/scale selections are reflected in real previews.
- The editor's **«Стиль»** tab produces a deterministic before/after theme proposal. Applying creates one undo checkpoint; saving uses normal optimistic revision checks. Text, notes, image assets/prompts, element/slide IDs and geometry remain unchanged. Recognized theme colors/fonts/backgrounds change; unusual literal colors/fonts/sizes and custom local gradients stay intact. Layout changes are chosen separately before design rather than silently moving manually edited blocks during a theme change.
- **186 backend tests passed on Windows and Linux; the final eight workflow regressions passed again on both platforms after the last preservation/category/metadata fixes. 22 frontend tests and TypeScript/Vite/Docker builds passed.** The two existing dependency/test-fixture deprecations remain nonblocking.
- **Isolated native MOCK browser checks passed:** updated required standard six-slide editing/save/reload/export/regeneration smoke; reference/profile integration; and text edit/reload → single-slide proposal/apply → explicit approval → real template preview/palette/fonts/per-slide layout → design without text calls → before/after restyle → undo/redo → save/reload → three-page PDF → saved v2 family. 390px checks had no horizontal overflow or JavaScript errors. Evidence: `workflow-browser.json`, `workflow-text.png`, `workflow-design.png`, `workflow-design-mobile.png`, `workflow-deck.pdf`; `smoke.json` and the current `references-browser.json` describe native MOCK runs.
- **The final production browser flow passed with real installed Gemma via LM Studio on localhost:8080**, including selective text regeneration, explicit approval, design with no text/planning calls, palette/font/layout selection, restyle/undo/redo, PDF and a saved eight-layout v2 family. Final `workflow-browser.json` records provider=lmstudio and single_plan_panel=true; the screenshots/PDF now describe this real run. A visual check exposed duplicate sibling React keys between the source-plan and design components; their keys are now namespaced, and the final browser regression verifies exactly one source-plan panel after the transition and template selection.
- Deployed migration 0010 with online backup `/studio/data/backups/before-workflow-c36395971b14450ba648b1c4f65fe276.sqlite3`, then deployed the final UI correction without restarting the backend. Strict read-only comparison immediately after migration and again after real browser cleanup confirmed all nine pre-existing application tables unchanged, including **3 user projects and 15 templates**. Both Compose services are healthy; no inference remains active. All uniquely owned workflow/reference fixtures were removed, the native standard smoke fixture was explicitly removed by its recorded exact name, and owned native preview processes were stopped.

Separate work remains: storyboard reordering, automatic visual direction/layout solving, broader reference/import adapters and actual generated images. The current design step uses built-in font-pair choices; uploaded fonts retain their existing editor/library support.

## Compact design gallery and accessible object layers — 2026-12-04

- Replaced the design-style dropdown/large inline configuration with a searchable topic-filtered grid of compact real previews. Clicking any preset/template opens that design's larger preview and palette/font/scale/image settings. Edits remain a local proposal until **«Использовать оформление»**; closing/discarding preserves the prior selection. The same compact gallery works in the editor's Style tab. Free LLM design remains a separate clearly identified tile.
- The three legacy preset tiles now use a read-only `/design-presets/{preset}/preview` endpoint with the actual preset compiler and authored demonstration text. No model is loaded and no project is written for previews. Existing template previews/font validation remain shared. Settings use a responsive two-column desktop dialog and one-column mobile layout.
- Added a visible layer toolbar above the canvas: front/back, one step forward/backward and **«Под текст»** for shapes/images. The **«Слои»** inspector tab lists every object from front to back and selects objects hidden behind others. Its six inspector tabs use two readable rows, including on narrow screens. New rectangles/dividers start behind all existing text.
- Layer movement updates ordinary IR array order and bounded z-indices together. Equal indices retain stable array order in CSS and the server's stable Jinja sort, including 30 objects within the existing 0–20 index limit. Element IDs, text, geometry, fonts, assets and prompts are preserved. Each reorder is one undo operation and persists through ordinary revision-checked save/reload. **IR remains 1.7; migration stays 0010.**
- **187 backend tests passed on Windows and again in the final Linux image; 28 frontend tests and TypeScript/Vite/Docker builds passed.** Regressions cover tied 30-object ordering, moving a figure below text without changing other objects, covered-object selection/undo, gallery draft/apply/discard/busy behavior, and real preset previews without inference or project writes.
- Native MOCK workflow and required six-slide standard browser smoke passed. The new deterministic layer browser check also passed on native and working Docker/nginx: shape behind text by default, bringing it above/below, selecting covered objects from the layer list, one-step moves, undo/redo, save/reload, identical HTML paint order and three-page PDF. Mobile editor/settings checks at 390px found no horizontal overflow or JavaScript errors. Evidence: `design-layers-browser.json`, `layers-desktop.png`, `layers-mobile.png`, `layers-export.png`, `layers-deck.pdf`, `design-settings-mobile.png`. Layer fixtures use authored manual IR and do not call a model.
- **The full gallery workflow passed again on the final Docker/nginx build with real installed Gemma via LM Studio**: reviewed text → miniature grid → settings dialog → palette/font choice → deterministic design → gallery-based restyle → undo/redo → save/reload → three-page PDF → saved v2 family. The final screenshots show all preview tiles loaded, and the settings dialog was inspected on desktop and at 390px. Evidence: `workflow-browser.json`, `workflow-gallery.png`, `workflow-design-settings.png`, `design-settings-mobile.png`. No JavaScript errors were reported.
- Deployed after online backup `/studio/data/backups/before-workflow-cad8daf0ae49484ea8edcc974791c24a.sqlite3`. Strict comparison immediately after deployment and again after production QA cleanup preserved all nine application tables, including **4 current user projects and 15 templates**. Both Compose services are healthy on localhost:8080, with no active inference. Only uniquely owned QA projects/templates were removed; native test fixtures were removed and native preview servers stopped.

## Rendered font previews — 2026-12-04

- Replaced native font selects with a shared FontPicker in text properties, heading/body design settings and the reference style profile. Each option shows its name and a text sample in the actual selected family; the editor sample uses the selected block's text. The closed selector also shows the current face. Existing built-in/custom font IDs and theme-inheritance behavior are unchanged.
- The searchable list supports keyboard arrows, Home/End, Enter and Escape, pointer selection and outside dismissal. Hovering only highlights an option; it never edits the slide. Escape closes the list while preserving its surrounding settings dialog. Popups stay within the viewport/dialog and reposition on resize/scroll; stale positions are cleared before reopening.
- Uploaded local faces are loaded for preview even when no slide uses them yet. Owned FontFace instances are released on unmount; loading/failure states are explicit. No external fonts or new packages are downloaded. The change is frontend-only: no API, database or IR migration, and no backend restart for deployment.
- **31 frontend tests and TypeScript/Vite/Docker builds passed.** Regressions cover actual family/sample rendering, no hover edits, search/keyboard/escape inside a dialog and previewing an unused uploaded font. Native MOCK workflow and reference/profile browser checks passed with the updated controls. The required six-slide smoke passed on sequential rerun; an earlier concurrent native run hit a Windows PermissionError during atomic brief mirroring, before font interaction. Only that exact recorded failed fixture and the successful smoke fixture were removed.
- **Dedicated browser checks passed on native and final Docker/nginx localhost:8080:** built-in preview/search/selection, selected-block sample text, undo/redo/save/reload, uploading an installed Arial fixture, previewing it while unused, applying/reloading it and three-page PDF export. Nested-dialog Escape and popup containment at 390px passed without JavaScript errors. These checks use authored manual IR and do not call a model. Evidence: `font-previews-browser.json`, `font-preview-editor.png`, `font-preview-uploaded.png`, `font-preview-settings-mobile.png`.
- Frontend deployed after online backup `/studio/data/backups/before-workflow-f41fb2b4361b4ed2bb7e8ef0556c6042.sqlite3`. Strict read-only comparison before and after production QA cleanup confirmed all nine application tables preserved, including **4 user projects and 15 templates**. Both Compose services remain healthy; owned native preview servers are stopped and all owned test fixtures are removed. Backend tests were not repeated for this frontend-only change; the preceding 187-test Windows/Linux result remains the backend baseline.


## Semantic visual director, editable connections and rendered Vision review - 2026-12-04

- Added an opt-in **Semantic design with LLM** mode after text approval. The selected style still supplies colors/background/fonts; the model chooses each slide's text/cards/comparison/process/callout scene from that slide's approved text, notes, bounded prior decisions and applicable reference guidance. No full lecture is resent. Illustration frames require an explicit per-scene decision and the existing images option. Raster image generation remains Phase 3.
- Approved title/bullets remain verbatim. Card/comparison indices must cover every bullet exactly once, with no empty group. Process nodes/edges are bounded and checked for valid references/connectivity. Wire schemas explicitly require fields and enumerate valid bullet indices for the native local-model grammar. Irrelevant supplemental nodes in text/callout answers are canonicalized away because those layouts render every approved bullet directly. Nodes in a process may cite source bullets without duplicating them in the rendered diagram. No model-authored HTML/CSS/scripts are executed.
- New design runs use versioned visual/compose/qa/render stages, with individual scene and Vision-review checkpoints. Legacy runs keep their original stages. Actual Chromium overflow measurements drive at most three text-fitting passes, preserving text and geometry; any residual overflow remains in the report. Optional LM Studio Vision sees each actual rendered slide and returns validated warnings, saved with preview hashes. Mock reports explicitly state that images were not analyzed. The report is generation-time evidence and is not refreshed after manual edits; Vision warnings are advisory, not automatic layout rewrites.
- **Migration 0011 / IR 1.8** adds attached same-slide UUID connectors with bounded stroke/color, matching trusted SVG rendering in React and HTML/PDF/PNG. Connections follow moved endpoint objects. The layer list selects arrows; endpoint/color/width controls, undo/redo, save/reload and removal with deleted endpoints are supported. Template instances remap connector IDs and omit connections to omitted slots. Older IR 1.0-1.7 is accepted; existing stored deck/compose checkpoints change only their version header at this migration. Diagram text and background shapes remain separate editable objects.
- **Checks:** full Windows backend suite passed **195 tests**. After live-provider contract adjustments, all **25 focused visual/LM Studio tests passed on Windows and in the final Linux image**. Frontend **33 tests**, TypeScript/Vite build and both Docker builds passed. Native browser checks passed the five-scene fixture, edge-following/undo/save/reload, PDF/HTML, 390px mobile, the prior generation smoke and layer/gallery regression. Owned QA fixtures were removed and both native QA servers stopped. **The final complete Linux-image suite passed 195 tests after all live-provider adjustments.**
- **Real Gemma 4 pilot completed:** project `0e129108-fdc4-4d4d-8f74-e58613746f52`, "Пилот · смысловой дизайн (5 слайдов)", takes original slides **9, 15, 13, 21, 10** from project `5044688e-859c-49e2-b84c-ba3dd344ea53`. Local reference analysis used page **7** of the supplied `II-bez-magii.pdf`, with palette/type/image influence disabled. Gemma selected **comparison -> process -> cards -> callout -> callout**; its VPN graph contains computer -> VPN server -> service site. This is a real local-model result, not mock data. All selected original text is retained, no empty image frames were inserted, and the five-page PDF was exported. One overflowing text frame was fitted from 26px to 24px; final measured overflow is **zero**. Five real image reviews returned **two advisory hierarchy warnings** on slides 4/5, visible in the report. Partial results survived the live contract corrections and resumes.
- **Production browser verification passed** through Docker/nginx at localhost:8080: actual Gemma report, five slides, endpoint controls, arrows following a manual move and undo, standalone HTML SVG, mobile 390px and no page JavaScript errors. The check left the pilot unchanged. Model ownership/release was verified: no active lease/release warning and the app-owned instance was unloaded. Artifacts: `test-results/visual-pilot.pdf`, `visual-pilot-contact.png`, `visual-pilot-report.json`, `visual-pilot-metrics.json`, `visual-live-browser.json`, `visual-live-*.png`. Reproduce the owned generic fixture using `scripts/smoke-visual.py`; the retained pilot can be resumed/exported with `scripts/check-visual-pilot.py --run`.
- Before migration, all data was backed up at `/studio/data/backups/before-workflow-5d25b95439f34f83bf3986dd26c08fa4.sqlite3`. Read-only comparison of **all nine application tables** after the pilot confirmed all **four original projects (including trash), their briefs/revisions/content and 15 templates** were preserved except IR version headers. Only the authorized new pilot and its owned run/reference/profile were added. Both production containers are healthy.

Limits: this is a bounded scene library and editable IR renderer, not unrestricted model-authored layouts or complete visual QA. Branching arrows can need manual adjustment. Reference style analysis does not import reference lecture content. Rich inline text spans, arbitrary imported SVG/HTML/CSS, raster image generation, fully automatic design repair and global layout solving remain follow-up work. See [SEMANTIC_DESIGN.md](SEMANTIC_DESIGN.md).


## Original use-case template expansion — 2026-12-04

- Added five original TemplateSpec v2 families: **«Редакционный разбор»**, **«Питч · Сигнал»**, **«Воркшоп · Полотно»**, **«Технический бриф · Модуль»** and **«Портфолио · Акцент»**. They use distinct heading/body font pairs, typography scales, semantic palettes, four coordinated variants, typed solid/gradient/pattern backgrounds and all eight existing named layouts.
- The public Gamma template overview was used only as a high-level adaptive-template reference. Its card visuals were blocked by Cloudflare in both direct and browser access; these are original use-case designs, not claimed pixel copies. No third-party HTML, CSS, images, fonts or other assets were copied or downloaded.
- **Migration 0012** adds only the five library rows from `template_catalog_expansion.json`, bringing a fresh catalog to **20 base templates**. Existing user projects, template snapshots and Presentation IR are unchanged. The catalog reader and render QA include both authored catalog files.
- **Checks:** all **196 backend tests passed** on Windows; **33 frontend tests** and the TypeScript/Vite production build passed. The focused catalog suite passed **9 tests**. A preflight instantiated all eight layouts for each new family (**40 slides**) with no measured text overflow. The final authored catalog render produced **60 sample slides / 60 PDF pages** across 20 templates with zero detected overflow and no external calls. Evidence: `catalog-render-check.json`, `catalog-previews.png`, `catalog-samples.pdf`.

## Interface recovery after backend rebuild — 2026-12-04

- The rebuilt backend was healthy and migration 0012 completed successfully; only the backend container existed, so no service published localhost:8080. Recent generation runs were completed without errors. Recreated the missing frontend using the existing image, without restarting backend or changing project data.
- Both services became healthy. Interface, health API, project list and template catalog returned HTTP 200; the catalog contains 20 templates. The production Chromium pilot check passed again: project loading, attached arrows/undo, HTML export, measured zero overflow and 390px mobile, with no page JavaScript errors or persisted edits. No model inference was started. README now documents starting both services after rebuilding and restoring a missing frontend independently.

## Twenty curated families and collection ordering — 2026-12-04

- Added **20 original TemplateSpec v2 families**, bringing the authored base catalog to **40**. Four new families per existing topic cover education, business, technology, creative work and focused messages. Compositions include Swiss typography, editorial columns, product modules, research rules, sticky notes, chapter layouts, reports, routes, consulting sidebars, brand capsules, architectural framing, portfolios, data modules, terminal panels, manifestos and airy/event designs. Every family provides **eight authored layouts**, a local heading/body font pair, an original palette and **four alternative palettes**. Reference research and the full family list are documented in [CURATED_TEMPLATE_CATALOG.md](CURATED_TEMPLATE_CATALOG.md). No third-party slide assets/fonts/code were imported; no model inference or image generation was needed.
- The API, mirrored catalog index, topic library and compact design picker now share explicit collection order: **20 curated → five previous use-case families → saved user styles → the original 15**. Category edits keep their prior revision checks and do not alter authored rank or immutable template snapshots. The library's alphabetical override was removed. Curated/classic labels clarify the collections. Free LLM design stays accessible at the start of the picker; the three legacy presets appear after library templates.
- **Migration 0013** inserts only the twenty new deterministic catalog rows; Presentation IR stays **1.8**. An online SQLite backup was created at `/studio/data/backups/before-workflow-0c84432d5fe94f61bc6e9082343781af.sqlite3`. Read-only comparison of all **nine application tables** before and after deployment verified that all **five existing projects, their content/revisions/snapshots and all twenty prior template rows** remained identical; only twenty library rows were added. The same check was repeated after the production browser fixture was removed.
- **198 backend tests passed on Windows and again in the final Linux image**, including collection ordering through category edits, saved-style placement, distinct authored structures and legacy compatibility. **33 frontend tests**, TypeScript/Vite production build and both Docker builds passed. The focused catalog suite passed **11 tests**. All **800 combinations** (20 new families × eight layouts × five palettes) were rendered using approved lecture text on **both Windows and Linux**, with **zero measured text overflow**. The complete forty-style export produced **120 sample pages** without overflow on both platforms. Scripts: `author-curated-catalog.py`, `check-curated-layouts.py`, `check-template-catalog.py`.
- **Native and production Chromium checks passed:** forty library entries, twenty curated entries first, original fifteen last, matching library/picker order, search/topic filters, palette/font overrides, unchanged approved text, three-page PDF and 390px mobile, without page JavaScript errors or model inference. The previous generation/editor/export smoke also passed on isolated mock storage. Owned QA projects were removed; the two native QA servers were stopped after verification. Both production containers are healthy at localhost:8080.
- Evidence: `test-results/curated-layout-check.json`, `catalog-render-check.json`, `catalog-previews.png`, `catalog-samples.pdf`, `curated-browser.json`, `curated-library.png`, `curated-settings-mobile.png`, `curated-editor.png`, `curated-browser.pdf`; Linux render evidence is under `test-results/catalog-linux/test-results/`. Existing content/layout limits and Phase 3 image-generation deferral remain unchanged.


## Real first-slide project covers — 2026-12-04

- Project cards now load the saved first slide through the existing Chromium PNG renderer instead of always showing the authored placeholder. Backgrounds, real text, geometry, images, fonts and MOCK markings therefore match the saved presentation. Drafts, unavailable Chromium and deleted projects retain the previous placeholder.
- The lightweight project-list response exposes only `preview_slide_id`; the full deck and lecture remain omitted. `ProjectCover` uses the existing authorization header and caches the Blob by project/slide/revision. Saving a new revision creates a new cover query and replaces the image. No database, Presentation IR or export-contract migration was needed.
- **Checks:** 13 focused API/rendering tests passed on Windows; **35 frontend tests** and the TypeScript/Vite production build passed. The complete fresh Linux backend image passed **217 tests**. Two full Windows attempts were interrupted by the previously observed unrelated `atomic_write`/`os.replace` PermissionError in JSON mirrors (205 passed/1 failed, then 204 passed/2 failed); no cover assertion failed.
- The required standard browser smoke passed on isolated MOCK storage, including editing/reload and six-page PDF. A dedicated browser check confirmed a real first-slide image, a changed cover after title edit/save, 390px layout and no JavaScript errors; its exact fixture was removed. Evidence: `project-cover-browser.json`, `project-cover-dashboard.png`. Temporary servers were stopped and no production data was used.
