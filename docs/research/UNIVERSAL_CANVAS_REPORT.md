# Phase 4.8 — CanvasSpec Foundation & Universal Canvas

Дата: 2026-12-12. Ветка: `feature/universal-canvas-v1` от принятого review
`906589d8938d5a7d40a3819bc4d70a3d51108e7c` / приложения `633b6a0`.
Код приложения: `bc58191562e8d5666a1a862a59a86c7e70af7c8f`
(backend `b20a933`, затем frontend fractional-input fix).
Main остаётся `f110c30f8fcedc109f2689112153371a6df5254d`; merge/push не выполнялись.
Исходная папка Kimi в текущем окружении отсутствует; она не изменялась этим этапом.
Пользовательская `.vscode/` не изучалась и не изменялась.

## Контракты и единицы

`backend/app/canvas.py` содержит immutable CanvasSpec 1.0 и runtime CanvasContext.
Авторитетная геометрия — width/height/unit в spec. Preset/orientation и
physical_size проверяются на согласованность; они не переопределяют размеры.
Presentation.width/height — проверяемые resolved mirrors, не второй источник.

Нативные координаты, размеры объектов и шрифты остаются CSS logical px:

| Исходная единица | CSS px | PDF pt | PNG |
|---|---:|---:|---|
| px | value | value × 72/96 | round(CSS px × DPI/96) |
| mm | value × 96/25.4 | value × 72/25.4 | через CSS px |
| pt | value × 96/72 | value | через CSS px |

CanvasSpec также фиксирует safe margins в своих единицах, raster_dpi и
`limits='bounded-v1'`. По умолчанию физические страницы имеют поля 12 mm;
custom px — 6% короткой стороны, минимум 16 px. Отсутствующий spec даёт ровно
прежние 1280×720, поля 52/64 и прежний JSON без нового canvas-поля.

IR 1.19 — additive opt-in для явного CanvasSpec. Старые IR читаются с прежним
смыслом координат. SQLite migration/mass rewrite не нужны и не добавлены.
Element проверяется в контексте owning Presentation; detached legacy Element
по-прежнему ограничен legacy-геометрией. Проверяются размеры, endpoints,
вращение и защищённые поля, а не только общий глобальный maximum.

Ресурсные пределы: 240–4096 logical px по каждой стороне, aspect 1:4–4:1,
не более 16 млн raster pixels и оценочных 256 MiB на поверхность экспорта
(16 B/pixel с запасом на промежуточные поверхности), 72–300 DPI, прежние
100 страниц и 30 элементов/страницу. Поля оставляют минимум 96 px по обеим
осям. Ограничения предотвращают заведомо огромные bitmap allocations; это
консервативная оценка, а не доказанный предел RSS Chromium.

## Рендеринг, редактор и компоновка

Один прежний React editor и один Chromium renderer используют owning geometry.
Изменены viewport/body/slide, CSS @page, connector SVG/viewBox, PNG clip,
thumbnail aspect, fit/zoom, drag/resize/inspector limits и новые manual blocks.
Для legacy сохранена точная ветка совместимости в том же renderer.

Карта геометрических изменений:

| Участок | Новый источник геометрии |
|---|---|
| `schemas.py`: owning validation | CanvasContext из Presentation.canvas |
| `composition_context.py` | immutable resolved CanvasContext, legacy adapter |
| `renderers/engine.py`, `deck.html.j2` | CSS/page/viewport/CDP clip/PDF из context |
| `alpha_geometry.py`, `composition_qa.py` | owning bounds/mask area/occupancy |
| `page_composition.py`, `page_seed.py` | content bounds, width-driven groups и physical type |
| `page_pipeline.py`, `composition_checkpoints.py` | geometry/source/resource/implementation identity |
| `SlideCanvas.tsx`, `Connector.tsx` | owning dimensions, relative fit/zoom, SVG routing |
| `PresentationEditor.tsx`, `blocks.ts`, preview callers | owning bounds, native blocks и fractional manual inputs |
| `canvas.ts`, `CanvasPicker.tsx`, ProjectCover | creation spec, server mirrors, thumbnail ratio |

Фиксированные размеры намеренно остаются в compatibility-ветках прежних
composition_layouts/typography_layout/experimental_layout, template/free-design
contracts и legacy draft tools. Новые страницы туда не маршрутизируются:
для неподдерживаемых действий возвращается объяснимое ограничение.

Новый PDF остаётся векторным с selectable text, embedded fonts и structure tags.
Chromium округляет физические страницы до своих внутренних шагов; после PDF
печати нормализуется только MediaBox/CropBox до точных физических размеров.
Content stream не растеризуется и не масштабируется повторно. PNG получает
плотность через CDP screenshot clip.scale, без последующего PIL-resize.

