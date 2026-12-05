# Phase 4.2 — Adaptive Typography & Visual Hierarchy

## Plan before implementation

Branch `feature/adaptive-typography-v2` starts at accepted `18d683b`.
Freeze the saved Phase 4.1 seven-slide output plus twelve authored educational,
technical and corporate cases before changing runtime code. Use a separate QA
store and preserve identical approved text, images and custom font references.

The observed causes are fixed global body sizes, shrink-only fitting, text boxes
expanded to their whole allocation, container heights unrelated to intrinsic
content and scoring based on estimated text area rather than painted text.
Static uploaded fonts also declare weights 100–900, while OS font availability
differs between Windows editing and Linux export.

Chosen architecture: an opt-in composition 2.1 / typography 2.0 contract, native
text-role/span metadata, global role policies separate from local element sizes,
one browser session with bounded batched intrinsic font probes, content-sized
containers, measured hierarchy scoring and explicit embedded local font faces.
Keep the existing 100px IR size cap; the proposed ranges are starting guidance.
An additive IR revision accepts all previous documents; no existing run silently
switches contracts. Old Composition 2.0 remains separate.

Alternatives considered: generation-only metadata cannot support editable span
and container styling reliably; uniformly scaling all text does not establish
hierarchy; extra model calls per candidate/size would waste context and GPU time;
relying on OS font aliases would retain editor/export substitutions. None is the
selected approach. No new models/fonts are downloaded.

Files: new typography policies/layout/scoring/font-resolution modules and pilot
fixtures/scripts; schemas/migration, composition planner and pipeline, draft
tools, renderer, React SlideCanvas/fonts/properties/design controls, schema
snapshots, tests and implementation status. Preserve text/UUIDs/groups/links,
custom assets, ordinary revisions/undo and current resource leases.

## Contract and execution

The design request adds `typography_engine=v2` (default `legacy`) and one of six
`typography_profile` values. It requires semantic design and composition v2.
The run records composition **2.1**, typography **2.0**, and the complete global
policy before inference. Existing composition 2.0/Visual v1–v3 contracts keep
their old execution path. IR **1.14**, migration 0019, adds optional `text_style`
and shape `container_style`; the migration changes only stored version headers.
All native UUIDs, text, groups, connectors, media, fonts and effects survive.

The existing per-slide composition inference call gains `visual_emphasis`
values and an optional exact `emphasis_quote`; the model cannot return markup.
Quotes must occur in the approved text. Native source groups are annotated before
role assignment and font binding. Parallel cards default to a shared heading;
an explicit quoted paragraph can instead receive focus. A long paragraph inside
a card uses `lead`, rather than the minimum 44px hero size. This is a layout
decision, not a rewrite. Six spatial candidates retain the same assigned roles.

The renderer opens one Chromium context for all candidates. Round 1 creates
escaped, hidden text clones at up to six sizes per element and measures intrinsic
line heights/scroll extents. Canvas widths constrain small cards without
expanding every card to its entire allocation. Python chooses fitting sizes,
adaptive padding and content heights; comparisons/corporate profiles/process
nodes use equal heights and vertical centering. Round 2 measures final geometry,
overflow, painted line rectangles and actual font faces. Invalid geometry is
rejected per candidate, rather than aborting the whole set. The highest-scoring
valid candidate wins. All-invalid results fail with diagnostics and preserve
the saved presentation/source; no truncation or below-floor escape exists.

Cover/hero/closing/editorial may render an existing semantic container as
`plain`. Its native group, shape and connections remain; it no longer paints an
opaque card. Scoring still counts its internal space. Containers are never
deleted merely to obtain a better score.

Per-slide checkpoints retain the original input, selected IR, report and input
hash including the frozen typography policy. Resume reuses completed scenes,
composition specifications and layouts. Font snapshots contain owned immutable
assets and hashes; resume never silently re-resolves an OS alias. The ordinary
legacy shrink-only fitter is skipped after selection. GPU ownership and stage
leases are unchanged; there are no model calls per font size or candidate.

## Global roles and local decisions

These are educational-profile tokens for a 1280×720 canvas. Actual chosen size,
weight, spacing and exact quote marks remain in editable native elements.
Line-height bounds are preferred −0.08…+0.10, clamped to 1…1.6. Alignments are
left/center/right; allowed physical weights are 400/600/700, subject to the actual
embedded face. Not all roles need to appear on a slide.

