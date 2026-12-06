param([ValidateSet('cpu','xpu')][string]$Vae='cpu',[switch]$DisableMmap)
$ErrorActionPreference='Stop'
$taskRoot=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (Get-NetTCPConnection -LocalPort 8190 -State Listen -ErrorAction SilentlyContinue) {throw 'Study port 8190 occupied; existing server left untouched'}
$health=Invoke-RestMethod -Uri 'http://127.0.0.1:8080/api/health' -TimeoutSec 10
if ($health.status -ne 'ok') {throw 'The web backend must remain available during this study'}
$runtime=Join-Path $taskRoot '.cache/qwen-image21-pilot/runtime'
$study=Join-Path $taskRoot '.cache/image-engine-v2-study'
[IO.Directory]::CreateDirectory($study) | Out-Null
$repo=Join-Path $runtime 'ComfyUI'
$plugin=Join-Path $repo 'custom_nodes/LPSResearchMetrics'
[IO.Directory]::CreateDirectory($plugin) | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'research_metrics.py') -Destination (Join-Path $plugin '__init__.py')
$tokenFile=Join-Path $study 'owner-token.txt'
if (Test-Path -LiteralPath $tokenFile) {$token=(Get-Content -LiteralPath $tokenFile -Raw).Trim()} else {$token=[Guid]::NewGuid().ToString('N');[IO.File]::WriteAllText($tokenFile,$token)}
if ($token -notmatch '^[a-f0-9]{32}$') {throw 'Invalid study ownership token'}
$userDirectory=Join-Path $study "lps-owned-$token"
[IO.Directory]::CreateDirectory($userDirectory) | Out-Null
$events=Join-Path $study "events-$Vae-$([DateTimeOffset]::UtcNow.ToUnixTimeSeconds()).jsonl"
$env:LPS_STUDY_EVENTS=$events;$env:HF_HUB_OFFLINE='1';$env:TRANSFORMERS_OFFLINE='1';$env:PYTHONUTF8='1'
$arguments=@('main.py','--listen','127.0.0.1','--port','8190','--offline','--disable-all-custom-nodes','--whitelist-custom-nodes','ComfyUI-GGUF','LPSResearchMetrics','--disable-auto-launch','--cache-none','--preview-method','none','--reserve-vram','2.0','--user-directory',"`"$userDirectory`"",'--extra-model-paths-config',"`"$(Join-Path $runtime 'models.yaml')`"")
if($Vae -eq 'cpu') {$arguments+='--cpu-vae'}
if($DisableMmap) {$arguments+='--disable-mmap'}
$process=Start-Process -FilePath (Join-Path $runtime '.venv/Scripts/python.exe') -ArgumentList $arguments -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $study "server-$Vae.out.log") -RedirectStandardError (Join-Path $study "server-$Vae.err.log")
@{pid=$process.Id;created=$process.StartTime.ToUniversalTime().ToString('o');port=8190;vae=$Vae;disable_mmap=$DisableMmap.IsPresent;events=$events;repo=$repo;arguments=$arguments} | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $study 'server.json')
Write-Output "Owned $Vae VAE study on isolated port 8190; production launchers/settings are unchanged."
