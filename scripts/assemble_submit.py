#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble submit_results/ folder for advisor submission.

Structure:
  submit_results/
    README_submit.txt
    Phase2_Plan_Results.pdf          <- copy of log/Vision_tomato...pdf
    figures/
      fig_r1_gate_ablation.png
      fig_r2_paired_gain.png
      fig_r3_baseline.png
      fig_r4_codebook.png
      fig_r5_pareto.png
    tables/
      T1_main_results_D1_D2_D3E.csv
      T2_gate_ablation_D3.csv
      T3_paired_gain_D3E_minus_D3D.csv
      T4_codebook_D5.csv
      T5_modulation_pareto_D4.csv
    key_results_summary.txt

Usage (from project root):
    python scripts/assemble_submit.py
"""

import os, shutil, csv
from pathlib import Path
from datetime import datetime

# ── paths ─────────────────────────────────────────────────────────────────────
ROOT   = Path(__file__).parent.parent
SUMDIR = ROOT / "runs" / "digital_rel19_multiseed" / "_summary"
LOGDIR = ROOT / "log"
FIGDIR = LOGDIR / "figures"
OUT    = ROOT / "submit_results"

SNR_GRID = [-5.0, 0.0, 5.0, 10.0, 15.0, 20.0]


# ── helpers ───────────────────────────────────────────────────────────────────
def load_mean_std(variant):
    path = SUMDIR / f"{variant}_mean_std.csv"
    rows = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            snr = float(row["snr_db"])
            rows[snr] = row
    return rows


def load_paired(a, b):
    path = SUMDIR / f"paired_{a}_minus_{b}.csv"
    rows = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[(row["metric"], float(row["snr_db"]))] = row
    return rows


def fmt(mean, std, dec=3):
    return f"{float(mean):.{dec}f} ± {float(std):.{dec}f}"


def write_csv(path, headers, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)
    print(f"  [TABLE] {path.name}")


# ── Table 1: Main results D1 / D2 / D3_E ─────────────────────────────────────
def make_t1():
    variants = [
        ("D1_awgn",           "D1 AWGN"),
        ("D2_tdl_relC",       "D2 TDL-C"),
        ("D3_E_tdl_gate_csi", "D3_E TDL-C+Gate+CSI"),
    ]
    headers = ["Variant", "SNR_dB",
               "Accuracy_mean", "Accuracy_std",
               "MacroF1_mean",  "MacroF1_std",
               "BER_mean",      "BER_std",
               "IER_mean",      "IER_std"]
    rows = []
    for vkey, vlabel in variants:
        d = load_mean_std(vkey)
        for snr in SNR_GRID:
            r = d[snr]
            rows.append([
                vlabel, int(snr),
                f"{float(r['accuracy_mean']):.4f}", f"{float(r['accuracy_std']):.4f}",
                f"{float(r['macro_f1_mean']):.4f}", f"{float(r['macro_f1_std']):.4f}",
                f"{float(r['ber_mean']):.5f}",      f"{float(r['ber_std']):.5f}",
                f"{float(r['ier_mean']):.5f}",      f"{float(r['ier_std']):.5f}",
            ])
    write_csv(OUT / "tables" / "T1_main_results_D1_D2_D3E.csv", headers, rows)


# ── Table 2: Full gate ablation D3_C / D3_D / D3_E ───────────────────────────
def make_t2():
    variants = [
        ("D3_C_tdl_no_gate",     "D3_C No-gate"),
        ("D3_D_tdl_gate_no_csi", "D3_D Gate-no-CSI"),
        ("D3_E_tdl_gate_csi",    "D3_E Gate+CSI"),
    ]
    headers = ["Variant", "SNR_dB",
               "Accuracy_mean", "Accuracy_std",
               "MacroF1_mean",  "MacroF1_std"]
    rows = []
    for vkey, vlabel in variants:
        d = load_mean_std(vkey)
        for snr in SNR_GRID:
            r = d[snr]
            rows.append([
                vlabel, int(snr),
                f"{float(r['accuracy_mean']):.4f}", f"{float(r['accuracy_std']):.4f}",
                f"{float(r['macro_f1_mean']):.4f}", f"{float(r['macro_f1_std']):.4f}",
            ])
    write_csv(OUT / "tables" / "T2_gate_ablation_D3.csv", headers, rows)


# ── Table 3: Paired gain D3_E − D3_D ─────────────────────────────────────────
def make_t3():
    data = load_paired("D3_E_tdl_gate_csi", "D3_D_tdl_gate_no_csi")
    headers = ["Metric", "SNR_dB",
               "Gain_mean", "Gain_std", "Gain_min", "Gain_max", "All_positive"]
    rows = []
    for metric in ["accuracy", "macro_f1", "ber", "ier"]:
        for snr in SNR_GRID:
            r = data[(metric, snr)]
            rows.append([
                metric, int(snr),
                f"{float(r['gain_mean']):.5f}",
                f"{float(r['gain_std']):.5f}",
                f"{float(r['gain_min']):.5f}",
                f"{float(r['gain_max']):.5f}",
                r["all_positive"],
            ])
    write_csv(OUT / "tables" / "T3_paired_gain_D3E_minus_D3D.csv", headers, rows)


# ── Table 4: Codebook D5 M∈{64,128,256,512} ──────────────────────────────────
def make_t4():
    codebook = {64: "D5_M64", 128: "D5_M128", 256: "D1_awgn", 512: "D5_M512"}
    b_src    = {64: 144, 128: 168, 256: 192, 512: 216}
    headers = ["M", "B_src_bits", "SNR_dB",
               "Accuracy_mean", "Accuracy_std",
               "MacroF1_mean",  "MacroF1_std"]
    rows = []
    for M in [64, 128, 256, 512]:
        d = load_mean_std(codebook[M])
        for snr in SNR_GRID:
            r = d[snr]
            rows.append([
                M, b_src[M], int(snr),
                f"{float(r['accuracy_mean']):.4f}", f"{float(r['accuracy_std']):.4f}",
                f"{float(r['macro_f1_mean']):.4f}", f"{float(r['macro_f1_std']):.4f}",
            ])
    write_csv(OUT / "tables" / "T4_codebook_D5.csv", headers, rows)


# ── Table 5: D4 Modulation Pareto ─────────────────────────────────────────────
def make_t5():
    pareto = [
        ("D4_16qam_rho1",     "16QAM", 1, 4,  48),
        ("D3_E_tdl_gate_csi", "QPSK",  1, 2,  96),   # reference
        ("D4_16qam_rho2",     "16QAM", 2, 4,  96),
        ("D4_bpsk_rho1",      "BPSK",  1, 1, 192),
        ("D4_qpsk_rho2",      "QPSK",  2, 2, 192),
        ("D4_16qam_rho4",     "16QAM", 4, 4, 192),
        ("D4_bpsk_rho2",      "BPSK",  2, 1, 384),
        ("D4_qpsk_rho4",      "QPSK",  4, 2, 384),
        ("D4_bpsk_rho4",      "BPSK",  4, 1, 768),
    ]
    headers = ["Variant", "Modulation", "Rho", "bits_per_sym", "N_sym", "SNR_dB",
               "Accuracy_mean", "Accuracy_std",
               "MacroF1_mean",  "MacroF1_std",
               "Source_bits", "Coded_bits"]
    rows = []
    for vkey, mod, rho, bps, nsym in pareto:
        d      = load_mean_std(vkey)
        b_src  = 192          # fixed source bits
        b_code = nsym * bps   # coded bits = N_sym * bits/sym
        label  = vkey if vkey != "D3_E_tdl_gate_csi" else "D3_E (ref QPSK rho=1)"
        for snr in SNR_GRID:
            r = d[snr]
            rows.append([
                label, mod, rho, bps, nsym, int(snr),
                f"{float(r['accuracy_mean']):.4f}", f"{float(r['accuracy_std']):.4f}",
                f"{float(r['macro_f1_mean']):.4f}", f"{float(r['macro_f1_std']):.4f}",
                b_src, b_code,
            ])
    write_csv(OUT / "tables" / "T5_modulation_pareto_D4.csv", headers, rows)


# ── Key results summary text ──────────────────────────────────────────────────
def make_summary():
    d1  = load_mean_std("D1_awgn")
    d2  = load_mean_std("D2_tdl_relC")
    d3e = load_mean_std("D3_E_tdl_gate_csi")
    d3d = load_mean_std("D3_D_tdl_gate_no_csi")
    d3c = load_mean_std("D3_C_tdl_no_gate")
    paired_ed = load_paired("D3_E_tdl_gate_csi", "D3_D_tdl_gate_no_csi")
    m64  = load_mean_std("D5_M64")
    m128 = load_mean_std("D5_M128")
    m512 = load_mean_std("D5_M512")
    d4_16q1 = load_mean_std("D4_16qam_rho1")

    lines = []
    A = lines.append

    A("=" * 70)
    A("KEY RESULTS SUMMARY — Phase 2 Multi-seed Reproduction")
    A(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    A("Seeds: 2026, 2027, 2028  |  All variants: 80 epochs  |  S=3")
    A("=" * 70)
    A("")

    A("─" * 70)
    A("1. MAIN TABLE: Accuracy and Macro-F1 at SNR=5 and SNR=10 dB")
    A("─" * 70)
    for label, d in [("D1 AWGN", d1), ("D2 TDL-C", d2), ("D3_E TDL+Gate+CSI", d3e)]:
        A(f"  {label}:")
        A(f"    SNR= 5 dB: Acc={fmt(d[5.0]['accuracy_mean'], d[5.0]['accuracy_std'])}"
          f"  F1={fmt(d[5.0]['macro_f1_mean'], d[5.0]['macro_f1_std'])}")
        A(f"    SNR=10 dB: Acc={fmt(d[10.0]['accuracy_mean'], d[10.0]['accuracy_std'])}"
          f"  F1={fmt(d[10.0]['macro_f1_mean'], d[10.0]['macro_f1_std'])}")
    A("")

    A("─" * 70)
    A("2. GATE ABLATION: Accuracy at SNR=5 and SNR=10 dB")
    A("─" * 70)
    for label, d in [("D3_C No-gate", d3c), ("D3_D Gate (no CSI)", d3d), ("D3_E Gate+CSI", d3e)]:
        A(f"  {label}:")
        A(f"    SNR= 5 dB: Acc={fmt(d[5.0]['accuracy_mean'], d[5.0]['accuracy_std'])}")
        A(f"    SNR=10 dB: Acc={fmt(d[10.0]['accuracy_mean'], d[10.0]['accuracy_std'])}")
    A("")

    A("─" * 70)
    A("3. PAIRED GAIN D3_E - D3_D (CSI gate contribution)")
    A("─" * 70)
    A("  Metric: Accuracy")
    for snr in SNR_GRID:
        r = paired_ed[("accuracy", snr)]
        ap = "all_pos=TRUE " if r["all_positive"].strip().lower() == "true" else "all_pos=false"
        A(f"    SNR={int(snr):3d} dB: gain={float(r['gain_mean']):+.4f} ± {float(r['gain_std']):.4f}  [{ap}]")
    A("  CLAIM: MODERATE — gain_mean>0 at SNR=5 but all_positive=False overall")
    A("  Manuscript: 'CSI-aware gating improves accuracy on average across three")
    A("    seeds, with seed-dependent variation at some SNR points.'")
    A("")

    A("─" * 70)
    A("4. CODEBOOK ABLATION D5: F1 at SNR=10 dB  (AWGN channel, K=24)")
    A("─" * 70)
    A(f"  M= 64  B_src=144b: Acc={fmt(m64[10.0]['accuracy_mean'],  m64[10.0]['accuracy_std'])}"
      f"  F1={fmt(m64[10.0]['macro_f1_mean'],  m64[10.0]['macro_f1_std'])}")
    A(f"  M=128  B_src=168b: Acc={fmt(m128[10.0]['accuracy_mean'], m128[10.0]['accuracy_std'])}"
      f"  F1={fmt(m128[10.0]['macro_f1_mean'], m128[10.0]['macro_f1_std'])}")
    A(f"  M=256  B_src=192b: Acc={fmt(d1[10.0]['accuracy_mean'],   d1[10.0]['accuracy_std'])}"
      f"  F1={fmt(d1[10.0]['macro_f1_mean'],   d1[10.0]['macro_f1_std'])}  [D1_awgn ref]")
    A(f"  M=512  B_src=216b: Acc={fmt(m512[10.0]['accuracy_mean'], m512[10.0]['accuracy_std'])}"
      f"  F1={fmt(m512[10.0]['macro_f1_mean'], m512[10.0]['macro_f1_std'])}")
    A("  FINDING: Non-monotonic. M512 highest F1 mean but std=0.051 (unstable).")
    A("    M256 most stable (std=0.004). Claim: 'non-monotonic behavior'.")
    A("")

    A("─" * 70)
    A("5. MODULATION PARETO D4: N_sym vs Accuracy at SNR=5 and SNR=10")
    A("─" * 70)
    pareto_rows = [
        ("D4_16qam_rho1",     "16QAM ρ=1",  48,  load_mean_std("D4_16qam_rho1")),
        ("D3_E_tdl_gate_csi", "QPSK  ρ=1",  96,  d3e),
        ("D4_16qam_rho2",     "16QAM ρ=2",  96,  load_mean_std("D4_16qam_rho2")),
        ("D4_bpsk_rho1",      "BPSK  ρ=1", 192,  load_mean_std("D4_bpsk_rho1")),
        ("D4_qpsk_rho2",      "QPSK  ρ=2", 192,  load_mean_std("D4_qpsk_rho2")),
        ("D4_bpsk_rho2",      "BPSK  ρ=2", 384,  load_mean_std("D4_bpsk_rho2")),
        ("D4_qpsk_rho4",      "QPSK  ρ=4", 384,  load_mean_std("D4_qpsk_rho4")),
        ("D4_bpsk_rho4",      "BPSK  ρ=4", 768,  load_mean_std("D4_bpsk_rho4")),
    ]
    A(f"  {'Variant':<14} {'N_sym':>6}  {'Acc@SNR5':>16}  {'Acc@SNR10':>16}")
    A("  " + "-" * 58)
    for vkey, label, nsym, d in pareto_rows:
        mark = " <-- Pareto ref" if "D3_E" in vkey else ""
        A(f"  {label:<14} {nsym:>6}  {fmt(d[5.0]['accuracy_mean'],d[5.0]['accuracy_std']):>16}"
          f"  {fmt(d[10.0]['accuracy_mean'],d[10.0]['accuracy_std']):>16}{mark}")
    A("")
    A("  STRONG claim: D3_E (QPSK ρ=1, 96 sym) > D4_16qam_rho1 at ALL SNR.")
    A("  PARETO: QPSK ρ=1 is efficient frontier — best Acc/N_sym ratio.")
    A("")

    A("─" * 70)
    A("6. CHECKLIST STATUS")
    A("─" * 70)
    checklist = [
        ("DONE", "Mỗi run có resolved_config.yaml; seed khớp tên thư mục"),
        ("DONE", "Mỗi cấu hình có đủ seed 2026, 2027, 2028"),
        ("DONE", "Không thay đổi train/val/test split giữa các seed"),
        ("DONE", "D3_C, D3_D, D3_E chạy xong, có snr_sweep.csv"),
        ("DONE", "aggregate_multiseed.py tạo all_variants_mean_std.csv"),
        ("DONE", "Paired gain D3_E − D3_D kiểm tra theo từng SNR"),
        ("TODO", "Cập nhật số trong manuscript sang mean±std [VIẾT PAPER]"),
        ("DONE", "D5 chạy đủ seed (M64/128/512 × 3; M256=D1_awgn)"),
        ("DONE", "D4 chạy đủ seed (8 variants × 3 seeds = 24 runs)"),
        ("TODO", "Thêm Limitation về compact TDL single-stream [VIẾT PAPER]"),
    ]
    for status, item in checklist:
        mark = "[✓]" if status == "DONE" else "[!]"
        A(f"  {mark} {item}")
    A("")
    n_done = sum(1 for s, _ in checklist if s == "DONE")
    A(f"  {n_done}/10 DONE  |  2/10 cần viết manuscript (không cần thêm thí nghiệm)")
    A("")

    A("=" * 70)
    A("FILE LIST IN THIS FOLDER")
    A("=" * 70)
    A("  Phase2_Plan_Results.pdf     — kế hoạch + kết quả 27 trang (all CPs)")
    A("  figures/fig_r1_*.png        — D3 gate ablation accuracy ± std vs SNR")
    A("  figures/fig_r2_*.png        — paired gain D3_E-D3_D vs SNR")
    A("  figures/fig_r3_*.png        — baseline D1/D2/D3_E so sánh")
    A("  figures/fig_r4_*.png        — D5 codebook ablation bar chart")
    A("  figures/fig_r5_*.png        — D4 Pareto scatter N_sym vs Accuracy")
    A("  tables/T1_main_results_*    — D1+D2+D3_E accuracy/F1/BER/IER × SNR")
    A("  tables/T2_gate_ablation_*   — D3_C/D/E accuracy/F1 × SNR")
    A("  tables/T3_paired_gain_*     — gain D3_E-D3_D per metric per SNR")
    A("  tables/T4_codebook_D5_*     — D5 M∈{64,128,256,512} accuracy/F1 × SNR")
    A("  tables/T5_modulation_D4_*   — D4 Pareto: N_sym, acc, F1, bits")
    A("  key_results_summary.txt     — file này")
    A("")
    A("Nguồn dữ liệu: runs/digital_rel19_multiseed/_summary/")
    A("Script gen figures: scripts/gen_figures_report.py")
    A("Script assemble:    scripts/assemble_submit.py")

    out_path = OUT / "key_results_summary.txt"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"  [SUMMARY] {out_path.name}")


# ── README ────────────────────────────────────────────────────────────────────
def make_readme():
    text = f"""Phase 2 Multi-seed Reproduction — Submission Package
