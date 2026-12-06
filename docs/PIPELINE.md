# Pipeline

Opt-in Phase 4.5 extends Director composition with preliminary measured layout
-> frozen asset_plan -> sequential existing image jobs -> assisted selection if
enabled -> final media composition -> QA -> publish. Resource/variant checkpoints
resume completed work without resubmission; required failures block publication.
Legacy/manual defaults preserve existing runs and image controls. No model is
downloaded or switched automatically. See VISUAL_ASSET_ORCHESTRATION_V1.md for
actual SDXL limitations and incomplete held-out acceptance.

Opt-in Phase 4.4: approved storyboard -> optional custom design -> shared frozen
DesignProfile/ArtDirectionProfile -> `deck_visual` (DeckVisualPlan 1.0) -> existing
VisualSceneV3 -> Composition 2.2 -> native IR -> measured ranking -> QA -> render.
Compact decks use one global call; longer decks checkpoint one common strategy
and bounded sections. Source lecture is not repeated. Local scene/composition
requests receive relevant intentions; candidates make no model calls. The same
GPU lease manager owns the additional planning stage. Resource planning never
starts ComfyUI. See [DECK_VISUAL_DIRECTOR_V1.md](DECK_VISUAL_DIRECTOR_V1.md).

With `art_direction_engine=v1`, the existing visual/composition requests receive
frozen global/per-slide artistic rules. Composition 2.2 chooses one compatible
grammar and known semantic icons; the compiler produces native IR before the
same capped six spatial candidates/two typography measurement rounds. Explicit
unique process source links can attach original paragraphs to nodes; ambiguous
links stay shared. Font/profile/input snapshots resume without repeating saved
inference. See [Art direction](ART_DIRECTION_V1.md).

Opt-in `typography_engine=v2` extends the existing composition call with focus
and quote hints. Native groups precede role assignment and local font binding;
composition 2.1 evaluates up to six candidates with two batched measurement
rounds in one Chromium context. Per-slide layouts and immutable font/policy
snapshots resume without repeated model calls. Legacy composition 2.0 and Visual
contracts keep their execution paths. See
[Adaptive typography](ADAPTIVE_TYPOGRAPHY_V2.md).

For new semantic design runs with `composition_engine=v2`, the separate recorded
contract is `visual → composition → compose → qa → render` (optional custom
`design` first). Composition planning and measured layout selection checkpoint
per slide; six candidates and two browser measurement passes are the limit.
Legacy runs retain their recorded paths. See
[Composition Engine v2](COMPOSITION_ENGINE_V2.md).

New runs with lecture/source material, or target/auto length, use `plan → outline → [design] → compose → render`. Short topic-only briefs in exact mode keep `outline → [design] → compose → render`. Custom visual design remains the existing validated three-layout design stage. Presentation IR is the authoritative editable document; the semantic plan is an immutable generation contract, not executable code or a replacement for IR.

## Semantic planning

1. Code creates stable `p0001` source chunks with exact character ranges, preserving every character. Paragraph, sentence and explicit slide-heading boundaries drive transport chunking, never the requested slide count. Long paragraphs are bounded; small adjacent paragraphs may share a chunk. IDs are local to the source hash/run.
2. The local provider extracts ordered semantic events with summary, kind, importance, must_keep and source IDs. Every input ID must be referenced or explicitly omitted with a reason. Missing/unknown references fail validation. If an ID is both used and marked omitted, its event/evidence is conservatively retained, the conflicting omission removed, and the correction reported in plan coverage. A full-source request is preferred when the input/output budget permits; otherwise successful analysis groups are checkpointed independently. Each response is capped at eight compact events. This is model summarization, not a proof of semantic completeness.
3. If the compact map cannot fit global planning, bounded map/reduce combines semantic events rather than resending the lecture. Code expands validated event references back into original source IDs. Reduction cannot omit IDs and must reduce event count; each group is checkpointed. At most eight reduction passes are allowed.
4. `exact` fixes N once; `target` chooses within max(1,N−tolerance)..min(100,N+tolerance); `auto` chooses once between min_slides/max_slides (1–100). The actual decision is saved before slide planning. The original brief/target is not overwritten.
5. Before any plan batch, code allocates ordered semantic events into the fixed number of slots. Categorical importance (low/medium/high) gives important events more space; adjacent events can share a slot and one event can span several slots. Allocation uses semantic events, never raw character lengths. This guarantees references/coverage without asking the model to copy IDs or to cram missed events into the last slide. The global map and assigned slots drive model-written titles, main messages, purposes and advisory layout hints (up to six slots per call). References are attached by code. Completed plan batches are retained. Explicit sequential `Слайд N.` / `Slide N.` headings matching exact N already specify the user's contract: their titles and source scopes are retained programmatically. A count mismatch uses the semantic allocation/model plan path.
6. Content batches (up to three slides with image prompts or four without) receive their plan fragment, linked raw source chunks, linked semantic evidence, two previous title/summary pairs and the next planned slide. They never use the legacy whole-lecture path. If even one slide's linked chapter exceeds context, saved semantic evidence replaces raw passages explicitly (`semantic_summary`); the UI discloses this compression. If the compact contract still cannot fit, generation fails explicitly with all checkpoints/source retained.

