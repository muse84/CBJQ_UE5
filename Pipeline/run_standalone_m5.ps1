param(
    [int]$RunCount = 3,
    [double]$TimeScale = 10.0,
    [string]$Res = '1280x720',
    [string]$Map = '/Game/Maps/L_M5_Mission',
    [int]$Lighting = 0,
    [string]$LabelPrefix = 'run',
    [int]$TimeoutSec = 300
)
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root 'Evidence\m5\standalone'
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$parts = $Res -split 'x'
if ($parts.Count -ne 2) { throw "Invalid Res '$Res'" }
$rx = [int]$parts[0]; $ry = [int]$parts[1]
$runs = @()
for ($i = 1; $i -le $RunCount; $i++) {
    $label = "$LabelPrefix$i"
    $report = Join-Path $evid "$label.report.json"
    $log = Join-Path $evid "$label.log"
    if (Test-Path $report) { Remove-Item -LiteralPath $report -Force }
    $env:CBJQ_M5_LABEL = $label
    $args = "`"$uproj`" `"$Map`" -game -CBJQAuto -CBJQTimeScale=$TimeScale -CBJQReport=`"$report`" -CBJQLighting=$Lighting -windowed -ResX=$rx -ResY=$ry -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=`"$log`""
    $started = Get-Date
    $p = Start-Process -FilePath $editor -ArgumentList $args -PassThru
    if (-not $p.WaitForExit($TimeoutSec * 1000)) {
        try { $p.Kill() } catch {}
        $runs += [ordered]@{ label = $label; ok = $false; reason = 'timeout'; report = $report; log = $log }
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
        logical10Min = [bool]($obj -and $obj.logicalSeconds -ge 600)
        bossSpawnedAndDead = [bool]($obj -and $obj.bossSpawned -and $obj.bossDead)
        waves = [bool]($obj -and $obj.waves -gt 0)
        kills = [bool]($obj -and $obj.kills -gt 0)
        shotsAndHits = [bool]($obj -and $obj.shots -gt 0 -and $obj.hits -gt 0)
        navProjected = [bool]($obj -and $obj.navProjectedEnemies -gt 0 -and $obj.navPathQueryEnemies -gt 0)
        hudPainted = [bool]($obj -and $obj.hudPaintCount -gt 0)
        audioLoadedAndPlayed = [bool]($obj -and $obj.audioCuesLoaded -ge 4 -and $obj.audioEvents -gt 0)
        noLogFailures = ($logFailures.Count -eq 0)
    }
    $ok = $true
    foreach ($k in $checks.Keys) { if (-not $checks[$k]) { $ok = $false } }
    $runs += [ordered]@{
        label = $label; ok = $ok; processExit = $exitCode; wallSeconds = [math]::Round(((Get-Date) - $started).TotalSeconds, 1)
        checks = $checks; logFailures = @($logFailures); reportObj = $obj; report = $report; log = $log
    }
    Write-Output "$label ok=$ok exit=$exitCode"
}
$allOk = ($runs.Count -eq $RunCount) -and (@($runs | Where-Object { -not $_.ok }).Count -eq 0)
$summary = [ordered]@{
    map = $Map; lighting = $Lighting; timeScale = $TimeScale; res = $Res; runCount = $RunCount; ok = $allOk; runs = @($runs)
    finishedAt = (Get-Date).ToString('s')
}
$name = if ($LabelPrefix -eq 'original') { 'original_smoke.json' } else { 'runs_summary.json' }
$summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $evid $name) -Encoding UTF8
if (-not $allOk) { Write-Error "M5 standalone gate failed; see $evid"; exit 1 }
Write-Output "M5 standalone gate passed ($RunCount runs, map $Map)"
