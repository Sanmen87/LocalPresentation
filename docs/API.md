# API 0.1

Experimental design review: `design.experimental_design="kimi-editorial-v1"` adds a
checkpointed measured editorial stage before QA. It requires semantic design,
Composition v2, Typography v2 and Art v1; the default remains `legacy`. The stage
uses no additional model/GPU calls, retains native IR and falls back per slide when
no candidate passes hard checks. `GET /api/runs/{id}/visual` returns
`experimental_design_report`. Kimi Editorial v1.1 also measures the original slide as
`original`, preserves it when no meaningful improvement is found, records source intent
and stores up to three native IR alternatives per slide. Vertical processes may use
additive IR 1.17 `connector_anchor='left'`; legacy connectors remain `auto`. See
KIMI_EXPERIMENTAL_COMPOSITION.md.

Image reuse: `GET /api/projects/{id}/assets/images` lists up to 128 project-owned
rasters, including unapplied variants and optional `source` provenance. Read-only,
no generation required. Image-prompt proposals additionally accept optional
`previous_prompt` separately from the user's new `instruction`; existing callers
remain valid. See IMAGE_LIBRARY.md for selection and stale-target behavior.

Phase 4.5: opt-in `design.asset_settings.engine="v1"` extends Director runs with
`mode: manual|automatic|assisted`, an explicitly installed `checkpoint`, bounded
`steps`, `variants` and hardware `profile`. Legacy/manual remain defaults.
`GET /api/runs/{id}/visual` returns the frozen asset plan and execution report.
Assisted runs persist `awaiting_selection` without holding a worker or GPU.
Select/regenerate routes require the project revision and expected image job;
the existing image job endpoints and editor gallery retain their contract.

Phase 4.4: `POST /api/projects/{id}/design` accepts `deck_director: "v1"`
(default `legacy`), requiring semantic design, Composition v2, Typography v2 and
Art v1. Optional `director_locks: {"3": {"family": "process"}}` fixes a family
without bypassing hard readability/media retention checks. Absent slide keys or
disabled prerequisite workflows are rejected; an impossible locked layout fails
without publishing a new presentation. Ordinary revision and active-run guards
apply. `GET /api/runs/{id}/visual` adds `deck_visual_plan`,
`deck_quality_report` and `deck_visual_telemetry`; run lists add
`has_deck_director` and the `deck_visual` stage. No additional generation endpoint,
MCP server or image-batch API is introduced.

Phase 4.3: opt-in `design.art_direction_engine="v1"` requires semantic design,
composition v2 and typography v2. `art_direction_style` accepts corporate,
editorial, technical, educational, minimal or marketing. Runs freeze composition
2.2/art 1.0 and global/per-slide profiles; visual reports expose those snapshots.
Reference `/analyze` accepts `art_direction=true` for a separate 2.0 typed/cache
contract. Derived/editable StyleProfile adds art observations and layout/imagery
influence switches. Native icon IDs are finite; arbitrary paths/markup are not
accepted. New image tasks may record art/effective-negative provenance while
canonical prompts and legacy input contracts remain unchanged.

Phase 4.2 additionally accepts `design.typography_engine="v2"` and
`design.typography_profile="educational"` (corporate/editorial/educational/
technological/minimal/marketing). Both semantic design and composition v2 must
be enabled; defaults remain legacy. The run freezes composition 2.1, typography
2.0 and role/font policies. `GET /api/typography` lists profiles and actual local
face/substitution availability. `POST /api/projects/{id}/assets/fonts/resolve`
accepts revision/family/weight, checks revision and active runs before commit,
and returns an immutable owned embedded font with physical metadata. Existing
font list/upload responses additionally report actual face/weight/Cyrillic data.
Visual reports include `typography_version` and `typography_fonts`. See the
2.1 composition, typography-policy and text-style schemas under `examples/`.

Composition Engine v2 is opt-in in the existing design request:
`design.semantic_design=true`, `design.composition_engine="v2"`. This snapshots
`composition_version=2.0`; defaults and old run execution stay unchanged.
`GET /api/runs/{id}/visual` additionally returns `composition_version`,
`compositions`, `composition_report` and `composition_failure`. Run summaries
include `has_composition` and may have stage `composition`. Typed contracts are
published in `examples/composition-spec-v2.schema.json` and the IR 1.13 schema.