Global constraints include language/audience, concise bullets and retaining examples/homework. The plan fixes output positions/count; each local provider schema additionally enforces the exact current batch length. A model's advisory layout_hint does not execute CSS/SVG or choose arbitrary layouts. Image prompts remain part of the current content contract; independent visual direction/image-prompt stages, generated images, SVG/charts and PPTX remain deferred.

The current UI uses two separate persistent runs. workflow=text stops after plan/outline and saves a structured storyboard for manual review and individual-slide proposals. Explicit approval saves the exact reviewed outline. workflow=design snapshots that approved outline and executes only optional custom design, composition and rendering. Template/design choices therefore occur after content review. Re-selecting a design never repeats semantic analysis or text generation. The legacy generate endpoint/runs retain the original uninterrupted execution contract.

TemplateSpec v2 compiles semantic colors and heading/body typography into existing IR properties. Catalog families add split_media/cards/columns/statement/section to cover/content/closing. Default selection is deterministic: first/last positions, then image prompt with images enabled, three short points, one point, two points, otherwise content. Explicit per-position layout choices override these rules. The model's advisory plan layout_hint does not select arbitrary code or act as a Visual Director.

## Checkpoints, retries and metrics

SQLite commits authoritative run input, provider/model, context, analysis/reduction groups, count decision, partial/final plan, completed content and stage attempts before atomic mirrors. `source_chunk_ids` in IR 1.7 link the original generation to `generation.plan_run_id`/source SHA-256. Read-only plan/source endpoints and the expandable UI expose this evidence. Source links measure traceability, not verified fidelity. Manual/scoped edits do not rewrite the original plan.

Run states are queued/running/completed/failed/cancelled/interrupted. Only full success replaces the project's current IR and increments its revision. Failure preserves the previous deck. Analysis, plan and content timeouts reduce the current batch at the same offset to a minimum of one; successful checkpoints are retained. Map reduction remains bounded and resumable. Structured replies have at most max_attempts (default two). Analysis coverage repair receives the previous valid map plus only missing evidence; schema/syntax repair receives the invalid output and errors, without repeating source passages. Compact plan/count semantic retries retain their local contract. Content/design repair retains its local input. No silent MOCK fallback.

Every completed provider HTTP inference response records reported prompt/completion/total/cached tokens, latency, request throughput, finish reason, stage and retry flag. Missing metrics stay null; MOCK never fabricates model usage. Cached tokens are only reported when supplied by the provider. Throughput divides output tokens by total HTTP request duration including input processing; it is not pure decoder speed. Calls and totals are available from the plan endpoint. Prompt size estimates (UTF-8 bytes / 3 plus framing reserve) are only context-planning heuristics. No prompts, original text or model reasoning are stored in telemetry.

Explicit resume skips valid checkpoints and rejects an edited project/different brief. Original provider-specific model and captured context remain required. Old runs without planning_version keep the previous source transport/checkpoint behavior, including legacy whole-source/focus ranges; they are not silently reinterpreted. Starting a new run opts into the new path.

## Runtime ownership

One active run per project and globally serialized provider groups; one backend worker per storage directory. Cancellation disconnects inference but cannot prove that the external server stopped computation. Cleanup unloads only instances whose ownership was confirmed by the app's load response; user-owned instances remain loaded. An interrupted load without a returned instance ID is marked unverified. Shutdown/startup mark unfinished work interrupted; continuation is explicit. SSE snapshots have active-run polling fallback. Redis/Celery, automatic crash resumption, manual storyboard approval and arbitrary version restoration remain deferred.
# Image workflow v2 / Phase 4.5.2

Approved storyboard and protected current media -> existing semantic/global plan
and preliminary native IR -> canonical image-prompt binding -> bounded optional
visual assignments -> frozen provider-aware AssetPlan 2.0 -> existing sequential
ImageTasks grouped under the existing GPU lease -> original/normalized PNG and
preview patches -> measured alpha-aware native composition -> final source-pixel
QA -> normal publication/export. Legacy visual/image runs retain recorded paths.

The local web default is Qwen by explicit user selection; SDXL is a manual backup.
The application backend stays running during web generation and resource studies.
Gemma and image models hand off under the same queue. Provider/model/workflow/
endpoint, canonical/effective prompts, partial variants and license decisions are
checkpointed. Native reference editing is explicit and preserves source size.

The CPU/XPU/tile/offload study uses a separate owned Comfy server and hidden typed
adapter, but the same ImageJobs worker and ResourceManager. It neither changes
the primary Qwen sampling/configuration nor starts a second inference scheduler.
See [image engine](IMAGE_ENGINE_V2.md) and [actual review](IMAGE_ENGINE_V2_REVIEW.md).
