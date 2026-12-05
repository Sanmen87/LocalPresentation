# Deck Visual Director v1 — Phase 4.4

## Plan before implementation

Branch `feature/deck-visual-director-v1`, accepted source `3eda4ae` (Phase 4.3).
Freeze the complete Phase 4.3 acceptance directory and its source hashes before
runtime changes. Keep Gamma's supplied PDF as a passive reference, not assets.

Observed path: approved storyboard -> DesignProfile + ArtDirectionProfile ->
one VisualSceneV3 call per slide -> one Composition 2.2 call per slide -> native
semantic elements -> at most six measured candidates / two rounds -> optional
vision -> SQLite + mirror -> the same IR in editor/export. There is no global
visual scenario. Artistic family/grammar preferences are repeated for every
slide; measured fitting accepts long side headings and narrow grouped text even
when they are unattractive. Grammar is selected before candidate ranking.
Icons are optional closed IDs without semantic descriptions or shortlists in
the actual Phase 4.3 prompt: empty IDs are a legal and easy local-model answer.

1. Add an opt-in versioned global stage after profiles and before semantic
   scenes. It consumes approved titles/purposes/bullets, audience, bounded
   presentation goal, profile/reference observations and actual resource limits,
   never the source lecture. A compact deck uses one call. Large decks use one
   common strategy plus bounded sections, reusing strategy/section checkpoints.
   Context is checked, never silently truncated; do not switch models/contexts.
2. Typed DeckVisualPlan owns narrative roles, rhythm, allowed preferences and
   resource intentions, not content/colors/fonts/coordinates. Position links to
   the frozen storyboard hash. All 17 roles and seven resource intents have
   closed values. Versioned resource entries prepare future image batching but
   cannot launch it. Existing image policies override model preferences.
3. Inject the frozen plan into existing semantic/composition calls. Reuse art
   grammar and typography engines. Retain every existing native/media element;
   only freshly planned optional auto images may be omitted. Add semantic local
   icon descriptions/shortlists; no suitable icon remains a valid choice.
4. Extend the existing bounded ranking with adjacent-slide history, soft plan
   preference and measured narrow-column/long-heading penalties. Hard geometry,
   text/group/media retention and font constraints remain authoritative. Record
   all deviations, rather than forcing unsuitable preferences. No model calls
   per candidate. Optional family locks filter candidates and fail safely if
   unreadable, with saved prior presentation unchanged.
5. Reuse DesignStep and VisualReport for opt-in, per-slide family locks and a
   readable scenario/resources/reasons/quality view. Persist immutable plan in
   run artifacts and string generation metadata; additive Brief fields need no
   IR geometry/version change or migration. Keep legacy resumes untouched.
6. Tests: contract/coverage/context/section resume/locks/media/data/icon safety,
   old workflows; frontend toggles/report; production browser/export. Compare
   three complete educational/technical/corporate decks, including a new held-out
   storyboard. Use the actual installed Gemma and original approved material;
   retain matched baseline/candidate PDF/PNG/IR/scenes, plans, resource decisions,
   quality and actual timing/token/RAM reports. Inspect every rendered slide and
   the whole deck, distinguish measured facts from aesthetic heuristics.

Alternatives rejected: a second semantic/typography engine, generating full
HTML/SVG, a model call per candidate, random layout rotation, forced icons,
automatic raster batches, a vision-repair loop, adding models/fonts. A finite
strategy+section plan is preferred to resending a long lecture for each batch.

Risks: global preferences can conflict with later scene classification; report
and relax only soft preferences. Neighbour scoring is a bounded greedy pass,
not an exhaustive solver. Model output budgets limit section size. Thin icon
catalog can legitimately produce no match. Current native data visualization
supports an approved metric, not invented chart series. Intentional whitespace
is not an error by itself. Original user assets are never deleted to improve a
score. Local model/resource pressure can dominate timings; report uncertainty.

Affected files: new director contracts/planner/ranking/report modules and tests;
schemas, pipeline, composition planner, visual planner, art-engine extension,
mock provider, visual API; React types/design options/report and tests; schema
snapshots; owned QA scripts; AGENTS, README, architecture/API/IR/pipeline/status
documentation. GPU lease implementation and image-task execution stay unchanged.

