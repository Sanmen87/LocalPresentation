# Presentation IR

Explicit IR 1.19 pages additionally use `canvas-base.v1` layout and
`page-typography.v1` policies. Their fonts and element coordinates remain CSS
logical pixels; physical body minima are 14 px (10.5 pt), preferred 15 px
(11.25 pt). `canvas-classic.v1` and `canvas-editorial.v1` share measured QA,
preserve native groups/IDs/locks/media and reject unfit content without pagination.
Legacy policies and their scores keep the previous contracts.

## IR 1.19: explicit canvas ownership

An optional immutable `canvas` stores CanvasSpec 1.0: authoritative width/height
in px/mm/pt, preset/orientation metadata, optional consistent physical size,
same-unit safe margins, raster DPI and versioned bounded limits. Native element
coordinates remain logical CSS px. Width/height on Presentation are validated
resolved mirrors; contradictory mirrors or unknown versions are rejected.

Missing CanvasSpec keeps the exact previous 1280×720 behavior and omits the new
field when serialized. Existing IR 1.18 or earlier does not acquire a spec or
change coordinate meaning. Explicit specs produce IR 1.19 on validated reads;
no database rewrite is needed. Filled project format changes are rejected until
an explicit safe-adaptation contract exists. DPI may be selected for a PNG
request without editing the saved page or changing physical PDF layout.

Contextual Element validation uses the owning page. Detached legacy elements
retain legacy bounds/font limits; new-page elements must be validated with their
resolved CanvasContext. Presentation revalidates nested slides/elements against
ownership, including full-frame connectors and rotated photo bounds. Object
locks, IDs, groups, endpoints, z-order, spans, asset/font contracts remain intact.

The single renderer uses logical dimensions for CSS/viewport and 72/96 conversion
for PDF points. Chromium's sub-point paper rounding is corrected only in new
PDF MediaBox/CropBox, preserving vector content, embedded fonts and structure
tags. PNG density is 72–300 DPI with a 16M-pixel/256-MiB estimated transient cap;
the bitmap is captured at the exact resolved dimensions through Chromium CDP.
Legacy PNG/PDF keep their old export path. This is page geometry support, not
pagination, flowing documents, Rich Design or a second document editor.

## IR 1.18: explicit object provenance and composition protection

Optional `Element.protection` version `1.0` has `provenance`
(`user|imported|generated|unknown`) and independent `layout`, `style`, `content`
booleans. Absence preserves legacy behavior; no startup rewrite or SQL migration.
Presence promotes the containing presentation monotonically to 1.18. Old readers
must be upgraded. This is native passive data, not executable styling or access
control; human editing remains available and uses normal optimistic save/undo.

- Layout protects x/y/width/height/layer/connector anchor.
- Style protects physical font identity/size/weight, line height/alignment,
  colors/fill, radius/stroke, effects/badge and visible quoted spans. Inferred
  typography role/dominance may change without changing the protected appearance.
- Content protects text/alt/icon, asset/prompt/generation/alpha provenance and
  fit/focal values. Composition always preserves approved ID-to-text associations,
  semantic membership/endpoints, fonts and existing media regardless of this flag.

New manual editor objects carry user provenance and all three protections; a
manual edit on an old object protects the edited category. Users can independently
uncheck categories in properties to allow future automatic layout/style changes.
No authorship is inferred from old IDs, shape sizes or AI traces. Existing
Editorial heuristics remain only for objects with no explicit marker.

Classic v2/typography/art and Editorial restore locked fields on private candidates
before final actual measurement and reject preservation/collision violations.
If the locked geometry makes every layout infeasible, no constraint is weakened:
Classic reports failure; Editorial retains its source with an explicit fallback.
Scoped layout tools enforce the same locks; their intentional unprotected frame
edits remain allowed. Legacy reflow may replace unclassified, unprotected
decoration but retains semantic nodes/containers and explicitly marked objects.

The flags constrain these automatic composition paths. They are not a promise of
global protection against explicit manual deletion, requested content replacement,
whole-theme/template transformations or unknown third-party integrations. Future
shared context must centralize those policies and group/component locks.

Image preservation includes asset identity, source PNG SHA256 and decoded alpha
when recorded, crop/fit/focal point, effects, canonical prompts and traces. Legacy
rasters lacking a digest rely on existing owned immutable-asset identity; this
extension does not fabricate retrospective hashes or user provenance.

