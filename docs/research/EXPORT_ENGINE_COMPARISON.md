# Export engine comparison

| Engine | Strength / cost | Verification |
|---|---|---|
| Current Jinja + Chromium | Same validated geometry as preview; self-contained HTML and PDF; no editable PPTX | Existing export tests; extend for fonts |
| Presenton export service | Export orchestration with larger document dependencies | Source review only |
| PPTist useExport | Editor-specific slide conversion | Source review only; AGPL code excluded |
| SlideForge PPTX service | Typed layout to PPTX approach | Source review only |
| ppt-maker slide_renderer.py | Python PowerPoint assembly beside Ollama/ComfyUI | Source review only |
| Casual PPTX exporter | Native document round-trip concerns | Source review only |
| Eigenpal modules | OOXML-centric API; some paths have extra licensing conditions | Source review only |

Do not advertise PPTX fidelity based on source review. Keep current HTML/PDF for this request, embed uploaded fonts as data, and await browser font loading before rendering. PPTX needs a separately measured round-trip corpus. [Sources](OPEN_SOURCE_AUDIT.md).
