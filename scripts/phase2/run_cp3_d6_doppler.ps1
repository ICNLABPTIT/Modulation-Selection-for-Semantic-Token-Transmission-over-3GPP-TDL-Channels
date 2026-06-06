# CP3 — Doppler Stress Test
# QPSK rho=1; TDL-C; ds=100ns; Doppler=0/30/120Hz; 1 seed = 3 run (dop0 = reuse D6_tdlC_ds100)
# Kiem tra: Doppler lam thay doi operating point nhu the nao?
# Neu trend khong ro: ghi thang la insight yeu, KHONG ep claim mobility robustness.
#
# Chay tu thu muc goc:
#   .\run_cp3_d6_doppler.ps1

$ErrorActionPreference = "Stop"
$PYTHON    = "python"
$ROOT      = "runs\paper2"
$SEED      = 2026
$START     = Get-Date

Write-Host "============================================" -ForegroundColor Cyan
Write-Host " CP3 D6 Doppler Stress" -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host " QPSK rho=1; TDL-C; ds=100; Doppler=0/30/120Hz" -ForegroundColor Cyan
Write-Host " 2 new runs (dop0 = reuse D6_tdlC_ds100)" -ForegroundColor Cyan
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

# Doppler 0Hz = reuse D6_tdlC_ds100 from CP1 (no new run needed)
Write-Host "  NOTE: dop0 = D6_tdlC_ds100 (CP1), skip if already done" -ForegroundColor DarkGray

Run-Variant "configs\paper2\D6_tdlC_ds100_dop30.yaml"  "D6_tdlC_ds100_dop30"
Run-Variant "configs\paper2\D6_tdlC_ds100_dop120.yaml" "D6_tdlC_ds100_dop120"

$total = [math]::Round(((Get-Date) - $START).TotalMinutes, 1)
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ("CP3 DONE - tong: " + $total + " phut") -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Chay aggregate (gom dop0 tu CP1):" -ForegroundColor Yellow
Write-Host "  python scripts\aggregate_operating_point.py --root runs\paper2 --variants D6_tdlC_ds100 D6_tdlC_ds100_dop30 D6_tdlC_ds100_dop120" -ForegroundColor White
Write-Host ""
Write-Host "QUAN TRONG: Neu trend Doppler khong ro -> ghi insight yeu, KHONG claim mobility robustness" -ForegroundColor Red
