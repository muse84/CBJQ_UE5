param(
    [string]$Variants = '',
    [string]$Styles = '0,1',
    [switch]$NoCloseup,
    [switch]$NoBody,
    [switch]$IncludeBase,
    [string]$OutDir = 'Evidence\m6\character_skins\raw',
    [int]$TimeoutSec = 240
)
# Per-skin showcase shots: close-up (Realistic/Original) + full-body (Realistic) at 1600x900 high quality (No-NR TSR).
# Entry: variant = asset variant dir / shot name prefix; slot = team slot; skin = -CBJQSkin token ('base' or variant).
$ErrorActionPreference = 'Stop'
$root = 'G:\CBJQ_UE5'
$skins = @(
    @('girl001_02','slot0','girl001_02','girl001'), @('girl001_03','slot0','girl001_03','girl001'), @('girl001a','slot0','girl001a','girl001'),
    @('girl001a_02','slot0','girl001a_02','girl001'), @('girl001a_03','slot0','girl001a_03','girl001'), @('girl001b','slot0','girl001b','girl001'),
    @('girl001b_02','slot0','girl001b_02','girl001'),
    @('girl002_02','slot1','girl002_02','girl002'), @('girl002_03','slot1','girl002_03','girl002'), @('girl002_04','slot1','girl002_04','girl002'),
    @('girl002a','slot1','girl002a','girl002'), @('girl002a_02','slot1','girl002a_02','girl002'), @('girl002a_03','slot1','girl002a_03','girl002'),
    @('girl002a_04','slot1','girl002a_04','girl002'), @('girl002b','slot1','girl002b','girl002'), @('girl002b_02','slot1','girl002b_02','girl002'),
    @('girl002b_03','slot1','girl002b_03','girl002'),
    @('girl007a','slot2','girl007a','girl007'), @('girl007a_02','slot2','girl007a_02','girl007'), @('girl007a_04','slot2','girl007a_04','girl007'),
    @('girl007a_05','slot2','girl007a_05','girl007')
)
if ($IncludeBase) {
    $base = @(
        @('girl001','slot0','base','girl001'), @('girl002','slot1','base','girl002'), @('girl007','slot2','base','girl007')
    )
    $skins = $base + $skins
}
$want = @()
if ($Variants) { $want = $Variants.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ } }
$styleList = $Styles.Split(',') | ForEach-Object { [int]$_.Trim() }
$runner = Join-Path $root 'Pipeline\run_character_life_shots.ps1'
$results = @()
foreach ($rec in $skins) {
    $variant = $rec[0]; $slot = $rec[1]; $skin = $rec[2]
    if ($want.Count -gt 0 -and ($want -notcontains $variant)) { continue }
    if (-not $NoCloseup) {
        foreach ($st in $styleList) {
            $name = "$variant`s${st}_cu"
            & powershell -ExecutionPolicy Bypass -File $runner -Style $st -Hq -Closeup $slot -Skin $skin -OutDir $OutDir -Name $name -TimeoutSec $TimeoutSec
            $results += [pscustomobject]@{ variant = $variant; name = $name; exit = $LASTEXITCODE }
        }
    }
    if (-not $NoBody) {
        $name = "$variant`s0_body"
        & powershell -ExecutionPolicy Bypass -File $runner -Style 0 -Hq -Closeup $slot -Skin $skin -Body -OutDir $OutDir -Name $name -TimeoutSec $TimeoutSec
        $results += [pscustomobject]@{ variant = $variant; name = $name; exit = $LASTEXITCODE }
    }
}
$results | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $root 'Evidence\m6\character_skins\shots_run.json') -Encoding UTF8
Write-Output ("shots done: " + $results.Count + " ok=" + @($results | Where-Object { $_.exit -eq 0 }).Count)
