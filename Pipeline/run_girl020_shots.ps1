param(
    [string]$OutDir = 'Evidence\m6\character_girl020\raw',
    [int]$TimeoutSec = 240
)
# Showcase shots for girl020 (卜卜) as the 4th slot: close-up (Realistic/Original), team-4 (R/O),
# body states (aim/idle/shoot/reload/victory) full body, face expressions, blink hold,
# 3-slot fallback team with -CBJQNoFourthSlot, and a real-game HUD shot (-CBJQAuto).
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$runner = Join-Path $root 'Pipeline\run_character_life_shots.ps1'
$results = @()
function Shot([string]$name, [string[]]$extra) {
    $a = @{ OutDir = $OutDir; Name = $name; TimeoutSec = $TimeoutSec }
    for ($i = 0; $i -lt $extra.Count; $i++) {
        $k = $extra[$i]
        if ($k -like '-*') { if ($i + 1 -lt $extra.Count -and -not ($extra[$i + 1] -like '-*')) { $a[$k.TrimStart('-')] = $extra[$i + 1]; $i++ } else { $a[$k.TrimStart('-')] = $true } }
    }
    & $runner @a
    $results += [pscustomobject]@{ name = $name; exit = $LASTEXITCODE }
}
# closeups + team
Shot 'girl020_s0_cu' @('-Style', '0', '-Hq', '-Closeup', 'slot3')
Shot 'girl020_s1_cu' @('-Style', '1', '-Hq', '-Closeup', 'slot3')
Shot 'girl020_team4_s0' @('-Style', '0', '-Hq')
Shot 'girl020_team4_s1' @('-Style', '1', '-Hq')
& $runner -Style 0 -Hq -ExtraArgs '-CBJQNoFourthSlot' -OutDir $OutDir -Name 'girl020_team3_nofourth_s0' -TimeoutSec $TimeoutSec
$results += [pscustomobject]@{ name = 'girl020_team3_nofourth_s0'; exit = $LASTEXITCODE }
# body states (full body)
Shot 'girl020_s0_body_aim' @('-Style', '0', '-Hq', '-Closeup', 'slot3', '-Body')
Shot 'girl020_s0_body_idle' @('-Style', '0', '-Hq', '-Closeup', 'slot3', '-Body', '-BodyAnim', 'base_idle01')
Shot 'girl020_s0_body_shoot' @('-Style', '0', '-Hq', '-Closeup', 'slot3', '-Body', '-BodyAnim', 'shoot_stand')
Shot 'girl020_s0_body_reload' @('-Style', '0', '-Hq', '-Closeup', 'slot3', '-Body', '-BodyAnim', 'reloadstand')
Shot 'girl020_s0_body_victory' @('-Style', '0', '-Hq', '-Closeup', 'slot3', '-Body', '-BodyAnim', 'show_victory_stand')
# face expressions (closeup)
foreach ($e in @('happy01', 'smile01', 'angry01', 'complain01', 'serious01', 'gacha', 'amaze', 'satisfy')) {
    Shot "girl020_expr_$e" @('-Style', '0', '-Hq', '-Closeup', 'slot3', '-FaceExpr', $e)
}
# blink hold (eyelid bones: Eye_uppereyelid / Eye_lowereyelid)
Shot 'girl020_blinkhold_s0_cu' @('-Style', '0', '-Hq', '-Closeup', 'slot3', '-BlinkHold')

# real-game HUD shot: -game -CBJQAuto -CBJQHudShot=<png> (same recipe as earlier HUD evidence)
$evid = Join-Path $root $OutDir
$hud = Join-Path $evid 'girl020_hud.png'
$hudLog = Join-Path $evid 'girl020_hud.log'
foreach ($p in @($hud, $hudLog)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$hudArgs = @(
    "`"$uproj`"", '"/Game/Maps/L_M5_Mission"', '-game', '-CBJQLighting=0', '-CBJQAuto', '-CBJQTimeScale=10',
    "-CBJQHudShot=`"$hud`"", '-windowed', '-ResX=1600', '-ResY=900', '-unattended', '-nop4', '-nosplash',
    '-DDC=NoZenLocalFallback', "-abslog=`"$hudLog`"", '-CBJQUpscaler=tsr',
    '-ini:Engine:[ConsoleVariables]:r.ScreenPercentage=100',
    '-ini:Engine:[ConsoleVariables]:r.Lumen.ScreenProbeGather.DownsampleFactor=1',
    '-ini:Engine:[ConsoleVariables]:r.Lumen.Reflections.DownsampleFactor=1',
    '-ini:Engine:[ConsoleVariables]:r.Lumen.Reflections.ScreenSpaceReconstruction.NumSamples=48',
    '-ini:Engine:[ConsoleVariables]:r.LumenScene.Radiosity.HemisphereProbeResolution=16'
) -join ' '
$env:__COMPAT_LAYER = 'HIGHDPIAWARE'
$p = Start-Process -FilePath $editor -ArgumentList $hudArgs -PassThru
$timedOut = -not $p.WaitForExit(260 * 1000)
if ($timedOut) { try { $p.Kill() } catch {} }
$results += [pscustomobject]@{ name = 'girl020_hud'; exit = if ($timedOut) { -1 } else { $p.ExitCode }; shot = (Test-Path -LiteralPath $hud) }
$results | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $root 'Evidence\m6\character_girl020\shots_run.json') -Encoding UTF8
Write-Output ("girl020 shots done: " + $results.Count + " ok=" + @($results | Where-Object { $_.exit -eq 0 }).Count)
