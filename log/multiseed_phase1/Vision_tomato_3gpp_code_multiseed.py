#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Plan PDF generator — PHASE 2 Multi-seed Reproduction.

Reads Vision_tomato_3gpp_code_multiseed.json và render kế hoạch PDF theo
tutorial_docs/huong_dan_multiseed_digital_semcom.pdf (Section I..XVII).

Usage:
    python Vision_tomato_3gpp_code_multiseed.py
    Output: log/Vision_tomato_3gpp_code_multiseed.pdf
"""
import os
import json
from fpdf import FPDF
from datetime import datetime
try:
    from PIL import Image as PILImage
except ImportError:
    PILImage = None

SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
JSON_PATH   = os.path.join(SCRIPT_DIR, "Vision_tomato_3gpp_code_multiseed.json")
OUTPUT_PDF  = os.path.join(SCRIPT_DIR, "Vision_tomato_3gpp_code_multiseed.pdf")
FIGURES_DIR = os.path.join(SCRIPT_DIR, "figures")

FIGURE_DEFS = [
    ("fig_r1_gate_ablation.png",
     "Fig. R1 — D3 Gate Ablation: Accuracy ± std vs SNR\n"
     "3 variants: D3_C (no gate), D3_D (gate, no CSI), D3_E (gate + CSI). "
     "TDL-C channel, QPSK ρ=1, 3 seeds.\n"
     "→ CSI gate giúp ở SNR=5 dB nhưng hiệu quả không đồng nhất theo SNR → MODERATE claim."),
    ("fig_r2_paired_gain.png",
     "Fig. R2 — Paired Gain D3_E − D3_D (Accuracy và Macro-F1) theo SNR\n"
     "Gain dương = CSI-gating giúp ích. Đây là bằng chứng trực tiếp cho claim về CSI gate.\n"
     "→ gain_mean > 0 ở SNR=5 dB nhưng âm ở một số SNR → all_positive=False → MODERATE."),
    ("fig_r3_baseline.png",
     "Fig. R3 — So sánh Baseline: D1 AWGN / D2 TDL-C / D3_E TDL-C+CSI\n"
     "Accuracy và Macro-F1 theo SNR với 3 seeds. D3_E là cấu hình đề xuất.\n"
     "→ Kết quả: D1 AWGN cao nhất (no channel noise); D2/D3 sát nhau trên TDL-C."),
    ("fig_r4_codebook.png",
     "Fig. R4 — D5 Codebook Ablation: F1 và Accuracy theo M∈{64,128,256,512}\n"
     "AWGN channel, K=24, B_src = K·log₂M bits. M=256 là điểm tham chiếu D1_awgn.\n"
     "→ Non-monotonic: M512 F1 cao nhất nhưng std lớn; M256 ổn định nhất."),
    ("fig_r5_pareto.png",
     "Fig. R5 — D4 Pareto: N_sym (overhead) vs Accuracy tại SNR=5 dB và SNR=10 dB\n"
     "BPSK/QPSK/16QAM × ρ∈{1,2,4}. Trục X = số symbol kênh (log scale).\n"
     "→ QPSK ρ=1 (D3_E, 96 sym) là điểm hiệu quả Pareto: tốt nhất acc/overhead ratio."),
]

FONT    = r"C:\Windows\Fonts\arial.ttf"
FONT_B  = r"C:\Windows\Fonts\arialbd.ttf"
FONT_I  = r"C:\Windows\Fonts\ariali.ttf"
FONT_BI = r"C:\Windows\Fonts\arialbi.ttf"

STATUS_LABELS = {
    "pending":     "[X] Chưa chạy",
    "in_progress": "[~] Đang chạy",
    "pass":        "[OK] PASS",
    "fail":        "[!] FAIL",
    "warn":        "[!] WARN",
    "optional":    "[o] OPTIONAL",
}


def sl(s):
    return STATUS_LABELS.get(s, s)


class PDF(FPDF):
    def __init__(self):
        super().__init__()
        self.add_font("vn", "",   FONT)
        self.add_font("vn", "B",  FONT_B)
        self.add_font("vn", "I",  FONT_I)
        self.add_font("vn", "BI", FONT_BI)

    def header(self):
        self.set_font("vn", "B", 13)
        self.cell(0, 10,
            "KẾ HOẠCH PHASE 2 — Multi-seed Reproduction (3 seed: 2026 / 2027 / 2028)",
            align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("vn", "I", 8)
        self.cell(0, 5,
            f"Cập nhật: {datetime.now().strftime('%d/%m/%Y %H:%M')}  |  "
            "Tutorial: huong_dan_multiseed_digital_semcom.pdf",
            align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(40, 80, 120)
        self.set_line_width(0.5)
        self.line(10, self.get_y() + 2, self.w - 10, self.get_y() + 2)
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("vn", "I", 8)
        self.cell(0, 10, f"Trang {self.page_no()}/{{nb}}", align="C")

    def sec(self, t):
        self.set_font("vn", "B", 12)
        self.set_fill_color(30, 60, 110)
        self.set_text_color(255, 255, 255)
        self.cell(0, 8, f"  {t}", fill=True, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(3)

    def sub(self, t):
        self.set_font("vn", "B", 10)
        self.set_fill_color(220, 230, 245)
        self.cell(0, 7, f"  {t}", fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def txt(self, t):
        self.set_font("vn", "", 9)
        self.multi_cell(0, 5, t)
        self.ln(2)

    def bld(self, t):
        self.set_font("vn", "B", 9)
        self.multi_cell(0, 5, t)
        self.ln(2)

    def code(self, t):
        self.set_font("vn", "", 8)
        x0 = self.l_margin
        y0 = self.get_y()
        w = self.epw
        try:
            h_txt = float(self.multi_cell(
                w - 6, 4.5, t, dry_run=True, output="HEIGHT"))
        except Exception:
            lines = max(1, t.count("\n") + 1 + len(t) // 110)
            h_txt = lines * 4.5
        h = h_txt + 1.0
        if y0 + h > self.h - self.b_margin:
            self.add_page()
            y0 = self.get_y()
        self.set_auto_page_break(False)
        self.set_fill_color(245, 245, 230)
        self.rect(x0, y0, w, h, "F")
        self.set_fill_color(160, 130, 50)
        self.rect(x0, y0, 2, h, "F")
        self.set_xy(x0 + 4, y0 + 0.5)
        self.multi_cell(w - 6, 4.5, t, align="L", border=0, fill=False)
        self.set_auto_page_break(True, margin=20)
        self.set_xy(x0, y0 + h)
        self.ln(3)

    def _box(self, text, bar, bg):
        self.set_font("vn", "", 8)
        text = str(text)
        x0 = self.l_margin
        y0 = self.get_y()
        w  = self.epw
        try:
            h_txt = float(self.multi_cell(
                w - 10, 4.5, text, dry_run=True, output="HEIGHT"))
        except Exception:
            lines = max(1, text.count("\n") + 1 + len(text) // 90)
            h_txt = lines * 4.5
        h = h_txt + 1.0
        if y0 + h > self.h - self.b_margin:
            self.add_page()
            y0 = self.get_y()
        self.set_auto_page_break(False)
        self.set_fill_color(*bg)
        self.rect(x0, y0, w, h, "F")
        self.set_fill_color(*bar)
        self.rect(x0, y0, 2, h, "F")
        self.set_xy(x0 + 5, y0 + 0.5)
        self.multi_cell(w - 10, 4.5, text, align="L", border=0, fill=False)
        self.set_auto_page_break(True, margin=20)
        self.set_xy(x0, y0 + h)
        self.ln(3)

    def info(self, t): self._box(t, (40,  80, 160), (220, 232, 248))
    def ok(self, t):   self._box(t, (40, 150,  40), (220, 245, 220))
    def warn(self, t): self._box(t, (220,120,  40), (255, 240, 220))
    def err(self, t):  self._box(t, (200,  50,  50), (255, 225, 225))
    def rule(self, t): self._box(t, ( 90,  50, 160), (235, 225, 248))

    def embed_figure(self, img_path, caption, max_w=170):
        if not os.path.exists(img_path):
            self.warn(f"[MISSING FIGURE] {img_path}")
            return
        if PILImage is None:
            self.warn(f"[PIL not available — cannot embed figure] {img_path}")
            return
        with PILImage.open(img_path) as im:
            iw, ih = im.size
        ratio  = ih / iw
        w_use  = min(max_w, self.epw)
        h_use  = w_use * ratio
        if self.get_y() + h_use + 12 > self.h - self.b_margin:
            self.add_page()
        x0 = (self.w - w_use) / 2
        self.image(img_path, x=x0, y=self.get_y(), w=w_use)
        self.set_y(self.get_y() + h_use + 2)
        self.set_font("vn", "I", 8)
        self.multi_cell(0, 4.5, caption, align="C")
        self.ln(4)

    def _row_h(self, widths, row, lh=4.5, pad=0.8):
        max_h = lh + 2 * pad
        for w, txt in zip(widths, row):
            self.set_font("vn", "", 7.5)
            try:
                h = self.multi_cell(w - 2, lh, str(txt),
                                    dry_run=True, output="HEIGHT")
                cell_h = float(h) + 2 * pad
            except Exception:
                words  = str(txt).split()
                lines  = 1
                curr_w = 0.0
                for word in words:
                    ww = self.get_string_width(word + " ")
                    if curr_w + ww > (w - 2) and curr_w > 0:
                        lines += 1; curr_w = ww
                    else:
                        curr_w += ww
                cell_h = lines * lh + 2 * pad
            max_h = max(max_h, cell_h)
        return max_h

    def tbl(self, headers, rows, widths=None, hl=-1):
        if widths is None:
            widths = [self.epw / len(headers)] * len(headers)
        lh  = 4.5
        pad = 0.8
        xs  = self.l_margin

        first_row_h = 6.5
        if rows:
            self.set_font("vn", "", 7.5)
            first_row_h += self._row_h(widths, [str(c) for c in rows[0]],
                                       lh=lh, pad=pad)
        if self.get_y() + first_row_h > self.h - self.b_margin:
            self.add_page()

        self.set_font("vn", "B", 7.5)
        self.set_fill_color(30, 60, 110)
        self.set_text_color(255, 255, 255)
        yh = self.get_y()
        self.set_auto_page_break(False)
        for i, h in enumerate(headers):
            self.set_xy(xs + sum(widths[:i]), yh)
            self.cell(widths[i], 6.5, h, border=1, fill=True, align="C")
        self.set_auto_page_break(True, margin=20)
        self.set_xy(xs, yh + 6.5)
        self.set_text_color(0, 0, 0)

        for ri, row in enumerate(rows):
            row    = [str(c) for c in row]
            row_h  = self._row_h(widths, row, lh=lh, pad=pad)
            y0     = self.get_y()
            if y0 + row_h > self.h - self.b_margin - 5:
                self.add_page()
                self.set_font("vn", "B", 7.5)
                self.set_fill_color(30, 60, 110)
                self.set_text_color(255, 255, 255)
                yh = self.get_y()
                self.set_auto_page_break(False)
                for i, h in enumerate(headers):
                    self.set_xy(xs + sum(widths[:i]), yh)
                    self.cell(widths[i], 6.5, h, border=1, fill=True, align="C")
                self.set_auto_page_break(True, margin=20)
                self.set_xy(xs, yh + 6.5)
                self.set_text_color(0, 0, 0)
                y0 = self.get_y()

            fc = (255, 245, 220) if ri == hl else (
                 (238, 244, 252) if ri % 2 == 0 else (255, 255, 255))

            self.set_auto_page_break(False)
            for j, (w, txt) in enumerate(zip(widths, row)):
                cx   = xs + sum(widths[:j])
                bold = "B" if (j == 0 and ri == hl) else ""
                self.set_font("vn", bold, 7.5)
                self.set_fill_color(*fc)
                self.set_xy(cx, y0)
                self.cell(w, row_h, "", border=1, fill=True)
                self.set_xy(cx + 1, y0 + pad)
                self.multi_cell(w - 2, lh, txt, align="L", border=0, fill=False)
            self.set_auto_page_break(True, margin=20)
            self.set_xy(xs, y0 + row_h)

        self.ln(3)


def load_data():
    if not os.path.exists(JSON_PATH):
        raise SystemExit(f"ERROR: {JSON_PATH} not found!")
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_pdf(data):
    pdf = PDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    meta   = data.get("meta", {})
    sp     = data.get("seed_principles", {})
    code   = data.get("code_changes", [])
    layout = data.get("output_layout", {})
    eqs    = data.get("equations", [])
    prio   = data.get("priority_order", {})
    cps    = data.get("checkpoints", [])
    claim  = data.get("claim_decision_d3", {})
    tabs   = data.get("manuscript_tables", {})
    rules  = data.get("manuscript_update_rules", {})
    errs   = data.get("common_errors", {})
    check  = data.get("final_checklist", {})
    hard   = data.get("hard_rules", [])
    rorder = data.get("recommended_run_order", {})
    concl  = data.get("conclusion", {})
    cv     = data.get("cross_cp_validation", {})
    slog   = data.get("session_log", [])

    # ── MỤC LỤC ─────────────────────────────────────────────
    pdf.add_page()
    pdf.sec("MỤC LỤC")
    toc = (
        "1. Mục tiêu Phase 2 & phạm vi\n"
        "2. Nguyên tắc seed (Section II) — Eq. 1\n"
        "3. Các file đã được sửa / bổ sung (Section III)\n"
        "4. Quy ước lấy kết quả: thư mục + 5 file mỗi seed\n"
        "5. 5 phương trình khoá: Eq. 1..5\n"
        "6. Thứ tự ưu tiên 7 checkpoint Phase 2\n"
    )
    for i, cp in enumerate(cps, 7):
        toc += f"{i}. {cp.get('id','?')} — {cp.get('name','?')}\n"
    base = 7 + len(cps)
    toc += (
        f"{base}. Quy tắc claim D3 theo 3 mức (Section VIII)\n"
        f"{base+1}. Bảng tối thiểu cần đưa vào paper (Section XII)\n"
        f"{base+2}. Quy tắc cập nhật manuscript (Section XIII)\n"
        f"{base+3}. Các lỗi thường gặp (Section XIV)\n"
        f"{base+4}. Checklist cuối (Section XV)\n"
        f"{base+5}. Lệnh chạy khuyến nghị (Section XVI)\n"
        f"{base+6}. Quy tắc bắt buộc (Hard Rules)\n"
        f"{base+7}. Kết luận (Section XVII)\n"
        "Phụ lục: Bảng tổng hợp nghiệm thu 7 CP multi-seed + Session log"
    )
    pdf.txt(toc)

    # ── 1. MỤC TIÊU ──────────────────────────────────────────
    pdf.add_page()
    pdf.sec("1. MỤC TIÊU PHASE 2 & PHẠM VI")
    pdf.info(
        f"Paper: {meta.get('paper_title','')}\n"
        f"Phase: {meta.get('phase','')}\n"
        f"Tutorial: {meta.get('tutorial_source','')}\n"
        f"Phase trước: {meta.get('previous_phase','')}\n"
        f"Hạn nộp mục tiêu: {meta.get('deadline','TBD')}"
    )
    pdf.sub("1.1 Nguyên tắc cốt lõi Phase 2")
    pdf.warn(meta.get("core_principle", ""))
    pdf.sub("1.2 Ranh giới phạm vi (Section II tutorial)")
    pdf.err(meta.get("scope_bounds", ""))

    # ── 2. NGUYÊN TẮC SEED ───────────────────────────────────
    pdf.add_page()
    pdf.sec("2. NGUYÊN TẮC SEED TRONG THÍ NGHIỆM NÀY (Section II) — Eq. 1")
    pdf.sub("2.1 Phương trình khoá")
    pdf.bld(sp.get("equation_id", "Eq. 1"))
    pdf.info(sp.get("equation", ""))
    pdf.sub("2.2 Seed điều khiển")
    for it in sp.get("controls", []):
        pdf.txt(f"  - {it}")
    pdf.sub("2.3 Seed KHÔNG điều khiển")
    for it in sp.get("does_not_control", []):
        pdf.txt(f"  - {it}")
    pdf.sub("2.4 Seed sử dụng & artifact audit")
    pdf.info(
        f"Seeds: {sp.get('seeds_used', [])}\n"
        f"Audit: {sp.get('audit_artifact', '')}"
    )

    # ── 3. CÁC FILE ĐÃ SỬA ───────────────────────────────────
    pdf.add_page()
    pdf.sec("3. CÁC FILE ĐÃ ĐƯỢC SỬA HOẶC BỔ SUNG (Section III)")
    rows = []
    for c in code:
        rows.append([
            c.get("file", ""),
            c.get("role", ""),
            c.get("must_pass", ""),
        ])
    pdf.tbl(
        ["File", "Vai trò trong bản sửa multi-seed", "Tiêu chí must pass"],
        rows,
        [42, 92, 50],
    )

    # ── 4. OUTPUT LAYOUT ─────────────────────────────────────
    pdf.add_page()
    pdf.sec("4. QUY ƯỚC LẤY KẾT QUẢ: THƯ MỤC + 5 FILE / SEED")
    pdf.sub("4.1 Cấu trúc thư mục")
    pdf.txt(
        f"Root: {layout.get('root_dir', '')}\n"
        "Per-variant pattern:\n"
        "  <variant>/seed_2026/\n"
        "  <variant>/seed_2027/\n"
        "  <variant>/seed_2028/\n"
        f"Summary: {layout.get('summary_files', [''])[0]}"
    )
    pdf.sub("4.2 5 file BẮT BUỘC mỗi seed_<n>/")
    for f in layout.get("per_seed_files", []):
        pdf.txt(f"  - {f}")
    pdf.sub("4.3 File summary sau aggregate")
    for f in layout.get("summary_files", []):
        pdf.txt(f"  - {f}")
    pdf.sub("4.4 SNR grid + quy tắc đặt tên")
    pdf.info(
        f"snr_grid_db = {layout.get('snr_grid_db', [])}\n"
        f"Quy tắc đặt tên: {layout.get('naming_rule', '')}"
    )

    # ── 5. EQUATIONS ─────────────────────────────────────────
    pdf.add_page()
    pdf.sec("5. 5 PHƯƠNG TRÌNH KHOÁ (Eq. 1..5)")
    rows = []
    for e in eqs:
        rows.append([
            e.get("id", ""),
            e.get("name", ""),
            e.get("expression", ""),
            e.get("purpose", ""),
        ])
    pdf.tbl(
        ["ID", "Tên", "Biểu thức", "Mục đích"],
        rows,
        [16, 38, 56, 74],
    )

    # ── 6. THỨ TỰ ƯU TIÊN ────────────────────────────────────
    pdf.add_page()
    pdf.sec("6. THỨ TỰ ƯU TIÊN 7 CHECKPOINT PHASE 2")
    pdf.sub("6.1 Rationale")
    pdf.info(prio.get("rationale", ""))
    pdf.sub("6.2 Sequence")
    rows = []
    for i, p in enumerate(prio.get("sequence", []), 1):
        rows.append([str(i), p])
    pdf.tbl(["#", "Checkpoint Phase 2"], rows, [10, 174])
    pdf.sub("6.3 Dependency graph 7 CP")
    pdf.txt(
        "CP0 (syntax check)\n"
        "  +-- CP1 (smoke test seed override)\n"
        "        +-- CP2 (D3 gate ablation — BẮT BUỘC)\n"
        "              +-- CP3 (aggregate paired gain)\n"
        "                    +-- CP4 (D1 AWGN + D2 TDL-C baseline)\n"
        "                          +-- CP5 (D5 codebook — TUỲ CHỌN)\n"
        "                                +-- CP6 (D4 modulation — TUỲ CHỌN)"
    )

    # ── 7..N. CHECKPOINT DETAILS ──────────────────────────────
    section_num = 7
    for cp in cps:
        pdf.add_page()
        cp_id   = cp.get("id", "?")
        cp_name = cp.get("name", "?")
        pdf.sec(f"{section_num}. {cp_id} — {cp_name}")

        pdf.sub(f"{section_num}.1 Mục tiêu")
        pdf.info(cp.get("goal", ""))

        pdf.sub(f"{section_num}.2 Thư mục & phụ thuộc")
        pdf.tbl(
            ["Mục", "Chi tiết"],
            [
                ["Section tutorial", cp.get("tutorial_section", "")],
                ["Phụ thuộc",        cp.get("dependency", "none")],
                ["Trạng thái",       sl(cp.get("status", "pending"))],
            ],
            [30, 154],
        )

        if cp.get("run_command"):
            pdf.sub(f"{section_num}.3 Lệnh chạy")
            pdf.code(cp["run_command"])

        if cp.get("deliverables"):
            pdf.sub(f"{section_num}.4 Sản phẩm cần nộp")
            for d in cp["deliverables"]:
                pdf.txt(f"  >> {d}")

        if cp.get("gate"):
            pdf.sub(f"{section_num}.5 Điều kiện nghiệm thu (GATE)")
            pdf.err(cp["gate"])

        if cp.get("stop_condition"):
            pdf.sub(f"{section_num}.6 STOP condition (tutorial)")
            pdf.warn(cp["stop_condition"])

        section_num += 1

    # ── CLAIM DECISION ────────────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. QUY TẮC CLAIM D3 THEO 3 MỨC (Section VIII)")
    pdf.sub("Rationale")
    pdf.info(claim.get("rationale", ""))
    for lvl in claim.get("levels", []):
        pdf.sub(lvl.get("level", ""))
        pdf.bld(f"Điều kiện: {lvl.get('condition','')}")
        pdf.ok(lvl.get("claim_text", ""))
    section_num += 1

    # ── MANUSCRIPT TABLES ─────────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. BẢNG TỐI THIỂU CẦN ĐƯA VÀO PAPER (Section XII)")
    rows = []
    for it in tabs.get("items", []):
        rows.append([
            it.get("table", ""),
            it.get("source", ""),
            it.get("purpose", ""),
        ])
    pdf.tbl(
        ["Bảng / Hình", "Nguồn dữ liệu", "Mục đích claim"],
        rows,
        [36, 58, 90],
    )
    section_num += 1

    # ── MANUSCRIPT RULES ──────────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. QUY TẮC CẬP NHẬT MANUSCRIPT (Section XIII)")
    for i, r in enumerate(rules.get("rules", []), 1):
        pdf.rule(f"Quy tắc {i}: {r}")
    section_num += 1

    # ── COMMON ERRORS ─────────────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. CÁC LỖI THƯỜNG GẶP (Section XIV)")
    for i, e in enumerate(errs.get("items", []), 1):
        pdf.err(f"Lỗi {i}: {e}")
    section_num += 1

    # ── FINAL CHECKLIST ───────────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. CHECKLIST CUỐI (Section XV)")
    for i, c in enumerate(check.get("items", []), 1):
        pdf.txt(f"  [ ] {i}. {c}")
    section_num += 1

    # ── RECOMMENDED ORDER ─────────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. LỆNH CHẠY KHUYẾN NGHỊ (Section XVI)")
    pdf.code("\n".join(rorder.get("commands", [])))
    section_num += 1

    # ── HARD RULES ────────────────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. QUY TẮC BẮT BUỘC (HARD RULES)")
    for i, r in enumerate(hard, 1):
        pdf.rule(f"Quy tắc {i}: {r}")
    section_num += 1

    # ── KẾT LUẬN ─────────────────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. KẾT LUẬN (Section XVII)")
    pdf.ok(concl.get("text", ""))

    # ── PHỤ LỤC ──────────────────────────────────────────────
    pdf.add_page()
    pdf.sec("PHỤ LỤC: BẢNG TỔNG HỢP NGHIỆM THU 7 CP MULTI-SEED")
    if cv:
        pdf.sub("Cross-CP validation")
        pdf.warn(
            f"Script: {cv.get('script', '')}\n"
            f"Run gần nhất: {cv.get('last_run', '')}\n"
            f"Kết quả: {cv.get('n_pass', 0)}/{cv.get('n_checks', 0)} PASS, "
            f"{cv.get('n_fail', 0)} FAIL, {cv.get('n_warn', 0)} WARN, "
            f"{cv.get('n_pending', 0)} PENDING\n"
            f"Verdict: {cv.get('verdict', '')}"
        )
        sumby = cv.get("summary_by_cp", {})
        if sumby:
            pdf.tbl(
                ["CP", "Verdict tóm tắt"],
                [[k, v] for k, v in sumby.items()],
                [18, 166],
            )

    pdf.sub("Bảng tổng hợp nghiệm thu 7 CP multi-seed")
    status_by_id = {cp.get("id"): cp.get("status", "pending") for cp in cps}
    pdf.tbl(
        ["CP", "Việc cần làm", "Sản phẩm chính", "Quyết định nghiệm thu", "Trạng thái"],
        [
            ["CP0",
             "Syntax check 3 file đã sửa",
             "py_compile rc=0 cho main_tomato.py, dataset_tomato.py, scripts/aggregate_multiseed.py",
             "3/3 PASS; nếu lỗi torchvision::nms — sửa env, KHÔNG đổi seed.",
             sl(status_by_id.get("CP0", "pending"))],
            ["CP1",
             "Smoke test seed override (2 seed, epoch=1-2)",
             "resolved_config.yaml ghi seed: 2026 và seed: 2027 (KHÁC nhau)",
             "PASS chỉ khi 2 file YAML resolve khác seed. Không khác — multi-seed VÔ NGHĨA.",
             sl(status_by_id.get("CP1", "pending"))],
            ["CP2",
             "D3 gate ablation 3 variant x 3 seed (BẮT BUỘC)",
             "D3_{C,D,E}/seed_{2026,2027,2028}/{5 file mỗi seed}",
             "45 file đầu ra; thiếu best.pt = chưa xong; thiếu snr_sweep.csv = không tạo bảng theo SNR.",
             sl(status_by_id.get("CP2", "pending"))],
            ["CP3",
             "Aggregate paired gain D3_E - D3_D và D3_E - D3_C",
             "_summary/{all_variants_mean_std.csv, paired_*.csv, summary_multiseed.md}",
             "Có cột gain_mean, gain_std, all_positive theo từng SNR.",
             sl(status_by_id.get("CP3", "pending"))],
            ["CP4",
             "D1 AWGN + D2 TDL-C baseline x 3 seed",
             "D1_awgn/seed_*/, D2_tdl_relC/seed_*/snr_sweep.csv",
             "D1/D2 dùng cùng SNR grid với D3; nếu khác — không gộp chung bảng main.",
             sl(status_by_id.get("CP4", "pending"))],
            ["CP5",
             "(Tuỳ chọn) D5 codebook size M in {64,128,256,512} x 3 seed",
             "D5_M*/seed_*/snr_sweep.csv + _summary/D5_*_mean_std.csv",
             "Báo cáo ĐỒNG THỜI accuracy + B_src = K*log2(M). Không claim 'optimal' nếu non-monotonic.",
             sl(status_by_id.get("CP5", "pending"))],
            ["CP6",
             "(Tuỳ chọn) D4 modulation + repetition x 3 seed",
             "D4_{bpsk_rho4,qpsk_rho1,16qam_rho2}/seed_*/snr_sweep.csv",
             "Phải báo cáo source bits + coded bits + N_sym. Cấm gọi 'tốt hơn tuyệt đối' chỉ vì F1 cao.",
             sl(status_by_id.get("CP6", "pending"))],
        ],
        [12, 38, 50, 58, 26],
    )

    pdf.ok(
        "Thứ tự ưu tiên nếu thiếu giờ (Section XVI):\n"
        "  1. CP0 syntax check\n"
        "  2. CP1 smoke test seed override\n"
        "  3. CP2 D3 ablation (bằng chứng #1 — BẮT BUỘC)\n"
        "  4. CP3 aggregate paired gain (bằng chứng #2)\n"
        "  5. CP4 D1+D2 baseline (bằng chứng #3)\n"
        "  6. CP5 HOẶC CP6 (bằng chứng #4, chỉ nếu manuscript giữ claim tương ứng)"
    )

    # ── FIGURES ──────────────────────────────────────────────────────────────
    pdf.add_page()
    pdf.sec("PHỤ LỤC FIGURES — Kết quả thực nghiệm (multi-seed)")
    pdf.info(
        "5 hình dưới đây được tạo tự động từ file CSV trong _summary/.\n"
        "Mỗi điểm = mean ± std qua 3 seeds (2026/2027/2028).\n"
        "Script: scripts/gen_figures_report.py"
    )
    for fname, caption in FIGURE_DEFS:
        img_path = os.path.join(FIGURES_DIR, fname)
        pdf.embed_figure(img_path, caption)

    if slog:
        pdf.add_page()
        pdf.sec("SESSION LOG")
        for it in slog:
            pdf.txt(f"  - {it}")

    pdf.output(OUTPUT_PDF)
    print(f"PDF saved: {os.path.abspath(OUTPUT_PDF)}")
    print(f"  Checkpoints: {len(cps)}")
    print(f"  Equations:   {len(eqs)}")
    print(f"  Hard rules:  {len(hard)}")
    print(f"  Source JSON: {JSON_PATH}")


if __name__ == "__main__":
    data = load_data()
    build_pdf(data)
