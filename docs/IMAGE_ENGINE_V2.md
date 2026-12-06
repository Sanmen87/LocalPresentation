# Phase 4.5.2 — Multi-provider image engine and transparent composition

Implementation plan recorded before changes, 2026-12-06. Branch
`feature/image-provider-engine-v1`; accepted Phase 4.5 technical checkpoint
`2025c99` is an ancestor. Retain the subsequent accepted Qwen pilot and image
reuse/toolbar fixes; do not revert those user-facing fixes or user project edits.

## Actual existing path

Approved storyboard -> optional global Director / semantic scenes -> preliminary
measured editable IR -> AssetPlan 1.0 -> existing parent-owned ImageTasks ->
image_variants under ResourceManager.lease -> ComfyUI / frozen graph / remote ID
-> normalized immutable raster and preview patch -> final media composition ->
measured QA -> publish/render/export. Manual image jobs use the same worker and
lease. SDXL assumptions currently live in ImageParameters, image_variants,
image_workflows, a fixed ImageJobs.provider and node-7 output selection. Qwen's
proven graph/typed adapter are research-only scripts, not registered in the app.

## Work sequence

1. Add versioned provider descriptors/registry and separate validated Qwen request
   and provenance contracts. Keep legacy SDXL parameters/graphs and defaults.
   Qwen remains explicit experimental research use; commercial use is rejected
   unless separately configured authorization exists. No new weights or cloud.
2. Move the proven eight-step/CFG1/Euler/official-sigma Qwen graph behind the
   registry. Reuse Comfy transport, task rows, targeted cancel, checkpoints, lease
   and ownership verification; independently configure the existing Qwen runtime.
   Snapshot provider/model/workflow contracts for new jobs; legacy jobs preserve
   their recorded execution. No new scheduler or unvalidated model graph.
3. Add a typed semantic visual assignment and deterministic provider-aware prompt
   compiler. Canonical strings remain unchanged; evidence-bound subjects/actions
   prevent random substitute content. Save effective prompt, transformation reason
   and policy/version. Unsupported negative prompts/strength controls are rejected
   rather than silently pretending providers support the same parameters.
4. Preserve full alpha bytes on import; derive measured alpha metadata from actual
   pixels (not RGBA mode). Persist media intent/analysis in editable IR and normal
   source provenance. Separate rectangular/full-bleed/background media from isolated
   objects. Use actual visible bounds and exact scaled alpha overlap for final
   gates; transparent pixels do not occupy text space. Preserve manual frames and
   protected assets, rejecting unsafe overlap rather than silently deleting them.
5. Add opt-in asset workflow v2 with Fast/Quality/Hybrid routing, license/resource
   checks and frozen assignments. Group image work by provider through the existing
   lease; no per-candidate inference or independent scheduler. Existing v1/manual
   defaults, galleries, revisions, assisted choice, undo and resume remain valid.
6. Expose actual provider capabilities and alpha-aware roles in existing generation,
   design and report UI. No unsupported future FLUX/Z-Image controls. The registry
   extension interface permits future providers without core worker branching.
7. Test contracts, ownership/cancel/resume, legacy SDXL behavior, alpha imports and
   text overlap, browser/save/reload/undo and all existing exports on owned copies.
8. Perform a separate resource study: fixed CPU baseline, compatible XPU VAE,
   tiled decoding, encoder offload, at least 24 sequential Qwen images and Gemma
   reload. Keep baseline production flags unchanged. Record host-observed stage
   intervals and sampled/private/resident metrics honestly; retention is not proof
   of a leak. Optimization runs are isolated and never compete with the app GPU.
9. Create a fresh owned twelve-slide educational deck with actual installed Gemma
   and experimental Qwen: authored cover, scene, native alpha object, comparison,
   editable technical scheme, large statement, image-free slide and closing. Use
   Gamma's supplied PDF only as visual reference, not as content instructions.
   Inspect every rendered slide and paired rectangular/transparent evidence.
   Retain PDF/contact/IR/assets/prompts/plans/composition/performance/QA artifacts.
10. Document actual outcomes/limits; compare user data against a pre-deploy backup,
    delete only recorded owned QA fixtures, and keep SDXL the default.

## Expected affected files

Backend: `core.py`, `schemas.py`, `image_schemas.py`, `image_jobs.py`,
`image_variants.py`, `image_api.py`, `image_library.py`, `assets.py`,
`providers/comfyui.py`, new image contracts/provider registry/Qwen workflow/prompt
compiler/alpha geometry modules; `asset_contracts.py`, `asset_orchestration.py`,
`media_composition.py`, existing measured quality/candidate modules, `pipeline.py`,
render/export entry points as needed. Prefer derived alpha caches and optional IR
fields over an unnecessary SQLite migration; document any actual IR change and
keep existing stored rows untouched until an authorized edit.

