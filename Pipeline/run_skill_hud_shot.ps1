param(
    [string]$OutDir = 'Evidence\m6\skill_anim',
    [string]$Name = 'hud_skill_shot',
    [string]$Unit = '',
    [int]$TimeoutSec = 300
)
# Real-game HUD shot taken while a skill AnimMontage is active: -game -CBJQAuto -CBJQHudShot + -CBJQHudShotOnSkill.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$hud = Join-Path $evid ($Name + '.png')
$hudLog = Join-Path $evid ($Name + '.log')
foreach ($p in @($hud, $hudLog)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$unitArg = ''
if ($Unit) { $unitArg = "-CBJQUnit=$Unit" }
$argList = @(
    "`"$uproj`"", '"/Game/Maps/L_M5_Mission"', '-game', '-CBJQLighting=0', '-CBJQAuto', '-CBJQTimeScale=10',
    "-CBJQHudShot=`"$hud`"", '-CBJQHudShotOnSkill', '-windowed', '-ResX=1600', '-ResY=900', '-unattended', '-nop4', '-nosplash',
    '-DDC=NoZenLocalFallback', "-abslog=`"$hudLog`"", '-CBJQUpscaler=tsr',
    '-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100',
    '-ini:Engine:[ConsoleVariables]:r.Lumen.ScreenProbeGather.DownsampleFactor=1',
    '-ini:Engine:[ConsoleVariables]:r.Lumen.Reflections.DownsampleFactor=1',
    '-ini:Engine:[ConsoleVariables]:r.Lumen.Reflections.ScreenSpaceReconstruction.NumSamples=48',
    '-ini:Engine:[ConsoleVariables]:r.LumenScene.Radiosity.HemisphereProbeResolution=16'
)
if ($unitArg) { $argList += $unitArg }
$argStr = $argList -join ' '
$env:__COMPAT_LAYER = 'HIGHDPIAWARE'
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $editor -ArgumentList $argStr -PassThru
$timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
if ($timedOut) { try { $p.Kill() } catch {} }
$sw.Stop()
$res = [pscustomobject]@{
    name = $Name; exit = if ($timedOut) { -1 } else { $p.ExitCode }; timedOut = $timedOut
    wallSeconds = [Math]::Round($sw.Elapsed.TotalSeconds, 1); shot = (Test-Path -LiteralPath $hud)
    shotPath = $hud; log = $hudLog; unit = $Unit
}
$res | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $evid ($Name + '.json')) -Encoding UTF8
Write-Output ("hud skill shot ok=" + $res.shot + " exit=" + $res.exit + " wall=" + $res.wallSeconds + "s shot=" + $hud)
if (-not $res.shot) { exit 1 }