Формат выбирается при создании проекта: legacy, 4:3, A4 Portrait/Landscape,
square, 9:16 или custom px/mm/pt. Изменение spec/DPI заполненной презентации
запрещено optimistic conflict-проверкой: скрытого destructive resize нет.

Явный canvas включает отдельные `canvas-classic.v1` / `canvas-editorial.v1`,
`canvas-base.v1` и `page-typography.v1`. Legacy стратегии, scores и default
не заменены. Новые стратегии используют тот же CompositionContext/shared
measurement/QA/preservation service, не отдельный renderer или scheduler.

Geometry строится из content bounds, доступной ширины, высоты реально
измеренного текста и групп: stack/grid, portrait process order, ширина колонок,
intrinsic высоты строк/контейнеров, bottom/side media slots. Это не умножение
старых x/y на width/1280. Существуют 2–5 кандидатов, максимум 6, два измерительных
раунда, до шести font probes; Editorial учитывает original и прежний margin 1.5.
Тексты, IDs, группы, connections, protected objects, pixels, crop/focal/effects
сохраняются. Все невалидные кандидаты дают диагностический отказ, а не публикацию
непроверенного source как fallback.

Базовые допустимые families: text-only, media-left/right/bottom, comparison,
bento, process, cover, closing. Остальные families имеют явный eligibility error.
Это поддержка базовой геометрии, а не новая полная библиотека художественной вёрстки.

Физическая типографика: body min 14 px = 10.5 pt / preferred 15 px = 11.25 pt;
supporting/footer 12–15 px = 9–11.25 pt; page title 30–48 px = 22.5–36 pt;
cover 40–72 px = 30–54 pt. Используются фактические физические локальные лица и
Chromium-метрики, переносы, line-height и ширина. При нехватке места текст не
обрезается, не переносится автоматически на следующую страницу и не сжимается
до нечитаемого минимума.

Alpha masks учитывают размеры owning canvas. Новый cover/crop mask вычисляется
локальным affine transform внутри видимого slot, без огромной промежуточной
увеличенной картинки. Legacy алгоритм оставлен для pixel parity. Canvas не
увеличивает diffusion resolution: ImageStart лишь валидирует target в контексте
его Presentation; параметры провайдеров и GPU ownership остаются прежними.

## Checkpoints и устранённые дефекты

CanvasSpec, resolved margins/geometry, unit, raster density и geometry policy
включены в context/cache/renderer identities, candidate checkpoints, source
hashes и native alternatives. Частичные страницы сохраняются последовательно
в существующем Run; resume проверяет implementation/source/fonts/assets/geometry.
Завершённый prefix восстанавливается без повторной компоновки. Отмена дожидается
одного уже запущенного ограниченного Chromium worker.

При проверках найдены и исправлены:

- повторная legacy-валидация image target ниже y=720 после contextual validation;
- зависимость legacy Editorial resume от локальной области импорта CanvasContext
  (`885279c`); первоначальный полный suite: 456 passed / 1 failed, 576.29 s;
- process-scene citations не являются полным partition: пустые/повторные индексы
  больше не теряют и не дублируют утверждённые тезисы (`b20a933`);
- PDF page rounding и PNG fractional clip rounding выявлены реальными экспортами,
  а не только schema/unit tests.

Ошибочные browser assertions (CSS serialization precision, duplicate connector
hit polyline, exact select-label matching) исправлены в тестовом harness.
Native bounds/overflow hard gates не ослаблялись.

## Доказательства совместимости

В `test-results/universal-canvas-v1/baseline` заморожены 550 файлов и их SHA256:
принятый Phase 4.7 review bundle, все исходные 272 baseline artifacts, final,
frozen и additional. `scripts/freeze-universal-canvas-baseline.py --verify`
и `scripts/verify-universal-canvas.py` воспроизводят проверку без AI/GPU.

Контрактный, renderer и итоговый composition replay каждый сохранил:
45/45 PNG байт-в-байт; шесть полных native IR; scores/selection/candidates и
133 native alternatives без нормализации. Реальные Chromium counts прежние:
45 sessions, 131 canvas text width, 2,025 probe rect, 1,635 final element rect.

Frozen: шесть Classic + шесть Editorial PNG и contact sheet точны.
Dense telemetry / protected user + Qwen RGBA outputs также точны. Их owned
replay создаёт новые font row UUID и timestamps: для native-сравнения только
эти поля нормализованы к проверенному physical font SHA и fixture timestamp;
геометрия, text/IDs/groups/locks/media не нормализовались. Это явно отличается
от полного ненормализованного сравнения основных шести деков.

