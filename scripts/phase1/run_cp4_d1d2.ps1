# CP4 - D1 AWGN + D2 TDL-C baseline: 2 variants x 3 seeds = 6 runs
# D1: AWGN channel (lower bound / simple baseline)
# D2: TDL-C gate+CSI (same config as D3_E — confirms reproducibility)
# Chay tu thu muc goc:
#   cd Vision_tomato_3gpp_code_fixed\Vision_tomato_3gpp_code_multiseed_25052026
#   .\run_cp4_d1d2.ps1
#
# Sau khi xong, chay CP3 lai de them D1/D2 vao aggregate:
#   python scripts\aggregate_multiseed.py --root runs\digital_rel19_multiseed --pair D2_tdl_relC:D1_awgn --pair D3_E_tdl_gate_csi:D1_awgn

$ErrorActionPreference = "Stop"

$PYTHON     = "python"
$ROOT       = "runs\digital_rel19_multiseed"
$SEEDS      = @(2026, 2027, 2028)
$START_TIME = Get-Date

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " CP4 D1+D2 Baseline - RTX 3060 / CUDA"  -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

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

# D1: AWGN baseline
Run-Variant "configs\ablation\D1_awgn.yaml" "D1_awgn"

# D2: TDL-C full system (gate + CSI) — same config as D3_E
Run-Variant "configs\ablation\D2_tdl_relC.yaml" "D2_tdl_relC"

$total = [math]::Round(((Get-Date) - $START_TIME).TotalMinutes, 1)
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ("CP4 DONE - tong: " + $total + " phut") -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Chay CP3 lai de aggregate D1+D2 cung D3:" -ForegroundColor Yellow
Write-Host "  python scripts\aggregate_multiseed.py --root runs\digital_rel19_multiseed --pair D2_tdl_relC:D1_awgn --pair D3_E_tdl_gate_csi:D1_awgn --pair D3_E_tdl_gate_csi:D3_C_tdl_no_gate --pair D3_E_tdl_gate_csi:D3_D_tdl_gate_no_csi --pair D3_D_tdl_gate_no_csi:D3_C_tdl_no_gate" -ForegroundColor White
