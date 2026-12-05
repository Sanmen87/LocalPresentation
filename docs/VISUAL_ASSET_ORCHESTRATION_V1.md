# Visual Asset Orchestration v1 — Phase 4.5

## Architecture plan before implementation

Branch `feature/visual-asset-orchestration-v1` from accepted Phase 4.4 `4cd813d`.
Freeze the three COMPLETED Director candidate decks (education, technical,
corporate), with IR/scenes/plans/fonts/PNG/PDF and SHA manifests. Do not compare
against failed Phase 4.3 pre-layout drafts. Gamma's supplied PDF is a passive
visual reference only; no assets or authored layouts are copied.

Observed path: approved storyboard -> frozen design/art profiles -> global
DeckVisualPlan -> local semantic scenes/composition specs -> measured native IR
-> optional vision QA -> render -> publish. ImageJobs currently requires a
published deck and produces unapplied proposals. Both engines already share
ResourceManager. Image tasks persist remote IDs, seeds, variants and OOM fallback;
existing ownership checks forbid unloading user-owned model instances.

Implementation sequence:

1. Add explicit `visual_assets=v1` with manual/automatic/assisted modes and an
   explicitly selected installed checkpoint/profile. Defaults retain legacy.
   Extend the existing VisualResource into a versioned execution record, derived
   from the frozen Director/semantic decisions, not a second visual planner.
   Record purpose/category/provider/required/placement/role/ratio/subject/prompt/
   guidance/art snapshot/status/source hash/provenance. No model code or data
   fabrication; numeric emphasis uses approved evidence, charts need typed series.
2. Improve global media instructions only in this workflow: explain artistic
   cover/example/closing uses and native alternatives. Retain all policies and
   protected media. No unconditional media quota. Reuse local scene prompt for
   concrete subjects; no extra per-candidate/size calls.
3. Keep existing compose as reproducible preliminary geometry, freeze resource
   requirements from its actual slots, then orchestrate SQLite ImageTasks through
   the existing worker/resource leases. Internal parent authorization is checked
   transactionally; public image APIs cannot bypass active-run/revision guards.
   Every resource/variant checkpoints independently. Reuse saved remote jobs and
   successes; a required failure blocks publication, optional omission is explicit.
4. Assisted produces a bounded gallery, then persists `awaiting_selection` with
   no live task/GPU lease. Explicit revision-checked select/continue applies one
   image per resource to a draft only. Manual keeps existing placeholder/editor
   controls. Cancel/resume remains targeted; unfinished parent-owned remote jobs
   must be adopted before another run or edit can acquire their project.
5. Add final measured media-aware composition after actual pixels, reusing six
   candidates/two rounds and existing typography/art/Director ranking. Preserve
   source text/groups/images/effects. Respect actual ratios/cover/contain/focal
   point. Cutout requires verified transparency; unsafe background text overlays
   are not inferred from palette alone. Improve native icon/process scale using
   measured role-aware reserved areas rather than decorative space filling.
6. Reuse design step/report/editor: modes, installed checkpoint, variants,
   per-slide off, resource status/gallery/errors/choice/resume. Final QA runs on
   real pixels; no Vision Auto Repair. Resource/style consistency is evidence and
   labelled heuristics, not an aesthetic guarantee.
7. Test isolated stores first, then sequential actual Gemma/SDXL owned projects:
   three identical frozen storyboards plus a fresh held-out topic, failures/resume,
   protected images, all individual pages, PDF and browser. Record calls/tokens,
   jobs/seeds/parameters/diffusion/composition/wall time/RAM/switch evidence;
   unknown GPU peaks/cached tokens remain null. No heavy tests during inference.

Alternatives rejected: second scheduler (conflicting ownership); automatic public
image API calls against an unpublished deck (revision/target ambiguity); holding
an async waiter and GPU lease for assisted choice (deadlock after restart);
rewriting text to fit media; arbitrary HTML/SVG/workflows; diffusion for native
icons/charts; four variants by default; changing Gemma/SDXL or downloading assets.

Risks: SDXL subject/crop quality is stochastic; independent characters are not
identity-consistent. Physical memory may be tight; use measured preflight and
sequential stages. Required media can make formerly legal text geometry invalid;
fail safely and retain the prior presentation. User activity can change DB during
QA; preserve unrelated rows, never rollback user work. Assisted decisions must
remain revision checked and no remote-unconfirmed job may be bypassed.

