param(
    [string]$OutDir = 'Evidence\m6\login\raw',
    [string[]]$States = @('Login', 'Switch', 'Notice', 'Connecting', 'ConnectFail'),
    [string]$BG = '',
    [string]$Suffix = '',
    [int]$TimeoutSec = 240
)
# Legacy offline login form screenshots (1600x900, -CBJQFullLogin; the default start screen is simplified):
#   Login / Notice / Connecting / ConnectFail via -CBJQLoginPresetState=<state>; Switch via -CBJQLoginPresetSwitch.
# Each run uses -CBJQLoginShot=<png> [-CBJQLoginShotDelay=<s>] and quits after capture.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$all = @()
foreach ($st in $States) {
    $name = 'login_' + $st.ToLower() + $Suffix
    $png = Join-Path $evid ($name + '.png')
    $lg = Join-Path $evid ($name + '.log')
    foreach ($p in @($png, $lg)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
    $extra = ''
    if ($st -eq 'Switch') { $extra = '-CBJQLoginPresetSwitch' } else { $extra = "-CBJQLoginPresetState=$st" }
    $extra += ' -CBJQFullLogin'
    if ($BG) { $extra += " -CBJQLoginBG=$BG" }
    $argsList = @(
        "`"$uproj`"", '"/Game/Maps/L_Login"', '-game', '-windowed', '-ResX=1600', '-ResY=900', '-unattended', '-nop4', '-nosplash',
        '-DDC=NoZenLocalFallback', "-abslog=`"$lg`"", '-CBJQUpscaler=tsr',
        '-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100',
        "-CBJQLoginShot=`"$png`"", '-CBJQLoginShotDelay=7', $extra
    ) -join ' '
    $env:__COMPAT_LAYER = 'HIGHDPIAWARE'
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process -FilePath $editor -ArgumentList $argsList -PassThru
    $timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
    if ($timedOut) { try { $p.Kill() } catch {} }
    $sw.Stop()
    $okShot = Test-Path -LiteralPath $png
    $entry = [pscustomobject]@{ state = $st; name = $name; bg = $BG; exit = if ($timedOut) { -1 } else { $p.ExitCode }; wallSeconds = [Math]::Round($sw.Elapsed.TotalSeconds, 1); shot = $okShot; png = $png; log = $lg }
    $all += $entry
    Write-Output ("$name ok=$okShot exit=$($p.ExitCode) wall=$([Math]::Round($sw.Elapsed.TotalSeconds,1))s png=$png")
}
$shotsPath = Join-Path $evid 'shots_run.json'
$merged = @{}
if (Test-Path -LiteralPath $shotsPath) {
    try { foreach ($o in @(Get-Content -LiteralPath $shotsPath -Raw -Encoding UTF8 | ConvertFrom-Json)) { if ($o.name) { $merged[$o.name] = $o } } } catch {}
}
foreach ($e in $all) { $merged[$e.name] = $e }
@($merged.Values | Sort-Object name) | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $shotsPath -Encoding UTF8
