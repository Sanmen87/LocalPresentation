# Architecture and decisions

Future changes follow the [Future Architecture Compatibility requirement](ROADMAP.md#future-architecture-compatibility): keep canvas geometry, semantic content, artistic styling and placement separable where possible. New algorithms must not assume only 1280×720/16:9. A4, arbitrary canvases, flowing documents, brandbooks and richer editable components remain future work; this note does not change current contracts or authorize their implementation.

The isolated `experiment/kimi-design-review-v1` branch adds an opt-in editorial
composer after semantic/artistic composition and any final media composition. Its
`experimental_design` stage uses content-aware native geometry, existing Chromium
probes/hard gates and explainable visual components, with per-slide checkpoints and
safe fallback. It requires the existing v2/v2/v1 design stack and does not replace
legacy production paths, IR versions, GPU ownership or providers. Version 1.1 compares
the original under the same probes/gates, preserves it within a 1.5-point improvement
margin, records intent and up to three native alternatives, and uses additive IR 1.17
only for left-anchored vertical process connectors. See
[KIMI_EXPERIMENTAL_COMPOSITION.md](KIMI_EXPERIMENTAL_COMPOSITION.md).

Phase 4.5 adds opt-in AssetPlan 1.0 / execution VisualResource 1.1. Existing
Director planning remains immutable. Preliminary measured geometry fixes media
requirements before sequential parent-owned ImageJobs; final measured composition
uses actual pixels. Assisted choice persists without a live worker or GPU lease.
Required failures block publishing; optional omissions are reported. Protected
pixels/text/groups remain authoritative. The existing worker and ResourceManager
remain the sole inference scheduler. No new IR or SQLite migration is required.

Phase 4.4 optionally inserts `deck_visual` between profile creation and the
existing `visual` stage. A typed DeckVisualPlan 1.0 guides the existing semantic,
Composition 2.2, Typography 2.0 and Art 1.0 engines. It owns narrative intentions
and resource planning, not text, palette/fonts or geometry. Successful global
strategy/sections and local layouts checkpoint independently. Neighbour ranking
extends the existing measured candidates in a bounded sequential pass. Legacy
workflows do not enter it. See [DECK_VISUAL_DIRECTOR_V1.md](DECK_VISUAL_DIRECTOR_V1.md).

Phase 4.3 adds an opt-in artistic grammar compiler to the existing measured
candidate engine. ArtDirectionProfile 1.0 links DesignProfile without competing
palette/fonts; CompositionSpec 2.2 adds one typed grammar choice. IR 1.15 stores
native icons/plain classified shapes. References, image provenance and GPU leases
reuse existing subsystems. See [Art direction](ART_DIRECTION_V1.md).

Phase 4.2 adds opt-in composition 2.1 / typography 2.0: global role policies,
native local text decisions, physical embedded font resolution, content-sized
containers and measured typography scoring. IR 1.14 adds optional metadata;
legacy contracts retain their paths. See
[Adaptive typography](ADAPTIVE_TYPOGRAPHY_V2.md) for formulas, bounds and evidence.

Phase 4.1 adds an explicitly opted-in spatial compiler after semantic planning.
CompositionSpec 2.0 is separate from VisualSceneV3; native grouped IR is evaluated
by a bounded candidate engine before commit. See
[Composition Engine v2](COMPOSITION_ENGINE_V2.md) for the actual legacy/new paths,
IR 1.13 compatibility, scoring, checkpoints and visual acceptance evidence.

Phase 0/1 plus user-authorized editor/design extensions form a modular monolith with an independently built React client. The empty initial workspace contained no source or Git history. Initial host inspection found Python 3.12.10, Node 26.13.0, npm 11.20.0 and Docker Compose 5.7.0.

1. FastAPI owns projects, pipeline, rendering and export. React uses a same-origin `/api` proxy in development and production. No cloud dependency is required.
2. SQLite with SQLAlchemy and Alembic is authoritative for metadata, IR, run inputs and stage checkpoints. Short transactions contain no network requests. JSON mirrors are atomic and repaired from SQLite on startup. A mirror is not an independent editable database.
3. IR 1.7 describes a 1280×720 canvas, theme, stable slide/element UUIDs, text, rectangular shapes and project-owned raster images. Migrations 0002–0007 upgrade legacy 1.0/1.1/1.2/1.3/1.4/1.5 projects/checkpoints and add image/font metadata plus reversible project trash. Trash retains bytes/rows. Permanent deletion requires trash and writes a cleanup tombstone in the same SQLite transaction as row deletion; bounded project paths are then removed and startup retries pending cleanup. Both actions are protected by revision and active-run checks. Strict schemas reject unsupported element kinds and invalid geometry. Image bytes are validated/reencoded with Pillow, written atomically, and referenced by UUID; HTML/PDF embed them through a project-scoped loader. Uploaded fonts use FontTools normalization to WOFF2, project ownership and fixed UUID aliases, FontFace in preview and data embedding in exports. A typed block catalog expands to ordinary IR elements; Radix Tabs hosts the contextual sidebar. HTML is derived with Jinja autoescaping; scripts, external image URLs and user HTML are not supported.
4. The persisted state machine is `outline → [design] → compose → render`; custom briefs add the design stage. Outlines use batches of up to six slides, with each complete batch checkpointed before the next request. Up to 100 slides are supported. Custom design creates a bounded palette and cover/content/closing frames from the description; composition applies those generated frames, normalizes collisions and stores ordinary editable IR. Each image-enabled slide gets an asset-free image block with its model-generated prompt, and exports label its missing pixels explicitly. Stages save validated results before advancing. Runs transition through queued/running/completed/failed/cancelled/interrupted. Resume uses original inputs and completed checkpoints. One active run per project and one provider group globally are allowed; deployment uses one worker.
5. A registry selects mock, LM Studio or Ollama via a protocol. Mock is deterministic scaffolding and never presented as factual AI research. Real providers require an already installed model. Structured output is schema-validated with bounded repair attempts. Calls are timed out and serialized. LM Studio uses native API v1 for discovery and bounded-context loading, and OpenAI-compatible chat completions for JSON/text and inline images. Only instances loaded by this app are unloaded; user-loaded models are preserved. Ollama uses `/api/ps` and LM Studio uses `loaded_instances` to verify residency, not physical VRAM release. The current local configuration selects `google/gemma-4-12b` in LM Studio; portable defaults remain mock.
6. Export uses synchronous Playwright in a worker thread, including on Windows, so subprocess creation does not depend on the server's event-loop policy. Each browser context blocks network access and waits for fonts. Slide geometry and print page geometry match. Chromium is a runtime dependency, not an AI model.
7. Local-only exposure is the supported release configuration. Development binds loopback and Docker publishes only loopback. Origin checks protect mutations, trusted hosts prevent DNS rebinding, rendering uses a restrictive CSP. LAN authentication and untrusted uploads are deferred and must precede LAN/file-import features.
8. Project edits use revision preconditions. Active runs reject editing. Previous successful presentations remain visible during regeneration and failures. Pipeline progress is persisted and streamed over SSE; the client also polls as a recovery path.
9. The manually requested editor extends Phase 0/1 with select/drag/resize, text typography, local image add/replace/crop, z-index controls and a bounded session undo/redo history. Changes update IR directly, not the HTML DOM. Uploads are staged immutable assets; saving the IR publishes their use. Unused assets are retained for undo/replacement and limited to 128 per project. File processing runs off the event loop with explicit byte/pixel limits; general project ZIP import remains out of scope; bounded Office text extraction is described below.

10. The style library stores sanitized cover/content/closing slots and independent copies of referenced fonts. Project creation/brief updates materialize immutable style/font snapshots, and runs snapshot them again. Thus source-project or library deletion cannot invalidate existing presentations. Style selection skips the design-model stage and fills stored slots with new content. SQLite remains authoritative; global template JSON/font mirrors live under `data/templates/`.
11. Scoped LLM edits are read-only proposals, not full-generation runs. The provider returns validated property patches or current-slide operations with no global IDs/asset assignment. Server revision/run/ownership checks bracket inference; the client compares the request draft before applying. Preview/discard writes nothing to the project. Apply is one local undo step; the existing presentation-save endpoint persists the result. Per-target provenance and slide backgrounds are IR 1.4 fields; mock traces are marked in all renderers.

## First release acceptance
Create project → enter brief → generate outline and IR → preview → edit text/notes → save → regenerate → download real multi-page PDF → restart and reopen without data loss. Mock mode needs no GPU or model service. Verify API, schema, cancellation/recovery, rendering, browser flow and exports, plus frontend production build. Later phases remain explicitly unavailable in documentation.

## Official references consulted
- [FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/)
- [SQLAlchemy session transactions](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
- [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/)
- [Playwright page/PDF](https://playwright.dev/python/docs/api/class-page)
- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [Ollama chat](https://docs.ollama.com/api/chat)
- [LM Studio structured outputs](https://lmstudio.ai/docs/developer/openai-compat/structured-output), [models/capabilities](https://lmstudio.ai/docs/developer/rest/list), [load](https://lmstudio.ai/docs/developer/rest/load), [unload](https://lmstudio.ai/docs/developer/rest/unload)
- [Pillow image validation](https://pillow.readthedocs.io/en/stable/reference/Image.html), [orientation and sizing](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html), [pointer capture](https://developer.mozilla.org/en-US/docs/Web/API/Element/setPointerCapture)
- [Vite](https://vite.dev/guide/), [TanStack Query](https://tanstack.com/query/latest/docs/framework/react/overview), [Tailwind Vite](https://tailwindcss.com/docs/installation/using-vite)

## Phase 2 document/reference/style baseline

ProjectFile stores original bytes, exact SHA-256, extracted text, normalized sample previews, settings and the latest valid vision analysis authoritatively in SQLite. Migration 0009 adds project_files, pending_file_purges and nullable projects.style_profile; it does not rewrite existing IR, templates or revisions. New files are committed before atomic mirrors under project/files/UUID. Preview/download read database bytes, so missing mirrors do not invalidate content. Document mirrors run after document mutations and on startup, rather than copying binary data on every generation checkpoint. Deletion commits a tombstone before bounded directory cleanup; existing project permanent deletion includes document rows.

A fixed Python subprocess parses each file from bounded stdin. PDFium renders samples without initializing PDF form/JavaScript actions. DOCX/PPTX are read as bounded ZIP/XML, never unpacked to caller paths, never executed or sent to Office. XML entities/DTD/external references and archive traversal/macros/oversized members are rejected. Parsing has CPU/memory/time and output bounds. This is process/resource isolation, not an OS security sandbox. Phase 2 completion adds sanitized passive HTML/SVG previews (see PHASE2_ACCEPTANCE.md). No remote URLs are fetched and no document program is executed.

Source and reference roles remain distinct. Text is appended to the immutable next-run brief only through explicit import-source. Vision sees one selected normalized preview, not original file paths or binary Office objects. Cached typed observations are keyed by file SHA, page, provider/model and analysis version. Repairs receive structured output/errors instead of resending the image. Revision and active-run checks bracket inference; stale results cannot overwrite current data. Provider leases retain the existing ownership/unload rules.

Derived profiles resolve project-wide positive references per selected property by descending priority, with stable-ID ties. Negative references are avoidance guidance; scoped styles preserve their targets and masks. Users review/edit the proposed profile before saving. Generation snapshots enabled profiles into run artifacts, passes compact applicable guidance to content/custom-design requests, and applies explicit palette/font overrides in IR at composition. Layout descriptions guide existing custom-design generation; ordinary/template geometry remains chosen by its current layout system. Scoped element IDs must exist in the generated layout or the run fails without replacing the old deck. Profiles/generation snapshots survive original-reference deletion.

Presentation IR stays 1.7: actual colors, backgrounds, fonts and prompts are stored directly in IR, with style_profile_run_id/hash and template_run_id provenance in generation metadata. Saved template specs optionally carry a typed historical profile; rendered slots remain authoritative and portable. Chained saved templates retain their original reference provenance. Current project-profile edits do not relabel an earlier deck's source. Manifests expose supported layouts, tokens, canvas/element/text limits, fonts and provenance.
# Text-first workflow

Project.storyboard is a typed, versioned intermediate text document with approval and source/rewrite provenance. SQLite commits precede its atomic project mirror. A text run uses the existing checkpointed semantic/content pipeline but stops before design/composition. The explicit approval endpoint saves the exact reviewed outline; a separate design run snapshots it with the chosen template/profile. Design runs contain no content-generation stage. Failed/cancelled runs preserve the previous storyboard/deck until their respective full stage succeeds. Legacy run execution and existing IR 1.7 documents are unchanged.

TemplateSpec v2 is a compiler input: tokens, font pairs, coordinated palette variants and named layouts become existing IR properties. Catalog adaptation is deterministic and independent of mutable library categories; existing database specs and attached snapshots are not rewritten. Renderers keep their existing bounded IR grammar. Real preview slides use the same compiler and optional verified template fonts. Theme-change proposals are deterministic, validate ownership/revision/run guards and remain uncommitted until applied and saved through the editor; applying records a single undo checkpoint.


## Semantic design / IR 1.8

New opt-in design runs snapshot `visual_version=1` and execute optional custom-theme design, per-slide visual planning, composition, measured text fitting/optional rendered-image review, then export. Successful scene calls and image reviews checkpoint individually. No lecture is resent to the visual director. All original slide text is retained. The model supplies typed scene decisions, never executable HTML/CSS/SVG; trusted renderers produce matching editable React and standalone exports. IR 1.8 adds same-slide UUID-attached connectors. Migration 0011 changes only existing presentation/compose version headers; previous runs do not acquire new stages. See [SEMANTIC_DESIGN.md](SEMANTIC_DESIGN.md).


## Phase 3 local image jobs

ImageJobs shares Pipeline.resources with text/vision providers. ComfyUI transport accepts only configured local origins, bounds responses/timeouts, discovers native nodes/checkpoints and executes authored versioned graphs. No AI-authored graph or script runs. ImageTask owns its remote UUID before POST, seed/resolved settings, attempts, remote uncertainty, optional committed result and progress. SQLite commits precede small atomic image-task mirrors. Result assets/proposals commit together; project Presentation remains untouched.

Startup marks active image jobs interrupted and preserves remote IDs; a recovered/uncertain remote execution blocks overlapping GPU work and project deletion until checked or stopped. Resume adopts queue/history and already committed assets before requesting new compute. Targeted cancellation never clears/interrupts the global queue. Cache release requires a verified dedicated-runtime marker and idle remote queue; before/after PyTorch telemetry is evidence, not a complete driver-memory audit. No models are silently downloaded. See PHASE3_IMAGES.md for runtime/model provenance and limitations.
