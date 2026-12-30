param(
    [string]$Script = 'pilot_render.py',
    [string[]]$ScriptArgs = @(),
    [switch]$FactoryStartup
)
# Resolve the portable Blender 5.2.6 LTS executable:
#   1) $env:CBJQ_BLENDER_EXE
#   2) D:\tools\blender-5.2.6\blender.exe
#   3) C:\Tools\blender-5.2.6\blender.exe
# then run: blender.exe -b --factory-startup --disable-autoexec --python-exit-code 1 -P <Pipeline/blender/Script> -- <ScriptArgs>
# Example: .\run_blender.ps1 -Script pilot_render.py -ScriptArgs '--preview','--device','HIP'
$ErrorActionPreference = 'Stop'
$candidates = @()
if ($env:CBJQ_BLENDER_EXE) { $candidates += $env:CBJQ_BLENDER_EXE }
$candidates += 'D:\tools\blender-5.2.6\blender.exe'
$candidates += 'C:\Tools\blender-5.2.6\blender.exe'
$exe = $candidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
if (-not $exe) { throw "blender.exe not found (set CBJQ_BLENDER_EXE or install to D:\tools\blender-5.2.6)" }
$scriptPath = Join-Path $PSScriptRoot $Script
$blenderArgs = @('-b')
if ($FactoryStartup) { $blenderArgs += '--factory-startup' }
$blenderArgs += @('--disable-autoexec', '--python-exit-code', '1', '-P', $scriptPath)
if ($ScriptArgs.Count -gt 0) { $blenderArgs += '--'; $blenderArgs += $ScriptArgs }
Write-Output ("blender=" + $exe)
& $exe @blenderArgs
exit $LASTEXITCODE