## IR 1.17: experimental left-anchored vertical connectors

Independent review revision `kimi-editorial-v1.1-review.1` makes schema promotion
monotonic: an existing 1.17 document with alpha cannot be downgraded to 1.16.
Legacy documents remain readable; no existing rows/templates are rewritten at
startup. Older readers need an upgrade to read 1.17, not a reverse migration.

Kimi Editorial v1.1 may set `connector_anchor='left'` on a connector. Vertical routing
then uses the left edge of both endpoint nodes, aligning the connection with their
icon spine. `auto` remains the default and preserves legacy edge-center routing;
`center` is an explicit equivalent for future typed use. React and standalone Chromium
use the same rule. IR 1.15/1.16 documents remain valid; using `left` promotes the JSON
header to 1.17. This is an additive Pydantic/TypeScript/JSON Schema contract only: no
SQLite migration or rewrite of existing decks is required. Arbitrary canvas dimensions
remain unsupported by production IR.

Phase 4.5 retains IR **1.15**, Composition **2.2** and SQLite migration **0020**.
Versioned AssetPlan/imagery snapshots and execution evidence live in existing
generation/run metadata. Final images use native editable image elements with
ordinary asset IDs/effects and provenance. Approved text and semantic groups
are checked before publication; legacy metadata and gallery contracts survive.

Phase 4.4 retains IR **1.15** and Composition **2.2**. Optional string generation
metadata stores `deck_director_version=1.0`, validated `deck_visual_plan`,
`deck_director_locks` and `deck_visual_input_sha256`. These are immutable evidence
of this generation, not a second source of slide text/colors/fonts or a live
manual-edit report. Native elements remain editable. Run artifacts own the
checkpointed plan, telemetry and whole-deck quality report; no data migration or
automatic rewrite of existing user projects/templates is required.

## IR 1.15: artistic composition and native icons

Migration 0020 changes only existing project/run deck headers. Optional artistic
CompositionSpec 2.2 contains typed GrammarSpec; native `kind=icon` uses a closed
local ID, badge, color, stroke and editable geometry. Classified shapes may stay
plain without losing semantic identity. Image provenance optionally records art
hash/effective negative prompt. Old IR 1.0–1.14 and Visual/Composition/Typography
contracts remain valid. See [Art direction](ART_DIRECTION_V1.md).

Source of truth: `backend/app/schemas.py::Presentation`. Pydantic emits JSON Schema; unknown fields, unsupported versions and unknown kinds are rejected. The generated JSON Schema is included at `examples/presentation-ir.schema.json`.

- `schema_version`: `1.7`. Legacy `1.0`–`1.6` input is explicitly upgraded on validation; migrations 0002–0008 upgrade saved presentations and compose checkpoints without changing text, IDs or geometry. Other versions are rejected.
- `project_id`: owning UUID. `title`, `language`, `width=1280`, `height=720`.
- `theme`: validated six-digit colors, built-in font enum (Arial/Georgia/Verdana/Tahoma/Trebuchet MS/Courier New), optional project `font_asset_id`, theme name (including custom).
- `slides`: 1–100 stable UUIDs, title, layout enum, notes, source UUIDs and elements.
- Elements: `text`, `shape` or `image`; stable UUID, semantic role, x/y/width/height in canvas pixels, z-index, typography or fill/radius.
- Image fields: project-scoped `asset_id` UUID, plain `alt`, optional `image_prompt` (max 2000 chars), `object_fit` (cover/contain), `focal_x`/`focal_y` in 0–100 percent. No arbitrary URL, file path, SVG or data URI is accepted from the client. An image needs either a project asset or a nonempty prompt; a prompt-only block is rendered as an explicitly labelled empty frame. Uploading/replacing its asset preserves its prompt. Asset ownership and aggregate size are validated before saving. Text/shape elements cannot reference image assets.
- Text fields: optional `font_family` or `font_asset_id` (mutually exclusive), `text_align` left/center/right, optional `line_height` 0.8–2.5. Font precedence: element custom → element built-in → theme custom → theme built-in. Non-text elements cannot reference fonts.
- Bounds and uniqueness are validated. NaN, infinity, CSS injection, script-bearing HTML and unsupported element kinds are rejected. Text is plain data and autoescaped when rendered.
- `generation`: provider/model/prompt version. Mock output has a visible label and explicit notes.
- Slides may override the theme with nullable `background`. Slides/elements may carry `ai` provenance: provider, model, user instruction and creation time. Scoped regeneration sets provenance only within its target; MOCK traces are labelled in preview/export. Old documents default to no overrides/traces.
- Theme and slide may also contain `background_style: {layers: [...]}`. At most four ordered layers; each is radial/linear with center_x/center_y 0–100%, angle 0–360 degrees, spread 10–200% and 2–8 ordered stops. Stops contain six-digit hex color, opacity 0–1 and offset 0–100%. Radial layers use CSS circle/farthest-corner sizing; spread scales stop offsets. The existing background color remains the base. Missing/null slide style inherits the theme only when slide background is also null; an explicit local background color without a style is solid. An empty layers list is explicitly solid. All numbers must be finite. No CSS string, URL, HTML or script is accepted as background data.

