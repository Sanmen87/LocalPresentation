# Shared design profile and bounded slide tools

## Active design, not a repeated style description

`DesignProfile` is derived from the applied template tokens and current IR colors/font choices. It contains semantic color roles, a local heading/body font pair, typography levels, scale, spacing, radius and image art direction. Semantic planning receives this exact profile. Version 3 composition uses its typography/colors and keeps every approved title/bullet verbatim. Existing custom fonts remain project-owned assets.

New semantic runs record `visual_version=3` and a persisted design-profile snapshot. Old v1/v2 runs retain their own schemas/composition contracts. Visual checkpoints resume at the next missing slide; hybrid composition checkpoints completed slide IR separately. Migration **0017 / IR 1.12** changes previous project/compose version headers only; template snapshots and image job inputs/results are not rewritten.

## Independent media decisions

An image can accompany text, cards, comparison, process or callout. `image_policy` and `slide_image_policies` select `auto`, `required` or `off`. Global disabled images/off wins over overrides. Policies are available under semantic design in the design step. Required means a visible placeholder and generation prompt, not automatic raster generation. ComfyUI generation remains a separate explicit action.

Authored hybrid layouts place media right/left or below content. Current text strings, existing image assets/prompts, uploaded text fonts and diagram connections are preserved. Plain text flows are measured with the actual local fonts; dense layouts try a wider bottom-image arrangement. Content is never silently cut to make an image fit.

V3 cards/comparisons support `shared_bullet_indices` for examples or qualifications applying to the whole comparison. If a valid grouping omits approved bullets, the server retains them in this shared block and records `coverage_repaired`; the report calls out the affected slide for review. Out-of-range/duplicate indices and empty groups remain errors. No new facts or source text are inferred by this repair.

## Palette-aware local images

The image dialog exposes **Согласовать с шаблоном / Match presentation style** and **Только мой промпт / Use my prompt only**. A new task snapshots the active presentation/slide palette (including unsaved IR supplied with the revision). Natural object/skin/plant colors are retained; art direction applies to surroundings, lighting, saturation and accessories. The canonical prompt remains unchanged. `ImageGeneration.effective_prompt` records the actual generator input and `palette_profile_sha256` identifies its palette snapshot. The actual Comfy graph uses that effective prompt. Seeds, variants, partial checkpoints and resume retain the same snapshot.

Old image tasks without `palette_version=1` execute their original prompt contract. Prompt generation also receives the current design profile; the full presentation is excluded from provider messages. No raw HTML/CSS/workflows, remote providers, fonts or new model downloads are introduced.

## Draft-only tool mode

Whole-slide editing defaults in the UI to **Компоновка и изображения — сохранить текст**. The content-rewrite mode remains available, and old API requests default to `method=rewrite`. `method=tools` supports the whole selected slide and exposes only these authored operations:

- `get_slide`: scoped handles, exact current text, compact presentation context and design profile.
- `add_image_block`: one new prompt-only image, with an app-assigned ID.
- `set_layout`: authored media/text geometry, measured text flow and preserved image/text ownership.
- `set_photo_frame`: one known image handle and a typed frame preset.
- `render_preview`: measured overflow, solid-surface contrast/overlap report and an actual bounded rendered image for LM Studio vision.
- `finish_proposal`: only after a changed draft was rendered and the preview/feedback delivered in a preceding turn, with no measured overflow or text/image overlap.

LM Studio uses native tool calls; Ollama receives the same bounded tool definitions. MOCK uses a labelled deterministic demo script. At most seven turns/fourteen calls run within the ordinary inference timeout and shared GPU lease. Unknown tools/handles/arguments produce actionable tool errors; the allowlist executes no model code or shell commands. Every operation must preserve all current text strings and existing image/font ownership. Tool results never save SQLite or overwrite the presentation. Ordinary revision-checked preview/apply/undo/save still controls acceptance; cancellation discards the private draft. External MCP publication is not part of this implementation.

## Validation and practical limits

Checks include IR geometry/ownership, measured text overflow, conservative text/image box intersections and contrast against underlying solid surfaces (4.5:1 normal text, 3:1 large text). Gradient/photo backgrounds still need rendered visual review; these checks do not certify every pixel or guarantee aesthetic quality. Vision review in the generation pipeline remains an editable report; the bounded tool loop can act on its own actual preview/feedback. An overly dense slide may require an explicit different media policy/layout rather than smaller unreadable text.

Acceptance scripts: `scripts/smoke-design-tools.py` targets the isolated MOCK app and checks policy UI, hybrid slots, tools preview/apply/undo/reload, effective prompt metadata, PDF and 390px. `scripts/check-design-tools-pilot.py --run --source-project UUID` creates a resumable five-slide copy of the chosen source and verifies real local semantic design, tool editing, palette-conditioned SDXL and PDF. Its `--cleanup` option removes only the owned completed pilot. Actual acceptance results are recorded in IMPLEMENTATION_STATUS.md.
