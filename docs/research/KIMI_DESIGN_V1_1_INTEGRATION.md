# Kimi Editorial v1.1 — Visual Acceptance & Integration Readiness

## Итог

Ветка `experiment/kimi-design-review-v1` продолжена без merge/push. V1.1 исправляет обнаруженные проблемы и одновременно делает исходный slide полноценным measured candidate. Флаг API остаётся `experimental_design='kimi-editorial-v1'`; фактическая generation/report version — `kimi-editorial-v1.1`.

Это кандидат на независимое сравнение, а не безусловно лучший алгоритм и не утверждение о качестве Gamma.

## 1. Исправленные визуальные проблемы

- **Vertical connectors:** добавлен typed `connector_anchor='left'`. React и Chromium используют левый край endpoint nodes; experimental geometry ставит centres stage icons на эту же ось. На technical/corporate/media/heldout renders стрелки больше не висят в центре пустого пространства.
- **Closing:** experimental CTA preferred size повышен до 68px до measured length adjustment. Technical closing: 36/50px title/body → 48/58px; corporate: 36/53px → 56/61px; educational body → 59px.
- **Media:** hero slot 608px full-height; supporting slot 432×432. Quality учитывает 90% исходной media area, а не только generic target. Phase 4.5.2 slides 11/12 сохранены через `original`, поэтому прошлые уменьшения image/body отсутствуют.
- **Title-first:** `title-focus` сохраняет доминирующий вопрос; statement-first не является универсальным. Явный `?` влияет только на balanced intent и не перекрывает explicit warning/statement.
- **Grouped media:** stacked candidates предотвращают узкие колонки. На media slide 3 выбран `media-stacked-left`; слово «самостоятельно» больше не разрывается.
- **Повторяемые иконки:** repeated non-process icons становятся quieter, без выдумывания нерелевантных IDs. Это уменьшает визуальный шум, но не создаёт ложное semantic diversity.

Все правила используют semantic kind, intent, groups, text/media metrics и соседний context. Условий по конкретным заголовкам/номерам benchmark slides нет.

## 2. Original candidate и альтернативы

`original` измеряется в той же browser batch и проходит тот же `composition_qa.assess`, что и новые candidates. Его geometry/font sizes не переписываются adapt-probes.

- Original выигрывает при highest score.
- Editorial candidate должен превзойти original минимум на 1.5 score points; иначе сохраняется original с `original_preserved_without_meaningful_score_improvement`.
- Порог является консервативным правилом выбора, а не доказанной perceptual единицей.
- До трёх высоких/Pareto alternatives на слайд сохраняются с полным native `Slide` IR, score и components.
- Endpoint для apply намеренно не добавлен: сейчас это evidence для будущего пользовательского выбора, а не скрытая смена текущего проекта.

Итоговый benchmark: **147 measured candidates**, **7 original selections**, **102 сохранённые alternatives**. Original выбран только в media case; это не universal preference и не доказательство, что все другие originals слабее.

## 3. Проверка дизайнерских намерений

Разделены:

- `title-first`: title display/dominance и отношение к body;
- `statement-first`: крупный dominant statement, не автоматический первый body;
- `media-first`: фактическая media area и сохранение исходной значимости;
- `metric-first`: existing/exact observed numeric role и масштаб до 96px;
- `diagram-first`: diagram area и readable native icons.

`intent_fit` — отдельный компонент score, а не decorative postscript. Отчёты сохраняют `source_intent`, `selection_reason` и alternatives.

В archived benchmark преобладают title/statement/diagram/metric. **Media-first дополнительно проверен отдельным measured test**, потому что frozen Phase 4.5.2 composition specs не содержат достаточного явного media-first покрытия. Это ограничение не скрывается.

## 4. Фактическая визуальная приёмка

Evidence root:

`D:/projects/prezentations-kimi-design-review-v1/test-results/kimi-design-review-v1.1/`

Для каждого из `educational`, `technical`, `corporate`, `media`, `artistic`, `heldout` сохранены:

- `baseline.pdf` и `kimi-candidate.pdf`;
- `comparison-contact-sheet.png` — **legacy слева, editorial справа**;
- `baseline-contact-sheet.png` и `candidate-contact-sheet.png`;
- `baseline-individual-slide-renders/` и `individual-slide-renders/`;
- `baseline-ir.json` и `candidate-ir.json`;
- `layout-decisions.json`, включая alternatives;
- `quality-report.json` с фактическим completed review;
- `performance-report.json`;
- owned source IR/storyboard/scenes/fonts/assets и hash/provenance data.

