# Phase 4.5.2 — actual visual and operational review

Status: technical checkpoint with known stability/visual limitations. This review records observed results, not
commercial-tier acceptance. The user subsequently selected Qwen as the local web
default and required the backend to stay available during generation.

## Evidence and scope

The owned educational storyboard has twelve slides, six actual Qwen images and
six slides without raster illustrations. Gemma produced the global plan, scenes,
composition specifications and visual assignments. The complete approved text
is retained in IR and in extracted PDF text. The Gamma PDF was inspected only as
a visual reference; its illustrations/content were not imported.

Artifacts are in `test-results/image-engine-v2/`: `presentation.pdf`, native IR,
HTML, twelve slide PNGs, contact sheet, original images/workflows, effective
prompts, semantic scenes, asset plan, composition/performance/QA reports and a
same-pixel alpha comparison. The initial local Windows run reached final QA and
render, then failed on an atomic JSON mirror replacement. A guarded recovery
backed up the separate QA database and published the exact final checkpoint;
`publication-recovery.json` retains the error and original QA. No model, source
text or image pixels were regenerated during recovery.

## Individual visual inspection

All twelve full-size PNGs were inspected in addition to the contact sheet.

| Slide | Observed result | Remaining weakness |
| --- | --- | --- |
| 1 | Clear title and artistic hand/prism illustration; relevant visual metaphor; readable separation | Large unused left area; gradient frame includes a secondary purple accent beyond the main teal palette |
| 2 | Meaningful teacher/learner illustration, clear two-part explanation | Cards resemble books; the deliberately different final card is weakly expressed |
| 3 | Genuine-alpha safe on the slide background; source/checking groups remain intact; no visible pixel/text collision | Safe door is rectangular with a wheel, rather than the specifically requested circular door; columns are fairly narrow |
| 4 | Two readable native comparison columns, no unnecessary raster | Considerable unused vertical space |
| 5 | Three numbered editable process stages with native connections and preserved source text | More deliberate baseline alignment would improve the rhythm |
| 6 | Equal native comparison peers, correct distinction between supplied source and blank-page work | Source phrases repeat in group labels; approved body text was deliberately not rewritten |
| 7 | Readable image-free warning with intact wording | Intended large thesis is underemphasized; does not yet meet a strong display-type treatment |
| 8 | Teacher/adult learner and physical blocks fit the exercise; all text remains visible | The two text columns are narrower than desirable |
| 9 | Three content-sized native cards; structure and source text retained | Middle card is taller; whitespace remains generous |
| 10 | Image-free privacy warning and supporting line; readable contrast | Weak visual tension and excessive vertical separation |
| 11 | Two blank sheets with geometric alternatives; relevant comparison action | Difference between orderly/disorderly alternatives is not as strong as requested |
| 12 | Strong large call to action and relevant single puzzle-piece illustration; expressive closing | The small heading is secondary to the call to action, by design |

No visible critical text overlap or off-slide text was found. This does not
establish perfect aesthetic quality. Sparse layouts, weak slide-7 dominance,
occasional frame/palette defaults and imperfect object attributes remain actual
limitations. No automatic vision repair or unapproved text rewrite was applied.

## Transparent versus rectangular treatment

The comparison uses identical PNG pixels, text, fonts and semantic groups.
Only spatial alpha treatment differs. Visible object area increases from
**42,696 to 85,065 slide pixels** (about 1.99×); visible bounds grow from
201×223 to 284×315 pixels. The full PNG remains editable and is never cropped
into a separate flattened slide image. The object reads more clearly without
its transparent padding consuming the same space as meaningful content.

The final shared design checker originally flagged two rectangular PNG-field
overlaps even though actual opaque pixels did not cover text. Its optional
verified raster loader now supplies the same alpha-mask geometry to final QA
and scoped slide previews. Rectangular/frame/rotation fallbacks stay conservative.

## Running web backend

After the user's steering, the original backend container was restored and its
four user projects/40 templates matched captured fingerprints. The guarded
web deployment preserved all ten existing SQLite tables and migration 0020.
Qwen is the configured default in `/api/image-providers`; SDXL is selectable.

