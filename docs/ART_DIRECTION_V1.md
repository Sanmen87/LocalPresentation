# Phase 4.3 — Art direction and visual grammar

## Plan before runtime changes

Branch `feature/art-direction-v1` starts at accepted Phase 4.2 `6164da6`.
Freeze its nineteen-slide IR, physical fonts, assets, per-slide PNG, PDF, QA
and hashes in separate ignored QA storage before changing the implementation.

Add an opt-in art-direction 1.0 / composition 2.2 workflow. Keep Visual v3,
composition 2.0/2.1 and typography 2.0 paths unchanged. ArtDirectionProfile is
linked by hash to DesignProfile and contains no competing palette/font tokens.
Six parameterized styles control native geometry, whitespace, panels, borders,
decoration, icons and image treatment. Typed observations extend existing
reference analysis/cache/evidence; no reference content becomes lecture text.

Extend the existing composition request with one typed grammar choice and known
semantic icon IDs. Compile that choice into native elements, then evaluate at
most six spatial candidates with existing two-round typography measurements.
Do not enumerate a Cartesian product or add per-candidate inference. Freeze
profiles, decisions and inputs in resumable checkpoints. Keep GPU leases intact.

Initial grammar set: connected cards, numbered steps, horizontal and vertical
process timelines; paired/open/emphasized comparisons; open/icon/accent/quote/
highlight statements; plain/numbered/icon/subtle/bento groups. A matrix is
deferred because current semantic scenes do not represent typed rows/cells;
before/after requires explicit source meaning rather than merely two groups.
Process explanations attach only to unique explicit node bullet references;
unassigned/ambiguous text remains shared. Comparison peers share roles/sizes.

Use a small original local path catalog (no additional dependency/download),
closed IDs and typed stroke/color/size. Render the same catalog in React and
trusted SVG export; persist editable icon elements, not supplied SVG markup.
Preserve semantic shapes as plain elements when their paint is suppressed.

Alternatives rejected: arbitrary generated HTML/CSS (unsafe and loses native
editing), another design planner (extra calls/duplicated authority), replacing
CompositionSpec (breaks separation), pairing bullets and nodes by count (false
semantics), CDN icons/new image/font downloads (unnecessary dependencies).

Risks: finite layouts may fail on dense text; equalizing peers can reduce size;
new icons consume the existing 30-element budget; references are approximate;
native icon parity and templates require additive IR compatibility; provider
mojibake needs diagnosis rather than blind recoding of approved content.

Affected files: new art contracts/profile/grammar/QA/icon catalog modules;
schemas/migration, reference analysis/providers, existing composition planner,
typography integration, pipeline/checkpoints, image prompt provenance and draft
tools; React design controls/native icon rendering/editor; schema snapshots,
tests, QA scripts, architecture/API/IR/status documentation.

Acceptance: same nineteen slides and assets; process atlas (at least three),
paired/open comparison, short thesis in multiple styles, corporate/editorial/
technical decks with identical storyboard; individual PNG/PDF inspection,
real local Gemma/reference/encoding diagnostics, measured CPU/RAM/time/calls,
full existing tests and browser/export checks. No commercial-quality claim from
scores alone; report cases where art direction does not help.

## Implemented architecture and compatibility

`art_direction_engine=v1` requires semantic design, composition v2 and adaptive
typography. Defaults remain legacy. The run freezes art direction **1.0**,
composition **2.2**, typography **2.0**, DesignProfile, global/per-slide art
profiles, reference evidence and native inputs. IR **1.15**, migration 0020,
adds closed native icon IDs/badges and artistic composition; old 1.0–1.14 inputs
upgrade in memory, and migration changes only stored project/run headers.
Existing Visual v1/v2/v3 and composition 2.0/2.1 keep their paths.

ArtDirectionProfile links to DesignProfile by SHA256 and contains **no competing
palette or font pair**. Explicit user typography/assets and current colors
remain authoritative. Artistic typography direction is advisory; the existing
measured role policy selects physical sizes/weights. Six presets control spatial
preferences, density/whitespace, geometry, cards/borders/decor, icon style,
process/comparison/statement/groups and imagery medium/light/saturation/
composition/consistency. Palette/font changes are not the style differentiator.

The existing composition request gains ONE GrammarSpec and known icon IDs/purpose.
The model never proposes coordinates, arbitrary SVG, HTML, CSS or scripts. The
compiler augments the private input with deterministic native icons, retains all
existing text/shapes/media/UUID links, then pairs that grammar with at most six
spatial proposals. Profile families join the existing list within that cap:
there is no Cartesian product or extra per-candidate/size inference. The shared
typography engine measures candidates in one context/two rounds. Existing hard
content/identity/asset/font/group/overflow/contrast gates plus icon-collision
checks reject invalid variants. All-invalid results preserve saved content.

