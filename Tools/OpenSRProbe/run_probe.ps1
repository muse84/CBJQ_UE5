# OpenSR v0.1.4 standalone offscreen D3D12 probe (repeatable)
# Writes ONLY to:
#   G:\CBJQ_UE5\Tools\OpenSRProbe, G:\CBJQ_UE5\Evidence\opensr, G:\CBJQ_UE5\Generated\opensr_cache
$ErrorActionPreference = 'Continue'
$Root = 'G:\CBJQ_UE5\Tools\OpenSRProbe'
$Ev   = 'G:\CBJQ_UE5\Evidence\opensr'
$Cache = 'G:\CBJQ_UE5\Generated\opensr_cache'
$Ext  = 'G:\CBJQ_UE5\ReferenceCache\opensr\upstream_v0.1.4\extracted'
$Dlss = 'D:\cbjq\game\Game\snowbreak\game\Game\Binaries\Win64\nvngx_dlss.dll'
$Mingw = 'G:\toolchain\mingw64\bin'
$Gxx = Join-Path $Mingw 'g++.exe'
New-Item -ItemType Directory -Force -Path $Root,$Ev,$Cache | Out-Null

# Process-local PATH only (never touches system/user environment variables)
$env:PATH = "$Mingw;$env:PATH"

# 1) Fetch pinned header if missing (already pinned to exact tag v0.1.4)
if (-not (Test-Path "$Root\opensr_api.h")) {
    curl.exe -L --fail -o "$Root\opensr_api.h" 'https://raw.githubusercontent.com/OpenNeuralRendering/OpenSR/v0.1.4/runtime/include/opensr_api.h'
}

# 2) Build x64 C++17 harness statically (no mingw DLL runtime dependency)
& $Gxx -std=c++17 -O2 -Wno-missing-braces -static -static-libgcc -static-libstdc++ `
    "$Root\probe.cpp" -I"$Root" -o "$Root\opensr_probe.exe" `
    -ld3d12 -ldxgi -ldxguid -lole32 -luuid *> "$Ev\build.log"
if (-not (Test-Path "$Root\opensr_probe.exe")) { throw 'Build failed, see build.log' }

# 3) Check adapter LUID + nvngx_dlss.dll compatibility
& "$Root\opensr_probe.exe" check > "$Ev\check_console.log" 2>&1
$checkCode = $LASTEXITCODE

# 4) Presets K/L/M: Quality (1280x720 -> 1920x1080) and native (1920x1080 -> 1920x1080), 32 steady + 1 RESET
$runs = @(
    @{tag='K_q';      p=0; rw=1280; rh=720},
    @{tag='K_native'; p=0; rw=1920; rh=1080},
    @{tag='L_q';      p=1; rw=1280; rh=720},
    @{tag='L_native'; p=1; rw=1920; rh=1080},
    @{tag='M_q';      p=2; rw=1280; rh=720},
    @{tag='M_native'; p=2; rw=1920; rh=1080}
)
$codes = @{}
foreach ($r in $runs) {
    & "$Root\opensr_probe.exe" run --preset $r.p --rw $r.rw --rh $r.rh --ow 1920 --oh 1080 --tag $r.tag --frames 32 --dlss $Dlss --cache $Cache --ext $Ext > "$Ev\$($r.tag)_console.log" 2>&1
    $codes[$r.tag] = $LASTEXITCODE
}

# 5) Convert raw RGBA16F to PNG and merge report.json
python "$Root\make_report.py" | Tee-Object "$Ev\report_build.log"

# 6) Ensure no leftover probe processes
$left = Get-Process -Name 'opensr_probe' -ErrorAction SilentlyContinue
if ($left) { $left | Stop-Process -Force; Write-Warning 'Killed leftover probe process' }
Write-Host "check_exit=$checkCode run_exits=$($codes | ConvertTo-Json -Compress)"
