# Qwen-Image-2.1-Turbo XPU pilot

Research experiment authorized 2026-12-06. Branch
`experiment/qwen-image21-xpu-pilot`, following Phase 4.5 technical checkpoint
`2025c99`. SDXL remains installed and production settings are unchanged. No
Qwen production integration before visual acceptance.

## Plan and affected files

1. Finish existing regression/browser/export checks; archive mixed SDXL results
   honestly, cancel/reconcile owned unfinished QA, verify user data and GPU release.
2. Verify primary licenses, exact model revisions/sizes/hashes, installed ComfyUI,
   XPU/PyTorch/GGUF compatibility and memory/disk. Obtain explicit weight approval.
3. Copy the existing XPU environment into an independent pilot runtime, pin
   ComfyUI/GGUF and only add small GGUF dependencies. Loopback 8189, offline,
   whitelist reviewed GGUF nodes; production 8188 runtime is untouched.
4. Build authored versioned API graph using official Turbo sigmas, eight Euler
   steps, CFG1, batch1. No generated executable code or CUDA optimizations.
5. Run exact control and concrete safe prompt; then four size/ratio cases,
   native-alpha and owned-image reference edit. Verify actual PNG alpha values;
   RGBA mode alone is not evidence of transparency.
6. If compatibility succeeds, compare ten fixed semantic prompts against SDXL;
   preserve unchanged first prompt and per-model params. Separate cold versus
   warm timings and change seeds to rule out graph-cache hits. Sequential jobs,
   bounded timeouts, memory samples, actual XPU evidence, errors and checkpoints.
7. Release GPU, verify before owned Gemma reload; retain images/contact sheets,
   metadata, logs and manual semantic review. Prepare future provider adapter only
   on success. Do not select Qwen as production default.

Expected files: this report, IMPLEMENTATION_STATUS/AGENTS, isolated pilot scripts
under scripts/qwen-image21/, versioned workflow under examples/image-workflows/;
no changes to production provider, image scheduler, IR or templates. All weights,
environments and generated evidence stay ignored under .cache/test-results.

## License and exact authorized weights

