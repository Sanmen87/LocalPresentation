# Phase 2 acceptance — 2026-12-04

Phase 2 now covers validated project documents, reference previews/gallery, cached local Vision analysis, editable scoped style profiles, design application and portable template provenance.

Passive SVG/HTML/CSS references are parsed into bounded allowlisted markup. Uploaded scripts, event handlers, foreign objects and external resources are discarded. Trusted Chromium runs with JavaScript and network access disabled. CSS-only references use a labelled demonstration slide. Original bytes and full extracted text remain in SQLite. Sampled PPTX previews support basic positioned text/shapes/raster pictures; groups, charts, masters and effects may differ. PDF is the appropriate input for faithful Office appearance. OCR and lossless Office conversion are outside this acceptance.

Extraction runs in a bounded subprocess with time/output limits and aggregate parent/descendant RSS/child-count monitoring. Windows asyncio may use a loopback wakeup socket. This is process/resource isolation, not an OS security sandbox. Reference lecture content is imported only by an explicit action.

The library imports/exports typed `.lps-template.json` packages with layouts, tokens, palettes, historical reference provenance and verified embedded local fonts. Font size/hash/embedding checks and slot/connector validation run before import; foreign raster references are rejected. Imports create new IDs and never overwrite existing templates.

Acceptance checks: **205 Windows backend tests**, **33 frontend tests**, TypeScript/Vite and Docker builds passed at the Phase 2 baseline. Linux passed **204 tests with one font-fixture skip**; after fixing Linux font lookup, that real embedded-font roundtrip passed separately in Linux. Native MOCK and production real-Gemma browser checks passed four passive preview formats, cached Vision analysis, profile editing/application, unchanged reviewed text, three-page PDF and portable-template UI roundtrip at desktop and 390px. Evidence: `test-results/phase2-complete-browser.json`, `phase2-profile.png`, `phase2-portable-mobile.png`, `phase2-complete.pdf`.

Production acceptance backup: `/studio/data/backups/before-workflow-80a3da2dffe54b4c82fcdfd241050223.sqlite3`. Exact comparison of all nine existing application tables confirmed **3 current user projects including trash and 40 templates** preserved after owned QA cleanup. User deletions since earlier backups were respected. App-owned Gemma instances were released. Phase 2 completion required no migration; its deployment baseline was **0013 / IR 1.8**.