## Runtime contracts and bounded decisions

The new workflow flag is `deck_director=v1`, requiring semantic design,
Composition v2, Typography v2 and Art Direction v1. Recorded stages add
`deck_visual` after a custom design (when present) and before `visual`.
IR stays 1.15 / Composition 2.2 / Typography 2.0 / Art 1.0; no geometry contract
or stored user data migration is needed. The new stage snapshot is validated
DeckVisualPlan 1.0 in run artifacts and string generation metadata. An input
SHA binds the exact approved outline, compact goal/audience, policies, locks,
profiles and reference snapshot. It also participates in layout checkpoint
hashing. Legacy hashes remain byte-for-byte unchanged when Director is absent.

The planner never receives source_text or full lecture-sized legacy topic.
Compact topic (at most 1000 characters) supplies the goal; otherwise the project
title does. Full approved title/purpose/bullets enter visual planning. Notes and
image prompts are preserved in storyboard but not resent as lecture context.
For at most min(8, output_budget/440) slides, one request returns the whole plan.
Larger decks first plan one common strategy/section partition from every title
and purpose, then send full approved bullets in bounded batches plus that frozen
strategy and two prior intentions. Successful strategy/sections checkpoint
individually; resume never silently replans them. Each call checks estimated
messages + JSON schema + output reserve against the selected context. Oversized
requests fail explicitly; no text is truncated and no model/context switched.

Policies and per-slide family locks override suggestions with recorded reasons.
Fresh auto images may be omitted before they become IR; existing media elements
are always retained by the existing hard gate. `required` still requires an
image block. Resources describe purpose, priority, placement, ratio and exact
numeric source quotes but cannot start ComfyUI. Native numeric emphasis is
supported; arbitrary chart series are not, and that limitation is reported.

Existing semantic/composition requests receive the strategy and local intent.
Native grammar/roles consume compatible preferences; incompatible grammar is
recorded, not forced on different semantic groups. The local icon catalog has
ten described semantic symbols (quote/numeric markers are not recommendation
matches). Keyword stems retrieve at most five relevant IDs; only the model
chooses them, and no match is valid. Explicit `semantic_icons` intent requires
actual matching IDs; models can choose another intent. Local composition calls
see both the global selection and ID/meaning shortlist. No paths are generated.

Director candidate selection reuses at most six existing layouts and two
measurement rounds. Up to three planned choices leave slots for a wide/row
fallback and local/art candidates. A small adjacent-slide term covers family,
grammar intent, image placement, density, open/structured treatment and emphasis.
Comparable series permit repeats; section transitions are not punished. Scores
use 88% prior typography/art score + 12% directive score, with a bounded penalty
for measured five-line narrow prose/long side titles. These are heuristics over
measured widths/line counts, not hard design laws. Whitespace alone is not an
error. The selected candidate is the highest-scoring valid one; deviations
record actual hard violations or a higher measured/rhythm score. Locked families
filter the pool and fail without replacing the prior deck when no valid option
exists. This is one sequential greedy pass, not an exhaustive deck solver.

VisualReport displays the frozen scenario and selected families/grammar/reasons,
resource intentions and per-slide deviations. DeckQualityReport separates
recorded facts/distributions from heuristic repetitions, topic transitions and
placement reviews. It describes the generation snapshot, not subsequent manual
edits; native editing/undo/export are unchanged. No automatic vision repair or
extra model review of every candidate is introduced.

## Findings during actual-model acceptance

The first actual global response and its bounded repair filled `data_quotes`
with nonnumeric text. Both were rejected without publishing a deck. The wire
now constrains quotes to a programmatically enumerated set of exact approved
numeric titles/bullets; without such evidence it requires an empty array and
removes the data-visualization choice for that request. The source and failed
response token/resource evidence are retained. The same run resumed normally.

