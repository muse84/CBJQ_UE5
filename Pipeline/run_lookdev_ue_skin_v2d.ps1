param(
    [string]$OutDir = 'Evidence\quality\2026-12-31-ue-skin-v2d',
    [int]$TimeoutSec = 240,
    [int]$ShotDelay = 8,
    [string]$FreezePose = '0.8',
    [string]$SkinPoreTiling = '1',
    [string]$FaceClip = 'dlg_stand01'
)
# UE skin v2d (Evidence/quality/2026-12-31-ue-skin-v2d): pore UV frequency halved (PoreTiling/FinePoreTiling x0.5) on the
# permanent sRGB-fixed baseline, A/B/A2 x full/half/face.
# A  = sRGB-fixed + WarmTint baseline (no -CBJQMainSkinPoreTiling switch)
# B  = runtime-only -CBJQMainSkinPoreTiling=1 (MID on the three skin slots face01_inst / face01_inst_2 / body00_inst,
#      SkinC/weak MIs: PoreTiling and FinePoreTiling = runtime before value x 0.5 (face 12->6, 14->7; body 14->7, 16->8);
#      nothing saved)
# A2 = same as A in a fresh process, confirms no residual MID/override after B
# Fixed conditions: L_Main, girl001 / skin01101, bg 001, TSR 100%, no UI, pose frozen at 0.8s,
# face clip dlg_stand01 (open eyes) on all three presets, camera preset full / half / face.
# No other lookdev switches passed (FillScale/ContactShadow/OutfitWeaponMetallic/OutfitLeatherRoughness/
# OutfitHairRoughness/SkinSubsurface/SkinSpecular/SkinRoughnessScale/SkinV2/SkinWarmTint/EnvLight/PerfLog all absent).
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$phases = @(
    @{ phase = 'A';  arg = '';     skin = '' },
    @{ phase = 'B';  arg = "$SkinPoreTiling"; skin = "-CBJQMainSkinPoreTiling=$SkinPoreTiling" },
    @{ phase = 'A2'; arg = '';     skin = '' }
)
$presets = @('full', 'half', 'face')
$all = @()

function Invoke-ShotAttempt {
    param([string]$name, [string]$png, [string]$lg, [string]$skinArg, [string]$preset)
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
    if ($skinArg -ne '') { $argsList += $skinArg }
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

foreach ($ph in $phases) {
    foreach ($preset in $presets) {
        $name = "$($ph.phase)_$preset"
        $png = Join-Path $evid ($name + '.png')
        $lg = Join-Path $evid ($name + '.log')
        $attempts = 0
        $retryNote = ''
        $res = $null
        while ($attempts -lt 2) {
            $attempts++
            $res = Invoke-ShotAttempt -name $name -png $png -lg $lg -skinArg $ph.skin -preset $preset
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
            name = $name; phase = $ph.phase; preset = $preset; arg = $ph.arg; faceClip = $FaceClip
            exit = $res.exit; timedOut = $res.timedOut; wallSeconds = $res.wallSeconds
            attempts = $attempts; retryNote = $retryNote
            shot = $res.shot; png = $png; log = $lg; keyLines = $keyLines
        }
        Write-Output ("{0} shot={1} exit={2} timeout={3} wall={4}s attempts={5} retry={6}" -f $name, $res.shot, $res.exit, $res.timedOut, $res.wallSeconds, $attempts, $retryNote)
    }
}
@($all) | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $evid 'shots_run.json') -Encoding UTF8
