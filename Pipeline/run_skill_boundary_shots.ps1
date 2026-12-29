param(
    [string]$OutDir = 'Evidence\m6\skill_anim_b\raw_b',
    [int]$TimeoutSec = 240
)
# Segment-boundary comparison shots for composite (multi-segment) skill montages (B.2):
# one frame inside the first segment, one past the last segment boundary.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$runner = Join-Path $root 'Pipeline\run_character_life_shots.ps1'
$cases = @(
    @('girl001', 'slot0', 'Burst', '1.0', 'b1'), @('girl001', 'slot0', 'Burst', '3.6', 'b2'),
    @('girl020', 'slot3', 'Normal', '0.5', 'b1'), @('girl020', 'slot3', 'Normal', '1.8', 'b2'),
    @('girl002b', 'slot1', 'Burst', '1.0', 'b1'), @('girl002b', 'slot1', 'Burst', '5.0', 'b2')
)
$log = @()
foreach ($c in $cases) {
    $unit = $c[0]; $slot = $c[1]; $role = $c[2]; $t = $c[3]; $tag = $c[4]
    $name = "${unit}_${role}_${tag}"
    & $runner -Style 0 -Hq -Closeup $slot -Unit $unit -Body -OutDir $OutDir -Name $name -ExtraArgs "-CBJQPresetSkill=$role -CBJQPresetSkillTime=$t" -TimeoutSec $TimeoutSec
    $log += [pscustomobject]@{ unit = $unit; role = $role; tag = $tag; time = $t; name = $name; exit = $LASTEXITCODE }
}
$log | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $root 'Evidence\m6\skill_anim_b\boundary_shots.json') -Encoding UTF8
Write-Output ("boundary shots done: " + $log.Count + " ok=" + @($log | Where-Object { $_.exit -eq 0 }).Count)
