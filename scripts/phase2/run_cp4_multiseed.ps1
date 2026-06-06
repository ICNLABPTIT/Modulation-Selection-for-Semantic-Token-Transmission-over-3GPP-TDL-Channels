# CP4 — Multi-seed Evidence (3 variants x 3 seeds = 9 runs)
# Top 3 QPSK operating points, seeds 2026/2027/2028
# seed_2026 da co san tu CP1 -> auto-skip
# Uoc tinh: 6 run moi x 30 phut = ~3 gio
#
# Chay tu thu muc goc:
#   .\run_cp4_multiseed.ps1

$ErrorActionPreference = "Stop"
$PYTHON = "python"
$ROOT   = "runs\paper2"
$START  = Get-Date

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " CP4 - MULTI-SEED EVIDENCE (3 variants x 3 seeds)" -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " D6_tdlA_ds300 / D6_tdlC_ds100 (ref) / D6_tdlC_ds300" -ForegroundColor Cyan
Write-Host " Seeds: 2026 (skip if done) / 2027 / 2028" -ForegroundColor Cyan
Write-Host " Story: TDL-A diversity gain vs TDL-C delay-spread sensitivity" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$VARIANTS = @(
    "D6_tdlA_ds300",
    "D6_tdlC_ds100",
    "D6_tdlC_ds300"
)
$CONFIGS = @(
    "configs\paper2\D6_tdlA_ds300.yaml",
    "configs\paper2\D6_tdlC_ds100.yaml",
    "configs\paper2\D6_tdlC_ds300.yaml"
)
$SEEDS = @(2026, 2027, 2028)

$total_runs = $VARIANTS.Count * $SEEDS.Count
$done_count = 0
$skip_count = 0
$fail_count = 0

foreach ($seed in $SEEDS) {
    Write-Host ""
    Write-Host ("=== seed=" + $seed + " ==================================================") -ForegroundColor Yellow

    for ($i = 0; $i -lt $VARIANTS.Count; $i++) {
        $Name   = $VARIANTS[$i]
        $Config = $CONFIGS[$i]
        $RunDir = $ROOT + "\" + $Name + "\seed_" + $seed
        $done_count++

        Write-Host ""
        Write-Host ("[$done_count/$total_runs] " + $Name + "  seed=" + $seed) -ForegroundColor Green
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

        & $PYTHON "main_tomato.py" --config $Config --seed $seed --run-dir $RunDir

        if ($LASTEXITCODE -ne 0) {
            Write-Host ("    FAIL exit=" + $LASTEXITCODE) -ForegroundColor Red
            $fail_count++
            continue
        }

        $elapsed = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
        Write-Host ("    done    : " + (Get-Date -Format 'HH:mm:ss') + "  (+" + $elapsed + " min)") -ForegroundColor Green
    }
}

$total_elapsed = [math]::Round(((Get-Date) - $START).TotalMinutes, 1)

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " CP4 DONE" -ForegroundColor Cyan
Write-Host ("  Tong thoi gian : " + $total_elapsed + " phut") -ForegroundColor Cyan
Write-Host ("  " + $total_runs + " total | " + $skip_count + " skipped | " + $fail_count + " failed") -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

if ($fail_count -gt 0) {
    Write-Host ("WARN: " + $fail_count + " run(s) failed") -ForegroundColor Red
}

Write-Host ""
Write-Host "Buoc tiep theo - chay aggregate (3 seeds):" -ForegroundColor Yellow
Write-Host ("python scripts\aggregate_operating_point.py " +
    "--root runs\paper2 " +
    "--variants D6_tdlA_ds300 D6_tdlC_ds100 D6_tdlC_ds300 " +
    "--seeds 2026 2027 2028 " +
    "--reference D6_tdlC_ds100") -ForegroundColor White
Write-Host ""
Write-Host "Ket qua: runs\paper2\_summary\pareto_operating_points.csv" -ForegroundColor White
Write-Host ""
Write-Host "GO/NO-GO OFDM-lite:" -ForegroundColor Yellow
Write-Host "  GO  - ranking thay doi ro rang giua TDL-A va TDL-C (>3% acc diff o 3 seeds)" -ForegroundColor Green
Write-Host "  NOGO- ranking on dinh, khong can mo rong scope" -ForegroundColor Red
