param(
    [string]$Variants = '',
    [string]$OutDir = 'Evidence\m6\skill_anim_variants\raw',
    [string]$Time = '0.6',
    [int]$TimeoutSec = 240
)
# Outfit/skin variant skill-preset shots (A.3): one 1600x900 Realistic shot per non-unit outfit variant.
# Each shot runs with -CBJQUnit=<owning unit> -CBJQSkin=<variant> -CBJQPresetSkill=Burst -CBJQPresetSkillTime=<t>.
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$runner = Join-Path $root 'Pipeline\run_character_life_shots.ps1'
# variant, owning unit, slot
$list = @(
    @('girl001_02', 'girl001', 'slot0'), @('girl001_03', 'girl001', 'slot0'),
    @('girl001a_02', 'girl001a', 'slot0'), @('girl001a_03', 'girl001a', 'slot0'),
    @('girl001b_02', 'girl001b', 'slot0'),
    @('girl002_02', 'girl002', 'slot1'), @('girl002_03', 'girl002', 'slot1'), @('girl002_04', 'girl002', 'slot1'),
    @('girl002a_02', 'girl002a', 'slot1'), @('girl002a_03', 'girl002a', 'slot1'), @('girl002a_04', 'girl002a', 'slot1'),
    @('girl002b_02', 'girl002b', 'slot1'), @('girl002b_03', 'girl002b', 'slot1'),
    @('girl007a_02', 'girl007a', 'slot2'), @('girl007a_04', 'girl007a', 'slot2'), @('girl007a_05', 'girl007a', 'slot2'),
    @('girl020_02', 'girl020', 'slot3'), @('girl020_03', 'girl020', 'slot3'), @('girl020_04', 'girl020', 'slot3'),
    @('girl020a_02', 'girl020a', 'slot3')
)
$want = @()
if ($Variants) { $want = $Variants.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ } }
$log = @()
foreach ($v in $list) {
    $var = $v[0]; $unit = $v[1]; $slot = $v[2]
    if ($want.Count -gt 0 -and ($want -notcontains $var)) { continue }
    $name = "${var}_Burst_s0"
    & $runner -Style 0 -Hq -Closeup $slot -Unit $unit -Skin $var -Body -OutDir $OutDir -Name $name -ExtraArgs "-CBJQPresetSkill=Burst -CBJQPresetSkillTime=$Time" -TimeoutSec $TimeoutSec
    $log += [pscustomobject]@{ variant = $var; unit = $unit; slot = $slot; role = 'Burst'; time = $Time; name = $name; exit = $LASTEXITCODE }
}
# merge with existing log so partial re-runs keep all entries
$logPath = Join-Path $root 'Evidence\m6\skill_anim_variants\shots_run.json'
$merged = @{}
if (Test-Path -LiteralPath $logPath) {
    try {
        $old = Get-Content -LiteralPath $logPath -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($o in @($old)) { if ($o.name) { $merged[$o.name] = $o } }
    } catch {}
}
foreach ($e in $log) { $merged[$e.name] = $e }
@($merged.Values | Sort-Object name) | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $logPath -Encoding UTF8
Write-Output ("variant shots done: " + $log.Count + " ok=" + @($log | Where-Object { $_.exit -eq 0 }).Count)