## Новые страницы и визуальная оценка

Окончательный корпус: `test-results/universal-canvas-v1/pages-accepted`.
Это authored acceptance fixtures, не заявленный свежий результат модели.
Один сохранённый Qwen cutout SHA256
`84fc57172e778ba81bad3e2d6950e4318c9d53c25d9b3518843da15ce501488f`
используется без изменения байтов/alpha в portrait, landscape и square.
68.2% его пикселей прозрачны; новые изображения/модели/шрифты не скачивались.

| Случай | Проверка |
|---|---|
| A4 Portrait text | полный текст, margins, selectable PDF |
| A4 Portrait cover + image | media slot, пропорции, отсутствие text overlap |
| A4 Portrait three groups | контейнеры, порядок, все IDs и связи с текстом |
| A4 Portrait alpha | сохранение cutout, alpha-aware placement |
| A4 Landscape technical diagram | nodes/edges, полный утверждённый текст |
| A4 Landscape comparison | обе группы и общий тезис |
| Custom 900×900 | текст + тот же cutout |
| Custom 720×1100 long title | измеренный перенос заголовка |
| Protected objects | exact layout/style/content protection, y>720 |
| Dense Russian | пять полных абзацев без потерь |
| Unfit | отказ без опубликованного результата/изменения source |
| Дополнительный A4 Landscape media | тот же Qwen ресурс на горизонтальной странице |

Для каждого успешного случая сохранены source/Classic/Editorial IR, физические
font manifests, geometry и measurement reports, checkpoints, PDF, PNG при
96/192/300 DPI. Для отказа — source и диагностический report. Общий contact sheet
содержит все двенадцать случаев. Новые PNG просмотрены на contact sheet;
плотный русский текст, длинный заголовок, группы и прозрачный объект проверены
в полном размере. Критических clipping/overlap/утрат текста не обнаружено.

Фактические MediaBox A4: **595.275591 × 841.889764 pt**, landscape — наоборот.
PNG A4 Portrait: **794×1123 / 1587×2245 / 2480×3508 px**; landscape — наоборот.
Custom square: 900×900 / 1800×1800 / 2812×2812; custom portrait:
720×1100 / 1440×2200 / 2250×3438. Raster DPI не меняет PDF layout/page dimensions.

Визуальные недостатки: sparse страницы имеют много свободного пространства;
простая новая quality policy предпочитает stack, а Editorial во всех этих
случаях сохраняет original после Classic. Варианты grid/side реально измеряются,
но это ещё не улучшенный глобальный Art Director. Качество Gamma не заявляется.

## Фактическая приёмка и ограничения

Backend полный итоговый suite: **459 passed**, 611.25 s; 13 существующих
deprecation/serializer warnings, без ошибок. Частичный повторный прогон был
остановлен для добавления process-preservation regression cases; окончательный
полный прогон включает оба новых случая.
Frontend: **70 passed**, production build passed (имеется прежнее предупреждение
о JS chunk >500 kB). **28 схем** актуальны.
Реальные page cancel/drain/resume, warm cache/DPI isolation, API workflow и legacy
Editorial resume после исправления: targeted suite **8 passed**, 60.31 s.
Для этих regression fixtures текстовый provider явно MOCK; геометрия,
Chromium workers, cancellation/drain и persistence настоящие. Они не заменяют
отдельную ниже проверку с установленной Gemma.

Чистый клон итогового application commit: authored JSON соответствуют manifest SHA,
миграция 0020 / 40 templates / zero projects, повторная миграция идемпотентна,
без workaround-файлов. Никакая пользовательская БД не использовалась для этого.
Чистый backend clone — `b20a933`; последующий `bc58191` меняет только frontend
manual-coordinate handling и browser harness.

Live browser на единственном Docker backend: A4 Portrait/Landscape, native cutout,
React/Chromium connectors, text edits/undo/redo, y=1000 save/reload, font 14 px,
keyboard resize, реальные pointer drag на 75%/125%, crop undo, mobile 390 px,
PDF MediaBox и PNG densities. После последнего process-preservation fix
окончательная проверка артефактов прошла повторно: `web-accepted`.
Ручной ввод сохраняет дробные logical px нового canvas, legacy округление
сохранено. Явная ручная правка корректно меняет provenance с unknown на user;
это изменение ожидается в тесте, автоматическая компоновка его не делает.
Перед каждым обновлением — idle guard и SQLite backup, сравнение всех десяти
существовавших таблиц. Все исходные строки 13 проектов, 20 runs, 34 image assets,
22 font assets, 40 templates, один project file и 11 image tasks совпадают с
первой резервной копией по всем колонкам, включая JSON/BLOB, без нормализации.
Изменения допускаются только в собственных QA fixtures.

