# Phase 4.7 — Shared Measured Composition Core plan

Branch: `feature/shared-composition-core-v1`, created exactly from accepted bundle
`95d4e0ffc8bc9a6341c0470ecc6719ae1cba6e35` (application `9732c19`). Main remains
release merge `f110c30`; source Kimi branch/worktree is not modified.

## Before implementation

Preserve all six accepted benchmark collections (45 candidate PNGs, native IR,
baseline IR, fonts/assets, source scenes, PDFs/reports) in an owned Phase 4.7
baseline directory with byte hashes. Re-run the unchanged implementation with
instrumentation, separately from any real AI or heavy regression process.
Also retain the frozen telemetry and explicit user-panel/Qwen RGBA cases.

Known duplication: Classic typography and Editorial separately prepare batches,
restore protection, invoke the same Chromium probe routine, validate native
geometry, call common hard gates and assemble selection/checkpoint diagnostics.
Group membership and actual image/font facts are repeatedly reconstructed. The
underlying typography/grammar geometry and quality policies remain intentionally
different. Existing alpha masks, font verification, rendering, preservation and
GPU ownership already have shared implementations and must not be reimplemented.

## 4.7.1 — passive context and functional strategy adapters

- Frozen typed CompositionContext holds canonical source/deck/token snapshots,
  canvas adapter, semantic group/intent/protection views, neighbour facts,
  verified immutable resource snapshots, budgets and revision identifiers.
  Accessors return private typed copies. No mutable global state/provider/DB
  session, no independently authored content/style/resource configuration.
- LayoutStrategy exposes eligibility, bounded proposals, initial geometry,
  measured adaptation, diagnostics, version and a separate quality policy.
  Classic/Editorial initially delegate existing mechanics through adapters;
  there is no placeholder Rich strategy or cross-policy score comparison.
- Confirm 45 identical PNGs and canonical native-IR equality, plus frozen Classic
  telemetry, before extracting measurement/orchestration mechanics further.

## 4.7.2 — shared measurement and validation

- Reuse existing Chromium implementation behind a measurement service. Add a
  bounded execution-scoped cache for identical text probes/intrinsic facts, with
  actual font bytes, rendered text/spans/style, available width/size, theme,
  resources, renderer/environment and algorithm versions in keys. Unverified
  fallback faces do not receive reusable cached measurements. No global user-
  content cache or stale resource-ID-only reuse.
- Share private candidate preservation/final measurement/native validation/hard
  gate mechanics. Preserve strategy-specific geometry and quality policies,
  exact original, stable ties, alternatives and baseline 1.5-point margin.
- New checkpoint envelopes record source/policy/resource/revision fingerprints
  and measurement diagnostics; legacy runs retain their contracts. Reject
  incompatible new partial envelopes before reusing completed results.
- Test cache invalidation for text/style/font bytes/width/resources/version,
  protected objects in actual final measurement, source immutability and cancel/
  resume. Preserve six candidates/two rounds per strategy.

## 4.7.3 — investigation after parity

Evaluate shared mechanical candidate orchestration separately from a global
cross-strategy budget/ranker. Keep sequential 6+6/2+2 if policy normalization or
source-contract risks are unresolved. Explore independent Editorial from a
complete frozen semantic/font/protection context: an invalid partial Classic
candidate must never become a trusted original. Explicit all-strategy failure,
no silent acceptance of invalid fallback. No production global-policy/margin
change without separate visual acceptance. Compare frozen margins 0/1.5/3.

## Files and risks

Expected additions: `backend/app/composition_context.py`, `layout_strategies.py`,
`measured_composition.py`, `composition_measurement.py`, targeted contract/cache/
adapter tests and Phase 4.7 acceptance/instrumentation scripts. Adapt existing
`typography_engine.py`, `experimental_engine.py`, `renderers/engine.py` and small
checkpoint plumbing in `pipeline.py` as necessary. Reuse `preservation.py`,
`composition_qa.py`, font/alpha/grammar/layout functions and schemas. Update
architecture/status/ADR documents. No frontend/provider/scheduler/model changes
are planned; no IR/CanvasSpec migration, Alternatives UI/API, Rich/Flow or repair.

Principal risks: nested mutable Pydantic snapshots; incomplete font/resource keys;
probe width/rounding changes; metadata breaking old resume hashes; accidental
strategy-name score bias; unvalidated original fallback; heavier cache/snapshot
RAM and checkpoint amplification. Preserve baselines, version new metadata,
bound state, keep hard gates, measure actual work/resources and disclose limits.

## Acceptance sequence

Stage parity → shared cache/gates parity → sequential before/after performance
study → clean-clone migrations/full backend, frontend/build/schema checks →
native editor/connector/protection/undo/export → one real installed-Gemma E2E
with actual cancellation/resume after architecture stabilizes. Never run heavy
regression and real AI together. Reuse Qwen pixels; no new models/assets/fonts.
Record actual candidate/round/browser/probe/cache/time/payload/RAM/call counts,
visual/native diffs and remaining fixed-canvas sites. No main merge.