Development base: `http://127.0.0.1:8765/api`; frontend/Compose use same-origin `/api`. Interactive OpenAPI: `/docs`. UUIDs are validated. Successful JSON responses use UTF-8. Optional `Authorization: Bearer <LPS_API_TOKEN>` is required everywhere except health when configured.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Database health, selected provider, Chromium installation availability |
| GET | `/system` | CPU/RAM snapshot, selected provider/model, unload warnings; LM Studio connection/model/vision discovery without loading or inference; GPU is explicitly unknown |
| GET/POST | `/projects` | List summaries / create from Brief (201) |
| GET | `/templates` | Saved style summaries, palette, font count, supported image slots and revision |
| POST | `/projects/{id}/templates` | `{revision, presentation, name, description, content_slide_id}`; sanitize style and copy owned fonts into library (201) |
| DELETE | `/templates/{id}?revision=N` | Delete library entry/files; existing project/run snapshots remain usable |
| POST | `/projects/{id}/regenerate` | `{revision, presentation, slide_id, element_id?, instruction}`; return validated scoped proposal `{slide, element_id, provider, model, mock}`, no automatic save |
| DELETE | `/projects/{id}?revision=N` | Move to trash, increment revision; reject active generation/stale revision |
| DELETE | `/projects/{id}/permanent?revision=N` | Permanently delete a trashed project and its files; 200 completed / 202 cleanup pending |
| POST | `/projects/{id}/image-prompt` | `{revision, slide_title, slide_text, instruction}`; managed local LLM returns `{prompt, provider, mock}`; caller saves it into IR |
| POST | `/projects/{id}/restore?revision=N` | Restore from trash, increment revision |
| GET | `/projects?trashed=true` | Only trashed project summaries; default listing excludes them |
| GET | `/projects/{id}/assets/fonts` | Project font metadata list |
| POST | `/projects/{id}/assets/fonts?revision=N&name=…` | Raw TTF/OTF/WOFF/WOFF2, max 5 MiB; normalize to WOFF2 (201) |
| GET | `/projects/{id}/assets/fonts/{asset_id}` | Authenticated normalized WOFF2 bytes |
| GET | `/projects/{id}` | Full project, IR and revision |
| PUT | `/projects/{id}/brief` | Complete Brief plus current `revision` |
| PUT | `/projects/{id}/presentation` | `{revision, presentation}`; project ID must match |
| POST | `/projects/{id}/assets/images?revision=N&name=…` | Raw PNG/JPEG/WebP body and matching Content-Type; validate/reencode and persist immutable asset (201), no IR change until saved |
| GET | `/projects/{id}/assets/images/{asset_id}` | Authenticated normalized raster bytes, scoped to this project |
| POST | `/projects/{id}/generate` | Persist and enqueue a run (202), previous IR remains available |
| GET | `/projects/{id}/runs` | Newest-first persisted run history |
| POST | `/runs/{id}/cancel` | Cancel active run; preserve checkpoints |
| POST | `/runs/{id}/resume` | Resume failed/cancelled/interrupted run (202) if project unchanged |
| GET | `/runs/{id}/events` | SSE progress snapshots with run-local sequence IDs; terminal event closes stream |
| GET | `/projects/{id}/preview` | Derived safe HTML |
| GET | `/projects/{id}/export/{format}` | Attachment: `html`, `json`, `pdf`; also saved to project output directory |
| GET | `/projects/{id}/slides/{slide_id}/preview.png` | Real Chromium-rendered PNG |
| GET | `/projects/{id}/layout-check` | Text overflow only; no vision QA or contrast/overlap guarantee |

Brief:

```json
{"name":"Стратегия","topic":"Развитие продукта","source_text":"Полный текст лекции…","context_tokens":81920,"audience":"Команда","slide_count":6,"language":"ru","style":"editorial"}
```

`slide_count`: 1–100; `language`: ru/en; `style`: editorial/midnight/botanical/custom/template. Custom style requires `design_prompt` (10–3000 chars); `include_images` enables per-slide prompt-only image frames. New UI projects enable image prompts by default; old briefs default to false for compatibility. Input fields reject extras and unsafe/invalid geometry. Project `revision` starts at 1 and increments on successful generation or save. A mismatched revision or active generation gives 409, missing entity 404, invalid schema/asset 422, missing Chromium 503. JSON is limited to 1 MiB (create-project/brief-update: 4 MiB; presentation PUT, template-save and scoped generation: 8 MiB), font upload to 5 MiB and raster upload to 10 MiB, including chunked bodies. PDF requests return a snapshot of the saved IR, not unsaved browser edits. Uploaded assets do not increment the project revision; uploads recheck revision/run status after decoding and saving the IR verifies all image/font ownership and size references. Trash blocks reads/exports/assets, edits, generation and resume until restoration. Moving to trash retains rows/files. Permanent deletion is available only in trash, checks revision and active jobs, removes project/assets/runs from SQLite and then project files. A durable cleanup record retries locked files at startup; 202 means cleanup_pending, 200 means files_removed. Existing backups are not erased.