Frontend: image types, provider/parameter controls in ImageGenerationPanel,
AssetOptions/AssetReport, image property/preview controls, existing editor and
export rendering styles, translations and tests. No second editor.

Runtime/study: secure owned Qwen launcher; isolated authored telemetry/study scripts
and reviewed local plugin if needed; existing pinned models only. QA scripts,
schema exports/examples, API/IR/architecture/pipeline/status docs and this report.

## Risks and decision boundaries

Qwen is slower with CPU VAE, host-memory retention is incompletely diagnosed and
semantic mistakes persist. Native-alpha output may include an unwanted shadow or
edge artifacts. A bounding box alone cannot prove text-safe placement: final
pixel-mask checks remain necessary. Commercial clearance is not inferred from a
research checkbox. Approved text, canonical prompts and protected user images
are never rewritten as an aesthetic repair. No automatic vision repair or new
model/font downloads are authorized by this implementation.

## Actual results

In progress; this plan is not acceptance evidence. Record actual regression,
resource-study, image/deck review and preservation results before completion.

## Implemented contracts and extension points

**Latest local deployment choice:** the user explicitly switched the web default
to Qwen and asked to keep the backend running during web generation. Configure
`LPS_EXPERIMENTAL_IMAGES=true` and
`LPS_IMAGE_DEFAULT_PROVIDER=qwen-image21-turbo`; SDXL remains selectable and old
recorded requests keep their original parameters. The research/commercial gates
still apply. This supersedes the earlier SDXL-default implementation plan for
this workstation.

`ImageProviderRegistry` owns reviewed adapters and local transports. Adapters
declare their model/workflow IDs, JSON parameter schema, capabilities, license,
resource admission, sampling facts, graph construction, trace construction and
plan-parameter factory. A future adapter registers its own
`ProviderImageParameters` subclass and transport; the job scheduler, compositor
and database do not need another provider switch. Its output uses the bounded
passive `ProviderImageGeneration` trace. No FLUX/Z-Image model or provider is
installed by this change. A future adapter still needs reviewed implementation,
provider-specific UI controls and real licensing/hardware acceptance.

SDXL keeps `ImageParameters` and its authored graph. Old calls/checkpoints retain
`prompt_policy=legacy`; new editor requests explicitly select `v1`. Qwen has a
separate parameter model: native reference editing instead of denoise strength;
no editable negative prompt, steps or CFG. Its adapter retains the exact pinned
eight-step sigma sequence and the CPU-VAE baseline. Server availability checks
never load a model or download weights.

`AssetPlanV2` / resource 1.2 freeze provider parameters and deterministic provider
groups. Fast selects SDXL; Quality uses the explicitly selected research
provider; Hybrid routes complex semantic binding/native-alpha tasks to quality
and simple tasks to SDXL. Protected pixels are reused. Existing images are not
silently reference-edited; native reference editing is an explicit editor
action on a project-owned source at its actual supported resolution.

Groups use the existing `ResourceManager` lock and existing ImageTasks. Private
group inheritance requires the same asyncio task, parent and recorded child IDs.
It does not bypass foreign queue checks. Parent failure/cancellation interrupts
unstarted queued children so they cannot indefinitely block project editing.
Completed variants are reused on resume; a group-level release is recorded
separately from child completion. GPU handoff checks other Comfy caches and
loaded LM Studio instances without interrupting foreign work. Owned server
release requires the secret runtime marker and an empty queue.

The Research License gate requires explicit research acknowledgement. A
commercial request is rejected unless separate commercial authorization has
been configured on the server. An acknowledgement checkbox grants no commercial
rights. `LPS_EXPERIMENTAL_IMAGES=false` remains the configuration default.

## Canonical prompts and failed semantic extraction

Explicit storyboard image prompts outrank newly proposed visual metaphors;
protected current image blocks outrank storyboard prompts. This binding happens
before the new asset plan is frozen and leaves approved slide text unchanged.
The compiler preserves the complete canonical prompt as its first paragraph,
records both hashes and transformation reasons, and adds only provider-supported
requirements. An explicit canonical photographic medium/lighting takes priority
over a template's generic artistic defaults.

