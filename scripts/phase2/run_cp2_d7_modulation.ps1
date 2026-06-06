# CP2 — Modulation Sensitivity
# D7: BPSK/QPSK/16QAM x TDL-C x ds=100/300ns; rho=1; 1 seed = 6 run (QPSK = reuse D6)
# Kiem tra: frontier modulation co doi khi channel kho hon (ds lon hon)?
#
# Chay tu thu muc goc:
#   .\run_cp2_d7_modulation.ps1
#
# Sau khi xong, chay aggregate (gom ca D6 reference):
#   python scripts\aggregate_operating_point.py `
#     --root runs\paper2 `
#     --variants D7_bpsk_tdlC_ds100 D7_bpsk_tdlC_ds300 `
#               D6_tdlC_ds100 D6_tdlC_ds300 `
#               D7_16qam_tdlC_ds100 D7_16qam_tdlC_ds300 `
#     --reference D6_tdlC_ds100

$ErrorActionPreference = "Stop"
$PYTHON    = "python"
$ROOT      = "runs\paper2"
$SEED      = 2026
$START     = Get-Date

Write-Host "============================================" -ForegroundColor Cyan
Write-Host " CP2 D7 Modulation Sensitivity" -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host " BPSK + 16QAM x TDL-C x ds=100/300ns" -ForegroundColor Cyan
Write-Host " (QPSK = D6_tdlC_ds100/300, da co san)" -ForegroundColor Cyan
Write-Host " 4 new runs (+ 2 reused from CP1)" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

function Run-Variant {
    param([string]$Config, [string]$Name)
    if (-not (Test-Path $Config)) {
        Write-Host ("SKIP - Missing config: " + $Config) -ForegroundColor Yellow
        return
    }
    $RunDir = $ROOT + "\" + $Name + "\seed_" + $SEED
    if (Test-Path ($RunDir + "\snr_sweep.csv")) {
        Write-Host ("SKIP (already done): " + $Name) -ForegroundColor DarkGray
        return
    }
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

# BPSK — robust, 1 bit/sym, N_sym=192
Run-Variant "configs\paper2\D7_bpsk_tdlC_ds100.yaml" "D7_bpsk_tdlC_ds100"
Run-Variant "configs\paper2\D7_bpsk_tdlC_ds300.yaml" "D7_bpsk_tdlC_ds300"

# 16QAM — bandwidth-efficient, 4 bit/sym, N_sym=48
Run-Variant "configs\paper2\D7_16qam_tdlC_ds100.yaml" "D7_16qam_tdlC_ds100"
Run-Variant "configs\paper2\D7_16qam_tdlC_ds300.yaml" "D7_16qam_tdlC_ds300"

# Note: QPSK rho=1 reuses D6_tdlC_ds100 and D6_tdlC_ds300 from CP1

$total = [math]::Round(((Get-Date) - $START).TotalMinutes, 1)
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ("CP2 DONE - tong: " + $total + " phut") -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Chay aggregate (gom ca QPSK reference tu CP1):" -ForegroundColor Yellow
Write-Host "  python scripts\aggregate_operating_point.py --root runs\paper2 --variants D7_bpsk_tdlC_ds100 D7_bpsk_tdlC_ds300 D6_tdlC_ds100 D6_tdlC_ds300 D7_16qam_tdlC_ds100 D7_16qam_tdlC_ds300 --reference D6_tdlC_ds100" -ForegroundColor White
