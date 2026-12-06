# Kimi Design Review v1 — сравнительный отчёт

Следующая acceptance/integrация версия: [KIMI_DESIGN_V1_1_INTEGRATION.md](KIMI_DESIGN_V1_1_INTEGRATION.md). Ниже сохранён исторический v1 результат без перезаписи его измерений.

## 1. Итог и независимая оценка

Эксперимент реализован, а не остановлен на рекомендациях. Выбран отдельный `kimi-editorial-v1`: deterministic editorial geometry + существующие Chromium measurements + прежние hard gates + компонентный soft quality report. Production остаётся на `legacy`; без явного флага новый код не входит в workflow.

Независимая оценка исходной архитектуры: сильная защита содержания/IR/ресурсов сочетается со слабым пространственным синтезом. Четырнадцать family names часто компилируются в одинаковые полосы; scoring поощряет preset, occupancy и близость к заранее заданному размеру. Глобальное намерение может перезаписывать локальную иерархию, а post-QA vision не участвует в выборе. Подробные доказательства с файлами/функциями и визуальными эффектами: [KIMI_DESIGN_AUDIT.md](KIMI_DESIGN_AUDIT.md).

Получено заметное улучшение на сохранённых paired fixtures, особенно для коротких тезисов, обложек, открытых сравнений и масштаба нативных схем. **Качество Gamma не объявляется**: оригинальный PDF был недоступен, референсы ограничены шестью PNG, а собственные слайды всё ещё более restrained и менее разнообразны.

## 2. Причины исходного низкого визуального качества

Основные причины по фактическому коду:

- `composition_layouts.arrange` и `typography_layout.prepare` повторно навязывают фиксированные title/content/process области;
- `composition.candidate_specs` варьирует токены, но не всегда создаёт принципиально разные focal structures;
- `director_layout.prepare_spec` перезаписывает emphasis/density глобальным intent;
- `visual_grammar.augment/Compiler.adapt` создаёт и оставляет icons около 26–28 px;
- `composition_qa.assess` имеет occupied target 42% и повторно использует utilization в score;
- `typography_scoring.score` поощряет preferred font size и 50% card fill, а `balance` означает лишь равенство высот panels;
- art/director preference влияют на score без доказательства визуального качества;
- renderer использует одинаковый title tracking и `overflow-wrap:anywhere`, без оптического wrapping;
- deck rhythm локален и не видит визуальный ритм всей последовательности.

Сохранены сильные механизмы: approved text, stable IDs, semantic groups/connectors, physical fonts, asset provenance, alpha masks, browser probes, hard checks, checkpoints/resume, native editing/export и GPU ownership.

## 3. Альтернативы и выбор

### A. Расширить текущие families/weights

Минимальный diff, но fixed bands и preset-biased ranking сохраняются. Отклонено как косметическое изменение основного bottleneck.

### B. Отдельный measured editorial composer — выбрано

Content-aware стратегии используют фактические groups/chars/media/position. Геометрия и типографика вычисляются программно, Gemma не вызывается. До шести кандидатов, одна browser session и две measurement rounds на слайд. Решения остаются нативными и сравниваются с production.

### C. Свободные координаты от Gemma

Потенциально гибче, но медленнее и менее стабильно для локальной 12B; усложняет resume и проверку. Не требуется для доказанного улучшения и не реализовано.

## 4. Реализация

