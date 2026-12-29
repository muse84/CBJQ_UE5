param(
    [string]$Units = '',
    [string]$Roles = 'Normal,Burst,Support',
    [switch]$NoOriginal,
    [string]$OutDir = 'Evidence\m6\skill_anim\raw',
    [int]$TimeoutSec = 240
)
# Skill pose showcase shots: per unit x role, Realistic (style 0) + Original (style 1) for at least girl001.
# Uses read-only diag flags -CBJQPresetSkill=<role> -CBJQPresetSkillTime=<t> with -CBJQPresetShot/-CBJQPresetCloseup + -CBJQPresetBody.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$runner = Join-Path $root 'Pipeline\run_character_life_shots.ps1'
$unitList = @(
    @('girl001', 'slot0'), @('girl001a', 'slot0'), @('girl001b', 'slot0'),
    @('girl002', 'slot1'), @('girl002a', 'slot1'), @('girl002b', 'slot1'),
    @('girl007', 'slot2'), @('girl007a', 'slot2'),
    @('girl020', 'slot3'), @('girl020a', 'slot3')
)
$times = @{ Normal = '0.35'; Burst = '1.5'; Support = '0.6' }
$wantU = @(); if ($Units) { $wantU = $Units.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ } }
$wantR = @(); if ($Roles) { $wantR = $Roles.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ } }
$log = @()
foreach ($u in $unitList) {
    $id = $u[0]; $slot = $u[1]
    if ($wantU.Count -gt 0 -and ($wantU -notcontains $id)) { continue }
    foreach ($role in @('Normal', 'Burst', 'Support')) {
        if ($wantR -notcontains $role) { continue }
        $t = $times[$role]
        $style = 0
        $name = "${id}_${role}_s0"
        & $runner -Style $style -Hq -Closeup $slot -Unit $id -Body -OutDir $OutDir -Name $name -ExtraArgs "-CBJQPresetSkill=$role -CBJQPresetSkillTime=$t" -TimeoutSec $TimeoutSec
        $log += [pscustomobject]@{ unit = $id; role = $role; style = $style; name = $name; time = $t; exit = $LASTEXITCODE }
        if (-not $NoOriginal -and $id -eq 'girl001') {
            $name1 = "${id}_${role}_s1"
            & $runner -Style 1 -Hq -Closeup $slot -Unit $id -Body -OutDir $OutDir -Name $name1 -ExtraArgs "-CBJQPresetSkill=$role -CBJQPresetSkillTime=$t" -TimeoutSec $TimeoutSec
            $log += [pscustomobject]@{ unit = $id; role = $role; style = 1; name = $name1; time = $t; exit = $LASTEXITCODE }
        }
    }
}
$log | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $root 'Evidence\m6\skill_anim\shots_run.json') -Encoding UTF8
Write-Output ("skill shots done: " + $log.Count + " ok=" + @($log | Where-Object { $_.exit -eq 0 }).Count)
