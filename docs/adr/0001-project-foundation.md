# ADR 0001 — Retain the local IR application for editor expansion

Date: 2026-12-03. Status: accepted for the user-authorized trash, sidebar/block editing and font upload change.

Context: the application already persists user projects and supports LM Studio, generation checkpoints, manual text/image editing and offline HTML/PDF. The user supplied open-source candidates and requested evaluation before replacing the foundation.

Options considered: (1) fork Presenton, (2) reuse its frontend/editor with our backend, (3) retain this app and integrate focused open-source primitives. See [audit](../research/OPEN_SOURCE_AUDIT.md), [editor](../research/EDITOR_COMPARISON.md), [export](../research/EXPORT_ENGINE_COMPARISON.md), [licenses](../research/LICENSE_MATRIX.md).

Decision: option 3 for this request. Preserve the Presentation IR and SQLite authority, upgrade saved documents without changing IDs/content, add reversible project deletion, a contextual block/properties/fonts sidebar, and project-owned embedded font assets. Reuse Radix and FontTools libraries directly. Do not copy AGPL source or introduce a second document model.

Consequences: no native PPTX editing/import is claimed. Presets remain editable primitives within the current 30-element limit. Uploaded font files and trash consume local storage; trash can be restored. A future foundation replacement needs runtime POCs, data migration, license path review and measured export fidelity before acceptance. Current authorization does not require that larger rewrite.
