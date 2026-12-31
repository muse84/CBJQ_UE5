param(
    [string]$OutDir = 'Evidence\quality\2026-12-31-round01',
    [int]$TimeoutSec = 240,
    [int]$ShotDelay = 8,
    [string]$FreezePose = '0.8'
)
# Lookdev round 01 (docs/LOOKDEV.md): fill-light hypothesis A/B/A2 at 1920x1080 native.
# A  = current lobby baseline (fill lights at map defaults 1.9 / 1.5)
# B  = runtime-only override -CBJQMainFillScale=0.5 (front fill group x0.5; nothing saved to assets)
# A2 = same as A in a fresh process, confirms the map/light defaults are restored after B
# Fixed conditions: L_Main, girl001 / skin01101, bg 001, TSR 100%, no UI, pose frozen at 0.8s,
# camera preset full / half / face (camera re-framed per shot, same preset for A/B/A2).
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$phases = @(
    @{ phase = 'A';  fill = '' },
    @{ phase = 'B';  fill = '-CBJQMainFillScale=0.5' },
    @{ phase = 'A2'; fill = '' }
)
$presets = @('full', 'half', 'face')
$all = @()
foreach ($ph in $phases) {
    foreach ($preset in $presets) {
        $name = "$($ph.phase)_$preset"
        $png = Join-Path $evid ($name + '.png')
        $lg = Join-Path $evid ($name + '.log')
        foreach ($p in @($png, $lg)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
        $argsList = @(
            "`"$uproj`"", '"/Game/Maps/L_Main"', '-game', '-windowed', '-ResX=1920', '-ResY=1080', '-unattended', '-nop4', '-nosplash',
            '-DDC=NoZenLocalFallback', "-abslog=`"$lg`"", '-CBJQUpscaler=tsr',
            '-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100',
            '-CBJQMainUnit=girl001', '-CBJQMainOutfit=skin01101', '-CBJQMainBg=001',
            "-CBJQMainShot=`"$png`"", "-CBJQMainShotDelay=$ShotDelay",
            '-CBJQMainShotNoUI', "-CBJQMainFreezePose=$FreezePose", "-CBJQCharacterFreezePose=$FreezePose",
            "-CBJQMainCamPreset=$preset", $ph.fill
        ) -join ' '
        $env:__COMPAT_LAYER = 'HIGHDPIAWARE'
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        $p = Start-Process -FilePath $editor -ArgumentList $argsList -PassThru
        $timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
        if ($timedOut) { try { $p.Kill() } catch {} }
        $sw.Stop()
        $exitCode = if ($timedOut) { -1 } else { $p.ExitCode }
        $okShot = Test-Path -LiteralPath $png
        $keyLines = @()
        if (Test-Path -LiteralPath $lg) {
            $keyLines = @(Get-Content -LiteralPath $lg -Encoding UTF8 | Where-Object {
                $_ -match 'CBJQ_MAIN (lookdev_|lobby_mat |state=enter|shot=|apply )|CBJQ_CHARACTER_LIFE|CBJQ_HOUSE_ANIM|CBJQ_EYE_SACCADE'
            })
        }
        $all += [pscustomobject]@{
            name = $name; phase = $ph.phase; preset = $preset; fillArg = $ph.fill
            exit = $exitCode; timedOut = $timedOut; wallSeconds = [Math]::Round($sw.Elapsed.TotalSeconds, 1)
            shot = $okShot; png = $png; log = $lg; keyLines = $keyLines
        }
        Write-Output ("{0} shot={1} exit={2} timeout={3} wall={4}s" -f $name, $okShot, $exitCode, $timedOut, [Math]::Round($sw.Elapsed.TotalSeconds, 1))
    }
}
@($all) | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $evid 'shots_run.json') -Encoding UTF8
