param([Parameter(Mandatory=$true)][int]$TargetPid, [ValidateRange(1,60)][int]$Samples=20)
$ErrorActionPreference='Stop'
$taskRoot=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$output=Join-Path $taskRoot 'test-results/qwen-image21-xpu'
[IO.Directory]::CreateDirectory($output) | Out-Null
$rows=@()
for($index=0;$index -lt $Samples;$index++) {
 $values=@(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine | Where-Object {$_.Name -like "pid_${TargetPid}_*"} | Select-Object Name,UtilizationPercentage)
 $rows+=@{observed_utc=(Get-Date).ToUniversalTime().ToString('o');process_id=$TargetPid;engines=$values}
 Start-Sleep -Seconds 1
}
$rows | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 (Join-Path $output 'xpu-counter-samples.json')
Write-Output 'Saved raw Windows per-engine samples for the requested research process. Engine percentages are not added into a device utilization percentage.'