Brief `topic` accepts 3–200000 characters; `source_text` defaults to empty and accepts up to 200000 characters without whitespace stripping. `context_tokens` is optional/null (inherit provider default), or 4096–262144; the selected model must support it. Create-project/brief-update JSON accepts **4 MiB**; other JSON limits above are unchanged. Existing JSON briefs remain compatible. Current presentation IR is 1.7; its migration is described in PRESENTATION_IR.md. Listing returns summaries: topic is limited to 600 characters and source_text is empty, with `source_characters` and `topic_characters` alongside it. For a saved deck, `preview_slide_id` identifies its first slide for the existing real PNG preview endpoint; the full presentation is still omitted. Fetch the individual project to edit the complete source.

`GET /system` also returns `generation_config` (`context_default`, `output_tokens`, `context_app_max`). LM Studio discovery returns `provider_status.max_context_length` and `loaded_context_length`; discovery never loads a model. Explicit context is applied to generation and scoped/image-prompt calls through a per-request provider configuration, without changing global defaults. Unsupported windows and undersized user-owned instances fail without unloading them.

Lecture runs retain the full Brief in SQLite/run input and mirrored files. New runs use checkpointed semantic analysis and a fixed source-linked slide plan, followed by local content batches. Matching explicit exact-N headings retain their titles/scopes; a mismatch is semantically planned. Legacy runs keep their original transport. See PIPELINE.md for context compression, repair, resume and telemetry limits.

SSE example:

```text
id: 4
event: progress
data: {"id":"…","status":"running","stage":"compose","progress":33,"sequence":4}

```

Events are current-state snapshots, not a durable event log; reconnect receives the current snapshot. The client polls active tasks as a recovery path. Raster uploads and the Phase 2 document/reference endpoints below are implemented. General ZIP import, chat, image generation and PPTX export remain unavailable.

Saved templates use Brief `style: "template"` with `template_id`. Creation/brief update copies an immutable sanitized style snapshot and independent font assets into the project; `template_name` is returned read-only. Existing snapshots remain valid if their library entry is deleted. A template without image slots in all three layouts requires `include_images: false`; images can be added manually afterward. Full runs snapshot the applied template before inference and skip the custom-design stage.

Scoped proposals use the current validated draft, including unsaved edits. Revision, active runs and asset/font ownership are checked before/after model inference. The selected model cannot address another slide or change an asset/font UUID. Invalid geometry/indices/kind-specific fields trigger bounded structured repair. Oversized context returns 422 with a suggestion to select a block. Cancellation discards client results and the server watches disconnects; timeouts return 504. Applying a proposal is local; normal presentation PUT persists it. Presentation, template-save and scoped-generation JSON payloads accept up to 8 MiB.

IR 1.5 adds typed theme/slide background_style layers; see PRESENTATION_IR.md for bounds and inheritance. Existing presentation PUT/revision/active-run rules apply to background edits. Saved styles preserve theme and cover/content/closing overrides. Template summaries include preview_background and preview_style for the effective cover background. Optional Brief template_tint is a hex color for template styles; it recolors all gradient stops in the instantiated snapshot copy, keeping opacity/offsets and original library/snapshot data. Null restores the snapshot's original colors. Whole-slide proposals can return background_style; an empty layers list makes it solid.

IR **1.6** introduced bounded grid/dot pattern data and radial shape=circle/ellipse. Template summaries also return category, builtin_key (null for user styles) and tint_color. POST /projects/{id}/templates optionally accepts category (default personal). PATCH /templates/{id}/category accepts {revision, category}, checks revision, increments it and returns the new summary; stale revisions give 409, unknown categories 422. It changes library metadata only and does not affect project/run snapshots. Categories are education, business, technology, creative, focus and personal. The UI provides topic navigation and cross-topic search; the GET /templates list remains compatible. Opaque white/dark gradient base stops are retained during tinting; pattern ink is recolored too.

IR 1.7 and semantic planning:

- Brief fields: slide_count_mode = exact (default), target or auto; tolerance 0–20 (default 3); min_slides/max_slides 1–100 (defaults 1/100, min ≤ max). Target bounds are N±tolerance clamped to 1–100; auto bounds are min/max. slide_count remains the original target and is not changed by a model decision.
- Runs/SSE add stage plan, has_planning, plan_ready, planned_slide_count and analyzed_chunks. Existing short exact-topic runs may omit planning.
- GET /runs/{UUID}/plan returns plan (null until ready), provider, source_batches and metrics.calls/totals/retry_count. The immutable versioned plan includes chunk ranges, events, fixed slides and linked/omitted coverage. Metrics use provider-reported counts; unsupported/cached values are null, not zero. Each call includes its semantic/content/design stage.
- GET /runs/{UUID}/source/{p0001} returns one bounded original text fragment from the run's immutable input/ranges. It never uses the currently edited project brief. Unknown runs/chunks or trashed projects return 404. Both endpoints use the existing authentication policy and perform no mutations/model calls.
- IR source_chunk_ids remain distinct from the existing UUID source_ids. Manual/scoped edits keep the original generation's provenance; the plan is not a factual verification of subsequent edits.

## Phase 2 documents, references and profiles

- GET /projects/{id}/files lists metadata, page samples, extraction warnings and cached analysis; no original bytes/base64/text in the list. GET /files/{file_id} (under the same project prefix) returns extracted text too.
- POST /projects/{id}/files?revision=N&role=source|reference&name=... accepts a raw file body, up to 10 MiB. Source: TXT/MD/PDF/DOCX/PPTX; reference: PNG/JPEG/WebP/PDF. Returns metadata/project_revision. Project quotas are 32 files and 64 MiB of stored payload including previews/extracted data. PDF: at most 200 pages, up to eight sampled previews. Extraction fails rather than truncating beyond 200000 characters.
- GET /projects/{id}/files/{file_id}/preview/{page} serves a normalized JPEG for a sampled page. GET /download serves original bytes as an attachment after SHA verification. File ownership/trash/authentication checks apply to both.
- PUT /projects/{id}/files/{file_id} accepts {revision,settings}. Settings include tags/comment/kind, priority 0–100, scope project|slides|element, slide positions 1–100, element_id, and use_palette/use_typography/use_layout/use_imagery. Element scope validates ownership and records its slide position. DELETE with ?revision=N removes the row and schedules recoverable mirror cleanup.
- POST /projects/{id}/files/{file_id}/import-source?revision=N explicitly appends all extracted text to source_text. Empty text/scanned PDF without OCR and a combined source over 200000 characters return 422. Reference text never enters the lecture automatically.
- POST /projects/{id}/files/{file_id}/analyze accepts {revision,page:1,force:false}. LM Studio requires a vision-capable installed model; MOCK is explicitly labelled, Ollama reference analysis is unavailable. A matching cached analysis does not call the model or increment revision. New valid analysis increments project revision; failure keeps previous analysis. Unknown sample page gives 404; stale revision/active generation gives 409; inference timeout gives 504.
- POST /projects/{id}/style-profile/derive?revision=N returns a proposed version-1.0 profile without saving. At least one analyzed positive project-wide reference is required. PUT /projects/{id}/style-profile accepts {revision,profile}, persists edits and enabled state, then returns Project. The profile is returned on individual-project GET; dashboard summaries omit it. Ready slides are affected only by subsequent generation.
- GET /templates/{id}/manifest returns manifest_version, layouts, canvas, design tokens, limits, font count, source provider and optional historical style profile/provenance. This is typed metadata, not imported executable template code.

All mutations reject active runs and stale revisions. Document/vision operations recheck revision after asynchronous work. Analysis is explicitly requested, has bounded retries, and never starts automatically during polling/restart. Saved profiles/templates retain snapshots after reference deletion. IR remains 1.7; migration 0009 only adds document/profile storage.

## Text review and design workflow

The UI now creates text first and requires explicit approval before design. The initial Brief form contains content/audience/count/context only. Existing POST /projects/{id}/generate remains the compatible uninterrupted API for older clients/runs; the UI uses the endpoints below.

