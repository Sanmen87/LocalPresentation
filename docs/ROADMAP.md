# Roadmap

## Future Architecture Compatibility

Архитектурное примечание к техническому заданию, добавлено 2026-12-06.
LocalPresentation в перспективе расширяется до универсальной локальной
AI-студии для презентаций, коммерческих предложений, аналитических отчётов
и маркетинговых документов.

При последующих изменениях учитывать будущую поддержку:

- Rich Design Engine;
- многослойных визуальных композиций;
- A4 Portrait и Landscape;
- произвольных размеров холста;
- потоковой многостраничной вёрстки;
- корпоративных брендбуков;
- редактируемых визуальных компонентов;
- универсальных дизайн-токенов.

Новые алгоритмы не должны быть привязаны исключительно к разрешению 1280×720
или пропорциям 16:9. Размеры и пропорции холста следует рассматривать как
параметры геометрии, отдельно от семантического содержания, художественного
оформления и алгоритма размещения элементов. По возможности сохранять это
разделение в новых контрактах и модулях; дизайн-токены не ограничивать
единственным форматом документа.

Это требование совместимости будущей архитектуры, а не разрешение реализовать
перечисленные возможности в текущем задании. Существующие ограничения,
legacy-контракты и поведение сохраняются; немедленный рефакторинг не требуется.
Назначение примечания — избегать новых архитектурных решений, затрудняющих
последующее расширение.

## Phases

- Phase 0: architecture, project skeleton, settings, migrations, containers, health, test harness.
- Phase 1: projects and brief editing, mock/LM Studio/Ollama generation, persistent three-stage pipeline, IR v1, HTML preview, content editor, HTML/JSON/PDF export, demo and restart recovery. LM Studio includes capability discovery and an internal vision adapter for Phase 2.
- Phase 2 (accepted): validated uploads, isolated extraction, passive raster/PDF/SVG/HTML/CSS/PPTX reference previews, reference gallery, portable typed templates/fonts, cached local vision, editable profiles and provenance. See PHASE2_ACCEPTANCE.md for checks and Office limitations.
- Phase 3 (working baseline accepted): local ComfyUI, installed-model discovery, bounded txt2img/img2img graphs, GPU telemetry/budgets/profiles, verified cache transitions, bounded OOM fallback, persistent tasks/resume and selective image proposals. Approved SDXL is installed/hash-verified and passed real Arc A770 browser acceptance. Advanced LoRA/ControlNet/IP-Adapter/inpaint/outpaint/upscale/model-family adapters remain follow-up work and have no inactive controls. See PHASE3_IMAGES.md.
- User-requested extensions (implemented): manual text/image editing, raster uploads, layers/undo, block/properties/fonts sidebar, project fonts with embedding, trash/restore/permanent deletion, 1–100 slides with batch checkpoints, LLM-designed templates from a description and image blocks storing LLM prompts. HTML/PDF support uploaded images/fonts and labelled empty frames. Actual image generation remains Phase 3.



- Phase 4 remaining: storyboard approval/reordering, full asset library, consultant chat, version restoration, dynamic layouts, Monaco and broader canvas editing.
- Phase 5: deterministic browser layout checks, vision QA, reports, targeted fixes.
- Phase 6: PptxGenJS native/raster/hybrid modes, safe ZIP import/export, stabilization and LAN authentication.

- Additional user-authorized work: reusable style library with portable font copies and immutable project snapshots; scoped block/slide LLM proposals with preview, explicit apply/discard and existing undo/redo. Full consultant chat and version restoration remain deferred.

Do not expose controls for unimplemented capabilities. Phase 2 and the bounded Phase 3 image baseline are accepted; broader adapters and subsequent phases need their own implementation and checks.