Expected files: `schemas.py`, `director_contracts.py`, `deck_director.py`,
`visual_design.py`, `image_jobs.py`, `image_variants.py`, `image_api.py`,
`pipeline.py`, `resources.py`, `art_engine.py`, `director_layout.py`, `db.py`,
`main.py`; new bounded asset orchestration/contracts/media modules; existing
frontend DesignStep/VisualReport/types/stages plus asset controls; backend and
frontend regressions; schema exporter/examples; owned QA scripts; README/API/
pipeline/IR/status documentation. Prefer additive generation snapshots over an
IR/SQL migration unless native persistent fields actually require one.

## Acceptance results

Technical checkpoint on 2026-12-06; visual acceptance remains incomplete.
Windows 345 tests / Linux 344 + one skip / frontend 56 passed; final builds and
19 schemas passed. Standard three-page browser/export smoke and read-only checks
of all 21 final slides passed, including images, physical embedded fonts, icons,
text overflow and mobile width. Portable archived IR/font/media replay passed.

Three paired seven-slide decks and a seven-slide first pilot completed on actual
installed Gemma/SDXL. All 28 pages were individually inspected. Sixty-two model
responses (two repairs) consumed 134,203 prompt / 21,510 completion tokens and
1318.785s summed provider latency; ten real image jobs completed. Final deck wall
intervals were 424.028 / 470.038 / 593.229s, including technical failure/resume.
GPU peak and cached tokens unknown; process RSS is not unique physical RAM.

The technical history race was reproduced: Comfy finished a second image before
the app observed it, then an empty queue was mistaken for a missing prompt.
History is now rechecked on queue misses. Resume reused both jobs without new
inference or diffusion submissions; failed-attempt evidence is retained.

SDXL images are not visually accepted: a chair/lamp illustrates cost analysis,
generic corridors substitute for expansion and closure, and printed artifacts
remain. Native process groups survive, but typography and spacing can still be
awkward. Improving prompts is not proof of improved actual image semantics.

The user redirected work to the Qwen pilot before held-out assisted acceptance
completed. That five-slide run was cancelled before its first variant; remote
queue termination and owned GPU cache release were verified. Real assisted
partial-variant/selection/Vision acceptance is outstanding despite mock tests.
No Qwen production switch is part of this checkpoint. Detailed raw evidence and
human-review.json remain under ignored test-results/visual-assets-v1.

## First actual pilot findings

The first educational deck completed automatically with two actual SDXL images,
all seven source slides and no geometry failure. It is retained separately in
`test-results/visual-assets-v1/educational-first-pilot`, including its real jobs,
parameters and evidence. It is not discarded as an inconvenient result.

The first hero candidate was rejected because one semantic container was treated
as an unsupported set of groups. That was too conservative: a single panel can
share the measured text column with hero media without deleting or flattening
it. The authored candidate now reserves its group/text widths before probes and
continues rejecting multiple squeezed groups. A measured six-candidate replay
selected the refined full-bleed candidate. No extra inference was used for that
geometry diagnosis. A fresh complete run will generate pixels for the actual
new region, rather than stretching/cropping the old landscape image.

The 8% media scale term also lost against older soft family preferences. For an
explicit cover/hero resource it is now 20%; other resources keep 8%. Hard gates
are unchanged and every score component remains recorded. This change is scoped
to the new workflow, not an instruction to fill every empty area.

The first closing image included unwanted print-like details and a webpage-like
treatment despite negative prompts. Imagery guidance now asks for a text-free
single scene, blank papers, closed books and screens turned away. This is a
constraint on the prompt, not proof that SDXL cannot render unwanted lettering;
actual pixels still require review. No automatic vision repair is introduced.

Actual preliminary placement and snapped generation ratio are preserved in the
execution extension. Original global preferences remain immutable in DeckVisualPlan
and provenance records requested placement/ratio separately from measured needs.
Empty protected frames are not falsely classified as completed pixels: they can
be finished when generation is allowed, and remain explicitly manual-pending
when the user disables new media. Uploaded/existing pixels are never replaced.

Plan refinement before role-aware icon measurement: `renderers/engine.py` and
`typography_layout.py` also need an optional leading reservation on a native
group. A single semantic-icon resource can reserve real horizontal space for a
standalone symbol rather than inheriting the tiny list-marker treatment. Default
leading remains zero for all legacy layouts; probes and final text geometry must
use the identical reserved width. This is not a new text-fitting engine.
