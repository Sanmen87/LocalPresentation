# Main Consolidation v1 — independent integration review

Date: 2026-12-13. Branch: `integration/main-consolidation-v1`.
Purpose: establish a stable engineering checkpoint before Creative Visual Toolkit.
No artistic algorithm expansion, new primitives, Document Flow, Vision Auto Repair or
Gamma-quality claim is part of this consolidation.

## Source Git ancestry

- Initial local and remote main: `f110c30f8fcedc109f2689112153371a6df5254d`.
- `integration/kimi-editorial-v1.1` `2315b5a` was already an ancestor of main through
  the accepted v0.1.0 merge. It was not merged twice.
- Common ancestor of main and `experiment/kimi-rich-design-v1`: `95d4e0f`.
- Kimi source `eedb33e519d18e52ddb8774766d02d43bad7d021` contains a linear chain of
  Phase 4.7 Shared Core, Phase 4.8 Universal Canvas, Rich and Declarative research.
- Integration authorization commit: `a42b997`.
- Merge commit: `69a1095`; only AGENTS/history conflicts occurred, no code conflicts.
- Contract hardening: `a1b4337`.
- No Qwen/provider/feature branch was merged merely because it existed. Their accepted
  content arrives only through the reviewed ancestry. Research branches were retained.

## Integrated capabilities

- Shared immutable CompositionContext, LayoutStrategy adapters and bounded Chromium
  measurement/cache with checkpoint identities.
- CanvasSpec 1.0, CanvasContext, owning bounds, physical units, universal React/
  Chromium geometry, exact A4/custom PNG/PDF and physical MediaBox.
- Classic remains the stable default; Editorial remains available by its existing
  opt-in contract. Existing original margin 1.5 is unchanged.
- Rich Registry and Rich Strategy are experimental and opt-in.
- GenerativeLayoutPlan, native compiler and DeclarativeStrategy remain isolated
  research functionality with authored plans and explicit real-model review.
- Static HTML/CSS oracle remains non-native, offline, no-JS research tooling.

## Independent findings and fixed defects

The source reports were not accepted without code/artifact checks. Adversarial tests
covered unknown/missing/reused bindings, duplicate mapping, invalid layers and frames,
canvas escape, visual-group cycles/depth, element budget, media refs, text/protection
mutation and connector/text intersections.

| Finding | Root cause | Evidence | Resolution/regression |
|---|---|---|---|
| Unknown media ref escaped as KeyError | Direct dictionary lookup | `adversarial-before.log` | Explicit ValueError; unknown media test |
| Missing binding could produce relation KeyError | Relations resolved before unbound content was diagnosed | Same | Explicit unbound-relation ValueError; coverage test |
| A4 content could select canvas space | Binding space lacked physical policy | Same | Text/groups/footer must use physical safe space |
| Treatment could be silently ignored | No binding-specific vocabulary validation | Same | Plain/panel/surface/accent checked per binding |
| Deterministic generated ID collision lacked guard | No source-ID collision test | Same | Explicit generated/source collision rejection |
| Baseline relation name was inaccurate | `same_baseline` actually compared frame bottoms | Code review | Honest `aligned_bottom`; schema regenerated |
| Original binding QA depended on external harness | Original source was not retained by CompiledLayout | Code review | Original retained and binding/layer/connector QA runs in strategy selection |

After the corrections, declarative + adversarial targeted suite passed **17 tests**;
raw-capture harness and oracle safety added separate tests. Existing hard gates were
not weakened and resource limits were not raised.

## Real Gemma review

Previous successful surface-only A4 plan was inspected from saved plan/native PNG/report:
one call, 28.52 s, 284 prompt + 768 completion tokens. The unadapted compiled draft had
text overflow; measured adaptation passed. Its narrow right group and uniform surface
remain artistic limitations, not integration blockers.

Three new unfamiliar approved fixtures were run: ordinary 16:9, A4 Portrait and a
16:9 process. A wrapper bug was independently detected before inference and fixed with
a GET/raw-POST regression test. The corrected runs saved prompts and every raw model
completion. All three new plans correctly failed validation after two attempts:

- ordinary 16:9: omitted/reused content and an out-of-bounds frame;
- A4 held-out: unbound approved source elements;
- process 16:9: missing semantic-group refs.

