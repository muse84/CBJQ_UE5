param(
    [string]$Stage = 'idle',
    [string]$OutDir = 'Evidence\m6\character_house\shots',
    [string]$Name = '',
    [switch]$Locked,
    [int]$TimeoutSec = 150
)
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$editor = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$uproj = Join-Path $root 'CBJQ\CBJQ.uproject'
$evid = if ([IO.Path]::IsPathRooted($OutDir)) { $OutDir } else { Join-Path $root $OutDir }
$logdir = Join-Path $root 'Evidence\m6\character_house\logs'
New-Item -ItemType Directory -Force -Path $evid, $logdir | Out-Null
if (-not $Name) { $Name = "house_girl001_$Stage" }
$shot = Join-Path $evid ($Name + '.png')
$log = Join-Path $logdir ($Name + '.log')
foreach ($p in @($shot, $log)) { if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } }
$argsList = @(
    "`"$uproj`"", '"/Game/Maps/L_House_Girl001"', '-game', '-CBJQHouse=girl001',
    "-CBJQHouseStage=$Stage", "-CBJQHouseShot=`"$shot`"",
    '-windowed', '-ResX=1600', '-ResY=900', '-unattended', '-nop4', '-nosplash',
    "-abslog=`"$log`""
)
if ($Locked) { $argsList += '-CBJQHouseLocked' }
$argString = $argsList -join ' '
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $editor -ArgumentList $argString -PassThru
$timedOut = -not $p.WaitForExit($TimeoutSec * 1000)
if ($timedOut) { try { $p.Kill() } catch {} }
$exitCode = if ($timedOut) { -1 } else { $p.ExitCode }
$logText = if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log -Raw -ErrorAction SilentlyContinue } else { '' }
$logFailures = @()
foreach ($pat in @('Assertion failed', 'Fatal error', 'appError called')) { if ($logText -match [regex]::Escape($pat)) { $logFailures += $pat } }
$ok = (-not $timedOut) -and (Test-Path -LiteralPath $shot) -and ($exitCode -eq 0) -and ($logFailures.Count -eq 0)
$res = $null
if (Test-Path -LiteralPath $shot) {
    Add-Type -AssemblyName System.Drawing
    $img = [System.Drawing.Image]::FromFile($shot)
    $res = "$($img.Width)x$($img.Height)"
    $img.Dispose()
}
$summary = [ordered]@{
    ok = $ok; name = $Name; stage = $Stage; locked = [bool]$Locked; res = $res; exit = $exitCode; timedOut = $timedOut
    wallSeconds = [math]::Round($sw.Elapsed.TotalSeconds, 1); shot = $shot; log = $log; logFailures = @($logFailures)
}
$summary | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $evid ($Name + '.json')) -Encoding UTF8
Write-Output ("$Name ok=$ok exit=$exitCode wall=$($summary.wallSeconds)s res=$res shot=$shot")
if (-not $ok) { exit 1 }
exit 0
