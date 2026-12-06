# Saved project images and semantic prompt proposals

Select an image block, then **Выбрать готовое изображение**. The project library
contains uploaded rasters and all saved generated variants, including images not
yet applied and committed partial results. It works without a connected generator.
Search by source slide title, filename or original prompt; choose a thumbnail to
preview it on the current slide, then explicitly insert. Size, position, frame,
focal point, alt text and current block prompt survive. Original generation/AI
provenance follows the selected image where available. Unknown uploaded sources
clear obsolete provenance. Normal save/revision guards and undo/redo apply.

`GET /api/projects/{id}/assets/images` is read-only and project-scoped, bounded to
128 immutable assets. Optional `source` includes the originating task/slide/block,
prompt, generation metadata and MOCK label. It is not limited to the thirty most
recent jobs. A failed/interrupted job does not hide an already committed variant.

Direct application from the original generation dialog now compares the target
snapshot rather than requiring the entire project's old revision. Saving another
slide no longer invalidates unchanged targets. Changed prompts/assets/geometry
still reject implicit application. Explicit library insertion captures the current
target/revision on opening; a target change requires reopening. Legacy absent
`icon_badge` and its migrated `false` default compare equally.

Manual LLM prompt proposals use `image-prompt.v2.txt`. `previous_prompt` is optional
historical data; `instruction` is a new user request. The editor's optional
**Задача для картинки** supplies that request, rather than automatically treating
an earlier generated description as an instruction. Rules prioritize the slide's
claim, concrete objects/actions/relationships and domain relevance over decorative
gears, buildings and server rooms. Exact labels/code/flowcharts belong in native
editable slide elements. Existing automatic/resumable visual contracts remain
unchanged; stronger instructions are not proof that generated pixels improved.

## Verification

The contract-interaction project exposed two distinct problems: four actual SDXL
batches (16 images) used generic UI/shields/gears/interiors, and saving its first
applied image advanced revision 5 to 6, invalidating other pending images. Legacy
default-field differences and a changed frame compounded the guard failure.
The original project was inspected read-only. Tests use an owned disposable copy
and explicitly recorded-response browser fixtures; no new diffusion is implied.
See IMPLEMENTATION_STATUS.md for final checks and measured prompt proposals.
