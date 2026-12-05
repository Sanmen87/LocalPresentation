# Editor comparison

| Candidate | Integration consequence | Current decision |
|---|---|---|
| Presenton | React editor, coupled document/font/export contracts | Learn sidebar and font UX; do not transplant subsystem |
| PPTist | Vue and a different slide model; AGPL-3.0 | UX reference only; no source copying |
| OpenSlides | HTML/reveal editor with injected editing and versioning | HTML-only workflow; would require IR round-trip adapter |
| Eigenpal | React OOXML editor, path-specific license exceptions | Future isolated PPTX POC; verify exact module licenses |
| Casual Slides | PPTX/Univer document and worker stack | Future import/export comparison |
| GrapesJS core | Extensible HTML component/block model | Possible template editor; not an IR editor without adapter |
| Konva / React Konva | Canvas scene graph and transformations | Useful for future complex selection; current DOM canvas preserves shared HTML rendering |
| Current editor + Radix Tabs | Existing IR, images, drag/resize, undo and PDF | Extend for the bounded request |

Evidence and commit pins: [audit](OPEN_SOURCE_AUDIT.md). Gamma is a UX reference for an add-content sidebar and contextual text controls, not source code to reuse: [official content help](https://help.gamma.app/en/articles/11016385-where-do-i-start-when-adding-content-in-gamma), [official text help](https://help.gamma.app/en/articles/11028318-how-do-i-add-edit-and-style-text-in-gamma).
