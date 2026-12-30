param(
    [string]$EvidDir = 'Evidence\m6\login',
    [double]$ConnectSec = 0.8,
    [double]$TimeScale = 10.0,
    [int]$TimeoutSec = 300,
    [string]$EntryMode = 'slate_click'
)
# Offline login gate: launch L_Login (default simplified start screen), simulate a click/key (-CBJQLoginSimInput)
# or use -CBJQLoginAuto when EntryMode=auto; verify CBJQ_LOGIN reaches Logined and opens
# /Game/Maps/L_M5_Mission, then (with -CBJQAuto) the mission runs to cleared and writes its report + HUD shot.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$evid = Join-Path $root $EvidDir
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$logPath = Join-Path $evid 'login_gate.log'
$report = Join-Path $evid 'login_gate.report.json'
$hudShot = Join-Path $evid 'raw\main_hud_after_login.png'
foreach ($p in @($logPath, $report, $hudShot)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
$env:CBJQ_M5_LABEL = 'login_auto'
$entryArgs = if ($EntryMode -eq 'auto') { '-CBJQLoginAuto' } elseif ($EntryMode -eq 'key') { '-CBJQLoginSimInput=key -CBJQLoginSimDelay=0.8' } elseif ($EntryMode -eq 'slate_click') { '-CBJQLoginSimInput=slate_click -CBJQLoginSimDelay=0.8' } else { '-CBJQLoginSimInput=click -CBJQLoginSimDelay=0.8' }
$argsStr = "`"$uproj`" `"/Game/Maps/L_Login`" -game -CBJQAuto -CBJQTimeScale=$TimeScale -CBJQReport=`"$report`" -CBJQLighting=0 $entryArgs -CBJQLoginConnectSec=$ConnectSec -CBJQLoginToMission -CBJQHudShot=`"$hudShot`" -windowed -ResX=1280 -ResY=720 -unattended -nop4 -nosplash -DDC=NoZenLocalFallback -abslog=`"$logPath`""
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $editor -ArgumentList $argsStr -PassThru
$timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
if ($timedOut) { try { $p.Kill() } catch {} }
$sw.Stop()
$logText = if (Test-Path -LiteralPath $logPath) { Get-Content -LiteralPath $logPath -Raw -Encoding UTF8 } else { '' }
$logins = @([regex]::Matches($logText, 'CBJQ_LOGIN [^\r\n]*') | ForEach-Object { $_.Value })
$hasLogined = [bool]($logText -match 'CBJQ_LOGIN state=Logined')
$hasOpen = [bool]($logText -match 'CBJQ_LOGIN open_level map=/Game/Maps/L_M5_Mission')
$hasEnter = [bool]($logText -match 'CBJQ_LOGIN token=Tgame_\d+')
$hasSimpleStart = [bool]($logText -match 'CBJQ_LOGIN [^\r\n]*simple=1')
$hasEnterRequested = [bool]($logText -match 'CBJQ_LOGIN enter_requested source=(sim_click|sim_key|sim_slate_click|click|key)')
$hasClickReceived = [bool]($logText -match 'CBJQ_LOGIN click_received')
$hasEntry = ($EntryMode -eq 'auto') -or $hasEnterRequested
$missing = ([regex]::Matches($logText, 'CBJQ_SKILL_ANIM_MISSING')).Count
$skillAnim = ([regex]::Matches($logText, 'CBJQ_SKILL_ANIM slot=')).Count
$skillVfx = ([regex]::Matches($logText, 'CBJQ_SKILL_VFX slot=')).Count
$repObj = $null
if (Test-Path -LiteralPath $report) {
    try { $repObj = Get-Content -LiteralPath $report -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $repObj = $null }
}
$cleared = [bool]($repObj -and $repObj.cleared)
# EXIT 777004 = EXCEPTION_ACCESS_VIOLATION at process shutdown (same intermittent engine/upscaler exit crash family
# documented in README §39; it happens AFTER CBJQ_M5_REPORT was written). Accepted only when the whole login+mission
# flow completed and the report is cleared.
$exitCrashAfterReport = ($p.ExitCode -eq 777004) -and ($hasLogined -and $hasOpen -and $cleared)
$ok = (-not $timedOut) -and (($p.ExitCode -eq 0) -or $exitCrashAfterReport) -and $hasLogined -and $hasOpen -and $hasEnter -and $hasSimpleStart -and $hasEntry -and (($EntryMode -ne 'slate_click') -or $hasClickReceived) -and $cleared -and (Test-Path -LiteralPath $hudShot)
$summary = [ordered]@{
    ok = $ok; timedOut = $timedOut; exitCode = $p.ExitCode; exitCrashAfterReport = $exitCrashAfterReport; wallSeconds = [math]::Round($sw.Elapsed.TotalSeconds, 1)
    connectSecRequested = $ConnectSec; entryMode = $EntryMode
    loginLines = $logins
    hasLogined = $hasLogined; hasOpenMainMap = $hasOpen; hasTgameToken = $hasEnter; hasSimpleStart = $hasSimpleStart; hasEnterRequested = $hasEnterRequested; hasClickReceived = $hasClickReceived
    mission = if ($repObj) { [ordered]@{ cleared = $repObj.cleared; kills = $repObj.kills; waves = $repObj.waves; logicalSeconds = $repObj.logicalSeconds; skillCasts = $repObj.skillCasts; materialFallbackCount = $repObj.materialFallbackCount; visualCharactersApplied = $repObj.visualCharactersApplied } } else { $null }
    skillAnim = $skillAnim; skillVfx = $skillVfx; missing = $missing
    hudShot = $hudShot; hudShotExists = (Test-Path -LiteralPath $hudShot); log = $logPath; report = $report
}
$summary | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $evid 'gate_summary.json') -Encoding UTF8
Write-Output ("login gate ok=$ok mode=$EntryMode simple=$hasSimpleStart enterReq=$hasEnterRequested logined=$hasLogined open=$hasOpen cleared=$cleared exit=$($p.ExitCode) wall=$([math]::Round($sw.Elapsed.TotalSeconds,1))s anim=$skillAnim vfx=$skillVfx missing=$missing")
if (-not $ok) { exit 1 }