- POST /projects/{id}/storyboard/generate with {revision} starts a persistent run with workflow=text. It executes semantic planning when needed, then outline batches, and stops. A completed run saves Project.storyboard and increments revision; it does not replace an existing presentation. Image prompts are prepared with the text, independently of whether image frames are later enabled.
- PUT /projects/{id}/storyboard with {revision,outline,rewrite_providers:{}} saves reviewed text and clears approval. Outline keeps 1–100 slides, title ≤120, purpose ≤300, 1–3 bullets of ≤160 characters, notes/image_prompt ≤2000. Slide count stays fixed within a review; change it through new text generation. Manual changes to Brief/imported lecture clear approval too.
- POST /projects/{id}/storyboard/rewrite with {revision,outline,position,instruction,rewrite_providers:{}} returns one proposed OutlineSlide plus provider/mock/source_mode. It never saves the proposal automatically. It sends the selected draft slide, adjacent titles and only linked source fragments from the immutable source run. Oversized local evidence falls back explicitly to semantic_summary; if that still does not fit, the request fails. Save/approve records applied proposal provider traces.
- POST /projects/{id}/storyboard/approve with {revision,outline,rewrite_providers:{}} saves the exact reviewed text with status=approved. Returning to text and saving marks it draft again.
- POST /projects/{id}/design with {revision,design} requires an approved/designed storyboard and starts workflow=design. DesignSelection contains style/template_id/template_variant/template_tint/design_prompt/include_images, heading_font/body_font, typography_scale (0.8–1.2) and per-position layout_choices. A run snapshots the approved outline/template/profile and never calls outline/planning again. Custom design calls the existing design provider; templates compose deterministically. Success publishes ordinary IR and marks the storyboard designed; failure leaves the prior presentation intact.
- POST /templates/{id}/preview with {design:{...}} returns five authored demonstration slides rendered from the actual template compiler, not a model response. GET /templates/{id}/fonts/{font_id} supplies SHA-verified embedded template fonts. Neither endpoint edits projects or loads a model.
- POST /design-presets/{editorial|midnight|botanical}/preview with {design:{...}} renders the same five authored samples through the real preset compiler, including selected font pairs/scale/image frames. It performs no inference/project writes. The design UI shows compact previews in a searchable topic-filtered grid; clicking opens draft settings. Confirming applies the choice; closing/discarding preserves the previous choice.
- POST /projects/{id}/style-preview with {revision,presentation,design} returns a proposed restyled IR. It validates project/assets/fonts/revision/run ownership, changes recognized theme colors/fonts/backgrounds, and retains text, geometry, IDs, images, notes, unusual literal styling and custom local gradients. The editor previews before/after, applies as one undo operation, then persists through the ordinary presentation PUT.

Project.storyboard is nullable for old projects. Its typed version 1.0 contains status, outline, source_run_id, provider/model and applied rewrite provenance. Run/SSE adds workflow=legacy|text|design. Old projects/snapshots and legacy run checkpoints remain readable; no existing deck is converted automatically. Storyboard requests accept up to 4 MiB; style-preview accepts the existing 8 MiB IR limit.

Template manifests now report manifest_version=2.0 for v2 templates (v1 stays 1.0), named layouts, semantic color tokens, typography tokens and coordinated palette variants. Existing catalog records are adapted on read without rewriting original template rows or project snapshots. Categories remain library metadata; the copied template family survives source-library deletion.


## Phase 3 image proposals

ImageParameters now accepts `variant_count` 1–4 (default 1 for API/legacy compatibility). Task summaries include completed_variants/requested_variants. Grouped result.variants holds `{index,asset,patch}` choices while result.asset/patch still represent the first result for old clients. Earlier committed choices survive task failure/cancellation; resume does not re-run them. New editor requests default to four variants and store a validated baseline snapshot for safe preview/apply. Effects remain part of the ordinary presentation update, not an inference endpoint.

- GET /images/status?refresh=true discovers the configured local image provider, native-node availability, installed `.safetensors` checkpoints and cached GPU telemetry. It never loads/downloads weights. Explicit MOCK returns a clearly labelled catalog.
- GET /projects/{id}/image-tasks returns up to 30 persistent task summaries/results. POST with `{revision,slide_id,element,parameters}` starts one validated proposal for an image block. Parameters include installed checkpoint/family, txt2img/img2img, prompt/negative prompt, bounded dimensions/steps/CFG/seed, sampler/scheduler, resource profile, optional owned source asset and one bounded OOM fallback.
- POST /projects/{id}/image-tasks/{task_id}/cancel or /resume targets only that project's job. Resume preserves uncertain remote prompt IDs/history and committed result assets. Confirmed terminal failures/cancellations may receive a new remote ID. Unconfirmed remote GPU work blocks edits/new GPU leases until explicitly checked or stopped.
- Successful tasks return `{asset,slide_id,element_id,baseline_element,patch,mock}` as a proposal; they never modify Presentation. The editor checks the baseline/revision, applies one undo checkpoint, then saves via the existing presentation PUT. Generated assets use the existing authenticated local image endpoint and all ordinary exports.

