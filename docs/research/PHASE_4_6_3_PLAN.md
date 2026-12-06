# Phase 4.6.3 — stabilization plan

Base: `6fcbba24cf69c1aea1491085bcead023e14a35b0`, on
`integration/kimi-editorial-v1.1`. No merge to main. Work only on owned fixtures;
keep the single backend, providers, GPU leases and legacy default.

1. Freeze the actual failed Gemma outline/scenes/specs/art policies as a small
   authored QA regression input. Rebuild native composition in an isolated store,
   without model calls. Capture failing candidates, actual measured collisions
   and PNG/PDF before changing layout. Add a failing regression test.
2. Fix preparation/adaptation with measured row budgets, preserving hard gates
   and approved text. Replay all six saved slides and render Classic + Editorial.
   Commit the Classic fix separately with its regression test.
3. Add a minimal passive, opt-in per-element provenance/protection contract:
   layout/style/content are independent, legacy absence retains old behavior.
   Restore explicitly protected fields before measurement and enforce a shared
   preservation gate. No bulk DB migration. Mark new/manual editor actions and
   provide a small functional control, preserving normal revision/undo paths.
4. Strengthen identity/text/group/endpoint/asset/alpha/crop/focal/effect/font gates;
   add adversarial tests. Record a new engine/preservation revision so old partial
   work cannot silently mix algorithms. Keep provider/GPU code unchanged.
5. Repeat clean-clone migrations/full backend, frontend/build/schema checks,
   six archived benchmarks and extra dense/user-object RGBA renders. Deploy only
   while idle with the existing backup/table preservation guard. Replay the saved
   real scenario through an owned QA project and run new installed-Gemma technical
   held-out generation. Verify partial cancel/resume, legacy/editor/export/undo.
6. Document measured results, failing-before/passing-after, visual inspection,
   user-data preservation and remaining limits. Extend future ADR boundaries,
   migration order and dependencies, without implementing future subsystems.

Expected files: `backend/app/typography_layout.py`, `visual_grammar.py`,
`typography_engine.py` (version/checkpoint identity if needed), shared preservation
module, `composition_qa.py`, `experimental_layout.py`, `schemas.py`, editor/types/
small protection controls, generated schemas, tests/owned JSON fixture, acceptance
scripts, `DESIGN_EVOLUTION_PLAN.md`, `PRESENTATION_IR.md`, `IMPLEMENTATION_STATUS.md`
and final research report. The touched set may narrow after reproduction.

Commit groups: existing `03fb1d3` reproducibility; imported `4669544`/`a30edbf`;
independent fixes `26ba672`; separate Classic fix; explicit protection/shared gates;
final regression/acceptance evidence. Do not rewrite accepted history.