| Role | Min / preferred / max px | Preferred weight | Line height |
|---|---:|---:|---:|
| display | 64 / 84 / 100 | 700 | 1.05 |
| hero_statement | 44 / 72 / 96 | 700 | 1.10 |
| cover_title | 56 / 76 / 96 | 700 | 1.05 |
| slide_title | 40 / 48 / 64 | 700 | 1.12 |
| section_title | 30 / 36 / 42 | 700 | 1.15 |
| card_title | 26 / 32 / 38 | 700 | 1.14 |
| lead | 28 / 36 / 44 | 400 | 1.22 |
| body_large | 28 / 32 / 36 | 400 | 1.26 |
| body | 22 / 28 / 30 | 400 | 1.28 |
| supporting_text | 20 / 24 / 26 | 400 | 1.28 |
| caption | 16 / 18 / 20 | 400 | 1.25 |
| eyebrow | 16 / 18 / 20 | 700 | 1.15 |
| quote | 36 / 52 / 64 | 400 | 1.18 |
| metric | 64 / 96 / 100 | 700 | 1.00 |
| call_to_action | 40 / 60 / 76 | 700 | 1.12 |
| footer | 16 / 16 / 18 | 400 | 1.20 |

The preferred size of cover/display/hero/CTA/quote falls by 0.28px per character
after 30, within role bounds. Short slide titles gain 8px; long titles lose 0.1px
per character after 70. This gives a target for real font probes, not a substitute
for measuring. There is no global multiplier. The existing IR cap remains 100px.

`TextStyle` version 2.0 stores role, dominant flag and at most eight typed spans.
Each span uses Unicode code-point offsets, an exact source quote and optional
physical weight/hex color. The editor uses React text nodes; export uses escaped
Jinja text. Editing the underlying text clears stale marks; template slot
replacement does likewise. Restyling maps mark colors through the palette.

## Local fonts

| Profile | Heading / body |
|---|---|
| corporate | Arial / Arial |
| editorial | Georgia / Arial |
| educational | Trebuchet MS / Arial |
| technological | Tahoma / Courier New |
| minimal | Arial / Arial |
| marketing | Georgia / Verdana |

Corporate reduces large preferred sizes by 8px and balances card heights;
marketing increases large preferred sizes by 8px; minimal uses regular large
headings. Explicit brief font overrides and existing custom asset IDs survive.
No more than the selected pair is introduced, apart from existing custom fonts.

Only existing local fonts are read: the six Windows families or installed Linux
Liberation faces. Linux substitutions are exposed in design settings and reports
and embedded as the actual owned WOFF2 face. Uploaded fonts use their original
asset IDs. FontTools checks Cyrillic, actual requested glyph coverage, physical
weight/italic/variable axes and SHA256; unsupported glyphs/weights fail clearly.
Static regular uploads cannot silently become bold. New-mode `@font-face`
descriptors declare real weights; `font-synthesis:none` applies in editor/export.
Chromium CDP verifies actual custom faces. The embedded body face also becomes
the theme inheritance font. Fonts are copied locally, never downloaded.

## Scoring and budgets

Content/identity/group/link/asset preservation, role size/style bounds, canvas
bounds, overflow, unplanned collisions and solid contrast are hard gates from
composition QA plus typography QA. Gradients still require visual review.

For valid candidates, `score = 100 × sum(weight × component)` with each component
in [0,1]. Clamp below means clamp to this range; means of empty sets are 1.

| Component | Formula / interpretation | Balanced | Hierarchy | Compact |
|---|---|---:|---:|---:|
| role_fit | mean clamp(1 − abs(size−target)/(target−minimum+4)) | .18 | .15 | .15 |
| dominance | clamp((largest focus / largest other − .9)/.7); media/diagram presence separately | .19 | .30 | .12 |
| levels | clamp((largest−smallest size)/28) | .13 | .20 | .10 |
| card_fill | mean clamp(1−abs(ink/card area−.5)/.5), including plain containers | .19 | .10 | .28 |
| balance | clamp(1−standard deviation(card heights)/mean height) | .08 | .05 | .10 |
| line_length | mean clamp(1−abs(characters/lines−44)/44), longer body/lead only | .10 | .08 | .10 |
| wrapping | mean clamp(1−max(0,lines−limit)/8), limit 4 titles / 10 others | .08 | .07 | .10 |
| profile | .7 × physical preferred-weight fit + .3 × model-preferred family match | .05 | .05 | .05 |

Painted area sums the union width of DOM Range rectangles on each actual text
line times its measured height. It is not the allocated box/card area and is an
approximation to painted glyph area, not a pixel mask. Card fill targets are
heuristics, not an instruction to fill every slide. Balanced weights select the
default output; all three weighted winners are saved for comparison.

Budgets are at most six spatial candidates, six size probes per native text
element and two batched measurement rounds in one browser context. Rendering
PNG/PDF and optional existing vision review are separate from candidate timing.
No automatic Vision Repair, Art Director or image batch generation is added.

## Reproduction and evidence

