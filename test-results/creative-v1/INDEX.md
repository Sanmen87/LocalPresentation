# Creative Visual Toolkit v1

[Отчёт](../../docs/research/CREATIVE_VISUAL_TOOLKIT_REPORT.md) · [Метрики](evidence.json) ·
[Каталог, схемы и планы](atlas-final/vocabulary.json)

| Корпус | Контактный лист | PDF |
|---|---|---|
| 46 авторских страниц | [Все форматы](review/atlas-final.png) | [Атлас](atlas-final/collection.pdf) |
| 5 сравнений A–F | [По строкам](review/comparison.png) | [30 страниц](comparison/collection.pdf) |
| Контрольные замены | [8 вариантов](review/comparison-ablation.png) | [PDF](comparison/ablation/collection.pdf) |
| Gemma 4 12B | [18 решений](review/gemma.png) | [PDF](gemma/collection.pdf) |
| Дополнительный выбор | [6 решений](review/alternatives.png) | [PDF](alternatives/collection.pdf) |
| Проверка связей | [4 схемы](review/graphs.png) | [PDF](graphs/collection.pdf) |

В Git сохранены код, отчёты, компактные данные и контактные листы. Большие файлы,
PDF, отдельные PNG, экспорт с локальными шрифтами и изолированные хранилища остаются
в рабочем дереве. [Локальный архив для просмотра](review.zip) исключает БД, файлы
шрифтов и HTML. Не публиковать архив без проверки прав на встроенные ресурсы.
Владельцем шрифтов и изображений остаётся локальный проект. Для повторного рендера
потребуются соответствующие ресурсы по ID.

Поле folder в atlas-final/vocabulary.json указывает на каталог с page.png, page.pdf,
page.html, native.json и checkpoint.json. Уровнем выше лежит source.json.
Для Gemma соответствующие подпапки содержат request.json, raw-responses.json и intent.json.
В comparison вариант E связан с каталогом accepted через PAIRS в creative_compare.py.
Вариант F хранит HTML и результаты проверки исходного текста. В editor находятся снимки
интерфейса и протокол. Папки trial, atlas, ed1 относятся к промежуточным опытам.

## Повтор в новом рабочем дереве

Используются Python проекта, проверенные локальные шрифты, установленные зависимости
frontend и Chromium. ROOT указывает на основную папку с принятыми QA-артефактами.
Запускать из нового экспериментального дерева без ранее созданных выходных каталогов.
Для backend-тестов использовать отдельный каталог. Не указывать путь к пользовательской БД.

```powershell
$root = 'D:\projects\prezentations'
$py = "$root\.venv\Scripts\python.exe"
$env:PYTHONPATH = (Resolve-Path backend).Path
$env:PLAYWRIGHT_BROWSERS_PATH = "$root\.cache\ms-playwright"
$env:PYTHONUTF8 = '1'
$prev = "$root\test-results\universal-canvas-v1"
$out = 'test-results/creative-v1'
& $py scripts/creative_probe.py
& $py scripts/creative_atlas.py --baseline "$prev/baseline" --output "$out/accepted" --only rollout choice system benefits metric risk lesson offer media essay dense
& $py scripts/creative_atlas.py --baseline "$prev/baseline" --output "$out/graphs" --only feedback routing
& $py scripts/creative_compare.py "$out/accepted" "$out/comparison"
Push-Location frontend
npm.cmd test -- --run
npm.cmd run build
Pop-Location
& $py scripts/creative_editor.py "$out/accepted" "$out/editor"
& $py scripts/check-shared-composition.py --fixture-root $root --output-root $out --stage parity
& $py scripts/check-kimi-review-extras.py --fixture-root $root --phase47 --output "$out/additional"
& $py scripts/check-integration-stabilization.py --phase after --context-adapters --output "$out/frozen"
$qa = 'test-results/universal-canvas-v1/baseline/phase47-final/media/source'
New-Item -ItemType Directory -Force -Path $qa
Copy-Item -Recurse -Path "$root/$qa/*" -Destination $qa
& $py scripts/check-universal-canvas.py --output "$out/pages"
& $py -m pytest -q backend/tests
& $py scripts/export-schemas.py --check
```

Следующий блок вызывает установленную локальную модель. Запускать при свободном
GPU и отсутствии одновременных заданий Kimi. Если полные исходные ответы сохранены
локально, для повторного рендера вместо вызовов модели доступен флаг --render-only.
Генерация модели не детерминирована. Проверка --replay сравнивает авторские IR.

```powershell
& $py scripts/creative_gemma.py "$out/accepted" "$out/gemma"
& $py scripts/creative_gemma.py "$out/accepted" "$out/alternatives" --alternative-to "$out/gemma"
& $py scripts/creative_verify.py $prev --replay
```