Total corrected-run telemetry: **6 calls**, 96.484 s summed latency, 2,565 prompt +
2,466 completion tokens. No invalid result was exported as a successful presentation.
No authored plan replaced a model response. These failures demonstrate the planner's
current reliability limit and motivate compact authoring tools; the isolated research
API is technically safe to retain without production activation.

## Visual acceptance

Final contact sheets and full-size examples were inspected across Classic, Editorial,
Rich, Declarative, A4 commercial and Gemma-generated plan.

- Technical integrity: no accepted source text/ID loss, clipping, alpha corruption or
  protected-object mutation was found. Invalid model plans were refused.
- Artistic expressiveness: Classic/Editorial remain repetitive; Rich improves process,
  bento and media integration; D adds independent regions, asymmetric cards and layers.
- Visual vocabulary: native panels remain uniform, and D's larger freedom does not
  guarantee hierarchy. Gemma's successful page is weaker than authored D/Rich.
- Gemma planning: wrong refs, omitted bindings, unsafe layers/accent and out-of-bounds
  frames were observed and rejected. They are planner limitations, not renderer failures.
- IR limits: flat semantic groups, no general vector path/mask graph, per-shape gradient
  or free transforms; orthogonal connectors only. None prevents the demonstrated D
  layouts. No IR expansion is justified by consolidation.

## Regression results

- Integration backend: **487 passed** in 480.24 s, 13 existing warnings.
- Frontend: **70 passed**; production build passed with the existing chunk warning.
- JSON schemas: **29 current**.
- Clean local clone: migration `0020`, zero projects, 40 authored templates; repeat
  migration idempotent.
- Actual integrated frozen replay: **45/45 PNG exact**, all six native decks and
  decisions/candidates/133 alternatives exact. Chromium counters remained 45 sessions,
  131 text widths, 2,025 probe rects and 1,635 final element rects.
- Dense technical and protected Qwen RGBA passed with no overflow/fallback, preserving
  user object and existing image identity/effects.
- Rich and D authored corpora were rerun after hardening with real Chromium/PNG/PDF;
  physical page dimensions and same-source bindings were checked.
- Existing editor undo/redo/save/reload and production cancellation/resume remain covered
  by the full suite. Declarative production resume is **not implemented or claimed**.

## User-data preservation

All integration tests used isolated stores. The running Docker backend was left healthy.
Current and accepted backup rows were compared by primary key across projects, runs,
image/font assets, purges, templates, files and image tasks. Original brief/presentation/
template/resource content was unchanged. The only old-row differences are archive
metadata (`revision`, `updated_at`, `deleted_at`) on nine prior QA projects; newer rows
are recorded QA additions. No integration write or mass migration occurred.

## Production / experimental matrix

| Capability | Status after consolidation |
|---|---|
| Classic legacy composition | Stable default |
| Editorial v1.1 | Existing opt-in |
| Universal Canvas/CanvasSpec/IR 1.19 | Supported production capability |
| Native editor/PNG/HTML/PDF/A4/custom | Supported |
| Rich Registry / Rich Strategy | Experimental opt-in |
| GenerativeLayoutPlan / native compiler | Isolated experimental research |
| Declarative production workflow/resume | Not exposed; no production resume claim |
| Real Gemma planner | Research smoke with known reliability limits |
| Static HTML oracle | Research-only, non-native, no JS/network |
| Qwen/providers/GPU | Existing policies unchanged |

## Remaining limitations and Toolkit recommendations

1. Build compact, validated intent/plan editing and clearer binding diagnostics before
   relying on a small local planner for complete free-form plans.
2. Add visual QA for optical hierarchy, plain/panel grouping and route readability, not
   only bounds/overflow. Preserve the new connector and accent checks.
3. Develop visual treatments as bounded native compiler capabilities; do not turn the
   oracle into production HTML export.
4. Keep authored Rich plans as reliable candidates and original margin 1.5. Do not pool
   incompatible strategy scores.
5. Investigate nested editor groups, vector paths, masks and table semantics only through
   separate evidence-driven contracts and resource/load acceptance.
6. Keep Document Flow, Auto Repair and provider/GPU changes outside the Toolkit's initial
   geometric vocabulary experiment.

## Final publication

The final main SHA, annotated tag and origin/main verification are recorded here after
merge. The pre-main rollback SHA remains `f110c30`; no force push or history rewrite was
used.