=====================================================
Paper : Digital Semantic Token Transmission for Tomato Leaf Disease
        Classification under 3GPP TR 38.901 Rel-19
Date  : {datetime.now().strftime('%Y-%m-%d')}
Seeds : 2026 / 2027 / 2028
Total : 45 training runs × 80 epochs each

WHAT'S IN THIS FOLDER
----------------------
Phase2_Plan_Results.pdf
  Full 27-page plan document covering Sections I-XVII of the tutorial,
  all 7 checkpoints (CP0-CP6), 5 equations, 5 figures, and session log.

figures/
  5 experiment figures generated from multi-seed CSV summaries.
  Each data point = mean ± std across 3 seeds.

tables/
  5 CSV tables ready for manuscript:
  T1  Main results   D1 AWGN / D2 TDL-C / D3_E (accuracy, F1, BER, IER)
  T2  Gate ablation  D3_C / D3_D / D3_E
  T3  Paired gain    D3_E − D3_D per SNR (CSI gate contribution)
  T4  Codebook D5    M∈{{64,128,256,512}} (B_src = K·log2M, K=24)
  T5  Pareto D4      BPSK/QPSK/16QAM × ρ∈{{1,2,4}} (N_sym vs accuracy)

key_results_summary.txt
  Plain-text summary of all main numbers and claim decisions.