Все **45 final pages** и все six side-by-side sheets просмотрены. Отдельный 12-page Qwen-media sheet:

`test-results/kimi-design-review-v1.1/media/comparison-contact-sheet.png`

Его размер 1184×4248, по одной строке на страницу: legacy left/editorial right. Повторная генерация Qwen/SDXL не выполнялась; исходные pixels и hashes не менялись.

## 5. Технические результаты и производительность

- Focused v1.1: **12 passed**, включая original margin, all five intent paths через benchmark/tests, left connector/IR 1.17, canvas-normalized quality, PDF и interruption/resume.
- Full backend: **376 passed, 2 existing deprecation warnings in 360.90s**.
- Frontend: **62 passed / 23 files in 10.11s**; connector routing parity test включён.
- Production TypeScript/Vite build: успешно, 2.71s; существующее >500kB chunk warning.
- JSON Schemas: **27 checked** после additive IR update.
- Benchmark: **45/45 pages, 0 text/caption overflow, 0 fallback**. Design-check overlap/contrast issues в final reports отсутствуют.

| Case | Candidates | Original selected | Engine, s | Всего case, s |
| --- | ---: | ---: | ---: | ---: |
| educational | 21 | 0 | 3.104 | 5.642 |
| technical | 21 | 0 | 3.090 | 5.638 |
| corporate | 21 | 0 | 3.215 | 5.729 |
| media | 57 | 7 | 7.658 | 12.780 |
| artistic | 21 | 0 | 3.646 | 6.155 |
| heldout | 15 | 0 | 2.303 | 4.495 |
| **Итого** | **147** | **7** | **23.015** | **40.439** |

Engine CPU total 2.891s; оба render/export total 14.402s; среднее engine 0.512s/slide. Это один Windows/Chromium run, не SLA. GPU не использовался и не тестировался одновременно с Codex.

Production `scripts/smoke.py` не запускался против чужого backend/БД. Isolated API design/interruption/resume/reload и реальные PDF/PNG exports выполнены на deliverable code. Новый real Gemma run не выполнялся.

## 6. Canvas/Rich Design readiness

### Уже независимо или нормализовано

- Intent classification зависит от смысла, текста, групп и media, а не от номера темы/формата.
- Candidate selection, original margin, Pareto/alternatives, identity and checkpoint contracts не зависят от 1280×720.
- Quality принимает `canvas_width/canvas_height`; occupancy, visual mass target и optical balance нормализуются. Synthetic test подтверждает invariant occupancy/balance при масштабировании.
- Vertical centering использует `plan.canvas_height`.
- Alpha metadata и source image provenance не привязаны к конкретной эстетике.

### По-прежнему жёстко задано

- Production `Presentation` разрешает только 1280×720; `Element` bounds используют те же числа.
- Большинство editorial coordinates — reference pixels: 64px margins, title/group bands, 608px hero, 432px supporting, icon sizes и footer.
- Typography policies заданы в px и ограничены 16–100px.
- Chromium viewport/@page, frontend geometry controls, `composition_qa` и alpha world masks предполагают 1280×720.
- Renderer `.slide` и PDF page size фиксированы; произвольный aspect ratio не проверен настоящим render.

### Что нужно для A4 Portrait/Landscape и arbitrary canvas

1. Ввести versioned CanvasSpec в IR и передавать его во prepare/adapt/quality/renderer/editor, не размножая глобальные constants.
2. Перевести margins/grid/media slots в normalized или constraint-based units; typography должна учитывать physical page size и available measure, а не просто scale всех px.
3. Параметризовать Chromium viewport, PDF @page, React limits, hard gates и alpha masks одним canvas context.
4. Проверять portrait отдельными real renders: вертикальная media/group strategy должна менять направление, а не только сжимать landscape.
5. Для multi-page documents понадобится отдельный flow/pagination contract. **Document Flow Engine и Rich Design здесь не реализованы.**

Synthetic normalization test не является A4 acceptance.

## 7. Fresh-clone blocker