Score is **80% existing measured typography + 20% art soft score**. Art components
are 25% preferred-family match, 25% semantic fit, 20% comparison peer parity,
15% icon consistency and 15% restraint/card policy. Negative reference grammar
preferences reduce semantic/restraint scores. Icon count itself earns no points.
These are heuristics, not proof of artistic quality; typography measurements and
readable floors remain authoritative.

Checkpoints hash frozen art profile, native input, spec, DesignProfile and
typography policy. Scenes/specs/layouts resume independently. Final IR stores
global/per-slide snapshots; scoped draft tools and image prompts reuse the target
slide's profile. GPU admission and resource leases are unchanged.

## Native visual grammar

- Processes: connected cards, numbered steps, horizontal timeline with numbered
  badges, vertical timeline. Numbering is an editable local vector glyph, not
  fabricated source text. Existing connector endpoints survive.
- Comparisons: paired cards, open columns, emphasized alternative only with an
  exact approved source quote. Equivalent peers share roles and the largest
  common measured size that fits both. Longer prose is left aligned.
- Statements: open, semantic icon, accent panel, editorial quote, highlighted
  phrase. No attributed quotation/name/date is invented. Marks use existing safe
  spans. An empty icon choice resolves to an open statement.
- Groups: plain, numbered, semantic icon, subtle panels and bento. Icon-led groups
  without selected IDs resolve to plain groups, rather than random decoration.

Matrix and before/after are deferred until scenes represent cells or chronology;
additional alternating/icon-led process variants are not advertised. Media
families still place all existing images; art direction does not generate them.

Semantic shapes are retained as native plain containers when paint is suppressed,
including diagram nodes and old accent decorations. The editor offers fill
visibility and icon ID/color/stroke/badge/geometry controls; ordinary revisions,
layers, undo/redo and save/export still apply. The sixteen-path original catalog
uses project MIT terms, is shipped in Python packaging and parity checked against
React's copy. Model data cannot add paths or external resources.

Process explanation attachment uses unique explicit node.bullet_indices only.
The fresh private semantic deck can split a shared paragraph into its original
verbatim approved bullets, retaining deterministic IDs and group links.
Duplicate/ambiguous/unassigned references remain shared. Equal counts never
establish a relationship. Frozen examples with no explicit links keep their
shared explanations; that is deliberate.

## References, image direction and encoding

The existing passive PDF/PPTX/raster extraction/preview path is reused. Analysis
with `art_direction=true` stores 2.0 observations and caches by content hash,
page, provider, model and mode; ordinary analysis retains its 1.0 cache. Typed
observations describe layout/cards/borders/whitespace/accents/typography/imagery/
icons/decor/process/comparison/proportions. Unobserved process/comparison may be
null, preserving preset choices. Existing priorities/scopes and layout/imagery
switches apply; negative references are preferences to avoid. Observations are
editable and snapshotted with provenance. Reference claims do not enter lecture
content without explicit import. Reference pictures are not copied into decks.

User-triggered image jobs in template palette mode freeze art profile, placement
and ratio alongside DesignProfile. Canonical positive/negative prompts remain
unchanged. Effective positive prompt adds medium, lighting, saturation, palette,
treatment, placement and meaningful purpose; effective negative guidance enters
the existing Comfy graph. Both effective prompts/art hash are provenance.
Bounds errors are explicit, not truncation. Legacy image jobs keep their input
contract; custom palette mode opts out. There is no automatic image batch.

Provider diagnostics record response hash, suspicious-string count and whether
raw UTF-8 JSON equals HTTPX's decoder, without storing prompts/reasoning or
silently recoding content. The UTF-8→CP1251 corruption pattern is tested against
ordinary Russian. Phase 4.3 reproduced the old symptom by decoding valid stored UTF-8 JSON as
CP1251: the diagnostic reader, not the saved provider text, caused the earlier
report. Current eighteen raw responses match UTF-8/HTTPX with no suspicious
strings. encoding-report.json records the reproduction and correction. No Vision Repair.

## Reproduction

The ignored `test-results/art-direction-v1/baseline` freezes nineteen slides and
baseline-manifest.json hashes. `scripts/check-art-direction.py` uses that IR and
the separate Phase 4.2 QA font store to create three same-font/palette/media
decks, a ten-example atlas, PNG/PDF/contact/decision/quality/performance reports.
The technical fixture supplies a few explicitly authored semantic icon choices;
these CPU fixtures are not new model inference. `scripts/check-art-pilot.py`
uses actual installed Gemma through normal APIs on a named owned project, tests
Gamma page 10 analysis/cache and resumes the same run. Cleanup removes only that
owned project. Tests never change existing user presentations/templates.

The supplied II-bez-magii.pdf is one reference: open columns, thin card edges,
restrained surfaces, icons adjacent to meaning and concrete side imagery. It is
not the only fixture or a copied template. Saved lecture, educational cases,
technical density, corporate comparison and custom font remain in acceptance.

## Acceptance results, 2026-12-05

The final runtime is deployed on localhost:8080. After text approval, enable
semantic design, Composition Engine v2, adaptive typography, then
**«Художественное направление»** and choose one of six styles. It remains opt-in;
existing projects/runs retain their saved workflow. Reference observations have
a separate **«Художественный анализ»** action and editable typed controls.

