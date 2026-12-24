param([int]$TimeoutSec = 300, [string]$ScriptName = 'pie_team3_scene_capture_verify.py')
$root = 'G:\CBJQ_UE5'
$report = Join-Path $root 'Evidence\pie_team3_visual.json'
if (Test-Path $report) { Remove-Item $report -Force }
$log = Join-Path $root 'Evidence\pie_team3_pie.log'
$script = Join-Path $root ('Pipeline\ue\' + $ScriptName)
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$env:CBJQ_PY_REPORT = $report
# Render without -nullrhi so materials and screenshots execute for real.
$argString = "`"$uproj`" -ExecCmds=`"py $script`" -unattended -nop4 -nosplash -windowed -ResX=1280 -ResY=720 -DDC=NoZenLocalFallback -abslog=`"$log`""
$p = Start-Process -FilePath $editor -ArgumentList $argString -PassThru
$deadline = (Get-Date).AddSeconds($TimeoutSec)
while (-not $p.HasExited -and (Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 500
    try { $p.Refresh() } catch {}
}
if (-not $p.HasExited) {
    try { Stop-Process -Id $p.Id -Force } catch {}
    throw "PIE verification timed out after $TimeoutSec seconds; log=$log"
}
$p.WaitForExit()
$p.Refresh()
$reportObj = if (Test-Path $report) { Get-Content $report -Raw -Encoding UTF8 | ConvertFrom-Json } else { $null }
$summary = [ordered]@{ processExit = $p.ExitCode; reportExists = (Test-Path $report); ok = ($reportObj -and $reportObj.ok); report = $reportObj; log = $log }
$summary | ConvertTo-Json -Depth 12 | Set-Content (Join-Path $root 'Evidence\pie_team3_visual_summary.json') -Encoding UTF8
if (-not $summary.ok) {
    Write-Error ('PIE visual verification failed; see ' + $report)
    exit 1
}
Write-Output ('PIE visual verification passed: ' + $report)
exit 0
