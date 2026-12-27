param(
    [string]$Filter = 'CBJQ',
    [int]$ExpectedMinTests = 25,
    [switch]$SkipTests
)
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$runningEditor = Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($runningEditor) {
    throw "UnrealEditor is currently running (PID $($runningEditor.Id -join ',')); refuse to compile project modules concurrently."
}
$buildLog = Join-Path $root 'Logs\cpp_build_latest.log'
$buildWrapper = Join-Path $root 'Toolchains\run_ue_build_with_autosdk.ps1'
$out = [ordered]@{ startedAt = (Get-Date).ToString('s'); buildLog = $buildLog; buildOk = $false; tests = $null }

& $buildWrapper -Configuration Development 2>&1 | Tee-Object -FilePath $buildLog | Out-Null
$out.buildExitCode = $LASTEXITCODE
$out.buildOk = ($LASTEXITCODE -eq 0)
if (-not $out.buildOk) {
    $out.finishedAt = (Get-Date).ToString('s')
    $out | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $root 'Evidence\cpp_tests_summary.json') -Encoding UTF8
    Get-Content $buildLog -Tail 80
    exit $LASTEXITCODE
}

if (-not $SkipTests) {
    $repDir = Join-Path $root 'Evidence\automation'
    New-Item -ItemType Directory -Force -Path $repDir | Out-Null
    $testLog = Join-Path $repDir 'automation_run.log'
    if (Test-Path $testLog) { Remove-Item $testLog -Force }
    $editorCmd = 'D:\Epic Games\UE_5.9\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
    $proj = Join-Path $root 'CBJQ\CBJQ.uproject'
    $exec = "Automation RunTests $Filter"
    # Pass ONE pre-quoted command line string: Start-Process with a string[] joins on spaces and breaks spaced -TestExit values.
    $argString = "`"$proj`" -ExecCmds=`"$exec`" -TestExit=`"Automation Test Queue Empty`" -unattended -nullrhi -nop4 -nosplash -DDC=NoZenLocalFallback -ReportExportPath=`"$repDir`" -AbsLog=`"$testLog`""
    $p = Start-Process -FilePath $editorCmd -ArgumentList $argString -PassThru
    $deadline = (Get-Date).AddSeconds(900)
    while (-not $p.HasExited -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 5; $p.Refresh() }
    if (-not $p.HasExited) { try { $p.Kill() } catch {}; throw 'Automation test process exceeded 900s and was terminated.' }
    $p.WaitForExit(); $p.Refresh()
    $logText = if (Test-Path $testLog) { [IO.File]::ReadAllText($testLog, [Text.Encoding]::UTF8) } else { '' }
    $passed = ([regex]::Matches($logText, 'Result=\{(?:Passed|Success)\}')).Count
    $failed = ([regex]::Matches($logText, 'Result=\{(?:Failed|Fail|Error)\}')).Count
    $idxFile = Join-Path $repDir 'index.json'
    if (Test-Path $idxFile) {
        $idxData = Get-Content $idxFile -Raw -Encoding UTF8 | ConvertFrom-Json
        $passed = [int]$idxData.succeeded
        $failed = [int]$idxData.failed
        # counts taken from authoritative index.json above
    }
    $zeroFound = $logText.Contains('Found 0 automation tests')
    $out.tests = [ordered]@{
        filter = $Filter
        exitCode = $p.ExitCode
        passedMatches = $passed
        failedMatches = $failed
        zeroFound = $zeroFound
        log = $testLog
        ok = ($passed -ge $ExpectedMinTests -and $failed -eq 0 -and -not $zeroFound)
    }
    $out.finishedAt = (Get-Date).ToString('s')
    $out | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $root 'Evidence\cpp_tests_summary.json') -Encoding UTF8
    if (-not $out.tests.ok) {
        ($logText -split "`r?`n" | Where-Object { $_ -match 'Error:|Fail|Automation' } | Select-Object -Last 60)
        exit 1
    }
}
Write-Output 'CPP build and automation checks succeeded.'
exit 0
