# Local image generation — Phase 3

The current implementation uses an explicitly configured local ComfyUI server. It never downloads model weights or calls a cloud image service automatically. Images are persistent proposals: apply to one block, undo/redo and save through the normal revision-checked editor. Generation never rewrites slide text or directly replaces the stored presentation.

## Runtime on this workstation

Official ComfyUI **v0.47.0**, commit `4ff9e8438fef74e5953a852e9ce22b738f0c837a`, is installed under `.cache/comfy-runtime`, separate from the application environment. PyTorch **2.14.1+xpu** and torchvision **0.29.1+xpu** are pinned; `environment.lock.txt` records the installed dependencies. The Intel Arc A770 XPU kernel probe passed and measured **16,706,793,472 bytes** of VRAM. No image-model weights were downloaded during software setup.

```powershell
.venv/Scripts/python scripts/setup-comfyui.py --install
powershell -NoProfile -File scripts/start-comfyui.ps1
```

The launcher binds loopback 8188, uses `--offline --disable-all-custom-nodes --disable-auto-launch`, records its PID/start time and writes logs under the runtime directory. It refuses to replace an existing listener. The runtime is not automatically started at Windows login or by the application.

Settings: `LPS_IMAGE_PROVIDER=comfyui` (or explicit `mock` for QA), `LPS_COMFYUI_URL=http://127.0.0.1:8188`, `LPS_IMAGE_TIMEOUT=900`. Docker uses `http://host.docker.internal:8188`. `LPS_COMFYUI_OWNER_TOKEN` can match the launcher token in `.cache/comfy-runtime/owner-token.txt`. Without verified ownership, the application leaves model caches untouched. Existing user-owned LM Studio instances retain their ownership contract.

## Supported paths and bounds

Authored versioned native-node graphs implement **txt2img.v1** and **img2img.v1** for explicitly selected compatible **SD 1.5 / SDXL single-file `.safetensors` checkpoints**. The checkpoint must already appear in the server catalog. Family is selected explicitly; a filename does not prove compatibility. Arbitrary imported or model-authored graphs/code are never executed. LoRA, ControlNet, IP-Adapter, inpainting, outpainting, upscale and other model families need separately verified adapters and are not exposed as working controls.

Each native graph generates one image, 256–1536 pixels per side, multiples of 64, at most 60 steps and a JavaScript-safe seed. A task may offer **1–4 sequential choices** under one GPU lease; every choice checkpoints independently. Resource profiles cap pixels at 524,288 / 1,048,576 / 1,572,864. Memory admission uses a documented conservative estimate against server GPU telemetry; this is not a guarantee of peak driver allocation. CPU fallback is never silent. Source images are verified project assets and resized before VAE encoding. Output downloads are bounded and pass the same raster normalization as uploads. See [IMAGE_CHOICES_EFFECTS.md](IMAGE_CHOICES_EFFECTS.md) for the gallery, IR 1.10 and photo/block effects.

LLM/image groups share one lease. Queue state/history remain authoritative; WebSocket progress is optional. Caller-assigned remote prompt IDs are saved before submission, and interrupted tasks inspect the original queue/history before resubmission. Explicit resume is revision checked. OOM can trigger only one automatic retry at smaller dimensions with the same seed; actual settings are saved. Cancellation targets only the owned prompt ID and never clears or interrupts the global queue. ComfyUI 0.47.0+ is required for this contract.

Migration **0014** adds `image_tasks`; IR **1.9** adds optional per-image generation provenance. Older IR remains readable; migration changes only previous deck/compose version headers. SQLite owns checkpoints/result assets; atomic task mirrors follow commit. Startup marks queued/running jobs interrupted without discarding remote IDs or completed results. Trash/permanent deletion and edits reject active jobs; permanent deletion includes image tasks. Generated output stays a proposal until explicit apply and save. Prompt edits flag the previous image as stale while preserving its pixels. Manual raster replacement clears obsolete generation provenance.

Owned-server cache release checks both the launcher marker and an empty server queue before `/free`. It then samples PyTorch reserved-memory telemetry and records before/after/verification. An HTTP success alone does not count as verification. Shared/occupied servers are not unloaded, and release uncertainty is reported. This metric is not a complete driver-level memory audit.

## Explicitly approved initial model

[Stability AI SDXL base 1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0) is a standalone base checkpoint under **CreativeML Open RAIL++-M**. The proposed file is **6,938,078,334 bytes** (6.94 GB / 6.46 GiB), revision `462165984030d82259a11f4367a4eed129e94a7b`, SHA-256 `31e35c80fc4829d14f90153f4c74cd59c90b779f6afe05a74cd6120b893f7e5b`. See the [official file metadata](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/blob/462165984030d82259a11f4367a4eed129e94a7b/sd_xl_base_1.0.safetensors).

The user explicitly approved this exact download and local GPU testing. A power interruption left verified byte ranges; rerunning the helper resumes those files rather than restarting the download:

```powershell
.venv/Scripts/python scripts/download-image-model.py --download-sdxl-base
```

The helper resumes a partial file, locks against concurrent downloaders, bounds requests/retries/bytes, verifies exact size/SHA and activates the `.safetensors` file only after verification. Short ranged requests with fresh connections recover stalled transfers without discarding completed ranges. It never overwrites an unrelated existing model. MOCK output remains visibly labelled in both UI and pixels.

## Accepted real-GPU baseline — 2026-12-04

The approved SDXL file is fully installed and SHA-256 verified. Production browser QA passed both authored workflows on the actual Arc A770 at 768×448: txt2img (16 steps, seed 12345) and img2img (20-step sampler, denoise 0.7). ComfyUI execution times were 18.34 and 17.38 seconds, without OOM fallback. Preview/reload-before-apply, apply/undo/redo/save/reload, stale-prompt indication, unchanged slide text, three-page PDF and 390px layout passed with `mock=false`. The raster was visually inspected. All owned QA records were removed; all existing user tables still matched the deployment backup.

Final telemetry showed no active provider/release warning and zero PyTorch reserved GPU memory, with full reported device memory free. The local server remains running. After reboot, start it with the launcher above; Windows autostart was not configured. See IMPLEMENTATION_STATUS.md for complete test counts and evidence. This acceptance covers the two verified native graphs; advanced adapters listed above remain unimplemented.
