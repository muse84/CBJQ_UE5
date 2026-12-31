param(
    [string]$OutDir = 'Evidence\quality\2026-12-31-ue-skin-asset',
    [ValidateSet('A','B','A2')][string]$Phase = 'A',
    [int]$TimeoutSec = 240,
    [int]$ShotDelay = 8,
    [string]$FreezePose = '0.8',
    [string]$FaceClip = 'dlg_stand01'
)
# Round UE-skin-asset-1: texture mask sRGB fix (asset-level, single variable), A/B/A2 x full/half/face.
# A  = before asset fix (original mask textures sRGB=True), no runtime skin switches.
# B  = after asset fix (5 mask textures sRGB=False; run this phase after applying the fix), no runtime skin switches.
# A2 = after restoring original assets from backup (verify srgb=True/SHA256 match first), no runtime skin switches.
# Run once per phase: -Phase A -> apply asset fix -> -Phase B -> restore backup -> -Phase A2.
# Fixed public args identical to the previous rounds: L_Main, girl001 / skin01101, bg 001, TSR 100%,
# 1920x1080, no UI, pose frozen at 0.8s, face clip dlg_stand01, camera preset full / half / face.
# No experimental lookdev switches of any kind are passed.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$presets = @('full', 'half', 'face')
$jsonPath = Join-Path $evid 'shots_run.json'
$all = @()
if (Test-Path -LiteralPath $jsonPath) {
    $old = Get-Content -LiteralPath $jsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($r in @($old)) { if ($r.phase -ne $Phase) { $all += $r } }
}

function Invoke-ShotAttempt {
    param([string]$name, [string]$png, [string]$lg, [string]$preset)
    foreach ($p in @($png, $lg)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
    $argsList = @(
        "`"$uproj`"", '"/Game/Maps/L_Main"', '-game', '-windowed', '-ResX=1920', '-ResY=1080', '-unattended', '-nop4', '-nosplash',
        '-DDC=NoZenLocalFallback', "-abslog=`"$lg`"", '-CBJQUpscaler=tsr',
        '-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100',
        '-CBJQMainUnit=girl001', '-CBJQMainOutfit=skin01101', '-CBJQMainBg=001',
        "-CBJQMainShot=`"$png`"", "-CBJQMainShotDelay=$ShotDelay",
        '-CBJQMainShotNoUI', "-CBJQMainFreezePose=$FreezePose", "-CBJQCharacterFreezePose=$FreezePose",
        "-CBJQMainFaceClip=$FaceClip",
        "-CBJQMainCamPreset=$preset"
    )
    $argsLine = $argsList -join ' '
    $env:__COMPAT_LAYER = 'HIGHDPIAWARE'
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process -FilePath $editor -ArgumentList $argsLine -PassThru
    $timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
    if ($timedOut) { try { $p.Kill() } catch {} }
    $sw.Stop()
    $exitCode = if ($timedOut) { -1 } else { $p.ExitCode }
    $okPng = Test-Path -LiteralPath $png
    return [pscustomobject]@{
        exit = $exitCode; timedOut = $timedOut; wallSeconds = [Math]::Round($sw.Elapsed.TotalSeconds, 1)
        shot = $okPng; ok = ($okPng -and -not $timedOut -and $exitCode -eq 0)
    }
}

foreach ($preset in $presets) {
    $name = "${Phase}_$preset"
    $png = Join-Path $evid ($name + '.png')
    $lg = Join-Path $evid ($name + '.log')
    $attempts = 0
    $retryNote = ''
    $res = $null
    while ($attempts -lt 2) {
        $attempts++
        $res = Invoke-ShotAttempt -name $name -png $png -lg $lg -preset $preset
        if ($res.ok) { break }
        if ($attempts -eq 1) {
            $retryNote = "attempt1 failed (exit=$($res.exit) timeout=$($res.timedOut) shot=$($res.shot)); retried once same args"
            Write-Output ("{0} attempt1 failed exit={1} timeout={2} shot={3} wall={4}s -> retry" -f $name, $res.exit, $res.timedOut, $res.shot, $res.wallSeconds)
        } else {
            $retryNote = $retryNote + "; attempt2 failed (exit=$($res.exit) timeout=$($res.timedOut) shot=$($res.shot))"
        }
    }
    $keyLines = @()
    if (Test-Path -LiteralPath $lg) {
        $keyLines = @([System.IO.File]::ReadAllLines($lg) | Where-Object {
            $_ -match 'CBJQ_MAIN (lookdev_skin|lookdev_hair|lookdev_outfit|lobby_mat |state=enter|shot=|apply |bg_plane )|CBJQ_CHARACTER_LIFE|CBJQ_HOUSE_ANIM|CBJQ_REALISM_PILOT'
        })
    }
    $all += [pscustomobject]@{
        name = $name; phase = $Phase; preset = $preset; arg = ''; faceClip = $FaceClip
        exit = $res.exit; timedOut = $res.timedOut; wallSeconds = $res.wallSeconds
        attempts = $attempts; retryNote = $retryNote
        shot = $res.shot; png = $png; log = $lg; keyLines = $keyLines
    }
    Write-Output ("{0} shot={1} exit={2} timeout={3} wall={4}s attempts={5} retry={6}" -f $name, $res.shot, $res.exit, $res.timedOut, $res.wallSeconds, $attempts, $retryNote)
}
@($all) | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $jsonPath -Encoding UTF8
