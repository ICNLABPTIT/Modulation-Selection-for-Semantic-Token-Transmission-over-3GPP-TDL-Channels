# Paper 2 - Diagnostic Run (CP1 + CP2 + CP3 + CP5)
# 15 variants x 1 seed, chay tuan tu tren 1 GPU
# Uoc tinh: ~15 run x 30 phut = 7-8 gio
#
# Chay tu thu muc goc:
#   .\run_paper2_diagnostic.ps1

$ErrorActionPreference = "Stop"
$PYTHON = "python"
$ROOT   = "runs\paper2"
$SEED   = 2026
$START  = Get-Date

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " PAPER 2 - DIAGNOSTIC FULL RUN (CP1 + CP2 + CP3 + CP5)" -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " 15 variants x 1 seed = 15 runs (~7-8 gio)" -ForegroundColor Cyan
Write-Host " GPU: 1 card, chay noi tiep" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 2 arrays song song: ten variant va duong dan config
$NAMES = @(
    "D6_tdlA_ds30",
    "D6_tdlA_ds100",
    "D6_tdlA_ds300",
    "D6_tdlC_ds30",
    "D6_tdlC_ds100",
    "D6_tdlC_ds300",
    "D7_bpsk_tdlC_ds100",
    "D7_bpsk_tdlC_ds300",
    "D7_16qam_tdlC_ds100",
    "D7_16qam_tdlC_ds300",
    "D6_tdlC_ds100_dop30",
    "D6_tdlC_ds100_dop120",
    "D8_qpsk_tdlC_csi_noisy",
    "D8_qpsk_tdlC_csi_quantized",
    "D8_qpsk_tdlC_csi_outdated"
)

$CONFIGS = @(
    "configs\paper2\D6_tdlA_ds30.yaml",
    "configs\paper2\D6_tdlA_ds100.yaml",
    "configs\paper2\D6_tdlA_ds300.yaml",
    "configs\paper2\D6_tdlC_ds30.yaml",
    "configs\paper2\D6_tdlC_ds100.yaml",
    "configs\paper2\D6_tdlC_ds300.yaml",
    "configs\paper2\D7_bpsk_tdlC_ds100.yaml",
    "configs\paper2\D7_bpsk_tdlC_ds300.yaml",
    "configs\paper2\D7_16qam_tdlC_ds100.yaml",
    "configs\paper2\D7_16qam_tdlC_ds300.yaml",
    "configs\paper2\D6_tdlC_ds100_dop30.yaml",
    "configs\paper2\D6_tdlC_ds100_dop120.yaml",
    "configs\paper2\D8_qpsk_tdlC_csi_noisy.yaml",
    "configs\paper2\D8_qpsk_tdlC_csi_quantized.yaml",
    "configs\paper2\D8_qpsk_tdlC_csi_outdated.yaml"
)

$total_runs = $NAMES.Count
$done_count = 0
$skip_count = 0
$fail_count = 0

for ($i = 0; $i -lt $total_runs; $i++) {
    $Name   = $NAMES[$i]
    $Config = $CONFIGS[$i]
    $RunDir = $ROOT + "\" + $Name + "\seed_" + $SEED
    $done_count++

    Write-Host ""
    Write-Host ("[$done_count/$total_runs] --- " + $Name + " ---") -ForegroundColor Green
    Write-Host ("    config  : " + $Config)
    Write-Host ("    run-dir : " + $RunDir)

    if (-not (Test-Path $Config)) {
        Write-Host ("    SKIP - config not found") -ForegroundColor Yellow
        $skip_count++
        continue
    }

    if (Test-Path ($RunDir + "\snr_sweep.csv")) {
        Write-Host ("    SKIP - da co snr_sweep.csv") -ForegroundColor DarkGray
        $skip_count++
        continue
    }

    Write-Host ("    started : " + (Get-Date -Format 'HH:mm:ss'))
    $t0 = Get-Date

    & $PYTHON "main_tomato.py" --config $Config --seed $SEED --run-dir $RunDir

    if ($LASTEXITCODE -ne 0) {
        Write-Host ("    FAIL exit=" + $LASTEXITCODE) -ForegroundColor Red
        $fail_count++
        continue
    }

    $elapsed = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
    Write-Host ("    done    : " + (Get-Date -Format 'HH:mm:ss') + "  (+" + $elapsed + " min)") -ForegroundColor Green
}

$total_elapsed = [math]::Round(((Get-Date) - $START).TotalMinutes, 1)

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " DIAGNOSTIC DONE" -ForegroundColor Cyan
Write-Host ("  Tong thoi gian : " + $total_elapsed + " phut") -ForegroundColor Cyan
Write-Host ("  " + $total_runs + " total | " + $skip_count + " skipped | " + $fail_count + " failed") -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

if ($fail_count -gt 0) {
    Write-Host ("WARN: " + $fail_count + " run(s) failed") -ForegroundColor Red
}

Write-Host ""
Write-Host "Buoc tiep theo - chay aggregate:" -ForegroundColor Yellow
Write-Host ("python scripts\aggregate_operating_point.py --root runs\paper2 " +
    "--variants D6_tdlA_ds30 D6_tdlA_ds100 D6_tdlA_ds300 D6_tdlC_ds30 D6_tdlC_ds100 D6_tdlC_ds300 " +
    "D6_tdlC_ds100_dop30 D6_tdlC_ds100_dop120 " +
    "D7_bpsk_tdlC_ds100 D7_bpsk_tdlC_ds300 D7_16qam_tdlC_ds100 D7_16qam_tdlC_ds300 " +
    "D8_qpsk_tdlC_csi_noisy D8_qpsk_tdlC_csi_quantized D8_qpsk_tdlC_csi_outdated " +
    "--reference D6_tdlC_ds100") -ForegroundColor White
Write-Host ""
Write-Host "Ket qua Pareto: runs\paper2\_summary\pareto_operating_points.csv" -ForegroundColor White