Gemma's accepted plan classified roles/compositions/grammar, but used generic
title attention and typography-only resource labels throughout. The compiler
interprets generic title/balanced attention for explicit question/process/metric/
warning/takeaway/CTA/closing roles, recording a deviation; it does not rewrite
the frozen model plan. Actual resources are reported separately from intentions.
Another local response chose valid icon IDs but left purpose at its `none`
default; the response and bounded repair were rejected. Active icon-capable
Director requests now offer meaningful typed purposes without that contradictory
default. No-match requests still allow no icons. Group icon lists must follow
actual scene node order; unbound global concepts are not assigned to card groups
by position. The actual three-group response selected target/document/check for
result/facts/criteria respectively, rather than copying an authored fixture.

Existing images are snapshotted from the current deck at run creation, before
fresh scene generation. Fixed media present in compiled template IR is also
retained. Global/local planners see protected counts and must reserve space;
`off` forbids new illustrations, not retaining existing ones. Fresh placeholders
are replaced with verbatim protected image elements (IDs/assets/prompts/effects/
groups); measured composition still positions them. Removing a source slide
with protected media fails until that media is explicitly moved/removed.
Retention maps by approved position and does not guarantee that an old photograph
remains relevant after rewriting a topic; users should review that case. No
previous user deck is rewritten during QA. New API integration coverage exercises
an uploaded image through redesign with new images off.

A cover's native text role remains `cover_title` when its spatial family is
`hero-statement`; section openings likewise use the existing section-title
policy. This is measured through the same two rounds and local physical font
faces, not a new text-fitting engine. No per-size or per-candidate inference is
added. The raw global plan remains immutable; compiled role/resource decisions
are explicitly distinguishable from its generic defaults.

Global family choices are preferences, not endpoint assertions. Actual held-out
Gemma replies suggested `cover` inside a deck; the local candidate filter rejects
that geometry and reports the deviation without throwing away an otherwise valid
global strategy. A single approved bullet cannot fill two nonempty independent
cards. Director-only scene wire choices now mirror that existing validity rule;
text/process/callout remain available, legacy schemas remain unchanged. No source
text was split, rewritten or padded to make a model response valid.

A process may need a different orientation when protected media consumes its
height. One orientation alternative replaces the last slot of the existing
six-candidate pool, rather than multiplying family/grammar candidates. Process
text caps use measured available height only in this workflow. A real Chromium
measurement regression verifies vertical rejection and horizontal selection with
locked bottom media, exact text and unchanged images.

## Actual acceptance evidence — 2026-12-05

Evidence is local under `test-results/deck-director-v1/`; generated PDFs, PNGs,
embedded verified local faces and user/model artifacts are intentionally ignored
by Git. `report-deck-director.py` assembles paired evidence;
`summarize-deck-director-study.py` aggregates all responses, including failures;
`render-director-artifact.py` replays archived IR/fonts without DB or a model.
Keep this directory when transferring the experiment; the source commit alone
does not contain these artifacts.

Five actual Director decks completed: three seven-slide education/technical/
corporate stories and two fresh five-slide held-out stories (31 slides). All
approved visible text survives in IR and extracted PDF text. Every candidate
slide was individually inspected; all 42 paired pages and ten held-out pages
were reviewed, with notes in `human-review.json`. Whole-deck contact sheets were
also inspected. Editor checks verified actual embedded physical faces, native
icons and no text overflow on all 31 slides, scenario/settings restoration,
read-only reload and 390px mobile width without console errors. Portable replay
of seven archived slides passed without text overflow. No raster was generated.

**Baseline qualification:** only the educational Phase 4.3 baseline completed.
The technical baseline failed composition at slide 4; the corporate baseline
failed at slide 3 after an earlier rejected semantic response. Their validated
prefixes contain three and two slides respectively. Retained baseline PDFs mark
the entire failed case **UNPUBLISHED BASELINE: LAYOUT FAILED** and include native
pre-layout drafts for the remaining pages. These are diagnostic source artifacts,
not completed old presentations. Thus three full successful before/after deck
pairs are **not established**. No full-deck speed or quality comparison is made
against those drafts. Existing legacy generation was not changed to hide failure.

Installed model: `google/gemma-4-12b`, Q4_K_M, selected context 16,384, output
budget 4096, temperature 0.3, reasoning off. Model instances before/after are
unchanged. No weights/fonts/assets were downloaded, no cloud was called, and
the ordinary backend GPU lease serialized all generation.

