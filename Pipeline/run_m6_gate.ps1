param(
    [switch]$SkipBuild,
    [switch]$SkipCook,
    [switch]$SkipStandalone,
    [switch]$NoCookedContent,
    [int]$RunCount = 1,
    [double]$TimeScale = 1.0,
    [string]$Res = '1280x720',
    [string]$LabelPrefix = 'gate',
    [string]$EvidenceSubdir = 'gate',
    [int]$ExpectedMinTests = 26,
    [int]$CookTimeoutSec = 1800,
    [int]$StandaloneTimeoutSec = 780,
    [switch]$SkipDemo,
    [switch]$SkipAudit,
    [int]$DemoTimeoutSec = 300,
    [int]$BuildDemoTimeoutSec = 900
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$pipe = Join-Path $root 'Pipeline'
$gate = [ordered]@{
    startedAt = (Get-Date).ToString('o')
    root = $root
    params = [ordered]@{
        skipBuild = [bool]$SkipBuild
        skipCook = [bool]$SkipCook
        skipStandalone = [bool]$SkipStandalone
        useCookedContent = (-not [bool]$NoCookedContent)
        runCount = $RunCount
        timeScale = $TimeScale
        res = $Res
        labelPrefix = $LabelPrefix
        evidenceSubdir = $EvidenceSubdir
        skipDemo = [bool]$SkipDemo
        skipAudit = [bool]$SkipAudit
    }
    steps = @()
    ok = $false
}

function Run-Step {
    param([string]$Name, [string]$Script, [string[]]$ScriptArgs)
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    Write-Output ("=== M6 gate step: " + $Name + " ===")
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $pipe $Script) @ScriptArgs
    $code = $LASTEXITCODE
    $sw.Stop()
    $script:gate.steps += [ordered]@{
        name = $Name
        script = $Script
        exitCode = $code
        wallSeconds = [math]::Round($sw.Elapsed.TotalSeconds, 2)
    }
    Write-Output ("=== M6 gate step " + $Name + " exit=" + $code + " wall=" + [math]::Round($sw.Elapsed.TotalSeconds, 1) + "s ===")
    if ($code -ne 0) { throw ("M6 gate step failed: " + $Name + " exit=" + $code) }
}

$failed = $false
$failMessage = $null
try {
    if (-not $SkipBuild) {
        Run-Step -Name 'build_and_test_cpp' -Script 'build_and_test_cpp.ps1' -ScriptArgs @('-ExpectedMinTests', $ExpectedMinTests.ToString())
    }
    if (-not $SkipDemo) {
        Run-Step -Name 'demolevel_build' -Script 'run_m6_demolevel_build.ps1' -ScriptArgs @('-TimeoutSec', $BuildDemoTimeoutSec.ToString())
    }
    if (-not $SkipCook) {
        Run-Step -Name 'cook' -Script 'run_cook_m6.ps1' -ScriptArgs @('-TimeoutSec', $CookTimeoutSec.ToString())
    }
    if (-not $SkipStandalone) {
        $sa = @('-RunCount', $RunCount.ToString(), '-TimeScale', $TimeScale.ToString([System.Globalization.CultureInfo]::InvariantCulture),
            '-Res', $Res, '-LabelPrefix', $LabelPrefix, '-EvidenceSubdir', $EvidenceSubdir,
            '-TimeoutSec', $StandaloneTimeoutSec.ToString())
        if (-not $NoCookedContent) { $sa += '-UseCookedContent' }
        Run-Step -Name 'standalone' -Script 'run_standalone_m6.ps1' -ScriptArgs $sa
    }
    if ((-not $SkipDemo) -and (-not $SkipStandalone)) {
        $da = @('-RunCount', '1', '-TimeScale', '10', '-Res', $Res,
            '-Map', '/Game/Maps/L_M5_DemoLevel_1021', '-Demo', 'DemoLevel_1021',
            '-MinLogicalSeconds', '180', '-LabelPrefix', 'demo1021',
            '-EvidenceSubdir', ($EvidenceSubdir + '_demo'),
            '-TimeoutSec', $DemoTimeoutSec.ToString())
        if (-not $NoCookedContent) { $da += '-UseCookedContent' }
        Run-Step -Name 'demolevel_standalone' -Script 'run_standalone_m6.ps1' -ScriptArgs $da
    }
    if (-not $SkipAudit) {
        Run-Step -Name 'full_material_audit' -Script 'run_m6_full_audit.ps1' -ScriptArgs @('-TimeoutSec', '300')
    }
} catch {
    $failed = $true
    $failMessage = $_.Exception.Message
    Write-Output ("M6 gate failure: " + $failMessage)
}

$sw = [System.Diagnostics.Stopwatch]::StartNew()
& python (Join-Path $pipe 'make_build_manifest.py')
$manifestExit = $LASTEXITCODE
$sw.Stop()
$gate.steps += [ordered]@{ name = 'build_manifest'; script = 'make_build_manifest.py'; exitCode = $manifestExit; wallSeconds = [math]::Round($sw.Elapsed.TotalSeconds, 2) }
if ($manifestExit -ne 0) { $failed = $true; $failMessage = "manifest exit=$manifestExit" }

$gate.finishedAt = (Get-Date).ToString('o')
$gate.ok = (-not $failed) -and ($manifestExit -eq 0)
if ($failMessage) { $gate.failure = $failMessage }
$evid = Join-Path $root ('Evidence\m6\' + $EvidenceSubdir)
New-Item -ItemType Directory -Force -Path $evid | Out-Null
$summaryPath = Join-Path $evid 'gate_summary.json'
$gate | ConvertTo-Json -Depth 12 | Set-Content $summaryPath -Encoding UTF8
Write-Output ("M6 gate summary: " + $summaryPath + " ok=" + $gate.ok)
if (-not $gate.ok) { exit 1 }
exit 0
