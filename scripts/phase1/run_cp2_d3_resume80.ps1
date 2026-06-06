# CP2 resume - D3 Gate Ablation epochs 41->80 (resume from last.pt)
# Tat ca 3 variants x 3 seeds = 9 runs, tiep tuc tu epoch 40
# Chay tu thu muc goc:
#   cd Vision_tomato_3gpp_code_fixed\Vision_tomato_3gpp_code_multiseed_25052026
#   .\run_cp2_d3_resume80.ps1
#
# Sau khi xong, chay lai CP3:
#   python scripts\aggregate_multiseed.py --root runs\digital_rel19_multiseed --pair D3_E_tdl_gate_csi:D3_C_tdl_no_gate --pair D3_E_tdl_gate_csi:D3_D_tdl_gate_no_csi --pair D3_D_tdl_gate_no_csi:D3_C_tdl_no_gate

$ErrorActionPreference = "Stop"

$PYTHON     = "python"
$ROOT       = "runs\digital_rel19_multiseed"
$SEEDS      = @(2026, 2027, 2028)
$START_TIME = Get-Date

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " CP2 Resume ep41->80 - RTX 3060 / CUDA" -ForegroundColor Cyan
Write-Host (" " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

function Run-Variant-Resume {
    param(
        [string]$Config,
        [string]$Name
    )
    if (-not (Test-Path $Config)) {
        Write-Host ("SKIP - Missing config: " + $Config) -ForegroundColor Yellow
        return
    }
    foreach ($Seed in $SEEDS) {
        $RunDir  = $ROOT + "\" + $Name + "\seed_" + $Seed
        $LastPt  = $RunDir + "\last.pt"

        if (-not (Test-Path $LastPt)) {
            Write-Host ("SKIP - No checkpoint: " + $LastPt) -ForegroundColor Yellow
            continue
        }

        Write-Host ""
        Write-Host ("--- " + $Name + " | seed=" + $Seed + " | resume from last.pt ---") -ForegroundColor Green
        Write-Host ("    run-dir : " + $RunDir)
        Write-Host ("    started : " + (Get-Date -Format 'HH:mm:ss'))
        $t0 = Get-Date

        $pyArgs = @(
            "main_tomato.py",
            "--config",     $Config,
            "--seed",       $Seed,
            "--run-dir",    $RunDir,
            "--checkpoint", $LastPt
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

Run-Variant-Resume "configs\ablation\D3_C.yaml" "D3_C_tdl_no_gate"
Run-Variant-Resume "configs\ablation\D3_D.yaml" "D3_D_tdl_gate_no_csi"
Run-Variant-Resume "configs\ablation\D3_E.yaml" "D3_E_tdl_gate_csi"

$total = [math]::Round(((Get-Date) - $START_TIME).TotalMinutes, 1)
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ("CP2 RESUME DONE - tong: " + $total + " phut") -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Chay CP3 lai de cap nhat aggregate:" -ForegroundColor Yellow
Write-Host "  python scripts\aggregate_multiseed.py --root runs\digital_rel19_multiseed --pair D3_E_tdl_gate_csi:D3_C_tdl_no_gate --pair D3_E_tdl_gate_csi:D3_D_tdl_gate_no_csi --pair D3_D_tdl_gate_no_csi:D3_C_tdl_no_gate" -ForegroundColor White