Четыре authored migration JSON отсутствуют в Git из-за общего `data/` ignore. Их bytes/SHA256, миграции и рекомендации зафиксированы отдельно в [KIMI_REPRODUCIBILITY.md](KIMI_REPRODUCIBILITY.md).

Для текущих тестов использованы неизменённые ignored local copies. Это скрытая зависимость базового репозитория, а не self-contained experimental branch. Основной команде нужно добавить authored files и fresh-clone CI до утверждения полной воспроизводимости.

## 8. Потенциальные конфликты с актуальной Codex worktree

Проверенная Codex worktree остаётся на `feature/image-provider-engine-v1` / `150294c` и содержит изменения только в:

- `AGENTS.md`;
- `docs/ARCHITECTURE.md`;
- `docs/ROADMAP.md`.

Поэтому:

- **Вероятны textual conflicts** в `AGENTS.md` и `docs/ARCHITECTURE.md`: обе стороны добавляют architecture/status instructions.
- `docs/ROADMAP.md` наш diff не меняет; конфликт возможен только при дальнейшем редактировании roadmap во время интеграции.
- Текущего Codex diff в backend/frontend нет, но `pipeline.py`, `schemas.py`, `main.py`, `renderers/engine.py`, `visual.py`, `types.ts` и connector files являются shared integration points и требуют review при появлении новых изменений.
- Generated schemas могут конфликтовать, если Codex одновременно изменит design/image contracts. Их следует перегенерировать после объединения, не выбирать вручную устаревшую сторону.
- Мои image providers, Qwen workflow, GPU scheduler, SQLite и production files не менялись.

## 9. Миграции и обратная совместимость

- API flag не меняется; default `legacy` сохраняется.
- `Presentation` дополнительно принимает IR 1.17; 1.15/1.16 остаются валидными.
- `connector_anchor` default `auto` сохраняет старое routing. `left` используется только у новых experimental vertical processes.
- SQLite migration **не требуется**: это additive JSON field. Нет automatic rewrite старых проектов.
- Обновлены Pydantic, TypeScript и generated schemas `presentation-ir`, `template-spec-v2`, `image-start-v2` (они содержат `$defs.Element`) плюс design-selection.
- Старые runs/checkpoints без нового field не изменяются. Новый engine version меняет input hash и требует пересчёта только новых v1.1 runs.
- `original` не мутирует вход. Alternatives — данные отчёта, не независимые source of truth.
- Риск: старый внешний consumer без additive-field tolerance может отклонить IR 1.17. Такому consumer нужен contract update или export compatibility adapter; silently понижать header нельзя.

## 10. Оставшиеся визуальные недостатки

- Display headings на некоторых peer/question slides очень крупные; title-first технически сохранён, но не всегда является лучшей editorial пропорцией.
- Repeated icons лишь приглушены, не заменены осмысленной визуальной системой.
- Original margin зависит от heuristic score; он не гарантирует сохранение каждого субъективно сильного решения вне текущих fixtures.
- Нет полноценного optical wrapping/tracking, layered Rich Design, свободных crops или background-image solver.
- Семантическое качество существующих Qwen images не улучшалось и не переоценивалось как новая генерация.
- Нет свежей Gemma evaluation, real A4 render, production-browser smoke или пользовательского apply UI для alternatives.
- Base fresh-clone issue требует отдельного исправления основной командой.

## 11. Рекомендация по переносу

1. Сначала основной команде восстановить migration data tracking/fresh-clone CI.
2. Переносить ветку как isolated review/cherry-pick без merge в main; разрешить docs conflicts вручную с учётом обеих команд.
3. Сохранить opt-in flag и original candidate; не переносить только красивые geometry rules без alternatives/measurement reports.
4. Провести отдельный UX design для просмотра/apply alternatives с revision checks и normal undo.
5. После интеграции повторить real Gemma owned QA, browser smoke и весь benchmark; image providers остаются вне этого change.
6. Не переводить production default на editorial до независимой визуальной приёмки и исправления fresh-clone blocker.

## 12. Git

- Base эксперимента: `150294c0488a5572b6b6f4740f903535546a7cb3`.
- V1 commit: `4d22fb7419c272305d0d3c4804c8ed06ddaaa1d5`.
- Итоговый v1.1 commit SHA указывается в финальном ответе после clean commit.
- Merge/push/force/rebase/изменения Codex branches не выполнялись.