The frozen nineteen-slide baseline is unchanged (manifest hashes verified).
Corporate, editorial and technical decks each retain all original element IDs,
82 exact text elements, four media blocks/canonical prompts/effects, the same
palette and physical fonts, and connector identities. All 57 rendered style
pages, ten atlas pages and six real Gemma pages were individually inspected.
The full notes are in `quality-report.json`, not just the contact sheet.

| Layout observation, 19 identical slides | Selection time | Python + children peak RSS | Model calls |
| --- | ---: | ---: | ---: |
| Typography v2 baseline | 16.1846s | 468,144,128 bytes | 0 |
| Corporate | 13.5232s | 475,439,104 bytes | 0 |
| Editorial | 13.2365s | 473,493,504 bytes | 0 |
| Technical | 14.3027s | 475,557,888 bytes | 0 |

This is one ordered sequential observation, not evidence of a general speed
advantage. Each art deck uses nineteen browser contexts / thirty-eight measured
rounds, no extra candidate/size inference, at most six candidates per slide.
Selection uses the maximum valid measured score, verified in saved reports.

Actual installed Gemma 4 12B produced six scenes, six composition proposals and
six rendered vision reviews: 18 responses, zero schema repairs, 23,326 prompt
tokens + 2,574 completion tokens = 25,900, summed provider latency 413.412s.
Layout selection took 7.822s (36 candidates, six contexts, twelve rounds).
One additional actual reference observation on Gamma page 10 returned 270
completion tokens; repeating it hit the cache. That reference call is separate
from run telemetry. Palette/font influence was explicitly disabled for this
reference to keep the QA deck's authoritative choices.

The pilot resumed after a GPU-ownership interruption, reusing completed semantic
checkpoints. Its two active observation intervals total 593.202s; the gap is
excluded. User Gemma/Comfy activity overlapped and caused paging: minimum host
available RAM 78,954,496 bytes, named LM Studio RSS peak 17,446,035,456 bytes.
RSS may double count shared pages, QA-client RSS excludes Docker backend, and
peak VRAM/GPU utilization were not measured. These are resource-pressure
observations, not a clean model-speed/engine-overhead benchmark. User-owned
model instances were unchanged. No own real image generation was performed.

Visual improvements are concrete but bounded: process orientation/badges,
comparison panels/open peers, semantic editable icons and panel/plain grouping
give different compositions using the same content and colors. Original media
is retained rather than recolored. Frozen ambiguous process explanations remain
shared; the actual pilot's explicit source links correctly attach each bullet.

Remaining visual weaknesses:

- Frozen slide 6 technical packs too much text into narrow columns beside
  media. Passing geometry checks does not make it the better design.
- Editorial quotation ornaments are often unnecessary on covers, questions or
  a number (slides 8/9/16); the small quotation glyph can look decorative.
- The real pilot's long side heading on slide 5 wraps excessively. The wide
  heading in the frozen comparison is preferable despite both passing bounds.
- One real vision warning remains: card title/body distinction relies heavily
  on weight on pilot slide 4. There is no automatic vision repair.
- Minimal and technical naturally converge for some short statements; six
  parameterized directions do not guarantee six radically different slides.
- Actual pilot icon proposals had empty IDs. Its artifacts retain the original
  `icon_statement` naming and open geometry; the final compiler resolves that
  empty request explicitly to `open_statement`. Semantic glyph examples are
  authored CPU fixtures, not evidence of successful model icon selection.
- Matrix/before-after and richer branching remain deferred. Unknown manual
  shapes are preserved, so ambiguous decoration can still require manual edits.

Final Linux backend: 317 passed / one existing source-parity skip (235.77s).
Windows full suite before the final two added regressions: 316 passed (428.80s);
final focused art suite including them: fourteen passed (36.68s). Frontend:
52 passed (8.87s), production builds and thirteen schema snapshots passed.
Production browser checks covered nineteen-slide native rendering/font embedding,
icon editing, highlight undo/redo/save/reload, PDF and 390px mobile; separate
standard three-slide smoke passed generation/edit/redesign/reload/PDF, no JS
errors. Migration 0020 and exact comparison of all ten tables against the fresh
deployment backup passed after owned fixture cleanup: four user projects and
forty templates unchanged. No commercial-quality claim follows from these tests.

Deliverables under `test-results/art-direction-v1`: `baseline.pdf`,
`art-direction.pdf`, `visual-grammar-atlas.pdf`, `style-comparison.pdf`,
`comparison-contact-sheet.png`, `art-direction-profile.json`,
`visual-grammar-decisions.json`, `presentation-ir.json`, `quality-report.json`,
`performance-report.json`, plus `encoding-report.json`, per-style IR/reports/
PNGs, frozen source hashes, actual-model artifacts and browser reports.
These generated local QA artifacts remain ignored by Git; no user documents,
font files, models or databases are included in the source commit.
