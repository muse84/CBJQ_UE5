param(
    [string]$Map = '/Game/Maps/L_M5_Mission',
    [int]$ResX = 1600,
    [int]$ResY = 1000,
    [int]$TimeoutSec = 120,
    [switch]$Wide,
    [switch]$Hwrt,
    [ValidateSet('', 'auto', 'tsr', 'opensr', 'fsr', 'dlss')]
    [string]$Upscaler = '',
    [string]$EvidenceSubdir = 'preset_shots',
    [string]$ExtraArgs = ''
)
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root ('Evidence\m6\' + $EvidenceSubdir)
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$runs = @()
$prefix = if ($Hwrt) { 'hwrt_' } elseif ($Wide) { 'panorama_' } else { '' }
$wideArg = if ($Wide) { ' -CBJQPresetWide' } else { '' }
$upscalerArg = if ($Upscaler) { " -CBJQUpscaler=$Upscaler" } else { '' }
# HWRT pilot only: override the project setting on this process command line so the default ini
# stays untouched; r.RayTracing is consumed once during RHI startup, before BeginPlay CVar calls.
if ($Hwrt) { $wideArg += ' -CBJQHWRT -ini:Engine:[/Script/Engine.RendererSettings]:r.RayTracing=True -ini:Engine:[/Script/Engine.RendererSettings]:r.SkinCache.CompileShaders=1' }
foreach ($style in @(0, 1)) {
    $name = if ($style -eq 0) { 'realistic' } else { 'original' }
    $shot = Join-Path $evid "$prefix$name.png"
    $log = Join-Path $evid "$prefix$name.log"
    foreach ($p in @($shot, $log)) { if (Test-Path $p) { Remove-Item -LiteralPath $p -Force } }
    $extraArg = if ($ExtraArgs) { ' ' + $ExtraArgs } else { '' }
    $args = "`"$uproj`" `"$Map`" -game -CBJQLighting=$style -CBJQPresetShot=`"$shot`"$wideArg$upscalerArg$extraArg -windowed -ResX=$ResX -ResY=$ResY -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=`"$log`""
    $started = Get-Date
    $p = Start-Process -FilePath $editor -ArgumentList $args -PassThru
    $timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
    if ($timedOut) { try { $p.Kill() } catch {} }
    $exitCode = if ($timedOut) { -1 } else { $p.ExitCode }
    $logText = if (Test-Path $log) { Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue } else { '' }
    $logFailures = @()
    foreach ($pat in @('Assertion failed', 'Fatal error', 'appError called')) { if ($logText -match [regex]::Escape($pat)) { $logFailures += $pat } }
    # UE may append .png or add no suffix; accept any produced png next to the requested name.
    $produced = @(Get-ChildItem -LiteralPath $evid -Filter "$prefix$name*.png" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending)
    $shotPath = if ($produced.Count -gt 0) { $produced[0].FullName } else { $null }
    $swap = if ($logText -match 'CBJQ_M6_PRESET_SHOT .*swapped=(\d+) failed=(\d+)') { [ordered]@{ swapped = [int]$Matches[1]; failed = [int]$Matches[2] } } else { $null }
    $arbiter = if ($logText -match 'CBJQ_UPSCALER backend=(\w+) requested=(\w+) available_dlss=(\d+) available_fsr=(\d+) available_opensr=(\d+)') {
        [ordered]@{ backend = $Matches[1]; requested = $Matches[2]; availableDlss = [int]$Matches[3]; availableFsr = [int]$Matches[4]; availableOpenSR = [int]$Matches[5] }
    } else { $null }
    $ok = (-not $timedOut) -and ($exitCode -eq 0) -and [bool]$shotPath -and ($logFailures.Count -eq 0) -and ($swap -ne $null) -and ($swap.failed -eq 0) -and ($arbiter -ne $null)
    $runs += [ordered]@{ name = $name; style = $style; ok = $ok; exit = $exitCode; timedOut = $timedOut
        wallSeconds = [math]::Round(((Get-Date) - $started).TotalSeconds, 1); shot = $shotPath; log = $log
        logFailures = @($logFailures); swap = $swap; arbiter = $arbiter }
    Write-Output "$name ok=$ok exit=$exitCode shot=$shotPath"
}
$allOk = ($runs.Count -eq 2) -and (@($runs | Where-Object { -not $_.ok }).Count -eq 0)
$summaryName = if ($Hwrt) { 'hwrt_summary.json' } elseif ($Wide) { 'panorama_summary.json' } else { 'preset_shots_summary.json' }
[ordered]@{ ok = $allOk; map = $Map; res = "$ResX x $ResY"; wide = [bool]$Wide; hwrt = [bool]$Hwrt; upscaler = $Upscaler; runs = @($runs); finishedAt = (Get-Date).ToString('s') } |
    ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $evid $summaryName) -Encoding UTF8
if (-not $allOk) { Write-Error "preset shots failed; see $evid"; exit 1 }
Write-Output "preset shots passed: $evid"
