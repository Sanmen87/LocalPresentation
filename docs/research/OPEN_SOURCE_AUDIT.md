# Open-source audit — 2026-12-03

Static source review, pinned to the commits below. Repository metadata, manifests, license files and selected implementation files were read through the connected GitHub API. External applications were not installed or benchmarked. Star counts and README claims are not evidence of runtime compatibility.

| Repository | Examined commit | License observed |
|---|---|---|
| [presenton/presenton](https://github.com/presenton/presenton/tree/53ffcb777719ca173d0be69d07e8d202305a2a11) | `53ffcb777719ca173d0be69d07e8d202305a2a11` | Apache-2.0 |
| [pipipi-pikachu/PPTist](https://github.com/pipipi-pikachu/PPTist/tree/f3b57809f553d80782357639e292a475fe71a9ca) | `f3b57809f553d80782357639e292a475fe71a9ca` | AGPL-3.0 |
| [YuxiangChai/OpenSlides](https://github.com/YuxiangChai/OpenSlides/tree/a71d3c02e17c8f9021191deeb9ed0bc030883684) | `a71d3c02e17c8f9021191deeb9ed0bc030883684` | MIT |
| [eigenpal/pptx-editor](https://github.com/eigenpal/pptx-editor/tree/fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0) | `fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0` | Apache-2.0 + path-specific exceptions |
| [prayush-gupta/ppt-maker](https://github.com/prayush-gupta/ppt-maker/tree/dfaf9a398bcaf69ac6af19c5c0ba474809fab539) | `dfaf9a398bcaf69ac6af19c5c0ba474809fab539` | MIT |
| [adhikareeprayush/slide-forge](https://github.com/adhikareeprayush/slide-forge/tree/a64436a31d9ed49f1915a8808eefa8da1f80aecb) | `a64436a31d9ed49f1915a8808eefa8da1f80aecb` | MIT |
| [CasualOffice/slides](https://github.com/CasualOffice/slides/tree/2762698ebbc2e2986ef2103798bdd21187182de2) | `2762698ebbc2e2986ef2103798bdd21187182de2` | Apache-2.0 |
| [GrapesJS/grapesjs](https://github.com/GrapesJS/grapesjs/tree/b2c8cadfd87d22e06a51f62493dc7e68a0707db6) | `b2c8cadfd87d22e06a51f62493dc7e68a0707db6` | BSD-3-Clause |
| [konvajs/konva](https://github.com/konvajs/konva/tree/41a62c89bee4ba421aee80fc6be729c24d092d43) | `41a62c89bee4ba421aee80fc6be729c24d092d43` | MIT |
| [konvajs/react-konva](https://github.com/konvajs/react-konva/tree/be9feb46cacfdff6c4c3bb0277b222448c7c94f7) | `be9feb46cacfdff6c4c3bb0277b222448c7c94f7` | MIT |

## Decision

Retain the existing local React/FastAPI/SQLite application for the requested trash, block sidebar and font management. A full Presenton fork remains a credible separate option for a future PPTX-focused product; it is not necessary to deliver these changes. Our saved IR, resumable jobs, LM Studio configuration and offline HTML/PDF export must remain compatible.

Use a typed block catalog compatible with the current IR and a project-scoped font store. Use maintained open-source primitives (Radix Tabs, FontTools), rather than extracting a second editor's state model. No application source from the examined repositories is copied in this change.

## Source evidence

### presenton/presenton

- [LICENSE](https://github.com/presenton/presenton/blob/53ffcb777719ca173d0be69d07e8d202305a2a11/LICENSE)
- [servers/nextjs/package.json](https://github.com/presenton/presenton/blob/53ffcb777719ca173d0be69d07e8d202305a2a11/servers/nextjs/package.json)
- [servers/fastapi/pyproject.toml](https://github.com/presenton/presenton/blob/53ffcb777719ca173d0be69d07e8d202305a2a11/servers/fastapi/pyproject.toml)
- [servers/fastapi/api/v1/ppt/endpoints/fonts.py](https://github.com/presenton/presenton/blob/53ffcb777719ca173d0be69d07e8d202305a2a11/servers/fastapi/api/v1/ppt/endpoints/fonts.py)
- [servers/nextjs/components/slide-editor/types.ts](https://github.com/presenton/presenton/blob/53ffcb777719ca173d0be69d07e8d202305a2a11/servers/nextjs/components/slide-editor/types.ts)
- [servers/nextjs/components/slide-editor/text/TextToolbar.tsx](https://github.com/presenton/presenton/blob/53ffcb777719ca173d0be69d07e8d202305a2a11/servers/nextjs/components/slide-editor/text/TextToolbar.tsx)
- [servers/nextjs/components/slide-editor/surface/fontLoading.ts](https://github.com/presenton/presenton/blob/53ffcb777719ca173d0be69d07e8d202305a2a11/servers/nextjs/components/slide-editor/surface/fontLoading.ts)
- [servers/fastapi/services/export_task_service.py](https://github.com/presenton/presenton/blob/53ffcb777719ca173d0be69d07e8d202305a2a11/servers/fastapi/services/export_task_service.py)

### pipipi-pikachu/PPTist

- [LICENSE](https://github.com/pipipi-pikachu/PPTist/blob/f3b57809f553d80782357639e292a475fe71a9ca/LICENSE)
- [package.json](https://github.com/pipipi-pikachu/PPTist/blob/f3b57809f553d80782357639e292a475fe71a9ca/package.json)
- [src/types/slides.ts](https://github.com/pipipi-pikachu/PPTist/blob/f3b57809f553d80782357639e292a475fe71a9ca/src/types/slides.ts)
- [src/store/snapshot.ts](https://github.com/pipipi-pikachu/PPTist/blob/f3b57809f553d80782357639e292a475fe71a9ca/src/store/snapshot.ts)
- [src/utils/font.ts](https://github.com/pipipi-pikachu/PPTist/blob/f3b57809f553d80782357639e292a475fe71a9ca/src/utils/font.ts)
- [src/hooks/useExport.ts](https://github.com/pipipi-pikachu/PPTist/blob/f3b57809f553d80782357639e292a475fe71a9ca/src/hooks/useExport.ts)

### YuxiangChai/OpenSlides

- [LICENSE](https://github.com/YuxiangChai/OpenSlides/blob/a71d3c02e17c8f9021191deeb9ed0bc030883684/LICENSE)
- [package.json](https://github.com/YuxiangChai/OpenSlides/blob/a71d3c02e17c8f9021191deeb9ed0bc030883684/package.json)
- [src/types/index.ts](https://github.com/YuxiangChai/OpenSlides/blob/a71d3c02e17c8f9021191deeb9ed0bc030883684/src/types/index.ts)
- [src/lib/injectInlineEditor.ts](https://github.com/YuxiangChai/OpenSlides/blob/a71d3c02e17c8f9021191deeb9ed0bc030883684/src/lib/injectInlineEditor.ts)
- [src/lib/versionControl.ts](https://github.com/YuxiangChai/OpenSlides/blob/a71d3c02e17c8f9021191deeb9ed0bc030883684/src/lib/versionControl.ts)
- [server/server.js](https://github.com/YuxiangChai/OpenSlides/blob/a71d3c02e17c8f9021191deeb9ed0bc030883684/server/server.js)

### eigenpal/pptx-editor

- [LICENSE](https://github.com/eigenpal/pptx-editor/blob/fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0/LICENSE)
- [packages/core/LICENSE](https://github.com/eigenpal/pptx-editor/blob/fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0/packages/core/LICENSE)
- [packages/react/LICENSE](https://github.com/eigenpal/pptx-editor/blob/fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0/packages/react/LICENSE)
- [packages/react/package.json](https://github.com/eigenpal/pptx-editor/blob/fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0/packages/react/package.json)
- [packages/core/src/contracts/editor-fonts.ts](https://github.com/eigenpal/pptx-editor/blob/fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0/packages/core/src/contracts/editor-fonts.ts)
- [docs/site/content/customization/fonts.mdx](https://github.com/eigenpal/pptx-editor/blob/fe0d1b37d08c81ed8e21903b315b7fb9f6c66fc0/docs/site/content/customization/fonts.mdx)

### prayush-gupta/ppt-maker

- [LICENSE](https://github.com/prayush-gupta/ppt-maker/blob/dfaf9a398bcaf69ac6af19c5c0ba474809fab539/LICENSE)
- [requirements.txt](https://github.com/prayush-gupta/ppt-maker/blob/dfaf9a398bcaf69ac6af19c5c0ba474809fab539/requirements.txt)
- [image_generation.py](https://github.com/prayush-gupta/ppt-maker/blob/dfaf9a398bcaf69ac6af19c5c0ba474809fab539/image_generation.py)
- [llm_helpers.py](https://github.com/prayush-gupta/ppt-maker/blob/dfaf9a398bcaf69ac6af19c5c0ba474809fab539/llm_helpers.py)
- [slide_renderer.py](https://github.com/prayush-gupta/ppt-maker/blob/dfaf9a398bcaf69ac6af19c5c0ba474809fab539/slide_renderer.py)

### adhikareeprayush/slide-forge

- [LICENSE](https://github.com/adhikareeprayush/slide-forge/blob/a64436a31d9ed49f1915a8808eefa8da1f80aecb/LICENSE)
- [apps/api/package.json](https://github.com/adhikareeprayush/slide-forge/blob/a64436a31d9ed49f1915a8808eefa8da1f80aecb/apps/api/package.json)
- [apps/web/lib/editor-store.ts](https://github.com/adhikareeprayush/slide-forge/blob/a64436a31d9ed49f1915a8808eefa8da1f80aecb/apps/web/lib/editor-store.ts)
- [packages/slide-schema/src/layout.ts](https://github.com/adhikareeprayush/slide-forge/blob/a64436a31d9ed49f1915a8808eefa8da1f80aecb/packages/slide-schema/src/layout.ts)
- [layouts/two-column/slide.config.ts](https://github.com/adhikareeprayush/slide-forge/blob/a64436a31d9ed49f1915a8808eefa8da1f80aecb/layouts/two-column/slide.config.ts)
- [apps/api/src/services/export/pptx.ts](https://github.com/adhikareeprayush/slide-forge/blob/a64436a31d9ed49f1915a8808eefa8da1f80aecb/apps/api/src/services/export/pptx.ts)

### CasualOffice/slides

- [LICENSE](https://github.com/CasualOffice/slides/blob/2762698ebbc2e2986ef2103798bdd21187182de2/LICENSE)
- [apps/web/package.json](https://github.com/CasualOffice/slides/blob/2762698ebbc2e2986ef2103798bdd21187182de2/apps/web/package.json)
- [apps/web/src/pptx/fonts-loader.ts](https://github.com/CasualOffice/slides/blob/2762698ebbc2e2986ef2103798bdd21187182de2/apps/web/src/pptx/fonts-loader.ts)
- [apps/web/src/pptx/pptx-export.ts](https://github.com/CasualOffice/slides/blob/2762698ebbc2e2986ef2103798bdd21187182de2/apps/web/src/pptx/pptx-export.ts)
- [apps/web/src/shell/toolbar/FontFamilyPicker.tsx](https://github.com/CasualOffice/slides/blob/2762698ebbc2e2986ef2103798bdd21187182de2/apps/web/src/shell/toolbar/FontFamilyPicker.tsx)

### GrapesJS/grapesjs

- [LICENSE](https://github.com/GrapesJS/grapesjs/blob/b2c8cadfd87d22e06a51f62493dc7e68a0707db6/LICENSE)
- [packages/core/LICENSE](https://github.com/GrapesJS/grapesjs/blob/b2c8cadfd87d22e06a51f62493dc7e68a0707db6/packages/core/LICENSE)
- [packages/core/package.json](https://github.com/GrapesJS/grapesjs/blob/b2c8cadfd87d22e06a51f62493dc7e68a0707db6/packages/core/package.json)
- [packages/core/src/block_manager/index.ts](https://github.com/GrapesJS/grapesjs/blob/b2c8cadfd87d22e06a51f62493dc7e68a0707db6/packages/core/src/block_manager/index.ts)
- [packages/core/src/block_manager/model/Block.ts](https://github.com/GrapesJS/grapesjs/blob/b2c8cadfd87d22e06a51f62493dc7e68a0707db6/packages/core/src/block_manager/model/Block.ts)

### konvajs/konva

- [LICENSE](https://github.com/konvajs/konva/blob/41a62c89bee4ba421aee80fc6be729c24d092d43/LICENSE)
- [package.json](https://github.com/konvajs/konva/blob/41a62c89bee4ba421aee80fc6be729c24d092d43/package.json)
- [src/shapes/Transformer.ts](https://github.com/konvajs/konva/blob/41a62c89bee4ba421aee80fc6be729c24d092d43/src/shapes/Transformer.ts)

### konvajs/react-konva

- [LICENSE](https://github.com/konvajs/react-konva/blob/be9feb46cacfdff6c4c3bb0277b222448c7c94f7/LICENSE)
- [package.json](https://github.com/konvajs/react-konva/blob/be9feb46cacfdff6c4c3bb0277b222448c7c94f7/package.json)
- [src/ReactKonvaHostConfig.ts](https://github.com/konvajs/react-konva/blob/be9feb46cacfdff6c4c3bb0277b222448c7c94f7/src/ReactKonvaHostConfig.ts)
