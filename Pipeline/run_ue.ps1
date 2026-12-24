param(
    [Parameter(Mandatory=$true)][string]$PythonScript,
    [string]$ReportName = "ue_python_last_report.json",
    [int]$TimeoutSec = 600,
    [switch]$NullRHI,
    [string[]]$ExtraArgs = @()
)
$ErrorActionPreference = 'Stop'
$workRoot = 'G:\CBJQ_UE5'
$engineRoot = 'D:\Epic Games\UE_5.9\UE_5.9'
$editor = Join-Path $engineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproject = Join-Path $workRoot 'CBJQ\CBJQ.uproject'
$env:CBJQ_SOURCE_ROOT = 'G:\cbjq_recon'
$env:CBJQ_WORK_ROOT = $workRoot
Set-Item -Path 'Env:UE-LocalDataCachePath' -Value (Join-Path $workRoot 'DDC\Local')
$logs = Join-Path $workRoot 'Logs'
New-Item -ItemType Directory -Force -Path $logs | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss_fff'
$log = Join-Path $logs "ue_python_$stamp.log"
$report = Join-Path $workRoot "Evidence\$ReportName"
if (Test-Path $report) { Remove-Item -LiteralPath $report -Force }
$pyAbs = (Resolve-Path -LiteralPath $PythonScript).Path
$env:CBJQ_PY_REPORT = $report
$argList = @($uproject, "-ExecutePythonScript=$pyAbs", '-unattended', '-nop4', '-nosplash', '-DDC=NoZenLocalFallback', "-AbsLog=$log")
if ($NullRHI) { $argList += '-nullrhi' }
$argList = $argList + $ExtraArgs
$p = Start-Process -FilePath $editor -ArgumentList $argList -PassThru
$finished = $p.WaitForExit($TimeoutSec * 1000)
if (-not $finished) {
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
    throw "UnrealEditor-Cmd timed out after ${TimeoutSec}s (killed PID $($p.Id)); log=$log"
}
$p.WaitForExit()
$p.Refresh()
$exitCode = $p.ExitCode
$exists = Test-Path -LiteralPath $report
$reportOk = $false
$errors = @('report_missing')
if ($exists) {
    try {
        $j = Get-Content -LiteralPath $report -Raw -Encoding UTF8 | ConvertFrom-Json
        $reportOk = ($j.ok -eq $true) -and ($null -eq $j.errors -or $j.errors.Count -eq 0)
        if (-not $reportOk) { $errors = @('report_not_ok') }
    } catch { $errors = @('report_parse_failed') }
}
$tail = @()
if (Test-Path $log) {
    $allLines = [System.IO.File]::ReadAllLines($log)
    $startAt = [Math]::Max(0, $allLines.Count - 40)
    if ($allLines.Count -gt 0) { $tail = @($allLines[$startAt..($allLines.Count - 1)] | ForEach-Object { [string]$_ }) }
}
$result = [ordered]@{
    script = $pyAbs; exited = $true; exitCode = $exitCode; report = $report; reportExists = $exists
    reportOk = $reportOk; errors = $errors; log = $log; logTail = $tail
}
$result | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $logs "ue_python_$stamp.json") -Encoding UTF8
$result | ConvertTo-Json -Depth 6
if ($exitCode -ne 0 -or -not $reportOk) { exit 1 }
exit 0