- `backend/app/experimental_layout.py`: стратегии, adaptive geometry, role assignment, measured adapt, peer parity, media slots, native icons and singleton grouping.
- `backend/app/experimental_quality.py`: hierarchy, focal scale, optical mass center, grouping, line length, alignment, density appropriateness, media integration, restraint, deck adjacency and Pareto flags.
- `backend/app/experimental_engine.py`: bounded candidate execution, existing hard gates, input hashes, safe fallback and whole-deck replay.
- `backend/app/renderers/engine.py`: optional internal `fixed_group_widths`; старое поведение без флага не меняется.
- `backend/app/schemas.py`: `experimental_design=legacy|kimi-editorial-v1` в Brief/DesignSelection.
- `backend/app/pipeline.py`: dependency validation и checkpointed `experimental_design` перед QA, после финального media compose.
- `backend/app/main.py`: `experimental_design_report` в visual report.
- `backend/tests/test_experimental_design.py`: native integrity, measured short statement/process/comparison/dense/metric/media cases, PDF, feature dependency, interruption/resume/report.
- `scripts/check-kimi-design.py`: offline paired benchmark without DB/LLM/GPU/network.
- `examples/design-selection.schema.json`: текущий typed contract.
- `docs/KIMI_EXPERIMENTAL_COMPOSITION.md`, `docs/API.md`, `docs/ARCHITECTURE.md`, `AGENTS.md`, `docs/IMPLEMENTATION_STATUS.md`: реализация и ограничения.
- `docs/research/KIMI_DESIGN_AUDIT.md` и этот отчёт.

Frontend source не изменялся; research flag доступен через API, без нефункционального UI control.

## 5. Воспроизводимый benchmark

Исходный код: `150294c0488a5572b6b6f4740f903535546a7cb3`. Все baseline перерендерены тем же renderer/Chromium, что и candidate, из owned archived IR. Старые PDF не подменяют paired baseline.

| Кейс | Слайды | Кандидаты | Содержание/медиа/палитра/шрифты |
| --- | ---: | ---: | --- |
| educational | 7 | 14 | одинаковые |
| technical | 7 | 14 | одинаковые |
| corporate | 7 | 14 | одинаковые |
| media / Phase 4.5.2 | 12 | 32 | одинаковые, включая six existing rasters/one alpha object |
| artistic | 7 | 14 | содержание одинаковое; намеренно marketing/warm palette/Trebuchet Bold/Arial |
| heldout backup verification | 5 | 10 | одинаковые; тема не использовалась в правилах движка |
| **Итого** | **45** | **98** | individual + whole-deck visual review |

Для технического архива два отсутствующих font files восстановлены по точным SHA256 из другого owned QA archive; восстановление записано в performance report. Для media физические Trebuchet/Arial также восстановлены по pinned SHA256. Новые шрифты не скачивались.

В каждом case сохранены:

- `baseline.pdf`, `kimi-candidate.pdf`;
- `baseline-contact-sheet.png`, `candidate-contact-sheet.png`;
- `baseline-individual-slide-renders/`, `individual-slide-renders/`;
- `baseline-ir.json`, `candidate-ir.json`;
- `layout-decisions.json`, `quality-report.json`, `performance-report.json`;
- archived source/storyboard/scenes/fonts/assets с проверкой hashes.

Evidence: `test-results/kimi-design-review-v1/` (ignored, не включён в commit).

## 6. Визуальные результаты до/после

Все 45 финальных слайдов просмотрены индивидуально; каждая колода также просмотрена как contact sheet. Отметки сохранены в каждом `quality-report.json`.

- **Обложки:** title и subtitle образуют один optically centered блок вместо верхнего title и удалённой нижней строки. Corporate/technical covers получают крупную двухстрочную типографику без лишней card.
- **Короткие тезисы:** educational slide 2 и Phase 4.5.2 slide 7 превращаются в крупный акцент с 72px semantic icon, а не 32px строку с 26px glyph.
- **Смысловые группы:** open comparisons/groups используют равную ширину, baseline и font parity. Скрытые borders прежних generated semantic panels убираются в open strategies.
- **Процессы:** вертикальные/горизонтальные кандидаты занимают существенную область, nodes и связи сохраняются. Это улучшение масштаба, но не идеальная timeline geometry.
- **Медиа:** hero получает full-height 584px slot; supporting images находятся в одном маршруте с peer text. Alpha/object IDs, pixels, focal/effects and prompts сохранены.
- **Плотный текст:** wide prose сохраняет длину строки и нативный body без narrow side heading.
- **Свободный художественный эксперимент:** тёплая светлая палитра и фактические Trebuchet/Arial дают отдельный coherent editorial result при verbatim content.
- **Held-out:** backup-verification story сохраняет весь текст, усиливает cover/statements и не требует topic-specific branch.

