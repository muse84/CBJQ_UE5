param(
    [string]$OutDir = 'Evidence\quality\2026-12-31-round06-perf',
    [int]$TimeoutSec = 240,
    [int]$ShotDelay = 8,
    [string]$FreezePose = '0.8',
    [string]$FaceClip = 'dlg_stand01',
    [string[]]$Only = @(),
    [switch]$NoUnattended,
    [switch]$Fullscreen,
    [string]$OutSuffix = '',
    [string]$JsonName = 'shots_run.json',
    [switch]$ProbeForeground
)
# Lookdev round 06 (docs/LOOKDEV.md "performance & enhancement"): frame-time baseline + single enhancement variable.
# A = TSR 100% (screen percentage 100, 1920x1080 output, internal 1920x1080).
# B = TSR 67%  (screen percentage 67, 1920x1080 output, internal ~1286x724; same built-in TSR upscaler).
# Only r.ScreenPercentage differs; -CBJQUpscaler=tsr is identical for both; no other experimental switches passed.
# -CBJQMainPerfLog is a runtime-only log switch (default off): samples tick-to-tick wall intervals from 3.0s to shot.
# -ini r.VSync=0 to avoid display refresh clamping; vsync value is echoed in the CBJQ_MAIN perf log line.
# Order: A_full_1..3, B_full_1..3, A_face_1, B_face_1 (8 runs). Crash/timeout retried once with identical args.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$jobs = @(
    [pscustomobject]@{ name = 'A_full_1'; phase = 'A'; preset = 'full'; screenpct = 100 },
    [pscustomobject]@{ name = 'A_full_2'; phase = 'A'; preset = 'full'; screenpct = 100 },
    [pscustomobject]@{ name = 'A_full_3'; phase = 'A'; preset = 'full'; screenpct = 100 },
    [pscustomobject]@{ name = 'B_full_1'; phase = 'B'; preset = 'full'; screenpct = 67 },
    [pscustomobject]@{ name = 'B_full_2'; phase = 'B'; preset = 'full'; screenpct = 67 },
    [pscustomobject]@{ name = 'B_full_3'; phase = 'B'; preset = 'full'; screenpct = 67 },
    [pscustomobject]@{ name = 'A_face_1'; phase = 'A'; preset = 'face'; screenpct = 100 },
    [pscustomobject]@{ name = 'B_face_1'; phase = 'B'; preset = 'face'; screenpct = 67 }
)
if ($Only.Count -gt 0) { $jobs = @($jobs | Where-Object { $Only -contains $_.name }) }
$all = @()

if ($ProbeForeground) {
    Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class CBJQFg {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
}
"@
}

