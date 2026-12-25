param(
    [int]$TimeoutSec = 900,
    [string]$EvidenceSubdir = 'demolevel_area02'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$ue = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$evid = Join-Path $root ('Evidence\m6\' + $EvidenceSubdir)
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$reportPath = Join-Path $evid 'map_build.json'
$manifestPath = Join-Path $root 'Evidence\m6\area02_work\manifest.json'
$log = Join-Path $evid 'ue_build.log'
if (Test-Path -LiteralPath $reportPath) { Remove-Item -LiteralPath $reportPath -Force }
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$ok = $false
$exitCode = -1
$report = $null
$failReason = $null
if (-not (Test-Path -LiteralPath $manifestPath)) {
    $failReason = 'missing area02 manifest: ' + $manifestPath
} else {
    $env:CBJQ_PY_REPORT = $reportPath.Replace('\', '/')
    $env:CBJQ_AREA02_MANIFEST = $manifestPath.Replace('\', '/')
    $argString = "`"$uproj`" -ExecCmds=`"py G:/CBJQ_UE5/Pipeline/ue/m6_import_area02_demolevel.py`" -unattended -nop4 -nosplash -windowed -ResX=1280 -ResY=720 -DDC=NoZenLocalFallback -abslog=`"$log`""
    $proc = Start-Process -FilePath $ue -ArgumentList $argString -PassThru
    if (-not $proc.WaitForExit($TimeoutSec * 1000)) {
        try { $proc.Kill() } catch {}
        $failReason = 'timeout after ' + $TimeoutSec + 's'
    } else {
        $exitCode = $proc.ExitCode
    }
    if (Test-Path -LiteralPath $reportPath) {
        try { $report = Get-Content -LiteralPath $reportPath -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $failReason = 'report parse: ' + $_.Exception.Message }
    } elseif (-not $failReason) {
        $failReason = 'report missing'
    }
    if ($report -and -not $failReason) {
        $c = $report.counts
        $checks = [ordered]@{
            processExitZero = ($exitCode -eq 0)
            reportOk = [bool]$report.ok
            saved = [bool]$report.saved
            meshesImported = ([int]$c.area02MeshesImported -eq 396)
            ismActors = ([int]$c.area02IsmActors -eq 396)
            instances = ([int]$c.area02Instances -eq 12509)
            noMissingMeshes = ([int]$c.missingMeshAssets -eq 0)
            covers = ([int]$c.blindageCovers -eq 50)
            spawnPoints = ([int]$c.npcSpawnPoints -eq 12)
            fallbackZero = ([int]$c.fixedFallbackSlots -eq 0)
            noErrors = (@($report.errors).Count -eq 0)
        }
        $ok = ($checks.Values -notcontains $false)
        if (-not $ok) { $failReason = 'checks failed' }
    }
}
$sw.Stop()
$run = [ordered]@{
    ok = $ok
    processExit = $exitCode
    reportExists = ($null -ne $report)
    report = $report
    log = $log
    failReason = $failReason
    wallSeconds = [math]::Round($sw.Elapsed.TotalSeconds, 2)
}
$run | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $evid 'run.json') -Encoding UTF8
Write-Output ("demolevel build ok=" + $ok + " exit=" + $exitCode + " wall=" + $run.wallSeconds + "s")
if (-not $ok) {
    if ($failReason) { Write-Output ("FAIL: " + $failReason) }
    exit 1
}
exit 0
