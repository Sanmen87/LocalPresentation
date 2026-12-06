# Fresh-clone reproducibility: migration data missing from Git

## Подтверждённая проблема

При проверке Kimi Editorial v1/v1.1 чистый worktree не мог выполнить стандартные backend tests: Alembic останавливался на миграциях 0006/0007, потому что authored JSON-файлы отсутствовали в commit, хотя присутствовали в локальной установке.

Это не дефект experimental engine и не ошибка тестового сценария. Проблема воспроизводится независимо от него.

Проверка исходного base commit:

```bash
git ls-tree -r --name-only 150294c0488a5572b6b6f4740f903535546a7cb3 backend/app/migrations/data
```

Команда возвращает пустой результат. При этом `.gitignore:23` содержит общее правило `data/`, которое также захватывает `backend/app/migrations/data/`.

## Четыре необходимых файла

SHA256 зафиксированы по существующим локальным authored files; это не новые данные и не пользовательские презентации.

| Файл | Bytes | SHA256 |
| --- | ---: | --- |
| `soft_corners.json` | 5,548 | `fcfbc07690a62be580090f341100e37e30d72e4bd5580c3222af149cad0bd05d` |
| `template_catalog.json` | 157,368 | `ee393b004bfa4c9616f5cbace17b8a1e84edca8f63d59fa60a5b824069489fe4` |
| `template_catalog_curated.json` | 1,051,069 | `86ca2a89c9d2326b14ceb9941679f658dd8e3e8d52555c5ed320652e7d965f56` |
| `template_catalog_expansion.json` | 241,140 | `ef403d0fb2d01588e4e86177b7e17ca6615a87b51d405b9a7236ced39583f406` |

Использование в коде:

- `0006_gradient_backgrounds.py` читает `data/soft_corners.json`;
- `0007_template_catalog.py` читает `data/template_catalog.json`;
- последующие catalog migrations используют curated/expansion JSON.

## Что сделано в эксперименте

Файлы скопированы без изменений из локальной установки в ignored `backend/app/migrations/data/` отдельного worktree. Это позволило выполнить реальные миграции и полный backend suite, но **не решает fresh clone** для другого разработчика.

В experimental diff отсутствует unrelated fix этих файлов. Документирование не должно создавать впечатление, что ветка самодостаточна без них.

## Рекомендации основной команде

1. Добавить четыре authored JSON в Git как обычные текстовые файлы; Git LFS не нужен при их размере.
2. Сузить общее правило `data/` или добавить явные исключения:

   ```gitignore
   !backend/app/migrations/data/
   !backend/app/migrations/data/*.json
   ```

   Проверить фактические ignore-правила через `git check-ignore -v`, а не полагаться на ожидание.
3. Хранить рядом manifest с SHA256 и source/revision каталога; миграции должны проверять hash перед seeding, чтобы повреждение authored data было явным.
4. Добавить CI job, который начинается с нового clone, а не от runner workspace cache:

   ```bash
   git clone --no-local <repository> fresh-clone
   # установить locked Python dependencies и Chromium штатно
   python -m pytest backend/tests
   ```

5. Отдельно проверять смонтированный/пустой `data/`: authored migration inputs должны находиться внутри package/repository, а не зависеть от production volume.
6. После исправления удалить локальные workaround-копии и повторить полный backend run. Не менять существующие SQLite rows/template IDs при этом.

## Остальные условия воспроизводимости benchmark

- `scripts/check-kimi-design.py` требует явный `--source-root` с owned archived IR/fonts/rasters; он не должен silently читать production SQLite.
- Отсутствующие archived fonts восстанавливаются только по точному SHA256 из перечисленных owned archives; иначе benchmark падает с явной ошибкой.
- Нужны существующий locked Python environment и Chromium. LLM/GPU/network AI calls не требуются.
- Генерируемые `test-results/` не коммитятся; для долгосрочного acceptance следует хранить manifest с hashes и использовать отдельный artifact archive/release storage основной команды.
