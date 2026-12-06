# Независимый дизайн-аудит LocalPresentation

## Паспорт исследования

- Экспериментальная ветка: `experiment/kimi-design-review-v1`.
- Исходный commit: `150294c0488a5572b6b6f4740f903535546a7cb3` (`origin/main` на момент начала).
- Рабочий каталог: отдельный Git worktree; production-каталог, SQLite, пользовательские проекты и шаблоны не изменяются.
- Аудит выполнен по исходному коду и фактическим PNG/PDF/JSON, а не только по документации.
- LLM/GPU для аудита не вызывались. Для первого эксперимента используются уже утверждённые storyboard, IR, локальные шрифты и сохранённые изображения.

## Краткая оценка

Архитектура хорошо защищает содержание, редактируемость, измеримость и возобновление запусков, но визуальный результат остаётся преимущественно **валидацией геометрии**, а не дизайнерским синтезом. Модель выбирает намерения и токены, однако последующие компиляторы сводят их к небольшому набору фиксированных прямоугольных зон. Затем ranking отбирает вариант по локальным числовым proxy: заполненность, близость к предпочтительному размеру шрифта, совпадение семейства и повторяемость. Эти proxy не измеряют достаточно полно focal point, оптический баланс, читаемый маршрут, ритм целой презентации и художественную целостность.

Главная проблема не в малом числе семейств. Четырнадцать названий семейств не означают четырнадцать разных пространственных решений: большинство веток используют одинаковые `title/content/media` области. Поэтому увеличение библиотеки шаблонов или enum само по себе не решит проблему.

## Что фактически происходит в pipeline

1. Утверждённый `Storyboard/Outline` остаётся источником содержания (`schemas.py:113-137`).
2. `deck_director.plan` получает глобальные narrative role, attention, до трёх preferred families, grammar и resource intent (`deck_director.py:102-177`, `director_contracts.py:23-55`).
3. `visual_design.plan` создаёт semantic scene; `composition.plan` затем отдельным локальным вызовом выбирает `ArtisticCompositionSpec` (`pipeline.py:330-368`, `composition.py:22-86`).
4. `compose_base`, `annotate`, `attach_sources`, `assign_roles`, `normalize_roles` создают нативный IR и присваивают роли (`pipeline.py:387-430`).
5. `art_engine.choose` замораживает art/grammar, а `DirectorCompiler` повторно изменяет spec и формирует кандидатов (`art_engine.py:12-31`, `director_layout.py:14-39,80-114`).
6. `typography_layout.prepare/adapt` и Chromium выбирают размеры и геометрию; весь поиск ограничен шестью кандидатами и двумя measurement rounds (`typography_engine.py:15-48`, `renderers/engine.py:118-179`).
7. `composition_qa.assess` применяет hard gates, `typography_scoring.score`, `visual_grammar.Compiler.score` и director/media rank рассчитывают soft score (`composition_qa.py:12-99`, `typography_scoring.py:13-50`, `director_layout.py:116-153`).
8. Renderer отображает нативные элементы как absolute-positioned HTML с editable text/image/shape/icon/connector и экспортирует через Chromium (`renderers/deck.html.j2:27-35`, `renderers/engine.py:80-90`).

Сильные стороны, которые обязательно сохраняются: verbatim text, stable IDs, typed IR, group/connector identity, physical font binding, asset provenance, alpha-aware checks, browser measurements, checkpoints и resume.

## Ответы на архитектурные вопросы

### 1. Что ограничивает художественную выразительность

- **Фиксированная геометрия вместо решения пространственной задачи.** `composition_layouts.arrange` жёстко задаёт `content=(64,216,1152,424)` и `title=(64,52,1152,124)`; cover/closing лишь перемещают эти полосы (`composition_layouts.py:80-97`). Визуальный эффект: одинаковый «верхний заголовок + средняя полоса», слабые обложки и заключения.
- **Typography снова навязывает те же зоны.** `typography_layout.prepare` устанавливает `content_y=204`, `content_end=640`, а process принудительно получает `gh=122` (`typography_layout.py:64-90`). Даже более свободное semantic intent возвращается к полосе процесса высотой 122 px. Визуальный эффект: схема остаётся маленьким рядом прямоугольников.
- **Кандидаты — незначительные вариации.** `candidate_specs` меняет family/grouping/density, но не focal architecture, масштаб группы или пропорции по фактическому содержанию (`composition.py:89-101`). Визуальный эффект: шесть кандидатов часто выглядят как один макет с небольшими отличиями.
- **Директор может перезаписать локальное намерение.** `prepare_spec` безусловно присваивает `s.visual_emphasis=intent.attention_target` и `s.content_density=intent.density` (`director_layout.py:29-39`). Визуальный эффект: глобальная абстракция побеждает фактический короткий тезис, пока отдельные специальные правила случайно не исправят её.
- **Renderer не поддерживает оптические текстовые свойства.** CSS использует `overflow-wrap:anywhere`, а title всегда получает `letter-spacing:-0.035em` (`renderers/deck.html.j2:18-20`). Визуальный эффект: длинные слова и узкие колонки дают технический, не editorial вид; отсутствуют balanced wrapping и управляемый tracking по роли.

