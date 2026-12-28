param(
    [int]$Style = 0,
    [string]$Closeup = '',
    [switch]$EyeDiag,
    [switch]$BlinkHold,
    [string]$IdleTime = '',
    [string]$FaceExpr = '',
    [string]$BodyAnim = '',
    [switch]$Wide,
    [switch]$Hwrt,
    [switch]$Hq,
    [int]$ResX = 1600,
    [int]$ResY = 900,
    [string]$OutDir = 'Evidence\m6\character_life\raw',
    [string]$Name = '',
    [string]$Skin = '',
    [string]$Unit = '',
    [switch]$Body,
    [string]$ExtraArgs = '',
    [int]$TimeoutSec = 150
)
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$evid = if ([IO.Path]::IsPathRooted($OutDir)) { $OutDir } else { Join-Path $root $OutDir }
New-Item -ItemType Directory -Force -Path $evid | Out-Null
if (-not $Name) {
    $bits = @('s' + $Style)
    if ($Closeup) { $bits += 'cu_' + $Closeup }
    if ($Wide) { $bits += 'wide' }
    if ($Hwrt) { $bits += 'hwrt' }
    if ($Hq) { $bits += 'hq' }
    if ($EyeDiag) { $bits += 'eye' }
    if ($BlinkHold) { $bits += 'blinkhold' }
    if ($IdleTime) { $bits += ('t' + $IdleTime) }
    $Name = $bits -join '_'
}
$shot = Join-Path $evid ($Name + '.png')
$log = Join-Path $evid ($Name + '.log')
$summaryPath = Join-Path $evid ($Name + '.json')
foreach ($p in @($shot, $log, $summaryPath)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }

$argsList = @(
    "`"$uproj`"", '"/Game/Maps/L_M5_Mission"', '-game', "-CBJQLighting=$Style",
    "-CBJQPresetShot=`"$shot`"", '-windowed', "-ResX=$ResX", "-ResY=$ResY",
    '-unattended', '-nop4', '-nosplash', '-DDC=NoZenLocalFallback', "-abslog=`"$log`""
)
if ($Hq) {
    # No-NR high-quality source (same口径 as character_materials): TSR selected explicitly so the upscaler arbiter does not re-enable OpenSR.
    $argsList += @('-CBJQUpscaler=tsr', '-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100',
        '-ini:Engine:[ConsoleVariables]:r.Lumen.ScreenProbeGather.DownsampleFactor=1',
        '-ini:Engine:[ConsoleVariables]:r.Lumen.Reflections.DownsampleFactor=1',
        '-ini:Engine:[ConsoleVariables]:r.Lumen.Reflections.ScreenSpaceReconstruction.NumSamples=48',
        '-ini:Engine:[ConsoleVariables]:r.LumenScene.Radiosity.HemisphereProbeResolution=16')
}
if ($Closeup) { $argsList += "-CBJQPresetCloseup=$Closeup" }
if ($EyeDiag) { $argsList += '-CBJQPresetCloseupEye=30' }
if ($BlinkHold) { $argsList += '-CBJQCharacterBlinkHold' }
if ($IdleTime) { $argsList += "-CBJQCharacterIdleTime=$IdleTime" }
if ($FaceExpr) { $argsList += "-CBJQFaceExpr=$FaceExpr" }
if ($BodyAnim) { $argsList += "-CBJQBodyAnim=$BodyAnim" }
if ($Wide) { $argsList += '-CBJQPresetWide' }
if ($Skin) { $argsList += "-CBJQSkin=$Skin" }
if ($Unit) { $argsList += "-CBJQUnit=$Unit" }
if ($Body) { $argsList += '-CBJQPresetBody' }
if ($Hwrt) {
    $argsList += @('-CBJQHWRT', '-ini:Engine:[/Script/Engine.RendererSettings]:r.RayTracing=True',
        '-ini:Engine:[/Script/Engine.RendererSettings]:r.SkinCache.CompileShaders=1')
}
if ($ExtraArgs) { $argsList += $ExtraArgs }
$argString = $argsList -join ' '

if ($Hq -or $Hwrt) { $env:__COMPAT_LAYER = 'HIGHDPIAWARE' }
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $editor -ArgumentList $argString -PassThru
$timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
if ($timedOut) { try { $p.Kill() } catch {} }
$exitCode = if ($timedOut) { -1 } else { $p.ExitCode }
$logText = if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue } else { '' }
$logFailures = @()
foreach ($pat in @('Assertion failed', 'Fatal error', 'appError called')) { if ($logText -match [regex]::Escape($pat)) { $logFailures += $pat } }
$ok = (-not $timedOut) -and ($exitCode -eq 0) -and (Test-Path -LiteralPath $shot) -and ($logFailures.Count -eq 0)
$life = if ($logText -match 'CBJQ_CHARACTER_LIFE slot=(\d+) id=(\S+) idle=(\d) blink=(\d) preset_frozen=(\d) frozen_t=([\-\d\.]+) blink_hold=(\d)') {
    [ordered]@{ slot = [int]$Matches[1]; id = $Matches[2]; idle = [int]$Matches[3]; blink = [int]$Matches[4]; frozen = [int]$Matches[5]; frozen_t = [double]$Matches[6]; blink_hold = [int]$Matches[7] }
} else { $null }
$upscaler = if ($logText -match 'CBJQ_UPSCALER backend=(\w+) requested=(\w+)') { [ordered]@{ backend = $Matches[1]; requested = $Matches[2] } } else { $null }
$res = $null
if (Test-Path -LiteralPath $shot) {
    Add-Type -AssemblyName System.Drawing
    $img = [System.Drawing.Image]::FromFile($shot)
    $res = "$($img.Width)x$($img.Height)"
    $img.Dispose()
}
$out = [ordered]@{
    ok = $ok; name = $Name; style = $Style; closeup = $Closeup; eyeDiag = [bool]$EyeDiag; blinkHold = [bool]$BlinkHold
    idleTime = $IdleTime; faceExpr = $FaceExpr; bodyAnim = $BodyAnim; wide = [bool]$Wide; hwrt = [bool]$Hwrt; hq = [bool]$Hq; res = $res
    exit = $exitCode; timedOut = $timedOut; wallSeconds = [math]::Round($sw.Elapsed.TotalSeconds, 1)
    shot = $shot; log = $log; logFailures = @($logFailures); life = $life; upscaler = $upscaler
}
$out | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $summaryPath -Encoding UTF8
Write-Output ("$Name ok=$ok exit=$exitCode wall=$($out.wallSeconds)s res=$res shot=$shot")
if (-not $ok) { exit 1 }
exit 0