Portable Phase 2 templates: GET /templates/{id}/package exports typed JSON with verified embedded fonts; POST /templates/import validates a package (8 MiB request cap) and creates a new local template. No script/HTML import is accepted by these endpoints.

Photo frames: ordinary presentation updates accept IR 1.11 typed `Element.effects` with authored frame IDs, bounded caption/rotation and color parameters. Scoped `/projects/{id}/regenerate` accepts its existing request contract and returns a preview slide; providers receive only the selected block kind's permitted patch properties. `photo_*` fields exist only in model proposals and resolve into authoritative `Element.effects`, never raw HTML/CSS. New semantic design runs record visual_version 2 and expose optional `image_frame`/`image_caption` in their visual report; v1 runs retain their wire/checkpoint contract. See PHOTO_FRAMES.md.

Design/tool extension (IR 1.12): new semantic runs record visual_version 3, a frozen design profile, independent media choices and shared source-bullet indices. Design selection accepts `image_policy` and per-position `slide_image_policies` (auto/required/off). `/regenerate` accepts `method=tools` for a whole slide and returns the ordinary candidate slide plus `tool_trace` and `design_checks`; default method remains rewrite for existing clients. The tool session never saves the deck. `/image-prompt` optionally accepts current `presentation`/`slide_id`; the server derives/overwrites style_context from owned IR. Image starts optionally accept current presentation and `parameters.palette_mode=template|natural`; only the derived profile snapshot is persisted, not a repeated full deck. New results record effective_prompt/profile hash; old image jobs without palette_version continue their original prompt. See DESIGN_SYSTEM_TOOLS.md.

## Phase 4.5.2 image providers

- `GET /image-providers?refresh=true` returns version 1.0, configured `default`
  and reviewed provider descriptors/status. It performs discovery only. This
  workstation uses `qwen-image21-turbo` as the web default by explicit user choice;
  SDXL stays selectable. The older `/images/status` remains SDXL/mock discovery
  for compatibility, not the new default-selection contract.
- The existing image-task POST accepts separate registered parameter schemas.
  Qwen uses `provider_id=qwen-image21-turbo`, prompt, bounded dimensions/seed,
  variant_count, palette mode, optional visual_assignment, usage_mode and explicit
  research_acknowledged. It has no client steps/CFG/negative/denoise/checkpoint
  controls. Native `mode=reference_edit` requires an owned source_asset_id and its
  actual supported dimensions; it is distinct from SDXL img2img strength.
- SDXL requests without provider_id retain their original contract. New editor
  requests explicitly select prompt_policy=v1; legacy/resumed requests without
  it keep the original prompt transformation. New jobs freeze provider/model/
  authored workflow/endpoint for resume. No executable workflow is accepted.
- Qwen requires enabled experimental images and research acknowledgement.
  Commercial use additionally requires separate server-side license authorization.
  Research acknowledgement does not confer commercial rights.
- Asset-library/upload responses include actual alpha analysis for PNG and the
  immutable normalized SHA256. Source task provenance can include image_media.
  Applied metadata is normal editable IR; optimistic save/undo behavior is unchanged.
- Asset workflow engine=v2 accepts Fast/Quality/Hybrid routing settings, freezes
  AssetPlan 2.0/resource 1.2 and executes provider groups via existing ImageJobs.
  Existing engine=v1 runs are not rerouted. Protected assets are reused; native
  reference editing remains explicit rather than automatic rewriting of images.
- Transport disconnects retain partial variants and unknown remote work, mark
  tasks interrupted and require server recovery/resume. They do not stop the
  application backend. A native Comfy process crash was observed in the real
  stress test; this remains a documented experimental-runtime limitation.

The hidden `qwen-image21-study` adapter is available only with the explicit
internal study flag and a separate owned local server. It is absent from public
provider choices and cannot be selected by presentation planning. Its closed
CPU/XPU/tile/offload inputs still use the same image-task API/GPU queue; no second
scheduler or backend shutdown is needed. See [Image engine v2](IMAGE_ENGINE_V2.md).
