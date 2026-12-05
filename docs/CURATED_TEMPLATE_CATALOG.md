# Curated template collection

The December 2026 collection adds twenty original TemplateSpec v2 families to the existing twenty. Each has eight named layouts, four alternative palettes plus its original palette, a heading/body font pair and editable native IR decorations. No external fonts or raster assets are bundled. Actual image generation remains a separate phase.

The research references were the [Gamma template catalog](https://gamma.app/ru/templates#browse-all), [Slidesgo minimalist collection](https://slidesgo.com/minimalist), [Slidesgo Minimalist Business Slides](https://slidesgo.com/theme/minimalist-business-slides) and [SlideSpeak Atelier](https://slidespeak.co/slide-design-prompts/prompts/atelier). Gamma's overview and categories were accessible, but individual template pages and image-proxy previews were unavailable through the research tool. The two latter cover previews were visually inspected. These references informed broad principles such as editorial typography, ample margins, structured modules and portfolio framing; source slide assets/code were not imported. This is a curated selection, not a measured popularity ranking.

| Topic | New families |
| --- | --- |
| Education | Исследование · Доказательство; Урок · Конспект; Практикум · Стикеры; Академия · Тезис |
| Business | Venture · Старт; Годовой отчёт · Баланс; Стратегия · Маршрут; Консалтинг · Решение |
| Technology | SaaS · Продукт; Нейро · Спектр; Данные · Сигнал; Терминал · Протокол |
| Creative | Журнал · Полоса; Бренд · Акцент; Ателье · Пространство; Портфолио · Кадр |
| Focus | Швейцарская сетка; Манифест · Контраст; Баланс · Воздух; Событие · Импульс |

The catalog API and mirrored index share an explicit order: the new twenty, the five previous use-case families, saved user styles, then the original fifteen. Mutable topic/category changes do not change authored rank, fonts or snapshots. The library preserves API order instead of sorting alphabetically. The compact design picker keeps free LLM design creation first and places the three legacy presets at the bottom. Search and topic filtering preserve collection order.

Migration 0013 only inserts twenty deterministic IDs from `template_catalog_curated.json`. Existing templates, project data, revisions and immutable generation snapshots are unchanged. Metadata such as `catalog_collection` and `catalog_order` is derived from the authored catalog, so no project/IR migration is required. Deleted old library items are not recreated.

Authoring source: `scripts/author-curated-catalog.py`. Render/export evidence: `scripts/check-template-catalog.py` produces forty covers, 120 sample pages and a contact sheet. It validates IR in batches within the 100-slide bound and merges only final PDFs. `scripts/check-curated-layouts.py` measures all 800 combinations (20 families × 8 layouts × 5 palettes), using a real approved lecture excerpt when available. `scripts/smoke-curated-catalog.py` checks the library and design picker, order/search/topics, palette/font overrides, unchanged text, PDF and 390px mobile on an owned project which it removes afterward, without model inference.