function Invoke-ShotAttempt {
    param([string]$name, [string]$png, [string]$lg, [int]$screenpct, [string]$preset)
    foreach ($p in @($png, $lg)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
    $displayMode = if ($Fullscreen) { '-fullscreen' } else { '-windowed' }
    $argsList = @("`"$uproj`"", '"/Game/Maps/L_Main"', '-game', $displayMode, '-ResX=1920', '-ResY=1080')
    if (-not $NoUnattended) { $argsList += '-unattended' }
    $argsList += @(
        '-nop4', '-nosplash', '-DDC=NoZenLocalFallback', "-abslog=`"$lg`"", '-CBJQUpscaler=tsr',
        "-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=$screenpct",
        '-ini:Engine:[ConsoleVariables]:r.VSync=0',
        '-CBJQMainPerfLog',
        '-CBJQMainUnit=girl001', '-CBJQMainOutfit=skin01101', '-CBJQMainBg=001',
        "-CBJQMainShot=`"$png`"", "-CBJQMainShotDelay=$ShotDelay",
        '-CBJQMainShotNoUI', "-CBJQMainFreezePose=$FreezePose", "-CBJQCharacterFreezePose=$FreezePose",
        "-CBJQMainFaceClip=$FaceClip", "-CBJQMainCamPreset=$preset"
    )
    $argsLine = $argsList -join ' '
    $env:__COMPAT_LAYER = 'HIGHDPIAWARE'
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process -FilePath $editor -ArgumentList $argsLine -PassThru
    $fg = ''
    if ($ProbeForeground) {
        Start-Sleep -Milliseconds 5000
        if (-not $p.HasExited) {
            $h = [CBJQFg]::GetForegroundWindow()
            [uint32]$fpid = 0
            [void][CBJQFg]::GetWindowThreadProcessId($h, [ref]$fpid)
            $fg = "at5s fg_pid=$fpid game_pid=$($p.Id) fg_is_game=$([int]($fpid -eq [uint32]$p.Id))"
        } else {
            $fg = "at5s process already exited"
        }
    }
    $timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
    if ($timedOut) { try { $p.Kill() } catch {} }
    $sw.Stop()
    $exitCode = if ($timedOut) { -1 } else { $p.ExitCode }
    $okPng = Test-Path -LiteralPath $png
    return [pscustomobject]@{
        exit = $exitCode; timedOut = $timedOut; wallSeconds = [Math]::Round($sw.Elapsed.TotalSeconds, 1)
        shot = $okPng; ok = ($okPng -and -not $timedOut -and $exitCode -eq 0); foreground = $fg
    }
}

foreach ($job in $jobs) {
    $name = $job.name
    $outBase = $name + $OutSuffix
    $png = Join-Path $evid ($outBase + '.png')
    $lg = Join-Path $evid ($outBase + '.log')
    $attempts = 0
    $retryNote = ''
    $res = $null
    while ($attempts -lt 2) {
        $attempts++
        $res = Invoke-ShotAttempt -name $outBase -png $png -lg $lg -screenpct $job.screenpct -preset $job.preset
        if ($res.ok) { break }
        if ($attempts -eq 1) {
            $retryNote = "attempt1 failed (exit=$($res.exit) timeout=$($res.timedOut) shot=$($res.shot)); retried once same args"
            Write-Output ("{0} attempt1 failed exit={1} timeout={2} shot={3} wall={4}s -> retry" -f $outBase, $res.exit, $res.timedOut, $res.shot, $res.wallSeconds)
        } else {
            $retryNote = $retryNote + "; attempt2 failed (exit=$($res.exit) timeout=$($res.timedOut) shot=$($res.shot))"
        }
    }
    $keyLines = @()
    if (Test-Path -LiteralPath $lg) {
        # ReadAllLines returns plain .NET strings (avoids PSPath note properties leaking into ConvertTo-Json).
        $keyLines = @([System.IO.File]::ReadAllLines($lg) | Where-Object {
            $_ -match 'CBJQ_MAIN (perf |lookdev_scene|lookdev_shot|lobby_mat |state=enter|shot=|apply |bg_plane |lookdev_outfit|lookdev_hair|lookdev_skin|lookdev_cam|lookdev_space|lookdev_faceclip)|CBJQ_UPSCALER|CBJQ_CHARACTER_LIFE|CBJQ_HOUSE_ANIM|CBJQ_REALISM_PILOT|Set CVar \[\[r\.(ScreenPercentage|VSync)'
        })
    }
    $all += [pscustomobject]@{
        name = $name; phase = $job.phase; preset = $job.preset; screenpct = $job.screenpct
        vSyncIni = 0; faceClip = $FaceClip; unattended = (-not $NoUnattended); fullscreen = [bool]$Fullscreen
        exit = $res.exit; timedOut = $res.timedOut; wallSeconds = $res.wallSeconds
        attempts = $attempts; retryNote = $retryNote; foreground = $res.foreground
        shot = $res.shot; png = $png; log = $lg; keyLines = $keyLines
    }
    Write-Output ("{0} shot={1} exit={2} timeout={3} wall={4}s attempts={5} retry={6} fg=[{7}]" -f $outBase, $res.shot, $res.exit, $res.timedOut, $res.wallSeconds, $attempts, $retryNote, $res.foreground)
}
@($all) | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $evid $JsonName) -Encoding UTF8