### 2. Почему много семейств всё равно дают однообразие

- В `arrange` ветки `media-left/right/background`, `comparison`, `bento` и `process` используют общие прямоугольники и общие flow/grid функции (`composition_layouts.py:80-152`).
- `typography_layout.prepare` повторно рассчитывает groups независимо от выбранного family; `columns` зависит в основном от их количества и ширины (`typography_layout.py:74-89`).
- `DirectorCompiler.candidates` сначала берёт preferred families, затем wide fallback и defaults, но сохраняет прежний spec/tokens (`director_layout.py:80-114`). Разнообразие названий не порождает разнообразие визуальной массы.
- Art score явно награждает совпадение с `art.composition_preferences` весом 25% (`visual_grammar.py:150-159`). Это стимулирует повторять preset, а не выбирать лучший результат для конкретного содержания.
- Deck rhythm влияет только на 12% смешанного score и штрафует соседний поверхностный repeat (`director_layout.py:125-150`). Он не оценивает последовательность всей презентации, повторы через слайд или чередование focal types.

Наблюдаемый эффект подтверждён артефактами: в held-out Director deck все пять слайдов используют panels, четыре повторяют check icon; предыдущий human review сам фиксирует монотонность (`test-results/deck-director-v1/human-review.json:177-205`).

### 3. Почему короткий текст не становится крупным акцентом

- Роль назначается по сложной цепочке условий и семейства, а не по измеренному соотношению содержания и доступного пространства (`typography_layout.assign_roles`, `typography_layout.py:8-39`).
- Для `callout` короткий body может получить `hero_statement`, но `preferred_size` уменьшает display size на `.28` за каждый символ после 30 (`typography_layout.py:42-48`). Уже фраза в 70–100 символов теряет значительную часть масштаба до измерения.
- `adapt` выбирает наибольший probe, который помещается в заранее выделенный cap; он не увеличивает сами зоны и не исследует alternate focal placement (`typography_layout.py:93-143`).
- При `visual_emphasis=media/diagram` текстовый dominant вообще снимается (`typography_layout.py:21`), даже если медиа отсутствует или является слабым placeholder.
- Иконки создаются размером 28×28 (`visual_grammar.py:66-72`) и обычно остаются 26×26 после adapt (`visual_grammar.py:140-147`). Визуальный эффект: «смысловая иконка» выглядит как интерфейсный glyph, а не часть композиции.

Фактический Phase 4.5.2 slide 7: title 48 px вверху, одна строка body 32 px около нижней середины и 26 px icon; большая часть холста не формирует акцент. Closing slide 12 лучше по масштабу body, но title падает до 36 px, поэтому финал выглядит как ещё один content slide.

### 4. Почему валидный кандидат может быть визуально слабым

Hard gates проверяют identity, overflow, bounds, collision, minimum font и contrast (`composition_qa.py:12-70`). Это необходимые, но не достаточные условия. Они не проверяют:

- существует ли один ясный визуальный центр;
- соответствует ли масштаб акценту;
- разорваны ли связанные фразы большим пустым интервалом;
- одинаковы ли baseline и оптические отступы у равнозначных групп;
- образует ли декоративная линия осмысленную ось;
- не выглядит ли слайд как панель интерфейса;
- есть ли у cover/closing отдельный художественный характер;
- хорошо ли изображение связано с текстом по направлению взгляда, crop и смежности.

Пример: юридически корректный title 48 px, body 32 px и icon 26 px проходят minimum gates, но создают слабый thesis slide.

### 5. Насколько scoring соответствует профессиональному дизайну

Текущий score полезен как технический фильтр, но не как художественная оценка.

