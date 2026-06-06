# CP6 - D4 Modulation x Repetition Pareto: 8 variants x 3 seeds = 24 runs
# Reference: D4_qpsk_rho1 = D3_E_tdl_gate_csi (already done, skipped)
#
# Channel symbols per variant (source_bits=192 fixed):
#   BPSK  rho=1: 192 sym  |  QPSK rho=1 (D3_E): 96 sym  |  16QAM rho=1:  48 sym
#   BPSK  rho=2: 384 sym  |  QPSK rho=2:        192 sym  |  16QAM rho=2:  96 sym
#   BPSK  rho=4: 768 sym  |  QPSK rho=4:        384 sym  |  16QAM rho=4: 192 sym
#
# Chay tu thu muc goc:
#   cd Vision_tomato_3gpp_code_fixed\Vision_tomato_3gpp_code_multiseed_25052026
#   .\run_cp6_d4.ps1
#
# Sau khi xong, chay aggregate:
#   python scripts\aggregate_multiseed.py --root runs\digital_rel19_multiseed `
#     --pair D4_qpsk_rho2:D3_E_tdl_gate_csi `
#     --pair D4_qpsk_rho4:D3_E_tdl_gate_csi `
#     --pair D4_bpsk_rho1:D3_E_tdl_gate_csi `
#     --pair D3_E_tdl_gate_csi:D4_16qam_rho1 `
#     --pair D4_16qam_rho2:D3_E_tdl_gate_csi `
#     --pair D4_bpsk_rho2:D4_qpsk_rho2 `
#     --pair D4_qpsk_rho4:D4_16qam_rho4

$ErrorActionPreference = "Stop"

$PYTHON     = "python"
$ROOT       = "runs\digital_rel19_multiseed"
$SEEDS      = @(2026, 2027, 2028)
$START_TIME = Get-Date

Write-Host "============================================" -ForegroundColor Cyan
Write-Host " CP6 D4 Modulation x Repetition - RTX 3060" -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))  -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host " 8 variants x 3 seeds = 24 runs"            -ForegroundColor Cyan
Write-Host " D4_qpsk_rho1 skipped (= D3_E reference)"   -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

function Run-Variant {
    param(
        [string]$Config,
        [string]$Name
    )
    if (-not (Test-Path $Config)) {
        Write-Host ("SKIP - Missing config: " + $Config) -ForegroundColor Yellow
        return
    }
    foreach ($Seed in $SEEDS) {
        $RunDir = $ROOT + "\" + $Name + "\seed_" + $Seed
        Write-Host ""
        Write-Host ("--- " + $Name + " | seed=" + $Seed + " ---") -ForegroundColor Green
        Write-Host ("    run-dir : " + $RunDir)
        Write-Host ("    started : " + (Get-Date -Format 'HH:mm:ss'))
        $t0 = Get-Date

        $pyArgs = @(
            "main_tomato.py",
            "--config", $Config,
            "--seed",   $Seed,
            "--run-dir", $RunDir
        )
        & $PYTHON $pyArgs

        if ($LASTEXITCODE -ne 0) {
            Write-Host ("FAIL - " + $Name + " seed=" + $Seed + " exit=" + $LASTEXITCODE) -ForegroundColor Red
            exit $LASTEXITCODE
        }
        $elapsed = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
        Write-Host ("    done    : " + (Get-Date -Format 'HH:mm:ss') + "  (+" + $elapsed + " min)") -ForegroundColor Green
    }
}

# --- BPSK variants (1 bit/sym, most robust) ---
Run-Variant "configs\ablation\D4_bpsk_rho1.yaml" "D4_bpsk_rho1"   # 192 sym
Run-Variant "configs\ablation\D4_bpsk_rho2.yaml" "D4_bpsk_rho2"   # 384 sym
Run-Variant "configs\ablation\D4_bpsk_rho4.yaml" "D4_bpsk_rho4"   # 768 sym

# --- QPSK variants (2 bit/sym, reference rho=1 = D3_E, skipped) ---
Run-Variant "configs\ablation\D4_qpsk_rho2.yaml" "D4_qpsk_rho2"   # 192 sym
Run-Variant "configs\ablation\D4_qpsk_rho4.yaml" "D4_qpsk_rho4"   # 384 sym

# --- 16QAM variants (4 bit/sym, least robust, most bandwidth-efficient) ---
Run-Variant "configs\ablation\D4_16qam_rho1.yaml" "D4_16qam_rho1" #  48 sym
Run-Variant "configs\ablation\D4_16qam_rho2.yaml" "D4_16qam_rho2" #  96 sym
Run-Variant "configs\ablation\D4_16qam_rho4.yaml" "D4_16qam_rho4" # 192 sym

$total = [math]::Round(((Get-Date) - $START_TIME).TotalMinutes, 1)
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ("CP6 DONE - tong: " + $total + " phut") -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Chay aggregate (D3_E = QPSK rho=1 reference):" -ForegroundColor Yellow
Write-Host "  python scripts\aggregate_multiseed.py --root runs\digital_rel19_multiseed --pair D4_qpsk_rho2:D3_E_tdl_gate_csi --pair D4_qpsk_rho4:D3_E_tdl_gate_csi --pair D4_bpsk_rho1:D3_E_tdl_gate_csi --pair D3_E_tdl_gate_csi:D4_16qam_rho1 --pair D4_16qam_rho2:D3_E_tdl_gate_csi --pair D4_bpsk_rho2:D4_qpsk_rho2 --pair D4_qpsk_rho4:D4_16qam_rho4" -ForegroundColor White
Write-Host ""
Write-Host "Ket qua Pareto o: runs\digital_rel19_multiseed\_summary\" -ForegroundColor White
