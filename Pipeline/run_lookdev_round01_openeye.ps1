param(
    [string]$OutDir = 'Evidence\quality\2026-12-31-round01-openeye',
    [string]$FaceClip = 'dlg_stand01',
    [string]$TagList = 'A,B,A2',
    [string]$NamePrefix = '',
    [string]$SummaryFile = 'shots_run.json',
    [int]$TimeoutSec = 240,
    [int]$ShotDelay = 8,
    [string]$FreezePose = '0.8',
    [int]$MaxRetries = 1
)
# Lookdev round 01 open-eye follow-up (docs/LOOKDEV.md): face preset only, runtime face clip override.
# A  = baseline (fill lights at map defaults 1.9 / 1.5) + -CBJQMainFaceClip=<suffix>
# B  = same + -CBJQMainFillScale=0.5 (runtime-only; nothing saved to assets)
# A2 = same as A in a fresh process, confirms defaults are restored after B
# Same-conditions as Pipeline\run_lookdev_round01.ps1 (L_Main, girl001/skin01101, bg 001, TSR 100%,
# no UI, pose frozen at 0.8s, face preset). A tag starting with 'B' gets the 0.5 fill scale.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$all = @()
foreach ($tag in ($TagList -split ',' | Where-Object { $_ })) {
    $name = if ($NamePrefix) { "$NamePrefix$tag" } else { "${tag}_face" }
    $fill = if ($tag -match '^B') { '-CBJQMainFillScale=0.5' } else { '' }
    $png = Join-Path $evid ($name + '.png')
    $lg = Join-Path $evid ($name + '.log')
    $retryNote = ''
    $attempts = 0
    $exitCode = $null
    $timedOut = $false
    $wall = 0.0
    while ($true) {
        $attempts++
        foreach ($p in @($png, $lg)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
        $argsList = @(
            "`"$uproj`"", '"/Game/Maps/L_Main"', '-game', '-windowed', '-ResX=1920', '-ResY=1080', '-unattended', '-nop4', '-nosplash',
            '-DDC=NoZenLocalFallback', "-abslog=`"$lg`"", '-CBJQUpscaler=tsr',
            '-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100',
            '-CBJQMainUnit=girl001', '-CBJQMainOutfit=skin01101', '-CBJQMainBg=001',
            "-CBJQMainShot=`"$png`"", "-CBJQMainShotDelay=$ShotDelay",
            '-CBJQMainShotNoUI', "-CBJQMainFreezePose=$FreezePose", "-CBJQCharacterFreezePose=$FreezePose",
            '-CBJQMainCamPreset=face', "-CBJQMainFaceClip=$FaceClip", $fill
        ) | Where-Object { $_ }
        $env:__COMPAT_LAYER = 'HIGHDPIAWARE'
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        $p = Start-Process -FilePath $editor -ArgumentList ($argsList -join ' ') -PassThru
        $timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
        if ($timedOut) { try { $p.Kill() } catch {} }
        $sw.Stop()
        $wall = [Math]::Round($sw.Elapsed.TotalSeconds, 1)
        $exitCode = if ($timedOut) { -1 } else { $p.ExitCode }
        $okShot = Test-Path -LiteralPath $png
        if (($exitCode -eq 0 -and $okShot) -or $attempts -gt $MaxRetries) { break }
        $retryNote += "attempt ${attempts}: exit=$exitCode timedOut=$timedOut shot=$okShot wall=${wall}s; "
        Write-Output ("{0} retry attempt {1} failed: exit={2} timeout={3} shot={4}" -f $name, $attempts, $exitCode, $timedOut, $okShot)
    }
    $okShot = Test-Path -LiteralPath $png
    $keyLines = New-Object System.Collections.Generic.List[string]
    if (Test-Path -LiteralPath $lg) {
        foreach ($line in [System.IO.File]::ReadAllLines($lg, [System.Text.Encoding]::UTF8)) {
            if ($line -match 'CBJQ_MAIN (lookdev_|lobby_mat |state=enter|shot=|apply )|CBJQ_CHARACTER_LIFE|CBJQ_HOUSE_ANIM|CBJQ_EYE_SACCADE') {
                $keyLines.Add([string]$line)
            }
        }
    }
    $all += [pscustomobject]@{
        name = $name; phase = $tag; faceClip = $FaceClip; fillArg = $fill
        exit = $exitCode; timedOut = $timedOut; wallSeconds = $wall; attempts = $attempts; retryNote = $retryNote
        shot = $okShot; png = $png; log = $lg; keyLines = @($keyLines)
    }
    Write-Output ("{0} clip={1} shot={2} exit={3} timeout={4} wall={5}s" -f $name, $FaceClip, $okShot, $exitCode, $timedOut, $wall)
}
@($all) | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $evid $SummaryFile) -Encoding UTF8