| Actual run | Completed responses (incl. rejects) | Active observation, s | Measured composition, s |
| --- | ---: | ---: | ---: |
| Education baseline | 14 | 276.878 | 7.757 |
| Education Director | 19 | 543.588 | 3.767 |
| Technical failed baseline | 14 | 244.733 | 8.636 (failed prefix/attempt) |
| Technical Director | 15 | 327.009 | 4.805 |
| Corporate failed baseline | 16 | 256.843 | 2.761 (failed prefix/attempt) |
| Corporate Director | 15 | 351.207 | 9.941 |
| Held-out handoff Director | 13 | 373.946 | 4.008 |
| Held-out backup Director | 13 | 291.256 | 3.845 |

Across those eight runs: **119 completed responses**, five automatic repair
responses (attempts, not five successful repairs), **235,205 prompt + 37,906
completion tokens**, **2345.143s summed provider latency**. Ten responses were
rejected by validation, including the bounded failed repairs. Five accepted
global plans have one successful compact logical call each; rejected attempts
remain in per-response metrics. No per-candidate/size inference was added.
The fresh held-out failures led to general feasibility validation fixes only;
no topic-specific artistic rules were authored from their content.

Observation intervals exclude development interruptions. Host available RAM
dropped to 32,243,712 bytes in one baseline interval. LM Studio named-process RSS
peaked around 16–17 GB and may double-count shared pages. QA client RSS excludes
the backend container. GPU peak/utilization and cached-token counts were not
measured and remain null, not zero. These timings are reproducible observations,
not an isolated speed benchmark. `study-summary.json` retains every interval.
All 119 response encoding diagnostics matched UTF-8 bytes with zero suspicious
strings. A Windows CP1251 diagnostic reader can distort the console display;
no automatic recoding of model/user text is performed.

Concrete visual gains: source-bound icons were actually selected by Gemma in
the correct card order; comparison groups use more of the slide; processes keep
explicit connections and peer typography; an isolated approved number gains
emphasis without invented data. Corporate panel counts follow 1–2–3–0–2–2–1.
Limitations remain visible: sparse covers, small/repeated check symbols, too much
separation between some warning bullets, ragged process anchors and sometimes
over-wrapped panels. The second unseen deck uses panels on all five slides and
is monotonous despite valid geometry. Rhythm scoring is a bounded greedy
heuristic and does not guarantee commercial-generator quality. Empty images in
the old baseline are placeholders, not actual raster quality comparisons.

Hierarchical 19-slide planning/checkpoint reuse was tested with an explicitly
labelled mock, not real Gemma. No claim is made for a real 100-slide performance
test. Very large compact title/purpose overviews may require a larger selected
context; the planner fails explicitly rather than truncating or switching it.
Global model reasons may be English even in a Russian deck; the UI preserves
the model's explanation while translating fixed roles/deviation codes.

Final deployed Linux suite: **335 passed, 1 skipped in 261.53s**; the existing
skip checks frontend source absent from the backend image. Frontend: **54 passed
in 10.78s**, TypeScript/Vite build passed. Final focused Windows Director suite:
**18 passed in 31.89s**. All sixteen published schemas checked. Standard browser
smoke completed editing/reload/regeneration and a three-page PDF; the dedicated
31-slide Director editor/scenario/mobile check passed. The full current Windows
suite also passed: **336 passed in 331.23s**. Warnings are the existing deprecated
TestClient/httpx and pypdf test API usage; Linux additionally has an unwritable
pytest-cache warning. No failed tests are hidden by those warnings.

Owned QA projects and the standard smoke project were removed by exact recorded
ID/name/revision only. Read-only SQLite comparison against the pre-phase backup
`before-workflow-cd55c17057c44189b95c5260140334a8.sqlite3` passed for all ten
application tables: four user projects, forty templates, migration 0020 unchanged.
The final system has no active provider lease or release warning. Frozen hashes
of all 221 Phase 4.3 evidence files still match. No user deck/template was used
as a writable test fixture.
