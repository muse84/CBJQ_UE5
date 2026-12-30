param(
    [string]$OutDir = 'Evidence\m6\mainmenu\raw',
    [string]$ExtraArgs = '',
    [int]$TimeoutSec = 240
)
# Main lobby screenshots (1600x900): default lobby, role/outfit switched, role panel.
# Uses -CBJQMainShot=<png> [-CBJQMainShotDelay=<s>] [-CBJQMainPreset=rolepanel] [-CBJQMainUnit=] [-CBJQMainOutfit=].
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$shots = @(
    @{ name = 'lobby_default'; extra = '' },
    @{ name = 'lobby_unit_outfit'; extra = '-CBJQMainUnit=girl002a -CBJQMainOutfit=skin02202' },
    @{ name = 'role_panel'; extra = '-CBJQMainPreset=rolepanel' },
    @{ name = 'setting_panel'; extra = '-CBJQMainPreset=setting' },
    @{ name = 'lobby_bg002'; extra = '-CBJQMainBg=002' }
)
$all = @()
foreach ($s in $shots) {
    $png = Join-Path $evid ($s.name + '.png')
    $lg = Join-Path $evid ($s.name + '.log')
    foreach ($p in @($png, $lg)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
    $argsList = @(
        "`"$uproj`"", '"/Game/Maps/L_Main"', '-game', '-windowed', '-ResX=1600', '-ResY=900', '-unattended', '-nop4', '-nosplash',
        '-DDC=NoZenLocalFallback', "-abslog=`"$lg`"", '-CBJQUpscaler=tsr',
        '-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100',
        "-CBJQMainShot=`"$png`"", '-CBJQMainShotDelay=8', $s.extra, $ExtraArgs
    ) -join ' '
    $env:__COMPAT_LAYER = 'HIGHDPIAWARE'
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process -FilePath $editor -ArgumentList $argsList -PassThru
    $timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
    if ($timedOut) { try { $p.Kill() } catch {} }
    $sw.Stop()
    $okShot = Test-Path -LiteralPath $png
    $all += [pscustomobject]@{ name = $s.name; exit = if ($timedOut) { -1 } else { $p.ExitCode }; wallSeconds = [Math]::Round($sw.Elapsed.TotalSeconds, 1); shot = $okShot; png = $png; log = $lg }
    Write-Output ("{0} ok={1} exit={2} wall={3}s png={4}" -f $s.name, $okShot, $p.ExitCode, [Math]::Round($sw.Elapsed.TotalSeconds, 1), $png)
}
@($all) | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $evid 'shots_run.json') -Encoding UTF8