Generation derives slide UUIDs from project UUID and slide position and element UUIDs from slide/role. This keeps identities stable across full regeneration of the same positions; semantic matching across reordered slides is a later editor feature. Saves retain the IDs supplied by the editor.

HTML, PDF and PNG derive from the same validated IR. React renders the same element geometry and text directly for live preview. Built-in fonts use system fallbacks; uploaded project fonts are loaded through FontFace in preview and embedded as WOFF2 data URIs in HTML/PDF/PNG. Built-in font metrics and rasterization can differ across OSes. Exact cross-platform pixel identity is not promised.

Raster bytes and normalized metadata are stored separately from IR under each project and in `image_assets`. HTML/PDF/PNG receive a project-scoped loader which verifies the SHA-256 and embeds immutable raster data. Exported HTML is self-contained; JSON references local assets and must be backed up with the complete project. Missing/corrupt images cause an explicit error rather than silently exporting a blank box.

Tables, charts, SVG, groups, connectors, user HTML and arbitrary canvas dimensions remain unsupported. Manual text/image editing, bounded raster uploads and a session undo/redo history are now implemented; broader Phase 4 editing and version restoration remain deferred.

Font bytes live under project `assets/fonts/` with metadata in `font_assets`. The selected custom font must belong to the same project. HTML/PDF/PNG embed fonts after integrity verification and wait for `document.fonts.ready`. JSON exports contain asset references, not font/image bytes; retain the full project for backups. Migration 0003 adds font storage and nullable project `deleted_at`, with no filesystem deletion.

Migration 0005 adds the style library and nullable project `template_snapshot`. A template holds sanitized cover/content/closing slots and palette, plus independently copied font files under `data/templates/<uuid>/fonts/`. Selecting one clones its fonts under new project-owned UUIDs and stores an immutable snapshot. Runs retain a snapshot too. Instantiation supplies fresh text and image prompts, generates stable project-specific IDs and retains layout/typography. Body slots receive new bullet groups; unused body text slots may be omitted and multiple image slots start with the slide's image prompt. Library deletion never removes project snapshots or copied assets.

Migration 0006 upgrades saved deck/compose schema versions and seeds the authored «Мягкие углы» template once, if the 100-entry library has room. Deleting it is persistent; startup does not recreate it. Template layouts preserve per-slide background_style as well as color, and theme gradients remain in the snapshot. Optional Brief template_tint recolors gradient stops when instantiating the project, without altering the library or immutable source snapshot; clearing the tint restores original snapshot colors. Existing presentations retain their solid backgrounds until explicitly edited or regenerated.

IR 1.6 extends radial layers with optional shape=circle/ellipse (legacy default circle) and background_style with optional pattern. A pattern is grid/dots with hex color, opacity 0–1, spacing 12–120px and thickness/radius 0.5–3px; null means none. Fixed renderer code produces bounded repeating gradients, not arbitrary CSS/URLs. Tint affects pattern ink and gradient accents while retaining opaque near-white and dark base stops for readable central/dark areas.

Migration 0007 adds library category (education/business/technology/creative/focus/personal) and nullable builtin_key. Existing user styles default to personal; the existing soft-corner preset is categorized without rewriting its spec, fonts or revision. Fourteen additional authored styles are inserted once; a previously deleted soft-corner preset is not resurrected. Projects/snapshots remain independent of category metadata. The limit is 100 user styles, excluding built-in presets. Category edits increment library revision and leave style/project snapshots unchanged.