[Primary Qwen Research License](https://huggingface.co/Qwen/Qwen-Image-2.1-Turbo/blob/fc13ba1986fcb905854dc8de2f52eee395f49b5b/LICENSE)
permits non-commercial research/evaluation. Commercial use needs a separate
license from Qwen (model-business@notice.qwencloud.com). Quantization does not
remove upstream restrictions. This is an evaluation, not commercial clearance.

User explicitly approved the following download after sizes/license disclosure:

| File | Bytes | SHA256 |
| --- | ---: | --- |
| qwen-image-2.1-turbo-Q4_K_M.gguf | 4,199,565,120 | 8940e8b522af886e0c0f5afddf720e82dd223cb9a43580b5f61c4d740452ac20 |
| qwen3vl_8b_int8_convrot.safetensors | 9,350,798,360 | 8bfd0f6e12abf2d2d697ecc888e5e90b0d6741d6708f05799f53afa560452e8f |
| qwen_image_2.1_vae_bf16.safetensors | 675,509,688 | bb21f7473051e1ac368515dd3f2e15cd44d7a11748ee8823e1ddca3e4876b7c9 |

Total **14,225,873,168 bytes**. GGUF revision
`bd53e520a64472adaff780da0b2f2d7eb1605e30`; Comfy-Org revision
`aacf31a6d48e707f352ecba714cee0680da3479b`. Resumable downloads verify exact
size/SHA256 before atomic final naming. No other weights are authorized.

## Initial environment and compatibility evidence

Windows / Arc A770: 33,934,004,224 bytes RAM, 16,706,793,472 bytes reported VRAM.
Initial D free 194,617,913,344 bytes. Existing ComfyUI 0.47.0 commit
`4ff9e8438fef74e5953a852e9ce22b738f0c837a`, PyTorch 2.14.1+xpu,
torchvision 0.29.1+xpu, safetensors 0.8.0, comfy-kitchen 0.2.42.
Pinned GGUF Loader `6ea2651e7df66d7585f6ffee804b20e92fb38b8a` supports
qwen_image metadata; no in-place GGUF architecture patch is assumed necessary.
Separate copied environment adds gguf 0.19.0 / protobuf 7.36.2; pip check passed.
Actual loading/inference compatibility verified by 17 completed A770 runs. No
GGUF metadata rewrite or CUDA-dependent optimization was needed.

[Official Turbo model index](https://huggingface.co/Qwen/Qwen-Image-2.1-Turbo/blob/fc13ba1986fcb905854dc8de2f52eee395f49b5b/model_index.json)
stores `[1, .978453, .95418, .926626, .89508, .845148, .704534, .414568]`.
Use those sigmas plus terminal zero in ComfyUI ManualSigmas/SamplerCustom, not
an arbitrary eight-step simple scheduler. Official scheduler config has shift1
and no dynamic shifting. Community examples of base Qwen 25/40-step schedules
are not the Turbo contract.

Reference Intel recipes target B580/12GB Windows or Arc Pro B70/32GB Linux;
their timing/memory claims do not establish A770 performance:
[Windows recipe](https://github.com/nur-zaman/comfyui-arc-setup),
[Linux experiments](https://github.com/hygurlabs/qwen-image-2.1-intel-arc).

## Results

Phase 4.5 regression/browser/export checks are finished as a technical checkpoint;
its SDXL visual acceptance is incomplete. Ten fixed SDXL controls have now also
completed at 768x768 / 30 Euler normal steps / CFG6 / one image, using the existing
application worker and GPU leases. Natural-palette mode and empty negative prompt
preserve the exact canonical control prompts with no appended design text. Seeds
2026120600..2026120609 are retained. The owned comparison project was removed;
evidence lives under `test-results/qwen-image21-xpu/sdxl`.

Individual SDXL review: vault geometry is recognizable but requested authenticity
seal/check mark is absent; the concrete safe prompt improves door/hinges. Human
review loses the magnifying glass and photographic treatment. Cost balance draws
coins on both unequal pans instead of a clock; learning access adds UI and loses
the key; event delivery yields four boxes without the requested directional
sequence; knowledge growth becomes a two-panel collage rather than three stacks.
One sample per task is an exploratory comparison, not a population benchmark.

All three weights finished after a DNS outage/resume and passed pinned SHA256.
The 8917.48 MiB encoder and 4196.98 MiB GGUF diffusion model load on xpu:0; VAE
decoding is explicitly CPU/float32 in this conservative configuration. Seventeen
Qwen runs completed without Comfy/model execution errors. The initial admission
guard encountered one HTTP read timeout before any GPU submission; retry worked.
Windows GPU counters initially required read-only elevation. Those harness issues
and the download outage are not suppressed as successful model calls.

| Actual Qwen test | Server seconds |
| --- | ---: |
| Original prompt, cold model/shape, 768x768 | 71.857 |
| Fresh-seed repeated controls, 768x768 | 70.424 / 62.766 |
| Original prompt, 1024x1024 | 95.378 |
| Concrete prompt, 768x1024 portrait | 76.586 |
| Concrete prompt, 1024x768 landscape | 79.685 |
| All 768-square text-to-image cases: min / median / max | 62.766 / 70.305 / 84.577 |
| Explicit native-alpha object, 768x768 | 70.305 |
| Reference edit, 768x768 | 96.128 |
| All seventeen Qwen runs combined | 1266.743 |

SDXL first control took 110.491s and its remaining controls 10.417–10.930s with
XPU VAE. Model/shape cold means the first recorded control after unload, not a
cold Windows reboot; the SDXL server pre-existed. These exact configurations
are not a normalized speed comparison, and Qwen is not claimed faster than SDXL.

### Actual visual review

All 27 images were inspected by the assistant, not accepted by the user. Original
prompts/seeds and failed semantic outcomes remain in the paired contact sheet.

| Task | Qwen observed result versus SDXL |
| --- | --- |
| Original conceptual vault | More recognizable vault/door with a glowing seal; SDXL uses a generic light |
| Concrete safe/check mark | Explicit check mark and requested metal hardware; SDXL misses the mark |
| Expert review | Expert, magnifier and robot retained; SDXL loses magnifier/photo treatment |
| Local privacy | Drive/cable/lock clear; Qwen still opens the laptop contrary to instruction |
| Cost/time balance | Coins left, clock right, nearly equal pans; SDXL puts coins on both sides; Qwen retains forbidden clock numerals |
| Learning access | Qwen fails: two laptops replace phone plus laptop; key/blank screens retained; no blanket improvement claim |
| Source verification | Two blank documents, right magnifier, central check seal retained |
| Event sequence | Three boxes, directed arrows, first parcel/final lock retained; SDXL makes four boxes |
| Urban observation | Researcher/notebook, sitting/walking people, tree and bicycle rack retained |
| Knowledge growth | Three increasing book stacks and a separate potted seedling retained |

Native alpha ranges 0–255: **97,213 fully transparent / 448,055 partially
transparent pixels**. Original PNG is untouched, no background removal. Inspected
over white, purple and teal; the silhouette is usable, but a soft shadow and small
edge artifacts remain despite a no-shadow instruction. The existing raster
normalizer preserves every alpha byte and PNG format without writing a project.

Reference editing uses the actual first generated vault, not another downloaded
asset. The output preserves its camera/geometry/ornate seal, switches teal light
to amber and adds a gold key. This is one observed edit, not general identity or
pixel-perfect preservation. All workflows, histories, seeds and alpha statistics
are retained. The control prompt was never extended with palette/style text.

### Memory and GPU ownership

Sampled peak PyTorch GPU reservation **11,217,666,048 bytes**, process-tree RSS
**14,351,106,048 bytes**, private commit **26,017,443,840 bytes**; minimum available
host RAM **3,917,176,832 bytes**. Private commit/RSS are not unique physical RAM;
2s sampled peaks are lower bounds; a separate observer collects counters during
inference.
The Windows venv launcher and actual child interpreter are both measured. A short
20-sample Windows trace observed Compute engine at 97% and Copy at 100%; these
different engines are never summed into a device percentage.

Peak memory plateaus over this finite seventeen-image series; no OOM or growing
GPU residency was observed. This does not establish unlimited leak-free operation.
After free/unload, only **2,097,152 reserved / 262,144 live GPU bytes** remain,
consistent with a tiny runtime context rather than resident model weights. Host
private commit remains **5,539,262,464 bytes**, above initial idle: allocator/driver
retention versus live objects is not fully diagnosed. Long-run memory behavior
needs further investigation before production. An actual app-owned Gemma text
job succeeds after that release (44.203s), and its instance is normally unloaded.
The verified idle owned Qwen process is then stopped to return host/context memory.
SDXL remains available and final device stats show zero PyTorch reservation there.

For exclusive actual pilot runs, `maintenance.py enter` verifies idle app jobs,
no loaded LM instance and records project/template fingerprints, then stops only
the existing backend container. This prevents a second app scheduler from racing
the independent experiment. `maintenance.py leave` restores that exact original
container and verifies fingerprints. No production provider/config/image changes.

Final strict comparison against pre-Phase-4.5 backup passed for all ten tables,
four user projects, forty templates and migration 0020. Both exact owned comparison
and Gemma-handoff projects were deleted after evidence archival; no user content
or template was changed. Existing GPU ownership contracts and one backend remain.

### Artifacts and future adapter

`test-results/qwen-image21-xpu/` contains comparison-contact-sheet.png,
comparison.html/data, visual-review.json, study-summary.json, ten SDXL histories,
seventeen Qwen PNG/workflow/history/resource reports, alpha/background tests,
Gemma handoff, service/preservation checks and pinned reproduction files/logs.
Evidence, environments and weights are ignored by Git.

Five graph/adapter contract checks and pip check pass, alongside the actual image
tests. `examples/image-workflows/qwen-image21-turbo.gguf.xpu.v1.json` is authored;
`scripts/qwen-image21/provider.py` validates a closed typed request and compiles
that graph for a future registry. It is intentionally not registered or imported
by production, cannot accept arbitrary nodes/models/code and starts no scheduler.
User visual acceptance, commercial clearance and long-run memory questions remain
open; this research success does not authorize a production default switch.

## Reproduction

The scripts have no default model download. After explicit weight approval:

```powershell
.venv/Scripts/python scripts/qwen-image21/prepare.py --prepare-runtime
.venv/Scripts/python scripts/qwen-image21/prepare.py --download-authorized-weights
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/qwen-image21/start.ps1
.venv/Scripts/python scripts/qwen-image21/maintenance.py enter
.venv/Scripts/python scripts/qwen-image21/run.py --case 01-vault-original --maintenance
.venv/Scripts/python scripts/qwen-image21/suite.py --maintenance
.venv/Scripts/python scripts/qwen-image21/maintenance.py leave
.venv/Scripts/python scripts/qwen-image21/gemma_handoff.py
.venv/Scripts/python scripts/qwen-image21/stop.py
```

Do not run the suite during application inference, a populated SDXL queue or
while LM Studio has a loaded instance. The pilot refuses those conditions and
periodically checks them. It does not modify user-owned instances. It runs only
after three size/hash-verified files exist, has bounded per-image time and RAM
checks, changes seeds for warm repetition and saves exact API graphs/history,
2s sampled process/system memory and PNG alpha statistics. Polled GPU peaks are
lower bounds, not guaranteed allocator high-water marks. CPU VAE is explicit.
Check error.json/history/server logs for failures; do not treat mock tests or
RGBA mode with opaque alpha as successful native transparency.
