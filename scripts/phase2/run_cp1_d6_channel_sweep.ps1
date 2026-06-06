# CP1 — Channel Selectivity Sweep
# D6: TDL-A/C x delay_spread=30/100/300ns; QPSK rho=1; 1 seed = 6 run
# Kiem tra: ranking operating point thay doi gi khi profile va delay spread thay doi?
#
# Chay tu thu muc goc:
#   .\run_cp1_d6_channel_sweep.ps1
#
# Sau khi xong, chay aggregate:
#   python scripts\aggregate_operating_point.py `
#     --root runs\paper2 `
#     --variants D6_tdlA_ds30 D6_tdlA_ds100 D6_tdlA_ds300 `
#               D6_tdlC_ds30 D6_tdlC_ds100 D6_tdlC_ds300 `
#     --reference D6_tdlC_ds100

$ErrorActionPreference = "Stop"
$PYTHON    = "python"
$ROOT      = "runs\paper2"
$SEED      = 2026
$START     = Get-Date

Write-Host "============================================" -ForegroundColor Cyan
Write-Host " CP1 D6 Channel Selectivity Sweep" -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host " 6 variants x 1 seed = 6 runs" -ForegroundColor Cyan
Write-Host " TDL-A/C x ds=30/100/300ns, QPSK rho=1" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

function Run-Variant {
    param([string]$Config, [string]$Name)
    if (-not (Test-Path $Config)) {
        Write-Host ("SKIP - Missing config: " + $Config) -ForegroundColor Yellow
        return
    }
    $RunDir = $ROOT + "\" + $Name + "\seed_" + $SEED
    Write-Host ""
    Write-Host ("--- " + $Name + " | seed=" + $SEED + " ---") -ForegroundColor Green
    Write-Host ("    run-dir : " + $RunDir)
    Write-Host ("    started : " + (Get-Date -Format 'HH:mm:ss'))
    $t0 = Get-Date
    & $PYTHON "main_tomato.py" --config $Config --seed $SEED --run-dir $RunDir
    if ($LASTEXITCODE -ne 0) {
        Write-Host ("FAIL - " + $Name + " exit=" + $LASTEXITCODE) -ForegroundColor Red
        exit $LASTEXITCODE
    }
    $elapsed = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
    Write-Host ("    done    : " + (Get-Date -Format 'HH:mm:ss') + "  (+" + $elapsed + " min)") -ForegroundColor Green
}

# TDL-A profile (flat fading — less frequency selective)
Run-Variant "configs\paper2\D6_tdlA_ds30.yaml"   "D6_tdlA_ds30"
Run-Variant "configs\paper2\D6_tdlA_ds100.yaml"  "D6_tdlA_ds100"
Run-Variant "configs\paper2\D6_tdlA_ds300.yaml"  "D6_tdlA_ds300"

# TDL-C profile (frequency selective — closer to urban NLOS)
Run-Variant "configs\paper2\D6_tdlC_ds30.yaml"   "D6_tdlC_ds30"
Run-Variant "configs\paper2\D6_tdlC_ds100.yaml"  "D6_tdlC_ds100"   # REFERENCE
Run-Variant "configs\paper2\D6_tdlC_ds300.yaml"  "D6_tdlC_ds300"

$total = [math]::Round(((Get-Date) - $START).TotalMinutes, 1)
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ("CP1 DONE - tong: " + $total + " phut") -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Chay aggregate:" -ForegroundColor Yellow
Write-Host "  python scripts\aggregate_operating_point.py --root runs\paper2 --variants D6_tdlA_ds30 D6_tdlA_ds100 D6_tdlA_ds300 D6_tdlC_ds30 D6_tdlC_ds100 D6_tdlC_ds300 --reference D6_tdlC_ds100" -ForegroundColor White
