param(
    [int]$TimeoutSec = 1800,
    [string]$TargetPlatform = 'Windows',
    [string[]]$Maps = @('/Game/Maps/L_M5_Mission', '/Game/Maps/L_M5_Mission_Original', '/Game/Maps/L_Dev_Lookdev', '/Game/Maps/L_M5_DemoLevel_1021', '/Game/Maps/L_Login')
)
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root 'Evidence\m6\cook'
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$log = Join-Path $evid 'cook.log'
$report = Join-Path $evid 'cook_report.json'
$cooked = Join-Path $root 'CBJQ\Saved\Cooked'
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }
if (Test-Path $report) { Remove-Item -LiteralPath $report -Force }
if (Test-Path $cooked) { Remove-Item -LiteralPath $cooked -Recurse -Force }
$mapArg = $Maps -join '+'
$args = "`"$uproj`" -run=Cook -TargetPlatform=$TargetPlatform -Map=$mapArg -SkipZenStore -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=`"$log`""
$started = Get-Date
$p = Start-Process -FilePath $editor -ArgumentList $args -PassThru
$timedOut = $false
if (-not $p.WaitForExit($TimeoutSec * 1000)) {
    $timedOut = $true
    try { $p.Kill() } catch {}
}
$exitCode = if ($timedOut) { -1 } else { $p.ExitCode }
$wall = [math]::Round(((Get-Date) - $started).TotalSeconds, 1)
$logText = if (Test-Path $log) { Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue } else { '' }
$fatalPatterns = @('Fatal error', 'Assertion failed', 'appError called', 'Critical error', 'Cook failed', 'BUILD FAILED')
$logFailures = @()
foreach ($pat in $fatalPatterns) {
    if ($logText -match [regex]::Escape($pat)) { $logFailures += $pat }
}
$errorLines = @()
if ($logText) {
    $errorLines = @($logText -split "`r?`n" | Where-Object { $_ -match 'LogCook: Error:|LogScript: Error:|LogAnimation: Error:|Error: Failed to load|Error: Unable to load|Error: Could not' } | Select-Object -First 80)
}
$fallbackHits = @()
if ($logText) {
    $fallbackHits = @($logText -split "`r?`n" | Where-Object { ($_ -notmatch 'Missing cached shadermap') -and ($_ -match 'MI_Fallback|Missing material|Failed to find material|DefaultMaterial.*fallback') } | Select-Object -First 40)
}
$cookedContent = Join-Path $cooked "$TargetPlatform\CBJQ\Content"
$allCooked = @()
if (Test-Path $cookedContent) {
    $allCooked = @(Get-ChildItem -LiteralPath $cookedContent -Recurse -File -ErrorAction SilentlyContinue)
}
$uassetCount = @($allCooked | Where-Object { $_.Extension -in '.uasset', '.umap', '.uexp', '.ubulk' }).Count
$cookedPackagesFromLog = 0
if ($logText -match 'Packages Cooked: (\d+),') { $cookedPackagesFromLog = [int]$Matches[1] }
$mapFiles = @('Maps\L_M5_Mission.umap', 'Maps\L_M5_Mission_Original.umap', 'Maps\L_Dev_Lookdev.umap', 'Maps\L_M5_DemoLevel_1021.umap', 'Maps\L_Login.umap')
$required = [ordered]@{}
foreach ($rel in $mapFiles) {
    $required[$rel] = Test-Path (Join-Path $cookedContent $rel)
}
$required['CBJQ\Audio\SFX_Fire.uasset'] = Test-Path (Join-Path $cookedContent 'CBJQ\Audio\SFX_Fire.uasset')
$required['Areas\Area01\Materials'] = Test-Path (Join-Path $cookedContent 'Areas\Area01\Materials')
$missingRequired = @($required.Keys | Where-Object { -not $required[$_] })
$ok = (-not $timedOut) -and ($exitCode -eq 0) -and ($logFailures.Count -eq 0) -and ($errorLines.Count -eq 0) -and ($missingRequired.Count -eq 0)
$summary = [ordered]@{
    ok = $ok
    command = $args
    targetPlatform = $TargetPlatform
    processExit = $exitCode
    timedOut = $timedOut
    wallSeconds = $wall
    startedAt = $started.ToString('s')
    finishedAt = (Get-Date).ToString('s')
    logFailures = @($logFailures)
    errorLineCount = $errorLines.Count
    errorLines = @($errorLines)
    fallbackLogHitCount = $fallbackHits.Count
    fallbackLogHits = @($fallbackHits)
    cookedFileCount = $allCooked.Count
    cookedAssetFileCount = $uassetCount
    cookedPackagesFromLog = $cookedPackagesFromLog
    requiredFiles = $required
    missingRequired = @($missingRequired)
    cookedContentDir = $cookedContent
    log = $log
}
$summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $report -Encoding UTF8
Write-Output "cook ok=$ok exit=$exitCode wall=$wall assets=$uassetCount errors=$($errorLines.Count) fallbackHits=$($fallbackHits.Count)"
if (-not $ok) { exit 1 }