Средний максимальный body size (не универсальная метрика качества):

| Кейс | Baseline, px | Candidate, px |
| --- | ---: | ---: |
| educational | 32.6 | 49.0 |
| technical | 34.0 | 41.1 |
| corporate | 44.1 | 48.3 |
| media | 34.2 | 40.7 |
| artistic | 32.6 | 51.0 |
| heldout | 41.8 | 54.0 |

Максимальный semantic icon в каждой серии увеличился до 72px (media baseline уже имел 36px process icons). Numeric `30` после визуально обнаруженного regress восстановлено до metric 96px.

## 7. Две итерации по визуальному анализу

### Итерация 1

Первый просмотр выявил чрезмерный разрыв title/singleton callout и карточный вид даже у `open` candidates. Исправлены measured vertical grouping, singleton content extents, standalone icon spacing и generated semantic borders. Исправления проверены повторным полным benchmark, а не только unit tests.

### Итерация 2

При индивидуальном просмотре corporate metric обнаружено уменьшение `30`: generic statement role заменила metric. Восстановлена существующая/точно наблюдаемая numeric role, добавлен measured test. Финальный slide снова использует 96px. Дальнейшие вкусовые изменения не вносились.

Технические ошибки до этих двух design iterations (icon collision, shared/loose overlap, group escape) зафиксированы в ходе разработки и закрыты focused tests; они не присутствуют в финальных renders.

## 8. Технические проверки

- Focused experimental backend: **8 passed**; реальные Chromium probes, PDF, feature validation и owned interruption/resume.
- Offline benchmark: **45/45 slides**, **0 text/caption overflow**, **0 fallback**, **0 candidate design-check overlap/contrast issues** в шести final reports.
- Text, IDs, groups, connectors and images прошли programmatic integrity assertions во всех cases; non-artistic fonts/theme совпадают.
- Typed schemas: **27 current schemas** проверены `scripts/export-schemas.py --check`.
- Python compileall: успешно.
- Полный backend: **372 passed, 2 warnings in 373.45s**. Warnings — существующие Starlette TestClient и pypdf `add_js` deprecations.
- Frontend: **61 passed / 23 files in 8.65s**; `tsc -b && vite build` успешно за 2.54s. Существующее bundle warning >500 kB не является новым regression.
- `npm ci` по существующему lockfile: 196 packages, 0 vulnerabilities. Offline cache был неполон; обычный package-registry install не добавлял зависимостей и не скачивал модели/шрифты.
- Общий `scripts/smoke.py` против production app не запускался, чтобы не использовать чужой backend/БД. End-to-end сценарий проверен в isolated MockProvider TestClient (approved storyboard → design → interrupt/resume → reload/report) и реальными PDF/PNG exports на deliverable code.

Base Git commit не содержит четыре локальных `backend/app/migrations/data/*.json`, необходимых старым миграциям. Для тестов они скопированы без изменений из существующей локальной установки в ignored worktree files; unrelated fix не включён в diff. Свежему clone нужно отдельно восстановить tracking этих authored data files.

Не выполнялся новый real Gemma run: benchmark намеренно использует frozen semantic choices, а API orchestration проверен через явно marked MockProvider. Не выполнялись GPU/image generation, облачные AI-вызовы или model downloads. Vision review не выдаётся за доказательство качества.

## 9. Производительность

Измерения на существующей Windows/CPU/Chromium инфраструктуре, без GPU:

| Кейс | Engine, s | Engine CPU, s | Оба render/export, s | Всего case, s |
| --- | ---: | ---: | ---: | ---: |
| educational | 3.005 | 0.297 | 2.136 | 5.395 |
| technical | 2.976 | 0.281 | 1.940 | 5.168 |
| corporate | 2.998 | 0.281 | 2.014 | 5.286 |
| media | 6.860 | 0.906 | 4.136 | 11.543 |
| artistic | 3.497 | 0.266 | 2.074 | 5.849 |
| heldout | 2.152 | 0.125 | 1.615 | 3.959 |
| **Сумма** | **21.488** | **2.156** | **13.914** | **37.199** |

Среднее engine time 0.478s/слайд при двух candidates на большинстве слайдов; media имеет 32 candidates на 12 слайдов. Browser measurements доминируют над Python CPU. Это локальные измерения конкретного прогона, не гарантированный SLA. Host RAM samples сохранены в per-case reports; GPU peak не измерялся, потому что GPU не использовался.

## 10. Где эксперимент хуже или не улучшает baseline

1. **Media slide 12 (closing):** body уменьшился с 55 до 47px и разбит на четыре строки; исходный closing имел сильнее крупный текст, хотя candidate сохраняет balanced hero split.
2. **Media slide 11:** image frame area уменьшилась примерно с 19.5% до 14.8% холста. Для более media-led намерения это хуже; candidate выбрал supporting role.
3. **Educational/artistic slide 2:** title 80→48px, потому что акцент перенесён на ответ. Если замысел требует доминировать именно вопросу, текущий statement selection хуже title-first baseline.
4. **Closing slides без медиа:** title 60→48px у educational closing; body стал сильнее, но title-led closing может быть предпочтительнее. Финалы всё ещё restrained, не «самостоятельные художественные произведения» на уровне лучших референсов.
5. **Vertical processes:** connector arrows находятся на центральной оси node shapes и визуально оторваны от left labels. Масштаб лучше, но связность рисунка требует следующей итерации за пределами лимита.
6. **Повторяемость:** check/target/document motifs остаются заметными; увеличение иконки не решает однообразие. Covers без изображений используют близкие open strategies.
7. **Качество самих изображений:** не изменилось и местами остаётся generic; композиция не делает семантически слабый raster хорошим.
8. **Художественная сложность:** нет нового decorative language, сложных editorial crops, balanced text wrapping или настоящего background-image solver. Это осознанный ограниченный эксперимент.

## 11. Рекомендации по интеграции

1. Не делать безусловной заменой. Оставить API flag и paired preview; добавить UI только после отдельного acceptance.
2. Сначала перенести сильные независимые идеи: content-aware statement/cover grouping, larger semantic icons, metric preservation, open treatment without stale borders, component report.
3. Исправить vertical connector geometry до production acceptance: authored timeline spine/endpoint policy внутри существующего native IR, без изменения approved groups.
4. Добавить user-visible choice между title-first и statement-first для неоднозначных narrative roles; не полагаться только на weighted score.
5. Сохранять baseline candidate как сравнимый render в preview, не только как failure fallback. Решение должно подтверждаться визуально.
6. Расширить benchmark новыми темами, длинными 100-slide checkpoints, manual/user-decorated shapes и бóльшим числом media/effects. Текущие 45 слайдов не доказывают универсальность.
7. Не объединять с Qwen/SDXL provider changes. После интеграции выполнить real Gemma smoke и обычный browser/export smoke на owned QA projects.

## 12. Git

- Branch: `experiment/kimi-design-review-v1`.
- Base: `150294c0488a5572b6b6f4740f903535546a7cb3`.
- Отдельный worktree: `D:/projects/prezentations-kimi-design-review-v1`.
- Production worktree оставлен другой команде; его незакоммиченные изменения не копировались.
- Merge/push/force/rebase/chужие branch changes не выполнялись.
- Итоговый commit SHA указывается в финальном ответе и истории этой ветки.