IR 1.7 adds `Slide.source_chunk_ids` (up to 1000 programmatically assigned p0001-style IDs). The existing UUID `source_ids` field retains its earlier meaning. Chunk IDs are scoped by generation.plan_run_id and source_sha256; the immutable plan and original Brief live in SQLite/run mirrors. Existing slides default to an empty list. Migration 0008 updates saved decks and compose checkpoints without changing content, revisions, geometry, template snapshots or legacy execution mode. JSON export preserves these links; backup the full project/database to retain referenced run/source data.

Phase 2 keeps IR 1.7 unchanged. Applied profile colors/backgrounds/fonts and generated prompts are ordinary IR properties. generation.style_profile_run_id/style_profile_sha256 identify the immutable run snapshot; template_run_id identifies the historical applied template. Project.style_profile and template manifest provenance are typed side contracts, not replacements for rendered IR. Reference deletion does not change an existing deck.
# Text review and template v2 compatibility

Layer editing keeps IR 1.7 and the existing 0–20 z_index / 30-element bounds. Paint order is (z_index, stable array position), matching CSS and Jinja's stable sort. Reordering normalizes the ordered array to bounded z-indices; positions beyond 20 share index 20 and retain their distinct array order. Text/geometry/assets/IDs stay unchanged, so even 30 initially tied objects can move one step reliably in preview and export. New rectangle/divider blocks are inserted below all existing text, above earlier background decorations. No schema migration is required.

Migration 0010 adds nullable Project.storyboard; it does not alter Presentation IR 1.7, saved decks or existing run artifacts. Storyboard 1.0 is a typed intermediate text document (Outline plus approval/provenance), committed in SQLite and mirrored to storyboard.json. Finished visual content remains ordinary editable IR.

TemplateSpec accepts version 1.0/2.0. V2 adds ThemeTokens (semantic colors, heading/body families, type scale/weights/line heights), coordinated variants, explicit block token bindings, optional background-token bindings and five additional named layouts. Old specs retain their three layouts and literal properties. Catalog records receive a deterministic v2 adapter only on read/attachment, preserving original DB rows and pre-existing snapshots.

The compiler resolves selected tokens into each Element's color/fill/font_family/font_size/weight/line_height and theme/slide backgrounds. React/HTML/PDF/PNG do not interpret a new CSS language. New-design runs keep content/design run IDs and an outline SHA; original source links remain historical after manual text edits. Style changes record their template identity/tokens while retaining the text, element/slide IDs, geometry, notes and assets. Saving a v2 design retains its source family's extra layouts/palettes from the immutable design run, independent of later library changes.

Migration 0012 adds five original use-case TemplateSpec v2 families from `template_catalog_expansion.json`. Their palettes, font pairs, backgrounds and eight named layouts compile to the existing IR; no Presentation IR or snapshot migration is required. No third-party HTML/CSS or design assets are included.



## IR 1.9: image provenance

Migration 0014 creates checkpointed image_tasks and changes only previous projects.presentation / runs.artifacts.compose version headers to 1.9. Older IR remains readable; existing text, geometry, connectors, assets, fonts, backgrounds and snapshots are preserved.

An image Element may carry image_generation with provider (comfyui or explicitly marked mock), job UUID, versioned workflow, checkpoint/family, prompt/negative prompt, seed, width/height, steps/CFG, sampler/scheduler, denoise, resource profile and optional source asset/hash. Actual immutable raster bytes remain project assets. AITrace additionally accepts comfyui. Saving a reusable style strips image assets/prompts/generation provenance from template slots. Manual image replacement clears obsolete trace; prompt edits preserve pixels and allow a stale-prompt indicator.

Image jobs persist proposals outside Presentation. No image result or progress can overwrite the deck without the ordinary explicit revision-checked save. HTML/PDF/PNG retain the same raster renderer and matching element/layer order.


## IR 1.10: image choices and block effects

Migration 0015 upgrades only existing presentation/compose version headers. Element.effects optionally stores bounded shadow/frame presets, frame/border colors and widths. Element.radius supplies rounding when effects are enabled for images; old unstyled image appearance is preserved. Shapes may use shadows/borders; photo/Polaroid frames require an image. Typed properties compile to matching React/HTML/PDF/PNG styles and stay in reusable template slots. No new HTML-only source of truth is introduced.

