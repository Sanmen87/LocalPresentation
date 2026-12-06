$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$runtime = Join-Path $taskRoot '.cache/qwen-image21-pilot/runtime'
$repo = Join-Path $runtime 'ComfyUI'
$python = Join-Path $runtime '.venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath (Join-Path $runtime 'runtime.json'))) { throw 'Prepare the separate Qwen runtime first' }
if (Get-NetTCPConnection -LocalPort 8189 -State Listen -ErrorAction SilentlyContinue) { throw 'Pilot port already occupied; existing server left untouched' }
$config = Join-Path $runtime 'models.yaml'
$modelRoot = Join-Path $taskRoot '.cache/qwen-image21-pilot/models'
$text = "qwen_pilot:`n  base_path: '$($modelRoot.Replace('\','/'))'`n  diffusion_models: diffusion_models`n  text_encoders: text_encoders`n  vae: vae`n"
[IO.File]::WriteAllText($config,$text)
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:PYTHONUTF8 = '1'
$tokenFile = Join-Path $runtime 'owner-token.txt'
if (Test-Path -LiteralPath $tokenFile) { $token = (Get-Content -LiteralPath $tokenFile -Raw).Trim() } else { $token = [Guid]::NewGuid().ToString('N'); [IO.File]::WriteAllText($tokenFile,$token) }
if ($token -notmatch '^[a-f0-9]{32}$') { throw 'Invalid runtime ownership token' }
$userDirectory = Join-Path $runtime "lps-owned-$token"
[IO.Directory]::CreateDirectory($userDirectory) | Out-Null
$arguments = @('main.py','--listen','127.0.0.1','--port','8189','--offline','--disable-all-custom-nodes','--whitelist-custom-nodes','ComfyUI-GGUF','--disable-auto-launch','--cache-none','--preview-method','none','--reserve-vram','2.0','--cpu-vae','--user-directory',"`"$userDirectory`"",'--extra-model-paths-config',"`"$config`"")
$process = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtime 'server.out.log') -RedirectStandardError (Join-Path $runtime 'server.err.log')
@{pid=$process.Id;created=$process.StartTime.ToUniversalTime().ToString('o');port=8189;repo=$repo;arguments=$arguments} | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $runtime 'server.json')
Write-Output "Owned isolated Qwen pilot starting on loopback 8189, PID $($process.Id). Production configuration is unchanged."