Реальный `google/gemma-4-12b` через LM Studio прошёл два полных UI сценария:
legacy и A4 Portrait, по три страницы, включая вторую подготовку текста,
подтверждение, дизайн, редактирование/сохранение/reload, мобильный режим и PDF.
Всего 8 completed runs: 4 text + 4 design, **4 фактических LLM calls**, все в
подготовке текста; design/layout — **0 LLM calls**, image generations — **0**.
Heavy regression suite завершён до этих запусков. Провайдер/модель не переключались.

| Сценарий | Text run wall, s | HTTP model latency, s | Design run wall, s |
|---|---|---|---|
| Legacy, два цикла | 50.711 / 31.238 | 23.699 / 24.133 | 0.234 / 0.398 |
| A4 Portrait, два цикла | 29.565 / 32.057 | 23.414 / 24.631 | 3.600 / 3.349 |

Run wall включает существующие preflight/lease/checkpoint действия; HTTP latency
отражает provider telemetry. Это разные величины. Реальные IR, storyboard,
все provider metrics, PDF MediaBox и PNG трёх страниц сохранены в
`web-legacy-gemma` / `web-a4-gemma`; все три A4 страницы просмотрены.
В Docker физические Trebuchet/Arial заменены установленными Liberation Sans
Regular/Bold с проверенной кириллицей и embedding; substitution явно записана
в font_manifest. Файлы Windows-шрифтов не подменялись и не скачивались.

Ресурсы окончательного authored run: Python peak RSS **169,209,856 B**, Chromium
process-tree peak **444,157,952 B**, minimum available host RAM **9,925,476,352 B**,
выборка каждые 100 ms. 22 успешных strategy calls: **19.181 s**, 71 candidates,
1,092 requested font probes, 777 probe cache hits / 315 misses. Refusal измеряется
отдельно. Эти цифры получены при фоновой CPU-регрессии; они не являются
изолированным speed benchmark или доказательством отсутствия утечек.
Максимальная оценка raster surfaces в A4@300 — **139,197,440 B**. Checkpoint
identity envelope — около **2.3–2.4 kB** в JSON serialization / **2.77–3.00 kB**
в сохранённом indented JSON. Это не полный SQLite Run checkpoint. Два measurement
reports вместе занимают до **158,832 B**; native alternatives ограничены тремя.
Фактические отчёты сохранены в корпусе. Layout calls добавляют
**0 LLM / 0 GPU / 0 image generation**.

Сохраняются ограничения canvas-base.v1: только три native palettes и локальные
font choices при генерации страниц; legacy template/free-design geometry,
reference style adaptation, global director/asset orchestration, vision repair,
scoped LLM slide regeneration/restyle явно отклоняются для нового canvas.
Manual objects, layers, fonts, backgrounds, image gallery/effects и exports
остаются доступны. Старые проекты сохраняют прежние функции.

Rich Design, flowing documents, pagination, multipage tables, safe resizing of
filled documents и полноценный Alternatives UI/API не реализованы. Для Phase 4.9
рекомендуется общий каталог native Rich Components поверх owning CanvasContext,
physical typography roles и measurement contracts; Document Flow требует
отдельной page-break/content-fragment архитектуры. Следующий шаг художественного
качества — улучшить новую page-quality policy на более разнообразном корпусе,
сохраняя отдельный legacy contract и meaningful original margin.

Рекомендация: **принять с замечаниями как CanvasSpec Foundation**. Контракты,
legacy parity, A4/custom renderer/editor, базовые measured strategies и resume
подтверждены. Художественная плотность/разнообразие новых страниц и поддержка
сложных families требуют отдельного следующего этапа. Предельные 100 страниц /
4096 px и всех комбинаций media/effects нагрузочно не проверялись.

Локальный review bundle: `test-results/universal-canvas-v1/INDEX.md`,
`review-bundle.json`, `compatibility.json`, `real-provider.json`,
`user-data-preservation.json`. Большие binary artifacts остаются локальными и
Git-ignored; их доступность и SHA зафиксированы в индексе. В приложении оставлены
два owned native QA проекта и A4 Gemma smoke; собственный legacy smoke перенесён
в корзину без permanent delete. Backend продолжает работать. Merge/push нет.
