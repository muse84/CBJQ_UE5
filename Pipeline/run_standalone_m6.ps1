param(
    [int]$RunCount = 1,
    [double]$TimeScale = 1.0,
    [string]$Res = '1280x720',
    [string]$Map = '/Game/Maps/L_M5_Mission',
    [int]$Lighting = 0,
    [string]$LabelPrefix = 'realtime',
    [string]$EvidenceSubdir = 'realtime',
    [int]$TimeoutSec = 780,
    [double]$MinLogicalSeconds = 600,
    [string]$Demo = '',
    [string]$ExtraArgs = '',
    [switch]$UseCookedContent
)
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root "Evidence\m6\$EvidenceSubdir"
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$parts = $Res -split 'x'
if ($parts.Count -ne 2) { throw "Invalid Res '$Res'" }
$rx = [int]$parts[0]; $ry = [int]$parts[1]
$runs = @()
for ($i = 1; $i -le $RunCount; $i++) {
    $label = if ($RunCount -eq 1) { $LabelPrefix } else { "$LabelPrefix$i" }
    $report = Join-Path $evid "$label.report.json"
    $log = Join-Path $evid "$label.log"
    if (Test-Path $report) { Remove-Item -LiteralPath $report -Force }
    $env:CBJQ_M5_LABEL = $label
    $cookedFlag = if ($UseCookedContent) { ' -UseCookedContent' } else { '' }
    $demoFlag = if ($Demo) { " -CBJQDemo=$Demo" } else { '' }
    $extraArg = if ($ExtraArgs) { ' ' + $ExtraArgs } else { '' }
    $args = "`"$uproj`" `"$Map`" -game -CBJQAuto -CBJQTimeScale=$TimeScale -CBJQReport=`"$report`" -CBJQLighting=$Lighting$demoFlag$extraArg -windowed -ResX=$rx -ResY=$ry -unattended -nop4 -nosplash -DDC=NoZenLocalFallback$cookedFlag -abslog=`"$log`""
    $started = Get-Date
    $p = Start-Process -FilePath $editor -ArgumentList $args -PassThru
    if (-not $p.WaitForExit($TimeoutSec * 1000)) {
        try { $p.Kill() } catch {}
        $runs += [ordered]@{ label = $label; ok = $false; reason = 'timeout'; wallSeconds = [math]::Round(((Get-Date) - $started).TotalSeconds, 1); report = $report; log = $log }
        continue
    }
    $exitCode = $p.ExitCode
    $obj = $null
    if (Test-Path $report) {
        try { $obj = Get-Content -LiteralPath $report -Raw -Encoding UTF8 | ConvertFrom-Json } catch {}
    }
    $logText = if (Test-Path $log) { Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue } else { '' }
    $logFailures = @()
    foreach ($pat in @('Assertion failed', 'Fatal error', 'appError called', 'CBJQ_M5_ERROR')) {
        if ($logText -match [regex]::Escape($pat)) { $logFailures += $pat }
    }
    $checks = [ordered]@{
        reportExists = [bool]$obj
        cleared = [bool]($obj -and $obj.cleared)
        logicalDuration = [bool]($obj -and $obj.logicalSeconds -ge $MinLogicalSeconds)
        bossSpawnedAndDead = [bool]($obj -and $obj.bossSpawned -and $obj.bossDead)
        waves = [bool]($obj -and $obj.waves -gt 0)
        kills = [bool]($obj -and $obj.kills -gt 0)
        shotsAndHits = [bool]($obj -and $obj.shots -gt 0 -and $obj.hits -gt 0)
        navProjected = [bool]($obj -and $obj.navProjectedEnemies -gt 0 -and $obj.navPathQueryEnemies -gt 0)
        hudPainted = [bool]($obj -and $obj.hudPaintCount -gt 0)
        teamVisuals = [bool]($obj -and $obj.visualCharactersApplied -ge 3 -and $obj.visualCharacterStates -and $obj.visualCharacterStates.Count -ge 3)
        audioLoadedAndPlayed = [bool]($obj -and $obj.audioCuesLoaded -ge 4 -and $obj.audioEvents -gt 0)
        materialAudit = [bool]($obj -and $obj.materialSlotsChecked -gt 0 -and $obj.materialFallbackCount -eq 0)
        materialPreset = [bool]($obj -and $obj.materialPresetFailedLoads -eq 0 -and (-not ($Lighting -ne 0 -and $Map -eq '/Game/Maps/L_M5_Mission') -or $obj.materialPresetSlotsSwapped -gt 0))
        demoConfig = (-not $Demo) -or [bool]($obj -and $obj.demoMode -and $obj.demoId -eq $Demo -and $obj.demoConfigLoaded)
        noLogFailures = ($logFailures.Count -eq 0)
    }
    $ok = $true
    foreach ($k in $checks.Keys) { if (-not $checks[$k]) { $ok = $false } }
    $runs += [ordered]@{
        label = $label; ok = $ok; processExit = $exitCode; wallSeconds = [math]::Round(((Get-Date) - $started).TotalSeconds, 1)
        checks = $checks; logFailures = @($logFailures); reportObj = $obj; report = $report; log = $log
    }
    Write-Output "$label ok=$ok exit=$exitCode wall=$([math]::Round(((Get-Date) - $started).TotalSeconds, 1))s"
}
$allOk = ($runs.Count -eq $RunCount) -and (@($runs | Where-Object { -not $_.ok }).Count -eq 0)
$summary = [ordered]@{
    map = $Map; lighting = $Lighting; timeScale = $TimeScale; res = $Res; runCount = $RunCount; ok = $allOk
    minLogicalSeconds = $MinLogicalSeconds; demo = $Demo
    useCookedContent = [bool]$UseCookedContent
    runs = @($runs)
    finishedAt = (Get-Date).ToString('s')
}
$summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $evid 'runs_summary.json') -Encoding UTF8
if (-not $allOk) { Write-Error "M6 standalone gate failed; see $evid"; exit 1 }
Write-Output "M6 standalone gate passed ($RunCount runs, map $Map, timeScale $TimeScale)"
