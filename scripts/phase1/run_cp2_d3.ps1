# CP2 - D3 Gate Ablation: 3 variants x 3 seeds = 9 runs
# Chay tu thu muc goc cua project:
#   cd Vision_tomato_3gpp_code_fixed\Vision_tomato_3gpp_code_multiseed_25052026
#   .\run_cp2_d3.ps1

$ErrorActionPreference = "Stop"

$PYTHON     = "python"
$ROOT       = "runs\digital_rel19_multiseed"
$SEEDS      = @(2026, 2027, 2028)
$START_TIME = Get-Date

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " CP2 D3 Gate Ablation - RTX 3060 / CUDA" -ForegroundColor Cyan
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

# --- BAT BUOC: D3 (3 variants x 3 seeds) ---
Run-Variant "configs\ablation\D3_C.yaml" "D3_C_tdl_no_gate"
Run-Variant "configs\ablation\D3_D.yaml" "D3_D_tdl_gate_no_csi"
Run-Variant "configs\ablation\D3_E.yaml" "D3_E_tdl_gate_csi"

$total = [math]::Round(((Get-Date) - $START_TIME).TotalMinutes, 1)
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ("CP2 DONE - tong thoi gian: " + $total + " phut") -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Buoc tiep theo - chay CP3 de aggregate ket qua:" -ForegroundColor Yellow
Write-Host "  python scripts\aggregate_multiseed.py --root runs\digital_rel19_multiseed --pair D3_E_tdl_gate_csi:D3_C_tdl_no_gate --pair D3_E_tdl_gate_csi:D3_D_tdl_gate_no_csi" -ForegroundColor White
