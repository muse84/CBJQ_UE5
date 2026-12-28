param(
    [string]$OutDir = 'Evidence\m6\character_skins\derived_before_after\after',
    [int]$TimeoutSec = 240
)
# "After" shots for the per-variant derived textures: same framing/names as the earlier raw close-ups.
# Realistic (style 0) close-up for all 26 variants + Original (style 1) for 5 skin/face-heavy variants as extra pairs.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$runner = Join-Path $root 'Pipeline\run_character_life_shots.ps1'
$all = @(
    'girl001_02','girl001_03','girl001a','girl001a_02','girl001a_03','girl001b','girl001b_02',
    'girl002_02','girl002_03','girl002_04','girl002a','girl002a_02','girl002a_03','girl002a_04','girl002b','girl002b_02','girl002b_03',
    'girl007a','girl007a_02','girl007a_04','girl007a_05',
    'girl020_02','girl020_03','girl020_04','girl020a','girl020a_02'
)
$extra_s1 = @('girl001_03','girl002a_02','girl002a_03','girl007a_04','girl007a_02')
function SlotOf([string]$v) {
    if ($v.StartsWith('girl001')) { return 'slot0' }
    if ($v.StartsWith('girl002')) { return 'slot1' }
    if ($v.StartsWith('girl007')) { return 'slot2' }
    return 'slot3'
}
$log = @()
foreach ($v in $all) {
    $slot = SlotOf $v
    & $runner -Style 0 -Hq -Closeup $slot -Skin $v -OutDir $OutDir -Name "${v}s0_cu" -TimeoutSec $TimeoutSec
    $log += [pscustomobject]@{ name = "${v}s0_cu"; exit = $LASTEXITCODE }
    if ($extra_s1 -contains $v) {
        & $runner -Style 1 -Hq -Closeup $slot -Skin $v -OutDir $OutDir -Name "${v}s1_cu" -TimeoutSec $TimeoutSec
        $log += [pscustomobject]@{ name = "${v}s1_cu"; exit = $LASTEXITCODE }
    }
}
$log | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $root 'Evidence\m6\character_skins\derived_before_after\shots_run.json') -Encoding UTF8
Write-Output ("derived after shots done: " + $log.Count + " ok=" + @($log | Where-Object { $_.exit -eq 0 }).Count)
