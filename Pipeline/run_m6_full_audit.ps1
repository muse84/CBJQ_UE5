param([int]$TimeoutSec = 300)
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root 'Evidence\m6\full_audit'
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$report = Join-Path $evid 'audit.json'
$log = Join-Path $evid 'audit.log'
if (Test-Path $report) { Remove-Item $report -Force }
$script = Join-Path $root 'Pipeline\ue\m6_full_audit.py'
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$env:CBJQ_PY_REPORT = $report
$argString = "`"$uproj`" -ExecCmds=`"py $script`" -unattended -nop4 -nosplash -windowed -ResX=1280 -ResY=720 -DDC=NoZenLocalFallback -abslog=`"$log`""
$p = Start-Process -FilePath $editor -ArgumentList $argString -PassThru
$deadline = (Get-Date).AddSeconds($TimeoutSec)
while (-not $p.HasExited -and (Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 500
    try { $p.Refresh() } catch {}
}
if (-not $p.HasExited) {
    try { Stop-Process -Id $p.Id -Force } catch {}
    Write-Error "Full material audit timed out after $TimeoutSec seconds; log=$log"
    exit 1
}
$p.WaitForExit()
$p.Refresh()
$reportObj = if (Test-Path $report) { Get-Content $report -Raw -Encoding UTF8 | ConvertFrom-Json } else { $null }
$summary = [ordered]@{
    processExit = $p.ExitCode
    reportExists = (Test-Path $report)
    ok = ($reportObj -and $reportObj.ok)
    report = $reportObj
    log = $log
}
$summary | ConvertTo-Json -Depth 12 | Set-Content (Join-Path $evid 'run.json') -Encoding UTF8
if (-not $summary.ok) {
    Write-Error ('Full material audit failed; see ' + $report)
    exit 1
}
Write-Output ('Full material audit passed: ' + $report)
exit 0