ImageGeneration adds variant_index/count (defaults 1 for old data). Choice assets remain immutable project rasters; the selected choice is stored through asset_id plus its own seed/provenance. Extra candidates/checkpoints remain in ImageTask.result.variants, leaving the deck unchanged until explicit apply/save. Legacy one-image results and jobs remain valid. See IMAGE_CHOICES_EFFECTS.md.

## IR 1.11: photo frames

Migration 0016 changes only project/compose version headers. BlockEffects adds authored matte/offset/gradient/inset/circle/browser/corners/cut/tape/leaf/stack frame IDs, secondary color, gradient angle, offset, rotation (−8…8°), caption (60 characters) and caption color. Existing fields/defaults remain compatible; frame padding now accepts 1–40 px. Shapes retain none/line frames and cannot carry captions/rotation. A circular frame requires a square image box. Renderers keep decorative layers and caption attached to the image; connector endpoints follow rotated boxes. Template extraction clears photo captions while retaining frame settings. See [PHOTO_FRAMES.md](PHOTO_FRAMES.md).

## IR 1.12: effective image prompts and shared design

Migration 0017 changes only previous project/compose headers. ImageGeneration optionally adds effective_prompt and palette_profile_sha256; canonical prompt stays unchanged for edit/stale/variant checks. New image tasks freeze palette_version/profile in their input and use the effective prompt in their validated graph. Legacy tasks retain the original graph/prompt contract. Design profiles remain typed snapshots in run artifacts and serialized generation metadata; authoritative text, image assets, geometry and fonts remain native IR. Scoped tools return one candidate IR slide, not executable scripts or HTML; application still requires ordinary revision-checked save. Visual v3 shared examples/media policies coexist with unchanged stored v1/v2 scenes. See DESIGN_SYSTEM_TOOLS.md.

## IR 1.13: native composition and semantic groups

Migration 0018 updates only existing project/compose version headers. Slide may
store `semantic_kind` and typed `CompositionSpec` version 2.0. Element optionally
stores `group_id` and a shape-only purpose: decoration, background_panel,
semantic_container or diagram_node. Text, geometry, UUID endpoints, assets,
effects and fonts remain native editable IR. Older 1.0–1.12 documents validate and
upgrade; existing scene/partial-run contracts are unchanged. Templates retain
the optional element metadata through their existing native block snapshots.
See [Composition Engine v2](COMPOSITION_ENGINE_V2.md).

## IR 1.14: adaptive native typography

Migration 0019 changes only project/compose version headers. Optional text-only
`text_style` version 2.0 stores a semantic role, dominant flag and validated exact
Unicode-code-point spans (source quote, physical weight, hex color). Shape-only
`container_style=panel|plain` changes painting while retaining group semantics.
Slides accept CompositionSpec 2.0 or opt-in AdaptiveCompositionSpec 2.1 with
extended visual emphasis and an exact emphasis quote. Native text/geometry/font
IDs remain authoritative. Global policies and embedded face manifests are
frozen in generation/run metadata. Old 1.0–1.13 documents and old workflows
remain valid. See [Adaptive typography](ADAPTIVE_TYPOGRAPHY_V2.md).

## Optional image-provider/alpha extension, IR 1.16

An edited presentation using image_media, a Qwen trace or the standard future
provider trace uses schema_version 1.16. Old documents remain readable and legacy
decks without these fields stay 1.15; no stored row/template is automatically
rewritten at startup. Existing SQL migration remains 0020 because these are
optional typed JSON fields. A current reader is required for new 1.16 content.

Image-only `image_media` version 1.0 stores kind (rectangular/full_bleed/supporting/
isolated_object/background), purpose, normalized asset SHA256, optional measured
AlphaAnalysis and explicit overlap policy. Alpha includes extrema/counts, actual
visible/solid pixel bounds, visible fraction and decoded-alpha SHA256. Geometry
checks read verified source pixels rather than trusting editable IR bounds.

Legacy SDXL image_generation remains valid. Qwen has a separate fixed-workflow
trace with provider/model IDs, canonical/effective prompt/compiler provenance,
exact Turbo sigmas, fixed eight steps/CFG1/Euler/CPU-VAE, source/variant/license
metadata and measured alpha. Future registered local adapters can use the bounded
passive image-provider.v1 trace with their own validated parameter snapshot.
None of these metadata fields can provide executable code or arbitrary graphs.

Original raster alpha remains in immutable PNG assets and all existing render/
export paths. Frames/shadows/rotation retain conservative geometry; explicit
background text overlap is a separate manual permission and contrast review.