KEY FINDINGS
------------
CP2/CP3  D3_E gate+CSI vs D3_D gate-no-CSI:
         MODERATE claim — gain_mean > 0 at SNR=5 dB (+1.25% acc)
         but all_positive=False at high SNR.
         Claim text: 'CSI-aware gating improves accuracy on average
         across three seeds, with seed-dependent variation at some SNR points.'

CP4      D1 AWGN  SNR=10: 0.777±0.005 acc
         D2 TDL-C SNR=10: 0.764±0.016 acc
         D3_E     SNR=10: 0.779±0.006 acc

CP5      D5 codebook non-monotonic: M512 highest mean F1 but
         std=0.051 (unstable). M256 most stable (std=0.004).

CP6      STRONG claim: D3_E (QPSK ρ=1, 96 sym) > 16QAM ρ=1 at ALL SNR.
         Pareto frontier: QPSK ρ=1 is most efficient (best acc/N_sym).

STILL NEEDED BEFORE FINAL SUBMISSION
--------------------------------------
[!] Update manuscript numbers to mean±std format
[!] Add Limitation paragraph: compact TDL single-stream, not full
    OFDM/MIMO/CDL; S=3 is 'consistent' not 'statistically significant'
"""
    out_path = OUT / "README_submit.txt"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"  [README] {out_path.name}")


# ── main ──────────────────────────────────────────────────────────────────────
def main():
    os.chdir(ROOT)

    # create folder structure
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    print(f"Created: {OUT}")

    # copy PDF
    src_pdf = LOGDIR / "Vision_tomato_3gpp_code_multiseed.pdf"
    dst_pdf = OUT / "Phase2_Plan_Results.pdf"
    shutil.copy2(src_pdf, dst_pdf)
    size_kb = dst_pdf.stat().st_size // 1024
    print(f"  [PDF]   Phase2_Plan_Results.pdf  ({size_kb} KB)")

    # copy figures
    fig_names = [
        "fig_r1_gate_ablation.png",
        "fig_r2_paired_gain.png",
        "fig_r3_baseline.png",
        "fig_r4_codebook.png",
        "fig_r5_pareto.png",
    ]
    for fn in fig_names:
        src = FIGDIR / fn
        if src.exists():
            shutil.copy2(src, OUT / "figures" / fn)
            print(f"  [FIG]   {fn}")
        else:
            print(f"  [WARN]  Missing figure: {fn}")

    # generate tables
    print("Generating tables ...")
    make_t1()
    make_t2()
    make_t3()
    make_t4()
    make_t5()

    # generate summary
    print("Generating summary ...")
    make_summary()
    make_readme()

    # final inventory
    print("\n" + "=" * 60)
    print("SUBMIT_RESULTS INVENTORY")
    print("=" * 60)
    total_bytes = 0
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            sz = p.stat().st_size
            total_bytes += sz
            rel = p.relative_to(OUT)
            print(f"  {str(rel):<50}  {sz//1024:>4} KB")
    print("-" * 60)
    print(f"  Total: {total_bytes // 1024} KB  ({len(list(OUT.rglob('*[!.]*')))} files)")
    print("=" * 60)
    print(f"\nReady: {OUT}")


if __name__ == "__main__":
    main()