`scripts/check-typography-pilot.py --mode baseline` freezes a separate QA store
before changes; `--mode after` applies the new engine; `--mode benchmark` compares
both engines with the same embedded fonts/assets and storyboard. The immutable
pre-change PDF remains under `baseline/baseline.pdf`; root `baseline.pdf` is the
matched-font baseline. `--mode real` uses the installed Gemma through the normal
application and resumes its owned QA run; `--cleanup` removes only that project.
`scripts/smoke-typography.py` checks editor rendering, all embedded native text
faces, marks, undo/redo/save/reload, mobile bounds and exported PDF on an owned
copy, then removes it. No user project/template is used as a mutable test fixture.

Artifacts are intentionally ignored by Git under `test-results/typography-v2`:
old/new native IR, scene/spec fixtures, before/after PNG per slide, two PDFs,
comparison contact sheet, typography decisions, composition/quality/performance
reports, physical font manifest, three-weight comparison, editor captures and
real Gemma call/resource observations. See IMPLEMENTATION_STATUS for completed
checks and actual measurements; timings include their stated scope only.

The final isolated nineteen-slide ordered pair measured **16.0871s legacy /
14.9197s adaptive** candidate evaluation (wall sampling scopes 16.105s/14.938s).
Legacy opened 23 browser contexts/rounds; adaptive opened 19 contexts with 38
batched rounds and 2,278 font probes. Neither path called an LLM. Python process
CPU was 1.391s/2.516s; this excludes Chromium CPU. Python-plus-child-process RSS
peaks were 439,951,360/469,999,616 bytes, +30,048,256 bytes for adaptive. RSS can
double-count shared pages. This single baseline-then-adaptive observation is not
a general speedup claim; PDF/PNG exports are outside candidate timing.

## Observed visual result and limitations

Every final nineteen-slide PNG and all six real-pilot PDF pages were inspected
individually. Short authored cover: 52→76px; question: 52→84px; key thesis:
31→72px; warning: 31→66px; example metric: 28→96px; CTA: 31→58px. On the accepted
dense slide, a grouped body block changes 24→22px while labels become 28→32px;
this retains all text and establishes separation. The long Russian heading fits
at 43px across three lines. The custom Georgia regular face remains regular and
embedded, rather than receiving synthetic bold. `42 %` is authored QA content,
not a measured product benefit.

Cards now have padding/heights related to content; process nodes retain equal
heights and connector endpoints; comparisons can become free editorial groups.
The saved source placeholders on slides 3/4/6 remain placeholders, as required
for the identical-asset comparison. Short card slides retain intentional outer
whitespace. Repeated accent bars and some similar editorial arrangements remain;
this phase improves hierarchy, not the whole art direction of a deck.

Changing weights changes the winner on **7/19** slides: 2, 5, 6, 7, 12, 15, 17.
Hierarchy-heavy scoring tends to prefer a large boxed statement or narrower
media arrangement; compact/balanced often choose free editorial groups. On
slide 6 compact changes spacing rather than family. The saved per-candidate
components/winners make this sensitivity reviewable. Balanced is retained after
visual review; these heuristic scores do not establish commercial quality.

The installed `google/gemma-4-12b` pilot completed six scenes, six composition
specifications and six actual rendered-image reviews: **18 responses, zero
repair requests, 20,606 tokens, 138.291s reported provider latency**. Selected
layout evaluations total **5.4492s / 36 candidates / 6 contexts / 12 rounds**.
Two failed layout attempts were fixed and resumed: one candidate previously
aborted the set on geometry validation; a dense quoted card used the wrong
hero floor because group annotation followed role binding. Completed scenes,
specifications and the first two layouts were reused without extra inference.
Sampled attempt times are **126.460 + 2.180 + 48.266 = 176.906s**, excluding the
maintenance gap and separate export. This is a resumed diagnostic run, not a
clean end-to-end before/after speed comparison. Tests ran concurrently during
parts of it. Actual vision reported no issues, as did numeric QA, and native slide text/PDF were unaffected. Phase 4.3 corrected the earlier
mojibake attribution: UTF-8 JSON had been read by a diagnostic probe using the
Windows CP1251 default. Stored provider summaries are correct; no provider-side
corruption was established. Vision remains advisory, not proof.

Observed real-pilot named LM Studio RSS peaks at **15,189,348,352 bytes**,
sampling client peak **81,117,184 bytes**, host available RAM minimum
**1,590,124,544 bytes**. Client RSS excludes the Docker backend; named-process
RSS may double-count shared pages. GPU allocation/utilization was not reliably
measured and remains null, not zero. User-owned model instances are identical
before/after. No model downloads or image tasks were started.

Remaining bounds: at most 600 characters per native text element and existing
30-element slide limits; finite candidates can all fail on excessive density.
There is no arbitrary HTML, OpenType shaping editor, automatic custom-font
weight download, global Art Director or automatic Vision Repair. A static custom
font needs a separately available physical weight. Linux uses explicit local
Liberation substitutes where Windows font files are absent; new-mode assets
freeze that choice so editor and PDF agree.