The first actual Qwen web task completed, applied and reloaded normally. Its
initial security-vault prompt was unchanged, and all **49 backend-health polls
returned HTTP 200**. Minimum sampled available Windows host RAM was
3,836,633,088 bytes. Browser checks verified Qwen default selection, visible
Research License, absence of incompatible SDXL controls, rendered image preview,
390px layout and no JavaScript errors.

## Stability finding during the 24-image series

After nine completed series images (plus the preceding single control), the
ComfyUI/Qwen process terminated with a **Windows native access violation** in
`torch/storage.py` while `safetensors.safe_open().get_tensor()` loaded the text
encoder. The web backend remained alive: all 422 health samples in that segment
returned HTTP 200. Minimum sampled available host RAM was 1,093,488,640 bytes;
the samples immediately before termination recovered to roughly 8–10 GB free.
These observations do not prove an out-of-memory cause, a leak, or a particular
driver/library defect.

The completed variants survived in SQLite and the gallery. Only the terminated
owned Comfy process was restarted. Resume retained the same job, prompt, seeds
and first completed variant; the application backend was not stopped. All **24
variants are complete**. This is a resumed series with a native-runtime failure,
not an uninterrupted stability success. Loader/cache/offload alternatives
belong to the separate measured study, not silent primary-workflow changes.

## Acceptance boundary

The requested series, bounded CPU/XPU/tiled/encoder study, live alpha/reference
checks, Gemma handoff and browser/export checks have been executed. Failed
experiments remain failures. Native-runtime stability and human visual acceptance
remain open; further CPU-tiled stress requires diagnosing the recorded crash
first. Do not equate this technical checkpoint with commercial-tier quality.

## Twenty-four-variant visual inspection

The saved `web-live/series24-contact.png` contains all six four-variant groups.
The original conceptual-vault prompt, concrete safe and human-review groups
produce recognizable subjects with appropriate navy/teal surroundings. The
human-review images show a person, printed document, magnifier and waiting robot.
The privacy group repeatedly shows an open/back-facing laptop despite the
explicit closed-laptop instruction. The balance group preserves coins on the
left and a clock on the right, but clock numerals violate the no-numerals clause.
In the learning-access group, three images have a phone/laptop pair; the fourth
has two laptops. This is better subject recognition than the previously inspected
generic SDXL images, but object attributes/counts are still not reliable.

The series median complete variant observation window is **108.69 seconds**.
It includes submission, loading, text encoding, sampling and polling. It is not
a pure denoising benchmark. Peak sampled PyTorch reservation is **10,246,684,672
bytes**; a separate raw WDDM process/adapter sample reaches **10,896,449,536
dedicated bytes**. These measurements cover different samples and neither is
whole-card memory usage. No leak-free claim is made.

## Separate resource-study failure

The CPU tiled decoder subsequently raised a native access violation in WanVAE
`strip_apply`. At the same time a concurrent Docker image build lost its daemon
connection and Docker services restarted. The externally published web port was
temporarily unavailable, although both containers later reported healthy.
Recreating only the frontend restored the port. The backend container reports
`OOMKilled=false` and restart count zero after the daemon-level restart; this
does not identify the host-level cause. No build/decode causality or OOM cause is
claimed. This experiment is a **failed availability/decode check**, separate
from the earlier 1,175 successful single/series health samples.

Further deployment/build work is separated from generation. The main provider
does not use this tiled CPU configuration. User-project/template fingerprints
were rechecked after recovery; raw study logs and failed-attempt samples remain.

## Resource configurations actually attempted

All use the same unchanged original vault prompt, seed 2026120600, 768×768,
one image, eight Euler steps, CFG 1 and official Turbo sigmas. The separate
reviewed study adapter runs through normal web ImageJobs/GPU leases.

