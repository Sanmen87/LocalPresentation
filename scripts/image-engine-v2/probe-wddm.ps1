param([Parameter(Mandatory=$true)][int[]]$TargetPids,[ValidateRange(1,60)][int]$Samples=20,[ValidatePattern('^[a-z0-9_-]+$')][string]$Label='study')
$ErrorActionPreference='Stop'
$taskRoot=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$output=Join-Path $taskRoot 'test-results/image-engine-v2/resource-study'
[IO.Directory]::CreateDirectory($output) | Out-Null
$pattern='^pid_('+($TargetPids -join '|')+')_'
$rows=@()
for($index=0;$index -lt $Samples;$index++) {
 $memory=@(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory | Where-Object {$_.Name -match $pattern} | Select-Object Name,DedicatedUsage,SharedUsage,TotalCommitted)
 $engines=@(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine | Where-Object {$_.Name -match $pattern} | Select-Object Name,UtilizationPercentage)
 $rows+=@{observed_utc=(Get-Date).ToUniversalTime().ToString('o');memory=$memory;engines=$engines}
 Start-Sleep -Seconds 1
}
@{process_ids=$TargetPids;samples=$rows;interpretation='Raw Windows WDDM per-process/adapter residency and per-engine counters. Shared usage is separate from dedicated. These are not whole-card totals; engine percentages are not added.'} | ConvertTo-Json -Depth 7 | Set-Content -Encoding UTF8 (Join-Path $output "wddm-$Label.json")
Write-Output 'Saved raw process-scoped WDDM memory/engine evidence without changing model state.'
