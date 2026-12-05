param([int]$Port = 8188)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$runtime = Join-Path $taskRoot '.cache/comfy-runtime'
$python = Join-Path $runtime '.venv/Scripts/python.exe'
$repo = Join-Path $runtime 'ComfyUI'
if (!(Test-Path -LiteralPath (Join-Path $runtime 'runtime.json'))) { throw 'Run scripts/setup-comfyui.py --install first' }
if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) { throw "Port $Port is already in use; the existing server was left unchanged" }
$tokenFile = Join-Path $runtime 'owner-token.txt'
if (Test-Path -LiteralPath $tokenFile) { $token = (Get-Content -LiteralPath $tokenFile -Raw).Trim() } else { $token = [Guid]::NewGuid().ToString('N'); [IO.File]::WriteAllText($tokenFile, $token) }
if ($token -notmatch '^[a-f0-9]{32}$') { throw 'Invalid runtime ownership token' }
$userDirectory = Join-Path $runtime "lps-owned-$token"
[IO.Directory]::CreateDirectory($userDirectory) | Out-Null
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:PYTHONUTF8 = '1'
$arguments = @('main.py', '--listen', '127.0.0.1', '--port', "$Port", '--offline', '--disable-all-custom-nodes', '--disable-auto-launch', '--user-directory', "`"$userDirectory`"")
$process = Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtime 'server.out.log') -RedirectStandardError (Join-Path $runtime 'server.err.log')
$info = @{ pid = $process.Id; created = $process.StartTime.ToUniversalTime().ToString('o'); port = $Port; repo = $repo; owner_marker = "lps-owned-$token" }
$info | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $runtime 'server.json')
$ready = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    $process.Refresh()
    if ($process.HasExited) { throw 'ComfyUI stopped during startup. Check .cache/comfy-runtime/server.err.log' }
    try { $null = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/system_stats" -TimeoutSec 2; $ready = $true; break } catch { Start-Sleep -Milliseconds 500 }
}
if (!$ready) { throw 'Startup is still pending. Check .cache/comfy-runtime/server.err.log' }
Write-Output "ComfyUI is ready on 127.0.0.1:$Port (PID $($process.Id)); no model weights are downloaded."