- `composition_qa.assess` задаёт occupied target 42%, затем выделяет 25 баллов за `space_use` и ещё 10 за emphasis, который в ряде случаев снова равен utilization (`composition_qa.py:72-96`). Это дважды поощряет заполненность и наказывает намеренный whitespace.
- `typography_scoring` использует `role_fit` — близость к предустановленному preferred size — и `card_fill` с целевой occupancy 50% (`typography_scoring.py:17-23,38-47`). Больший акцент может проиграть просто потому, что отличается от preset или оставляет карточке воздух.
- `dominance` оценивает отношение font sizes, но не площадь/контраст/положение акцента (`typography_scoring.py:31-37`).
- `balance` — лишь равенство высот semantic panels, не оптический баланс (`typography_scoring.py:43-44`).
- Art score по существу проверяет соответствие собственному preset и parity (`visual_grammar.py:150-159`), поэтому не является независимой оценкой красоты.
- Director preference составляет 45% directive score (`director_layout.py:135-144`), хотя model preference не является визуальным доказательством.
- LLM vision review в QA не влияет на ranking и выполняется после выбора (`pipeline.py:522-568`). Пустой `issues` является advisory и не доказывает качество, что уже отмечено в прошлых отчётах.

Вывод: не следует заменить эти эвристики одним новым «магическим» score. Нужны раздельные hard gates, измеримые компоненты и обязательный человеческий просмотр принципиально разных решений.

### 6. Достаточно ли выразителен Presentation IR

IR достаточен для нативного editorial experiment: absolute geometry, z-order, text roles/spans, native shapes/icons/connectors, gradients, images, crop/focal point, alpha metadata и effects уже существуют (`schemas.py:250-355`). Растрировать слайд не требуется.

Ограничения:

- отсутствуют отдельные letter-spacing, text-wrap/balance и font-style, хотя их можно добавить аддитивно;
- только weights 400/600/700 и font size до 100 px; для 1280×720 этого обычно достаточно, но display может упираться в потолок;
- max 30 elements ограничивает сложные нативные схемы;
- composition enum описывает выбор семейства, а не измеренное дизайнерское решение;
- renderer одинаково обрабатывает все title с фиксированным tracking.

Первый эксперимент не требует миграции IR. Дизайнерские решения можно сохранять в run artifacts и `Presentation.generation`, не меняя старые проекты.

### 7. Не ограничивают ли схемы и промпты Gemma

Да, но закрытые схемы сами по себе полезны для локальной 12B-модели. Проблема в том, **какие решения разрешено принимать модели**:

- `Family`, `Grammar`, `Attention`, `VisualResource` закрывают только высокоуровневые токены (`director_contracts.py:6-33`).
- Composition prompt просит один typed spec и прямо запрещает coordinates (`composition.py:36-46`). Модель не может предложить focal hierarchy, visual mass или spatial relation.
- Media placements ограничены left/right/bottom/background; full bleed фактически означает только жёсткую боковую половину (`composition_layouts.py:81-92`).
- `media_placement=background` в prompt объясняется как side media, а не настоящий background (`composition.py:36`). Enum обещает больше, чем реализует compiler.
- Grammar разрешает закрытый список representations, а compiler превращает его в повторяемые panels/plain groups (`visual_grammar.py:9-29,91-124`).
- Director влияет на выбор, но не видит измеренные render candidates и не может пересмотреть intention после измерения.

Рекомендация: оставить Gemma семантику, narrative role, emphasis и объяснимые preferences; детерминированному engine отдать геометрию, масштаб и measured alternatives. Не заставлять LLM генерировать координаты или код.

### 8. Уничтожается ли дизайнерское намерение на следующих этапах

Частично да:

1. Director и Composition производятся отдельными вызовами и могут расходиться.
2. `prepare_spec` перезаписывает emphasis/density глобальным intent (`director_layout.py:29-39`).
3. `augment` добавляет icons/panels до окончательной геометрии; `Compiler.prepare` меняет padding, style, alignment и container treatment (`visual_grammar.py:53-73,91-124`).
4. `typography_layout.prepare` заново размещает elements уже после `arrange`, а `adapt` сжимает их под probes.
5. Итоговый score снова предпочитает preferred family, поэтому даже удачное отклонение от intent может проиграть без визуального обоснования.

При этом текст и semantic structure надёжно защищены. Теряется не содержание, а пространственная иерархия.

### 9. Адаптация к объёму текста и медиа

Адаптация существует, но преимущественно как shrink-to-fit:

