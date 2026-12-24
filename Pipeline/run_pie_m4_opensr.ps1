param(
    [ValidateSet('tsr', 'opensr')]
    [string]$Mode = 'opensr',
    [string]$Res = '1280x720',
    [int]$TimeoutSec = 300
)

$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root "Evidence\m4_opensr\$Mode"
$report = Join-Path $evid 'report.json'
$log = Join-Path $evid 'pie.log'
$script = Join-Path $root 'Pipeline\ue\m4_opensr_verify.py'
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$profileDir = Join-Path $root 'CBJQ\Saved\Profiling'

New-Item -ItemType Directory -Force -Path $evid | Out-Null
if (Test-Path $report) { Remove-Item -LiteralPath $report -Force }

$parts = $Res -split 'x'
if ($parts.Count -ne 2) { throw "Invalid Res '$Res', expected WxH" }
$rx = [int]$parts[0]
$ry = [int]$parts[1]

$env:CBJQ_PY_REPORT = $report
$env:CBJQ_M4_MODE = $Mode
$env:CBJQ_M4_RES = $Res
$env:CBJQ_M4_EVID_DIR = $evid

$argString = "`"$uproj`" -ExecCmds=`"py $script`" -unattended -nop4 -nosplash -windowed -ResX=$rx -ResY=$ry -DDC=NoZenLocalFallback -abslog=`"$log`""
$startedAt = Get-Date
$p = Start-Process -FilePath $editor -ArgumentList $argString -PassThru
$deadline = (Get-Date).AddSeconds($TimeoutSec)
while (-not $p.HasExited -and (Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 500
    $p.Refresh()
}
if (-not $p.HasExited) {
    try { $p.Kill() } catch {}
    throw "PIE OpenSR verification timed out after $TimeoutSec seconds; log=$log"
}
$p.WaitForExit()
$p.Refresh()
$exitCode = $p.ExitCode

$timingCsv = $null
if ($Mode -eq 'opensr' -and (Test-Path $profileDir)) {
    $csv = Get-ChildItem -LiteralPath $profileDir -Filter 'CBJQOpenSR_*.csv' -File -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($csv) {
        $timingCsv = Join-Path $evid 'opensr_timing.csv'
        Copy-Item -LiteralPath $csv.FullName -Destination $timingCsv -Force
    }
}

$reportObj = $null
if (Test-Path $report) {
    try { $reportObj = Get-Content -LiteralPath $report -Raw -Encoding UTF8 | ConvertFrom-Json } catch {}
}
$logFailures = @()
if ($Mode -eq 'opensr' -and (Test-Path $log)) {
    $logText = Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue
    foreach ($pattern in @('OpenSR failure', 'Assertion failed', 'Fatal error', 'ComputeContext', 'appError called')) {
        if ($logText -match [regex]::Escape($pattern)) { $logFailures += $pattern }
    }
}
$summary = [ordered]@{
    mode = $Mode
    res = $Res
    processExit = $exitCode
    reportExists = [bool]($reportObj)
    ok = [bool]($reportObj -and $reportObj.ok -and ($logFailures.Count -eq 0))
    logFailures = @($logFailures)
    report = $report
    log = $log
    timingCsv = $timingCsv
}
$summary | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $evid 'run.json') -Encoding UTF8

if (-not $summary.ok) {
    Write-Error "PIE OpenSR verification failed; see $report"
    exit 1
}
Write-Output "PIE OpenSR verification passed ($Mode $Res)"
