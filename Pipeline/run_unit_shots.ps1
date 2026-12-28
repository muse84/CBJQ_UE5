param(
    [string]$Units = '',
    [switch]$NoUnitShots,
    [switch]$NoOutfitShots,
    [string]$OutDir = 'Evidence\m6\character_units\shots',
    [string]$OutfitDir = 'Evidence\m6\character_units\outfit_shots',
    [int]$TimeoutSec = 240
)
# Showcase shots for the unit split:
#  - per unit: Realistic/Original close-up + Realistic/Original full body (4 shots x 10 units)
#  - girl020 outfit variants (newly imported): close-up s0/s1 + body s0 (5 variants)
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$runner = Join-Path $root 'Pipeline\run_character_life_shots.ps1'
$unitList = @(
    @('girl001', 'slot0'), @('girl001a', 'slot0'), @('girl001b', 'slot0'),
    @('girl002', 'slot1'), @('girl002a', 'slot1'), @('girl002b', 'slot1'),
    @('girl007', 'slot2'), @('girl007a', 'slot2'),
    @('girl020', 'slot3'), @('girl020a', 'slot3')
)
$want = @()
if ($Units) { $want = $Units.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ } }
$log = @()
if (-not $NoUnitShots) {
    foreach ($u in $unitList) {
        $id = $u[0]; $slot = $u[1]
        if ($want.Count -gt 0 -and ($want -notcontains $id)) { continue }
        & $runner -Style 0 -Hq -Closeup $slot -Unit $id -OutDir $OutDir -Name "${id}_s0_cu" -TimeoutSec $TimeoutSec
        $log += [pscustomobject]@{ name = "${id}_s0_cu"; exit = $LASTEXITCODE }
        & $runner -Style 1 -Hq -Closeup $slot -Unit $id -OutDir $OutDir -Name "${id}_s1_cu" -TimeoutSec $TimeoutSec
        $log += [pscustomobject]@{ name = "${id}_s1_cu"; exit = $LASTEXITCODE }
        & $runner -Style 0 -Hq -Closeup $slot -Unit $id -Body -OutDir $OutDir -Name "${id}_s0_body" -TimeoutSec $TimeoutSec
        $log += [pscustomobject]@{ name = "${id}_s0_body"; exit = $LASTEXITCODE }
        & $runner -Style 1 -Hq -Closeup $slot -Unit $id -Body -OutDir $OutDir -Name "${id}_s1_body" -TimeoutSec $TimeoutSec
        $log += [pscustomobject]@{ name = "${id}_s1_body"; exit = $LASTEXITCODE }
    }
}
if (-not $NoOutfitShots) {
    # girl020 family new outfit variants; shot naming matches the skin raw naming convention (<variant>s0_cu etc.)
    $outs = @(
        @('girl020_02', 'girl020', 'slot3'), @('girl020_03', 'girl020', 'slot3'), @('girl020_04', 'girl020', 'slot3'),
        @('girl020a', 'girl020a', 'slot3'), @('girl020a_02', 'girl020a', 'slot3')
    )
    foreach ($o in $outs) {
        $variant = $o[0]; $unit = $o[1]; $slot = $o[2]
        if ($want.Count -gt 0 -and ($want -notcontains $variant)) { continue }
        & $runner -Style 0 -Hq -Closeup $slot -Unit $unit -Skin $variant -OutDir $OutfitDir -Name "${variant}s0_cu" -TimeoutSec $TimeoutSec
        $log += [pscustomobject]@{ name = "${variant}s0_cu"; exit = $LASTEXITCODE }
        & $runner -Style 1 -Hq -Closeup $slot -Unit $unit -Skin $variant -OutDir $OutfitDir -Name "${variant}s1_cu" -TimeoutSec $TimeoutSec
        $log += [pscustomobject]@{ name = "${variant}s1_cu"; exit = $LASTEXITCODE }
        & $runner -Style 0 -Hq -Closeup $slot -Unit $unit -Skin $variant -Body -OutDir $OutfitDir -Name "${variant}s0_body" -TimeoutSec $TimeoutSec
        $log += [pscustomobject]@{ name = "${variant}s0_body"; exit = $LASTEXITCODE }
    }
}
$log | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $root 'Evidence\m6\character_units\shots_run.json') -Encoding UTF8
Write-Output ("unit shots done: " + $log.Count + " ok=" + @($log | Where-Object { $_.exit -eq 0 }).Count)