- `preferred_size` зависит от длины, probes измеряют реальные строки, overflow запрещён.
- Group widths content-sized, comparison peers выравниваются по размеру.
- Однако структура зон почти не зависит от text volume, а long text чаще приводит к shrink или узким колонкам.
- Одинаковые fill/readability targets применяются к cover, metric, dense prose и process. Нет отдельных compositional policies для minimal, educational, technical и commercial narrative.
- Изображения получают одну из нескольких фиксированных областей; aspect-ratio penalty штрафует отклонение от исходного ratio (`composition_qa.py:79-90`), хотя профессиональный crop может быть намеренным. Для transparent PNG есть полезная alpha geometry, но она почти не управляет общей композицией.

### 10. Что сохранить, изменить или заменить

**Сохранить:** typed semantic scenes/storyboard, approved text, stable IDs, Design/Art/Typography profiles, native IR, asset/font loaders, alpha checks, Chromium probes, hard content/geometry gates, bounded candidates, checkpoints/resume, GPU leases.

**Изменить:** candidate generation, роль глобального Director как soft intent, typography role assignment, icon scale, process/comparison geometry, ranking components, deck-level review.

**Заменить в experimental workflow:** фиксированные content/title bands и сведение качества к одному weighted sum. Production engine остаётся доступным без изменения его legacy contracts.

## Независимые визуальные наблюдения

### Доступные референсы и ограничение

Оригинальный `II-bez-magii.pdf` в репозитории и доступных артефактах не найден. Изучены шесть сохранённых PNG-страниц Gamma: `art-direction-v1/reference/gamma-01/04/08/10.png` и `image-engine-v2/gamma-reference-01/05/09.png`. Также просмотрены contact sheets Typography v2, Art Direction, Deck Director, Phase 4.5 и 12-slide Phase 4.5.2, а также отдельные полноразмерные слайды. Это достаточная выборка для диагностики, но не полный страничный аудит исходного Gamma PDF.

### Что работает у Gamma в предоставленных страницах

- Cover строится как крупный split: изображение занимает около 37% ширины и всю высоту, а title/subtitle образуют единый спокойный блок на оптической середине. Это не «первый контентный слайд».
- Изображение и текст делят один маршрут чтения; media не является вставленным прямоугольником под сеткой.
- Заголовок, explanatory copy и группы имеют ясную последовательность; свободное пространство окружает смысловой блок, а не разрывает его.
- Панели используются выборочно для диалога, действий или групп, а не как универсальный контейнер.
- Даже плотные примеры сохраняют широкие строки и читаемую иерархию; иллюстрация может занимать 37–50% холста.
- Визуальный центр не обязан совпадать с геометрическим центром; асимметрия поддерживается размером изображения и выравниванием текста.

Gamma на этих страницах не является эталоном во всём: присутствуют обычные карточки и консервативные grids. Нельзя объявлять достижение её качества по этим ограниченным референсам или по числовому score.

### Дополнительные проблемы LocalPresentation, не исчерпывающиеся исходным списком

1. **Разорванная вертикальная связь.** Заголовок и тезис могут находиться на y≈50 и y≈450 без промежуточной структуры; whitespace становится разрывом, а не паузой.
2. **Разные оптические anchors у равных peer groups.** Content-sized widths центрируют каждую группу независимо, из-за чего открытые колонки начинаются с разных x (`renderers/engine.py:143-150`, `typography_layout.py:109-131`).
3. **Шрифтовая пара не всегда ощущается как пара.** Большая часть текста имеет 28–32 px и одинаковый weight; иерархия опирается на размер, а не на согласованную систему display/label/body.
4. **Пустые media placeholders имеют чрезмерный вес.** До генерации изображения placeholder участвует в layout как полноценное фото и может испортить title/comparison. Это допустимо как честный mock, но не должно считаться доказательством хорошей media composition.
5. **Декор не несёт композиционной функции.** Малые check/quote icons и accent lines повторяются без изменения маршрута чтения.
6. **Deck-level rhythm поверхностный.** Сравниваются только два предыдущих слайда и последний selected family; нет учёта повторов через один слайд, последовательности масштабов или одинакового vertical split.
7. **Слабый closing не диагностируется отдельно.** Closing использует те же content/plain/panel treatments и минимальные role gates.
8. **QA смешивает факт и оценку.** Хорошо, что это указано в limitations, однако итоговый selection всё равно представляется одним score без обязательного человеческого решения между сильными альтернативами.

