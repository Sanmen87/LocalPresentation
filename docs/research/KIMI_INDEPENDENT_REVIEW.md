# Phase 4.6.2 — Independent Kimi Editorial v1.1 review

Status: independent checks and integration in progress, 2026-12-06.
Source reviewed: `5791f9d` (`4d22fb7` plus v1.1 refinements), base `150294c`.
Integration branch: `integration/kimi-editorial-v1.1`. No merge to main.

## Review plan and scope

1. Read the five audit/report/contracts, actual diff and archived native artifacts.
2. Independently reproduce missing migration inputs and their exact hashes;
   fix packaging in a separate commit and run migrations/full suite on a clean
   clone, with no copied workaround inputs.
3. Replay the six-case benchmark before changes; add adversarial native-IR,
   original/alpha, user-object, fallback, connector and checkpoint tests.
4. Fix bounded integration defects, retain legacy defaults, providers and GPU
   ownership; replay benchmark and inspect actual rendered results.
5. Real installed-Gemma E2E on owned QA projects through the one running backend;
   existing Qwen assets reused without generation. Browser/editor/export and
   interruption/resume checks. Record unavailable checks separately.
6. Document findings, actual metrics and plans for alternatives/CanvasSpec/shared
   strategies. No alternatives UI, Rich Design or Document Flow implementation.

Affected integration files: experimental_engine/layout/quality, pipeline,
schemas, existing typography measurement hook, tests, generated schemas and
review/status documents. Providers/workflows/resource manager remain unchanged.

## Confirmed defects in the reviewed source

Original-source line references below refer to commit `5791f9d`, before fixes.

| Severity | Finding | Source | Independent evidence |
| --- | --- | --- | --- |
| P1 | The `original` candidate runs alpha enlargement and may acquire a new composition contract; it is not the unchanged baseline | `backend/app/experimental_engine.py:28`; `experimental_layout.py:139` | `test_original_cutout_is_measured_without_any_geometry_change` fails against original code with real Chromium |
| P1 | A valid user decorative shape attached to a semantic group is collapsed to a four-pixel rule; effects/appearance can be discarded | `backend/app/experimental_layout.py:271` | `test_user_decorative_shape_is_not_collapsed_or_restyled` fails against original code |
| P2 | A native slide without a title raises uncaught `StopIteration` instead of conservative fallback | `backend/app/experimental_layout.py:136` | `test_native_slide_without_title_falls_back_without_losing_content` fails against original code |
| P1 | Fresh clones lack four authored migration inputs | `.gitignore:23` | Clean Git tree has no inputs; existing migration readers require them. Independent bytes/hashes match the audit |
| P2 | Resume compares the saved input with its own hash instead of the authoritative compose input | `backend/app/pipeline.py:549` | Code inspection; adversarial checkpoint verification being added |

Before-fix evidence: `test-results/kimi-independent-review/confirmed-defects-before.xml`
(three failing independent checks). Unmodified benchmark replay completed all
45 pages/six cases with zero reported overflow/fallback; this did not expose the
adversarial failures above and is not sufficient acceptance by itself.

## Reproducibility repair

Independent commit `03fb1d3` changes only ignore/attribute rules, the four exact
authored inputs, their manifest/readme and a verification test. Original CRLF
bytes are deliberately preserved with explicit `-text` attributes. Broad runtime
`data/` directories and unreviewed migration files remain ignored. No migration
logic, existing databases or template UUIDs are changed.

Fresh clone: `.cache/kimi-review/fresh-clone`, created with `git clone --no-local`
at that commit. Installed dependency environment and Chromium cache are reused,
not migration workarounds. `app.__file__` is asserted inside the clone. Fresh
migrations reached `0020` and all 40 seeded IDs exactly match authored catalogs.
Full suite result is pending; JUnit output is stored separately from source.
