# Kimi Editorial Composition v1.1 — experimental, opt-in

Phase 4.6.3 records `kimi-editorial-v1.1-stable.1`, preserving the same opt-in
flag and legacy default. It adds shared per-ID preservation gates and explicit
optional IR 1.18 object protection, and fixes upstream measured timeline rows.
Completed old native IR stays readable; old partial Editorial versions still
require their pinned implementation. See `PRESENTATION_IR.md` for protection
scope and `research/PHASE_4_6_3_PLAN.md` for the stabilization plan.

## Scope

`kimi-editorial-v1` is a separate measured editorial workflow on top of the existing semantic/artistic native IR. It is not a replacement for Composition v2, Adaptive Typography, Art Direction, Deck Director or image providers.

Phase 4.6.2 integration records implementation revision
`kimi-editorial-v1.1-review.1`. Independent defects, fixes and actual checks are
tracked in [research/KIMI_INDEPENDENT_REVIEW.md](research/KIMI_INDEPENDENT_REVIEW.md).
Partial runs require their recorded implementation; old completed native IR
remains readable. The API flag and legacy default do not change.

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

## Version 1.1 acceptance changes

- The unmodified source is an `original` candidate in the same browser batch and under
  the same hard gates. It wins outright or is retained when the best editorial score is
  less than 1.5 points higher. This margin is a conservative selection rule, not a claim
  of perceptual equivalence.
- Source intent is classified as title-first, statement-first, media-first, metric-first
  or diagram-first from the frozen composition/text/media structure. `intent_fit` affects
  ranking, and title/question is no longer converted universally into statement emphasis.
- Each slide report stores up to three high-scoring/Pareto native IR alternatives,
  including the original when useful. There is intentionally no apply endpoint yet.
- Left-anchored vertical processes use IR 1.17 with matching React/Chromium routing.
- Hero media uses a 608px full-height slot; supporting media uses 432×432. Grouped media
  also has a stacked alternative to avoid narrow columns and mid-word wrapping.
- Repeated non-process icons become quieter instead of forcing unrelated icon IDs.
  This reduces their visual dominance but does not pretend to create semantic diversity.
- Experimental CTA preferred size is at least 68px before measured length adjustment;
  the frozen production policy is not mutated.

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

- Additive IR 1.17 describes non-default connector anchors; legacy IR 1.15/1.16
  remains readable. No SQLite migration or automatic user-project rewrite.
- Approved text, stable IDs, semantic membership, connectors, user images, alpha metadata, image prompts/generation/effects and physical fonts survive.
- Normal save/undo/redo/export operate on ordinary editable IR.
- Per-slide input hashes and completed results checkpoint independently. Resume
  validates the authoritative compose input and implementation before reuse.
  Cancellation drains the in-flight CPU measurement before acknowledging resume.
- No new model, font, asset, network provider, scheduler or image workflow.
- Benchmark uses only owned archived QA inputs, never the production database or user projects.

## Reproduction

With the existing environment and installed Chromium:

```bash
python scripts/check-kimi-design.py \
  --source-root /path/to/LocalPresentation/test-results \
  --output test-results/kimi-design-review-v1.1
```

The script covers educational, technical and corporate paired decks, the 12-slide existing-media/alpha deck, a free artistic variant with actual local Trebuchet MS Bold/Arial faces, and the held-out backup-verification story. It writes baseline/candidate PDF, individual PNG, contact sheets, source/result IR, layout decisions, quality and performance reports per case. It performs zero model/GPU/network calls.

The v1.1 evidence archive is in ignored `test-results/kimi-design-review-v1.1/`; v1 remains separately retained. Generated artifacts are not committed. Every case includes a `comparison-contact-sheet.png` with legacy left/editorial right. See [research/KIMI_DESIGN_V1_1_INTEGRATION.md](research/KIMI_DESIGN_V1_1_INTEGRATION.md) for actual results, visual review and cases where the experiment is not better.

## Known limits

- Strategies are programmatic composition grammars, not a general constraint solver or proof of global optimality.
- Left-anchored vertical processes use matching React/Chromium routing. Other
  connectors retain the legacy automatic routing contract.
- Ordinary semantic panels/attached thin rules can be restyled by the opt-in
  workflow. Two-dimensional decorations and nontrivial effects are protected;
  the IR does not yet identify every manually styled semantic panel reliably.
- Repeated semantic icons may remain repetitive even at a better scale.
- The free art variant intentionally changes profile/palette/font faces; paired non-artistic cases preserve them exactly.
- Archived Gemma choices are inputs, not a fresh evaluation of Gemma prompt changes. Mock API tests verify orchestration only.
- Numeric scores must not be compared with Gamma or used without the retained visual review.
