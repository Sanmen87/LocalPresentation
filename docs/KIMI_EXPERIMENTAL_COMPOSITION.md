# Kimi Editorial Composition v1 — experimental, opt-in

## Scope

`kimi-editorial-v1` is a separate measured editorial workflow on top of the existing semantic/artistic native IR. It is not a replacement for Composition v2, Adaptive Typography, Art Direction, Deck Director or image providers.

The implementation addresses the audited fixed title/content bands, small statement typography, 122px process strip, 26px semantic icons, repeated painted cards and preference-heavy ranking. The audit and alternatives are in [research/KIMI_DESIGN_AUDIT.md](research/KIMI_DESIGN_AUDIT.md).

## Activation

`POST /api/projects/{id}/design` accepts:

```json
{
  "semantic_design": true,
  "composition_engine": "v2",
  "typography_engine": "v2",
  "art_direction_engine": "v1",
  "experimental_design": "kimi-editorial-v1",
  "include_images": false
}
```

The default is `legacy`. Enabling the experiment without Composition v2, Typography v2 and Art v1 returns 409. Deck Director and visual asset orchestration remain optional and retain their own prerequisites.

The experiment runs as the checkpointed `experimental_design` stage immediately before QA, after `media_compose` when assets are enabled. `GET /api/runs/{id}/visual` exposes `experimental_design_report`. No UI control was added for this research-only API flag.

## Algorithm

1. Read a private copy of the completed native slide. Never call an LLM or GPU.
2. Derive available strategies from actual semantic kind, group count, character count, endpoint position and existing media:
   - open/offset covers and closings;
   - offset/centered statements and wide dense prose;
   - open/painted/stacked peer groups and comparisons;
   - horizontal/vertical processes;
   - full-height hero and supporting media on either side;
   - bottom media for a compatible process.
3. Allocate geometry by strategy and content, rather than reusing a common content band. Preserve every original element ID, text, group, connector endpoint, font and image contract. Generated semantic panel borders may become plain in open strategies; raster effects are never changed.
4. Preserve or assign native typography roles, including exact observed numeric `metric` roles. Use the frozen physical fonts and existing role policy.
5. Probe at most six sizes per text in Chromium. The existing bounded helper runs one browser session and two measurement rounds per slide. `fixed_group_widths` prevents incidental natural-width shrinkage when peer geometry must remain equal.
6. Apply the existing content/media/font/overflow/bounds/collision/contrast hard gates. Invalid candidates are reported individually.
7. Rank valid, spatially different candidates with separate hierarchy, focal scale, optical balance, grouping, line length, alignment, density appropriateness, media integration, restraint and adjacency components. Pareto flags are recorded. The score is an explainable heuristic, not an artistic certificate.
8. If no candidate passes, retain the original slide and record `baseline_fallback` instead of breaking the production run.

## Compatibility and resources

- No IR schema-version change or SQLite migration. Only `Presentation.generation['experimental_design_version']` and run artifacts are added.
- Approved text, stable IDs, semantic membership, connectors, user images, alpha metadata, image prompts/generation/effects and physical fonts survive.
- Normal save/undo/redo/export operate on ordinary editable IR.
- Per-slide input hashes and completed results checkpoint independently. Resume validates the frozen input and does not recompute completed slides.
- No new model, font, asset, network provider, scheduler or image workflow.
- Benchmark uses only owned archived QA inputs, never the production database or user projects.

## Reproduction

With the existing environment and installed Chromium:

```bash
python scripts/check-kimi-design.py \
  --source-root /path/to/LocalPresentation/test-results \
  --output test-results/kimi-design-review-v1
```

The script covers educational, technical and corporate paired decks, the 12-slide existing-media/alpha deck, a free artistic variant with actual local Trebuchet MS Bold/Arial faces, and the held-out backup-verification story. It writes baseline/candidate PDF, individual PNG, contact sheets, source/result IR, layout decisions, quality and performance reports per case. It performs zero model/GPU/network calls.

The current evidence archive is in ignored `test-results/kimi-design-review-v1/`; generated artifacts are not committed. See [research/KIMI_DESIGN_REPORT.md](research/KIMI_DESIGN_REPORT.md) for actual results, visual review and cases where the experiment is not better.

## Known limits

- Strategies are programmatic composition grammars, not a general constraint solver or proof of global optimality.
- Vertical process connectors attach to the centers of native node shapes; arrows can look detached from left-aligned labels.
- Repeated semantic icons may remain repetitive even at a better scale.
- The free art variant intentionally changes profile/palette/font faces; paired non-artistic cases preserve them exactly.
- Archived Gemma choices are inputs, not a fresh evaluation of Gemma prompt changes. Mock API tests verify orchestration only.
- Numeric scores must not be compared with Gamma or used without the retained visual review.