## Архитектурные альтернативы эксперимента

### A. Расширить существующие families и веса

Добавить ещё несколько authored families, увеличить display sizes и переписать коэффициенты текущих scorers.

- Плюсы: минимальный diff, легко интегрировать в существующий `choose`, дешёвые тесты.
- Минусы: сохраняются общие fixed bands, последовательная перезапись intent и локальные proxy. Высок риск получить те же слайды с другими размерами.

### B. Отдельный measured editorial composer поверх semantic/native IR

Сохранить Storyboard → Director → Scene → Art/Typography roles, но в opt-in `kimi-editorial-v1` сформировать несколько **принципиально разных пространственных стратегий** из фактического содержания. Детерминированный solver рассчитывает visual mass, focal region, semantic group extents, media/alpha bounds и density; Chromium измеряет текст. Hard gates отбрасывают невалидное; компонентный quality report помогает выбрать без утверждения, что score равен красоте.

- Плюсы: не требует новых LLM/GPU вызовов, работает на сохранённых IR, сохраняет editability и позволяет paired A/B; устраняет именно найденные architectural bottlenecks.
- Минусы: требует отдельного layout/adapt кода и тщательной проверки connectors/effects/fonts; heuristic scoring останется лишь вспомогательным.

### C. Разрешить Gemma проектировать координаты и свободные дизайн-токены

Дать локальной LLM typed grid/focal/coordinates, затем валидировать и измерять результат.

- Плюсы: потенциально больше семантического разнообразия и менее жёсткие authored rules.
- Минусы: дополнительная latency и нестабильность 12B-модели, сложная проверка, риск одинаково плохих координат и потери resume determinism. Не выбрано для первого эксперимента.

**Выбор: B.** Это не новая библиотека статических шаблонов: стратегии порождают разные пропорции и масштаб по content metrics, а не просто добавляют enum. Производственный engine не заменяется.

## Контракт экспериментального подхода

- Feature flag: отдельный opt-in engine `kimi-editorial-v1`; default остаётся `legacy`.
- Вход: копия завершённого нативного IR, включая группы, связи, фактические media и физические шрифты.
- Без изменения текста, asset/font IDs, image prompts/generation/effects, semantic group membership и connector endpoints.
- До шести пространственных кандидатов на слайд; одна browser session и до двух measurement rounds на слайд, без LLM.
- Стратегии: editorial statement, asymmetric cover/closing, scaled process, open comparison, adaptive grouped composition, media hero/supporting, dense prose. Их доступность определяется фактическим IR, а не только модельным intent.
- Hard gates остаются обязательными. Soft quality report разделяет hierarchy, focal clarity, optical balance, grouping, line length, alignment, media integration, density appropriateness и restraint.
- Whitespace не имеет универсального target; допустимый диапазон зависит от narrative role и content density.
- Все baseline/candidate PDF, PNG, IR, decisions, quality и performance сохраняются для ручного визуального сравнения.
- Тестируются образовательная, техническая и корпоративная серии с одинаковым содержанием/палитрой/шрифтами/медиа; отдельно free-art experiment и новая held-out тема.

## Воспроизводимый baseline

Исходный код зафиксирован на `150294c`. Для paired CPU-only replay используются сохранённые результаты текущего production pipeline:

- `test-results/visual-assets-v1/phase44/educational/presentation-ir.json` и соответствующие PDF/PNG/fonts;
- `test-results/visual-assets-v1/phase44/technical/presentation-ir.json`;
- `test-results/visual-assets-v1/phase44/corporate/presentation-ir.json`;
- для медиа и alpha: `test-results/image-engine-v2/presentation-ir.json`, original images и manifest;
- для дополнительной проверки коротких/плотных текстов: `test-results/typography-v2/matched-after/presentation.json` и `art-direction-v1/presentation-ir.json`.

Baseline и candidate должны рендериться одной версией renderer и Chromium из одних исходных файлов. Это исключает смешение старого browser output с новым candidate. Старые PDF/PNG используются только для визуального аудита, не как подмена воспроизводимого paired baseline.

Ограничение фаз 4.4: техническая и корпоративная legacy baseline ранее завершались с ошибкой на части слайдов. Для нового эксперимента baseline должен быть **успешно отрендеренным сохранённым Director IR**, а не unpublished draft. Это будет явно указано в отчёте, чтобы не выдавать сравнение с failed baseline за честную победу.