| VAE / encoder | Total observed seconds | Decoder node wall seconds | Peak sampled process-tree RSS GiB | Peak sampled Torch reservation GiB | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| CPU full / CPU | 108.43 | 34.49 | 12.16 | 5.26 | Completed |
| XPU full / CPU | 94.30 | 4.69 | 11.70 | 5.26 | Completed |
| XPU tiled / CPU | 172.77 | 28.19 | 11.63 | 5.26 | Completed |
| CPU full / default | — | — | — | — | Native encoder-loader access violation |
| CPU full, disable-mmap / default | 9.93 to interruption | — | — | — | Same encoder-loader access violation |
| XPU full / default | 15.79 to interruption | — | — | — | Same encoder-loader access violation |
| CPU tiled / CPU | — | — | — | — | Native WanVAE decode failure and web outage described above |

These are exploratory single runs with different cold/warm file-cache conditions
and host load. Node timings include host-observed asynchronous boundaries and
model transfer; do not sum overlapping intervals or infer universal speedups.
RSS includes shared/mapped pages, private commit is separately retained, and
allocator reservation is not device VRAM. All three completed experiments
reported zero Torch allocated/reserved after the owned release. That does not
prove zero driver residency or absence of a leak. CPU encoder runs succeeding
does not establish the cause or cure of the intermittent loader crash.

The encoder file SHA256 was rechecked and matches the authorized pinned hash.
`--disable-mmap` did not prevent the native failure. The known-pinned ComfyUI
implementation still calls `safe_open().get_tensor()` before copying tensors
under that flag. No dependencies, weights or primary launch flags were changed.
Further high-risk CPU-tiled repetitions were stopped after the native failure.

## Live native-alpha and reference editing

The primary web workflow generated a 768×768 isolated safe, applied it through
normal optimistic revision checks, reloaded it and exported PDF. The normalized
PNG has **145,688 fully transparent pixels**, 393,402 partial-alpha pixels and
50,734 opaque pixels. Inspection on white/purple backgrounds and in rasterized
PDF confirms actual alpha rather than a painted checkerboard. A faint baked
shadow remains despite the negative instruction; it is not editable CSS shadow.

A separate native reference-edit proposal preserves the recognizable safe,
changes the teal seal to amber and adds a gold key. It **does not preserve the
alpha background**: the output is effectively opaque with magenta surroundings,
minimum alpha 217 and zero fully transparent pixels. The source remains intact
and no proposal was automatically applied. The editor now initializes the asset
purpose from the current image, so editing an existing cutout retains the
transparent-purpose validation instead of silently defaulting to scene mode.
An explicit transparent request must pass actual native-alpha validation;
unsupported output is rejected rather than substituted as a cutout.

A second real reference-edit run explicitly retained transparent purpose. It
returned **144,110 fully transparent pixels**, preserved the safe geometry,
changed the seal to amber and added the gold key. It was inspected over purple;
the background is genuinely transparent. A baked soft shadow still remains.
Thus native transparent editing succeeded in this measured example, while
ordinary scene editing must not be assumed to retain alpha automatically.
Both edit results are proposals; the applied original cutout stays unchanged.

## Gemma handoff

After the 24-image series and live alpha/reference checks, the running web queue
loaded the installed Gemma and completed a new one-slide text task. The measured
handoff observation window is **51.04 seconds**, with 16 successful health
samples and minimum available Windows RAM **6,398,275,584 bytes**. Qwen reports
2,097,152 reserved Torch bytes afterward, within the recorded context tolerance;
this is not a full-device residency measurement. No application backend stop,
second scheduler, model download or user-owned model eviction was used.

## Final automated/browser checks

The complete backend regression run passed **364 tests** in 500.80 seconds.
After the final canonical-style priority fix, **18 provider/alpha tests** passed.
The focused orchestration run had one Chromium render timeout under resource
stress; that test passed alone in 28.73 seconds. Frontend: **61 passed**, production
TypeScript/Vite Docker build passed, **27 schema snapshots** current.

Actual browser smoke against the one running backend used installed Gemma,
generated/reviewed/designed three slides, edited/saved/reloaded/regenerated and
exported a three-page PDF. Mobile width 390px had no horizontal overflow and no
JavaScript errors. The exact smoke fixture was removed. A separate final image
browser check verified Qwen default, research acknowledgement, correct controls,
real cutout rendering and preservation of the existing transparent purpose.
All four original project fingerprints and the 40-template library still match.