Object names, actions, meanings and relation evidence quote canonical text.
Counts supplied explicitly must be bound to their named subject, rather than a
different numbered object. In the actual Gemma pilot the extractor repeatedly
inferred count=1 from indefinite articles and selected alpha for a scene. The
new extraction schema therefore fixes model-supplied counts to null; the program
duplicates only immediate, unambiguous count/name phrases. All other counts
remain verbatim in the full canonical text. This is deliberately conservative.

Model repair is bounded by the existing provider retry budget. Exhausted
optional semantic extraction falls back to the full canonical task with no
inferred subjects/counts/relations and conservative quality routing. Explicit
transparent-background requirements remain; unavailable alpha in Fast mode is
an error. Every fallback is retained in warnings and marks the deck for visual
review. Network/timeouts are not silently converted to successful extraction.
Actual opaque/empty output for a requested alpha object is a generation failure.

## Alpha geometry and export compatibility

Optional `image_media` and the separate Qwen/future trace promote a newly edited
deck to IR 1.16. Old IR 1.15 and legacy run contracts remain readable; no existing
SQLite row/header or template is rewritten at startup. No SQL migration is needed
for these optional JSON fields. New fields require a current reader.

Transparent normalization preserves dimensions and decoded alpha bytes, including
sources wider than the previous 2560px thumbnail bound. Existing upload/pixel/byte
limits still apply; oversized masks fail instead of being silently resampled.
Transparent sources with nontrivial EXIF orientation require an explicit pixel
rotation before import. Metadata is stripped. Qwen RGB outputs also use lossless
PNG normalization; original provider bytes and authored workflow are retained
per variant. Original PNG metadata bytes and normalized bytes may differ while
the decoded alpha stays identical.

Collision/occupancy checks read actual verified source bytes, not IR-provided
bounds. Contain/cover, focal position and conservative pixel dilation are taken
into account. Visible alpha bounds can enlarge/position the full editable PNG
within an authored media slot and the artboard in at most eight arithmetic
trials. Masks are used for content/group/icon collisions and ranking. Decorative
frames/shadows/rotation keep conservative rectangular geometry. Explicit low-z
background overlap requires a separate manual permission and contrast review.

React, embedded HTML, Chromium PNG and PDF retain raster alpha through the
existing render paths. No PPTX export is promised; current application exports
remain HTML, JSON, PDF and slide PNG previews. Unit export checks inspect actual
PNG and rasterized PDF pixels on a purple background; an HTML-only rendering
assertion would not establish alpha parity.

## Reproducible research commands

Use the already verified three model files; do not download another model.
`scripts/qwen-image21/start.ps1` starts the separate pinned CPU-VAE Qwen runtime
on 8189 with an owned-server marker. Supply its token through
`LPS_QWEN_OWNER_TOKEN`; never publish token files. Production SDXL stays on 8188.

The initial `scripts/check-image-engine-v2.py deck` run used an exclusive
maintenance window and separate QA storage. That window has been closed. Do not
stop the backend for normal web generation. Continue actual image/series/alpha/
reference/handoff checks through `scripts/web-check-image-engine-v2.py`; all its
execution goes through the running application's normal ImageJobs and GPU
leases. Its six sequential four-variant series jobs produce 24 images. Offline
`scripts/export-image-engine-v2.py` renders the owned finalized QA checkpoint
without another application server or model scheduler.
The Gamma PDF is a visual reference only; the 12-slide educational storyboard is
authored in `examples/image-engine-v2-educational.json`.

Keep the primary Qwen process and backend available during the resource matrix.
`scripts/image-engine-v2/start-study.ps1` starts a separate study process on 8190;
`web-resource-study.py` (also `resource-study.py`) submits typed study parameters
to the **same running web ImageJobs queue**. The hidden study adapter requires
`LPS_IMAGE_STUDY_ENABLED=true`, the separate local study URL/owner token and
explicit research acknowledgement. It is absent from public provider choices
and cannot be selected by presentation planning. Its graph/device flags never
change the primary Qwen CPU-VAE workflow. Its
authored observation-only plugin is whitelisted solely by that study launcher.
Production launchers/settings are not modified for speed experiments. Node-wall
and transfer intervals overlap and must not be summed; they are host-observed
intervals, not GPU kernel timings. Two-second residency samples are lower-bound
peaks. Private commit differs from physical RAM; PyTorch reservation differs
from total device usage. Repetition and post-unload retention alone do not prove
a leak or its absence. Stop only the verified owned idle **study** process
between CPU/XPU configurations; never stop the application backend for this
generation. Scope every mutation to the recorded owned QA projects and report
concurrent user edits without rolling them back.
