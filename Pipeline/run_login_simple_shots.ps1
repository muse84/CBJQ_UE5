param(
    [string]$OutDir = 'Evidence\m6\login\simple_start',
    [string]$BG = '',
    [string]$Suffix = '',
    [int]$ShotDelay = 7,
    [string]$ExtraArgs = '',
    [int]$TimeoutSec = 240
)
# Simplified start screen screenshots (default L_Login: original art + "点击进入游戏", no form), 1600x900.
# -BG <key> picks an original background version (e.g. 005); empty = default (video/001).
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$name = if ($BG) { 'start_' + $BG + $Suffix } else { 'start_default' + $Suffix }
$png = Join-Path $evid ($name + '.png')
$lg = Join-Path $evid ($name + '.log')
foreach ($p in @($png, $lg)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
$extra = ''
if ($BG) { $extra = "-CBJQLoginBG=$BG" }
$argsList = @(
    "`"$uproj`"", '"/Game/Maps/L_Login"', '-game', '-windowed', '-ResX=1600', '-ResY=900', '-unattended', '-nop4', '-nosplash',
    '-DDC=NoZenLocalFallback', "-abslog=`"$lg`"", '-CBJQUpscaler=tsr',
    '-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100',
    "-CBJQLoginShot=`"$png`"", "-CBJQLoginShotDelay=$ShotDelay", $extra, $ExtraArgs
) -join ' '
$env:__COMPAT_LAYER = 'HIGHDPIAWARE'
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $editor -ArgumentList $argsList -PassThru
$timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
if ($timedOut) { try { $p.Kill() } catch {} }
$sw.Stop()
$okShot = Test-Path -LiteralPath $png
$entry = [pscustomobject]@{ mode = 'simple_start'; name = $name; bg = $BG; exit = if ($timedOut) { -1 } else { $p.ExitCode }; wallSeconds = [Math]::Round($sw.Elapsed.TotalSeconds, 1); shot = $okShot; png = $png; log = $lg }
$shotsPath = Join-Path $evid 'shots_run.json'
$merged = @{}
if (Test-Path -LiteralPath $shotsPath) {
    try { foreach ($o in @(Get-Content -LiteralPath $shotsPath -Raw -Encoding UTF8 | ConvertFrom-Json)) { if ($o.name) { $merged[$o.name] = $o } } } catch {}
}
$merged[$entry.name] = $entry
@($merged.Values | Sort-Object name) | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $shotsPath -Encoding UTF8
Write-Output ("$name ok=$okShot exit=$($p.ExitCode) wall=$([Math]::Round($sw.Elapsed.TotalSeconds,1))s png=$png")
