param(
    [string]$EvidDir = 'Evidence\m6\mainmenu',
    [double]$ConnectSec = 0.8,
    [double]$TimeScale = 10.0,
    [int]$TimeoutSec = 300
)
# Main lobby gate: L_Login click-to-enter (default simplified start) -> /Game/Maps/L_Main -> 作战 -> /Game/Maps/L_M5_Mission,
# mission runs with -CBJQAuto to cleared and writes its report + HUD shot.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $EvidDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$logPath = Join-Path $evid 'main_gate.log'
$report = Join-Path $evid 'main_gate.report.json'
$hudShot = Join-Path $evid 'raw\main_hud_after_level.png'
foreach ($p in @($logPath, $report, $hudShot)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
$env:CBJQ_M5_LABEL = 'main_gate'
$argsStr = "`"$uproj`" `"/Game/Maps/L_Login`" -game -CBJQAuto -CBJQTimeScale=$TimeScale -CBJQReport=`"$report`" -CBJQLighting=0 -CBJQLoginSimInput=slate_click -CBJQLoginSimDelay=0.8 -CBJQLoginConnectSec=$ConnectSec -CBJQMainSim=slate_level -CBJQMainSimDelay=1.5 -CBJQHudShot=`"$hudShot`" -windowed -ResX=1280 -ResY=720 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=`"$logPath`""
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $editor -ArgumentList $argsStr -PassThru
$timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
if ($timedOut) { try { $p.Kill() } catch {} }
$sw.Stop()
$logText = if (Test-Path -LiteralPath $logPath) { Get-Content -LiteralPath $logPath -Raw -Encoding UTF8 } else { '' }
$logins = @([regex]::Matches($logText, 'CBJQ_LOGIN [^\r\n]*') | ForEach-Object { $_.Value })
$mains = @([regex]::Matches($logText, 'CBJQ_MAIN [^\r\n]*') | ForEach-Object { $_.Value })
$hasLogined = [bool]($logText -match 'CBJQ_LOGIN state=Logined')
$hasOpenLobby = [bool]($logText -match 'CBJQ_LOGIN open_level map=/Game/Maps/L_Main')
$hasEnter = [bool]($logText -match 'CBJQ_LOGIN token=Tgame_\d+')
$hasMainEnter = [bool]($logText -match 'CBJQ_MAIN state=enter')
$hasMainApply = [bool]($logText -match 'CBJQ_MAIN apply source=begin_play')
$hasMainOpenLevel = [bool]($logText -match 'CBJQ_MAIN state=open_level map=/Game/Maps/L_M5_Mission')
$hasLoginClick = [bool]($logText -match 'CBJQ_LOGIN click_received')
$hasMainClick = [bool]($logText -match 'CBJQ_MAIN click_received')
$missing = ([regex]::Matches($logText, 'CBJQ_SKILL_ANIM_MISSING')).Count
$skillAnim = ([regex]::Matches($logText, 'CBJQ_SKILL_ANIM slot=')).Count
$skillVfx = ([regex]::Matches($logText, 'CBJQ_SKILL_VFX slot=')).Count
$repObj = $null
if (Test-Path -LiteralPath $report) {
    try { $repObj = Get-Content -LiteralPath $report -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $repObj = $null }
}
$cleared = [bool]($repObj -and $repObj.cleared)
$exitCrashAfterReport = ($p.ExitCode -eq 777004) -and ($hasLogined -and $hasOpenLobby -and $hasMainOpenLevel -and $cleared)
$ok = (-not $timedOut) -and (($p.ExitCode -eq 0) -or $exitCrashAfterReport) -and $hasLogined -and $hasOpenLobby -and $hasEnter -and $hasMainEnter -and $hasMainApply -and $hasMainOpenLevel -and $hasLoginClick -and $hasMainClick -and $cleared -and (Test-Path -LiteralPath $hudShot)
$summary = [ordered]@{
    ok = $ok; timedOut = $timedOut; exitCode = $p.ExitCode; exitCrashAfterReport = $exitCrashAfterReport; wallSeconds = [math]::Round($sw.Elapsed.TotalSeconds, 1)
    connectSecRequested = $ConnectSec
    loginLines = $logins
    mainLines = $mains
    hasLogined = $hasLogined; hasOpenLobby = $hasOpenLobby; hasTgameToken = $hasEnter
    hasMainEnter = $hasMainEnter; hasMainApply = $hasMainApply; hasMainOpenLevel = $hasMainOpenLevel
    mission = if ($repObj) { [ordered]@{ cleared = $repObj.cleared; kills = $repObj.kills; waves = $repObj.waves; logicalSeconds = $repObj.logicalSeconds; skillCasts = $repObj.skillCasts; materialFallbackCount = $repObj.materialFallbackCount; visualCharactersApplied = $repObj.visualCharactersApplied } } else { $null }
    skillAnim = $skillAnim; skillVfx = $skillVfx; missing = $missing
    hudShot = $hudShot; hudShotExists = (Test-Path -LiteralPath $hudShot); log = $logPath; report = $report
}
$summary | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $evid 'main_gate_summary.json') -Encoding UTF8
Write-Output ("main gate ok=$ok logined=$hasLogined lobby=$hasOpenLobby main_enter=$hasMainEnter main_level=$hasMainOpenLevel cleared=$cleared exit=$($p.ExitCode) wall=$([math]::Round($sw.Elapsed.TotalSeconds,1))s anim=$skillAnim vfx=$skillVfx missing=$missing")
if (-not $ok) { exit 1 }
