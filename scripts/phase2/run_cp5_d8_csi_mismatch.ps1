# CP5 — CSI Mismatch (sau khi co CP4)
# D8: QPSK rho=1; TDL-C ds=100; noisy/quantized/outdated CSI; 1 seed = 3 run
# Kiem tra: gate con gia tri khi CSI khong hoan hao?
# Neu gate sap nhanh -> gating chi la co che phu trong Paper 2.
#
# Chay tu thu muc goc:
#   .\run_cp5_d8_csi_mismatch.ps1

$ErrorActionPreference = "Stop"
$PYTHON    = "python"
$ROOT      = "runs\paper2"
$SEED      = 2026
$START     = Get-Date

Write-Host "============================================" -ForegroundColor Cyan
Write-Host " CP5 D8 CSI Mismatch" -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host " noisy / quantized / outdated CSI; 1 seed = 3 run" -ForegroundColor Cyan
Write-Host " Reference: D6_tdlC_ds100 (perfect CSI, CP1)" -ForegroundColor Cyan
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

Run-Variant "configs\paper2\D8_qpsk_tdlC_csi_noisy.yaml"     "D8_qpsk_tdlC_csi_noisy"
Run-Variant "configs\paper2\D8_qpsk_tdlC_csi_quantized.yaml" "D8_qpsk_tdlC_csi_quantized"
Run-Variant "configs\paper2\D8_qpsk_tdlC_csi_outdated.yaml"  "D8_qpsk_tdlC_csi_outdated"

$total = [math]::Round(((Get-Date) - $START).TotalMinutes, 1)
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ("CP5 DONE - tong: " + $total + " phut") -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Chay aggregate (so voi perfect CSI):" -ForegroundColor Yellow
Write-Host "  python scripts\aggregate_operating_point.py --root runs\paper2 --variants D6_tdlC_ds100 D8_qpsk_tdlC_csi_noisy D8_qpsk_tdlC_csi_quantized D8_qpsk_tdlC_csi_outdated --reference D6_tdlC_ds100" -ForegroundColor White
Write-Host ""
Write-Host "QUYET DINH: Neu gate sap nhanh -> gating la co che phu, khong phai headline." -ForegroundColor Red
