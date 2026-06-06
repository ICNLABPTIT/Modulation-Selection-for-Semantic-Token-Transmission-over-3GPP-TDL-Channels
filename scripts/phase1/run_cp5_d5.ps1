# CP5 - D5 Codebook size ablation: M in {64, 128, 512} x 3 seeds = 9 runs
# M=256 reference = D1_awgn (same config), so skip to avoid redundant training
# Budget bits: M64=144, M128=168, M256=192(D1), M512=216
# Channel: AWGN (isolates codebook effect from fading)
#
# Chay tu thu muc goc:
#   cd Vision_tomato_3gpp_code_fixed\Vision_tomato_3gpp_code_multiseed_25052026
#   .\run_cp5_d5.ps1
#
# Sau khi xong, chay aggregate:
#   python scripts\aggregate_multiseed.py --root runs\digital_rel19_multiseed --pair D5_M512:D1_awgn --pair D1_awgn:D5_M128 --pair D5_M128:D5_M64

$ErrorActionPreference = "Stop"

$PYTHON     = "python"
$ROOT       = "runs\digital_rel19_multiseed"
$SEEDS      = @(2026, 2027, 2028)
$START_TIME = Get-Date

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " CP5 D5 Codebook Ablation - RTX 3060"   -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " Variants: M64, M128, M512 (M256=D1_awgn, skipped)" -ForegroundColor Cyan
Write-Host " Seeds: 2026, 2027, 2028" -ForegroundColor Cyan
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

# D5_M64: num_codes=64, b=6 bits/token, budget_bits=144
Run-Variant "configs\ablation\D5_M64.yaml" "D5_M64"

# D5_M128: num_codes=128, b=7 bits/token, budget_bits=168
Run-Variant "configs\ablation\D5_M128.yaml" "D5_M128"

# D5_M512: num_codes=512, b=9 bits/token, budget_bits=216
Run-Variant "configs\ablation\D5_M512.yaml" "D5_M512"

$total = [math]::Round(((Get-Date) - $START_TIME).TotalMinutes, 1)
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ("CP5 DONE - tong: " + $total + " phut") -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Chay aggregate (M256 reference = D1_awgn):" -ForegroundColor Yellow
Write-Host "  python scripts\aggregate_multiseed.py --root runs\digital_rel19_multiseed --pair D5_M512:D1_awgn --pair D1_awgn:D5_M128 --pair D5_M128:D5_M64" -ForegroundColor White
Write-Host ""
Write-Host "Ket qua o: runs\digital_rel19_multiseed\_summary\" -ForegroundColor White
