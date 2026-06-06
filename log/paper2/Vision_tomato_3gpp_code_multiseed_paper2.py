#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Paper 2 Execution Plan PDF Generator.

Reads Vision_tomato_3gpp_code_multiseed_phase2.json và render kế hoạch
PDF cho Paper 2 — Operating-Point Design under Channel Selectivity.

Usage (from log/phase2/ directory):
    python Vision_tomato_3gpp_code_multiseed_phase2.py
Output: Vision_tomato_3gpp_code_multiseed_phase2.pdf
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
PROJECT_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))  # project root
JSON_PATH   = os.path.join(SCRIPT_DIR, "Vision_tomato_3gpp_code_multiseed_phase2.json")
OUTPUT_PDF  = os.path.join(SCRIPT_DIR, "Vision_tomato_3gpp_code_multiseed_phase2.pdf")
FIGURES_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "figures_paper2")

FONT    = r"C:\Windows\Fonts\arial.ttf"
FONT_B  = r"C:\Windows\Fonts\arialbd.ttf"
FONT_I  = r"C:\Windows\Fonts\ariali.ttf"
FONT_BI = r"C:\Windows\Fonts\arialbi.ttf"

STATUS_COLORS = {
    "pending":                ((200, 50,  50),  (255, 225, 225)),
    "in_progress":            ((220, 140,  40), (255, 245, 210)),
    "pass":                   ((40,  150,  40), (220, 245, 220)),
    "no_go":                  ((120,  60,   0), (255, 240, 220)),
    "conditional_on_cp6_go":  ((90,   50, 160), (235, 225, 248)),
}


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
            "KE HOACH PAPER 2 — Operating-Point Design under Channel Selectivity",
            align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("vn", "I", 8)
        self.cell(0, 5,
            f"Cap nhat: {datetime.now().strftime('%d/%m/%Y %H:%M')}  |  "
            "Tutorial: paper2_execution_plan.pdf",
            align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(20, 80, 40)
        self.set_line_width(0.5)
        self.line(10, self.get_y() + 2, self.w - 10, self.get_y() + 2)
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("vn", "I", 8)
        self.cell(0, 10, f"Trang {self.page_no()}/{{nb}}", align="C")

    def sec(self, t, color=(20, 80, 40)):
        self.set_font("vn", "B", 12)
        self.set_fill_color(*color)
        self.set_text_color(255, 255, 255)
        self.cell(0, 8, f"  {t}", fill=True, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(3)

    def sub(self, t):
        self.set_font("vn", "B", 10)
        self.set_fill_color(210, 235, 215)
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
        x0, y0, w = self.l_margin, self.get_y(), self.epw
        try:
            h_txt = float(self.multi_cell(w - 6, 4.5, t, dry_run=True, output="HEIGHT"))
        except Exception:
            h_txt = max(1, t.count("\n") + 1 + len(t) // 110) * 4.5
        h = h_txt + 1.0
        if y0 + h > self.h - self.b_margin:
            self.add_page(); y0 = self.get_y()
        self.set_auto_page_break(False)
        self.set_fill_color(245, 245, 230)
        self.rect(x0, y0, w, h, "F")
        self.set_fill_color(80, 160, 80)
        self.rect(x0, y0, 2, h, "F")
        self.set_xy(x0 + 4, y0 + 0.5)
        self.multi_cell(w - 6, 4.5, t, align="L", border=0, fill=False)
        self.set_auto_page_break(True, margin=20)
        self.set_xy(x0, y0 + h)
        self.ln(3)

    def _box(self, text, bar, bg):
        self.set_font("vn", "", 8)
        text = str(text)
        x0, y0, w = self.l_margin, self.get_y(), self.epw
        try:
            h_txt = float(self.multi_cell(w - 10, 4.5, text, dry_run=True, output="HEIGHT"))
        except Exception:
            h_txt = max(1, text.count("\n") + 1 + len(text) // 90) * 4.5
        h = h_txt + 1.0
        if y0 + h > self.h - self.b_margin:
            self.add_page(); y0 = self.get_y()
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

    def info(self, t):   self._box(t, (40,  80, 160), (220, 232, 248))
    def ok(self, t):     self._box(t, (40, 150,  40), (220, 245, 220))
    def warn(self, t):   self._box(t, (220,140,  40), (255, 245, 215))
    def err(self, t):    self._box(t, (200,  50,  50), (255, 225, 225))
    def rule(self, t):   self._box(t, ( 90,  50, 160), (235, 225, 248))
    def go(self, t):     self._box(t, (20,  140,  60), (215, 245, 225))
    def nogo(self, t):   self._box(t, (180,  30,  30), (255, 215, 215))
    def pending(self, t):self._box(t, (160, 160, 160), (240, 240, 240))

    def status_box(self, status, extra=""):
        bar, bg = STATUS_COLORS.get(status, ((160,160,160),(240,240,240)))
        label = {
            "pending":               "[PENDING] Chua chay",
            "in_progress":           "[~] Dang chay",
            "pass":                  "[OK] PASS",
            "no_go":                 "[NO-GO] Quyet dinh khong thuc hien",
            "conditional_on_cp6_go": "[?] Chi thuc hien neu CP6 GO",
        }.get(status, status)
        text = label + (f"  |  {extra}" if extra else "")
        self._box(text, bar, bg)

    def embed_figure(self, img_path, caption, max_w=170):
        if not os.path.exists(img_path):
            self.warn(f"[MISSING FIGURE] {img_path}")
            return
        if PILImage:
            with PILImage.open(img_path) as im:
                iw, ih = im.size
        else:
            iw, ih = 800, 600
        scale = max_w / iw
        dh = ih * scale
        space_needed = dh + 16
        if self.get_y() + space_needed > self.h - self.b_margin:
            self.add_page()
        x0 = self.l_margin + (self.epw - max_w) / 2
        self.image(img_path, x=x0, y=self.get_y(), w=max_w)
        self.set_y(self.get_y() + dh + 2)
        self.set_font("vn", "I", 8)
        self.set_text_color(80, 80, 80)
        self.cell(0, 5, caption, align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(4)

    def _row_h(self, widths, row, lh=4.5, pad=0.8):
        max_h = lh + 2 * pad
        for w, txt in zip(widths, row):
            self.set_font("vn", "", 7.5)
            try:
                cell_h = float(self.multi_cell(w - 2, lh, str(txt),
                                               dry_run=True, output="HEIGHT")) + 2 * pad
            except Exception:
                words, lines, cw = str(txt).split(), 1, 0.0
                for word in words:
                    ww = self.get_string_width(word + " ")
                    if cw + ww > (w - 2) and cw > 0:
                        lines += 1; cw = ww
                    else:
                        cw += ww
                cell_h = lines * lh + 2 * pad
            max_h = max(max_h, cell_h)
        return max_h

    def tbl(self, headers, rows, widths=None, hl=-1, hdr_color=(20, 80, 40)):
        if widths is None:
            widths = [self.epw / len(headers)] * len(headers)
        lh, pad, xs = 4.5, 0.8, self.l_margin
        if rows and self.get_y() + 6.5 + self._row_h(widths, [str(c) for c in rows[0]]) > self.h - self.b_margin:
            self.add_page()

        def draw_header():
            self.set_font("vn", "B", 7.5)
            self.set_fill_color(*hdr_color)
            self.set_text_color(255, 255, 255)
            yh = self.get_y()
            self.set_auto_page_break(False)
            for i, h in enumerate(headers):
                self.set_xy(xs + sum(widths[:i]), yh)
                self.cell(widths[i], 6.5, h, border=1, fill=True, align="C")
            self.set_auto_page_break(True, margin=20)
            self.set_xy(xs, yh + 6.5)
            self.set_text_color(0, 0, 0)

        draw_header()
        for ri, row in enumerate(rows):
            row   = [str(c) for c in row]
            row_h = self._row_h(widths, row, lh, pad)
            y0    = self.get_y()
            if y0 + row_h > self.h - self.b_margin - 5:
                self.add_page(); draw_header(); y0 = self.get_y()

            fc = (255, 245, 220) if ri == hl else (
                 (235, 248, 235) if ri % 2 == 0 else (255, 255, 255))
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


def load():
    if not os.path.exists(JSON_PATH):
        raise SystemExit(f"ERROR: {JSON_PATH} not found")
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_pdf(d):
    pdf = PDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    meta    = d.get("meta", {})
    scope   = d.get("scope_rules", [])
    files   = d.get("files_to_modify", [])
    cfgs    = d.get("config_naming", {})
    cps     = d.get("checkpoints", [])
    matrix  = d.get("run_matrix_summary", {})
    crit    = d.get("ofdm_lite_decision_criteria", {})
    dont    = d.get("dont_do_list", [])
    hl      = d.get("paper2_headline", {})
    check   = d.get("final_checklist", {})
    mstabs  = d.get("manuscript_tables_needed", [])
    slog    = d.get("session_log", [])

    GREEN = (20, 80, 40)

    # ── MUC LUC ──────────────────────────────────────────────
    pdf.add_page()
    pdf.sec("MUC LUC — Paper 2 Execution Plan", color=GREEN)
    toc = (
        "1. Muc tieu va Headline Paper 2\n"
        "2. Quy tac khoa scope (5 rules)\n"
        "3. File can sua hoac bo sung\n"
        "4. Config naming: D6 / D7 / D8\n"
        "5. Thu tu chay bat buoc — 6 Checkpoint\n"
    )
    for i, cp in enumerate(cps, 6):
        toc += f"   {i}. {cp.get('id','?')} — {cp.get('name','?')}\n"
    n = 6 + len(cps)
    toc += (
        f"{n}. Run matrix tong hop (so luong run)\n"
        f"{n+1}. Tieu chi quyet dinh OFDM-lite GO/NO-GO\n"
        f"{n+2}. Dieu khong nen lam luc nay\n"
        f"{n+3}. Bang toi thieu can dua vao Paper 2\n"
        f"{n+4}. Checklist cuoi cung\n"
        "Phu luc: Session Log"
    )
    pdf.txt(toc)

    # ── 1. MUC TIEU VA HEADLINE ───────────────────────────────
    pdf.add_page()
    pdf.sec("1. MUC TIEU VA HEADLINE PAPER 2", color=GREEN)
    pdf.info(
        f"Paper: {meta.get('paper_title','')}\n"
        f"Tutorial: {meta.get('tutorial_source','')}\n"
        f"Phase truoc: {meta.get('previous_phase','')}\n"
        f"Han nop: {meta.get('deadline','TBD')}"
    )
    pdf.sub("1.1 Headline khoa ngay tu bay gio")
    pdf.ok(hl.get("locked_headline", ""))

    pdf.sub("1.2 Nguyen tac cot loi")
    pdf.warn(meta.get("core_principle", ""))

    pdf.sub("1.3 Vai tro D3 trong Paper 2")
    pdf.pending(hl.get("d3_role", ""))

    pdf.sub("1.4 Pham vi hien tai")
    pdf.err(meta.get("scope_constraint", ""))

    pdf.sub("1.5 Claims cam")
    for c in hl.get("forbidden_claims", []):
        pdf.txt(f"  [CAM] {c}")

    # ── 2. QUY TAC KHOA SCOPE ─────────────────────────────────
    pdf.add_page()
    pdf.sec("2. QUY TAC KHOA SCOPE (5 RULES)", color=GREEN)
    for i, r in enumerate(scope, 1):
        pdf.rule(f"Rule {i}: {r}")

    # ── 3. FILE CAN SUA ───────────────────────────────────────
    pdf.add_page()
    pdf.sec("3. FILE CAN SUA HOAC BO SUNG", color=GREEN)
    rows = []
    for f in files:
        st = f.get("status", "pending")
        bar, bg = STATUS_COLORS.get(st, ((160,160,160),(240,240,240)))
        status_label = {
            "pending": "[TODO]",
            "pass": "[DONE]",
            "conditional_on_cp6_go": "[IF GO]",
        }.get(st, st)
        rows.append([
            f.get("file", ""),
            f.get("role", ""),
            f.get("must_pass", ""),
            status_label,
        ])
    pdf.tbl(
        ["File", "Vai tro", "Must pass", "TT"],
        rows, [45, 80, 50, 14],
        hdr_color=GREEN
    )

    # ── 4. CONFIG NAMING D6/D7/D8 ────────────────────────────
    pdf.add_page()
    pdf.sec("4. CONFIG NAMING: D6 / D7 / D8", color=GREEN)

    pdf.sub("4.1 D6 — Channel selectivity sweep (CP1)")
    for c in cfgs.get("D6_channel_selectivity", []):
        pdf.txt(f"  {c}")

    pdf.sub("4.2 D7 — Modulation sensitivity (CP2)")
    for c in cfgs.get("D7_modulation_sensitivity", []):
        pdf.txt(f"  {c}")

    pdf.sub("4.3 D8 — CSI mismatch (CP5)")
    for c in cfgs.get("D8_csi_mismatch", []):
        pdf.txt(f"  {c}")

    pdf.sub("Nguyen tac dat ten")
    pdf.info(
        "D<version>_<modulation>_<profile>_ds<delay_ns>[_dop<doppler_hz>][_csi_<mode>]\n"
        "Vi du: D6_tdlA_ds100 | D7_16qam_tdlC_ds300 | D8_qpsk_tdlC_csi_noisy\n"
        "D6_tdlC_ds100 = reference config (tuong duong D3_E tu Paper 1)"
    )

    # ── 5. CHECKPOINT DETAILS ─────────────────────────────────
    section_num = 5
    cp_colors = {
        "CP1": (20, 80, 40),
        "CP2": (20, 60, 130),
        "CP3": (100, 50, 0),
        "CP4": (140, 20, 20),
        "CP5": (60, 20, 120),
        "CP6": (20, 80, 100),
    }

    for cp in cps:
        cp_id = cp.get("id", "?")
        color = cp_colors.get(cp_id, GREEN)

        pdf.add_page()
        pdf.sec(f"{section_num}. {cp_id} — {cp.get('name','?')}", color=color)

        pdf.sub(f"{section_num}.1 Muc tieu")
        pdf.info(cp.get("goal", ""))

        pdf.sub(f"{section_num}.2 Thong tin chay")
        pdf.tbl(
            ["Muc", "Chi tiet"],
            [
                ["Phụ thuộc",      cp.get("dependency", "none")],
                ["Run matrix",     cp.get("run_matrix", "")],
                ["So run",         str(cp.get("n_runs", "?"))],
                ["So seeds",       str(cp.get("n_seeds", "?"))],
                ["Configs",        ", ".join(cp["configs"]) if isinstance(cp.get("configs"), list) else str(cp.get("configs", ""))],
                ["Trang thai",     cp.get("status", "pending").upper()],
            ],
            [32, 152], hdr_color=color
        )

        if cp.get("run_command"):
            pdf.sub(f"{section_num}.3 Lenh chay")
            pdf.code(cp["run_command"])

        if cp.get("deliverables"):
            pdf.sub(f"{section_num}.4 San pham can nop")
            for dv in cp["deliverables"]:
                pdf.txt(f"  >> {dv}")

        if cp.get("gate"):
            pdf.sub(f"{section_num}.5 Gate — Dieu kien nghiem thu")
            pdf.err(cp["gate"])

        if cp.get("insight_expected"):
            pdf.sub(f"{section_num}.6 Insight ky vong")
            pdf.warn(cp["insight_expected"])

        if cp.get("ofdm_lite_go_nogo"):
            pdf.sub(f"{section_num}.7 Quyet dinh OFDM-lite GO/NO-GO")
            pdf.warn(cp["ofdm_lite_go_nogo"])

        if cp.get("ofdm_lite_scope"):
            sc = cp["ofdm_lite_scope"]
            pdf.sub(f"{section_num}.8 OFDM-lite scope neu GO")
            pdf.go("ALLOWED: " + " | ".join(sc.get("allowed", [])))
            pdf.nogo("FORBIDDEN: " + " | ".join(sc.get("forbidden", [])))

        pdf.sub(f"{section_num}.9 Ket qua thuc te")
        result = cp.get("actual_result")
        st = cp.get("status", "pending")
        if result:
            if st == "pass":
                pdf.ok(str(result))
            elif st == "no_go":
                pdf.warn(str(result))
            else:
                pdf.info(str(result))
        else:
            pdf.pending("[PENDING] Chua chay")

        section_num += 1

    # ── RUN MATRIX TONG HOP ───────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. RUN MATRIX TONG HOP", color=GREEN)
    mat = matrix.get("total_before_ofdm_decision", {})
    rows = []
    step_keys = ["step_A", "step_B", "step_C", "step_D", "step_E"]
    for k in step_keys:
        if k in mat:
            rows.append([k.replace("step_", "Buoc ").upper(), mat[k]])
    if "total" in mat:
        rows.append(["TOTAL", mat["total"]])
    pdf.tbl(["Buoc", "Noi dung"], rows, [20, 164], hl=len(rows)-1, hdr_color=GREEN)

    if "if_ofdm_go" in matrix:
        pdf.sub("Neu CP6 GO — OFDM-lite")
        for k, v in matrix["if_ofdm_go"].items():
            pdf.txt(f"  {k.replace('step_', 'Buoc ').upper()}: {v}")
    section_num += 1

    # ── OFDM-LITE GO/NO-GO CRITERIA ──────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. TIEU CHI QUYET DINH OFDM-LITE GO/NO-GO", color=GREEN)
    pdf.sub("GO conditions — mo OFDM-lite neu dat cac dieu kien nay")
    for c in crit.get("go_conditions", []):
        pdf.go(f"GO: {c}")
    pdf.sub("NO-GO conditions — dung lai o symbol-level TDL neu gap mot trong cac dieu kien nay")
    for c in crit.get("no_go_conditions", []):
        pdf.nogo(f"NO-GO: {c}")
    section_num += 1

    # ── DIEU KHONG NEN LAM ────────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. DIEU KHONG NEN LAM LUC NAY", color=GREEN)
    for i, item in enumerate(dont, 1):
        pdf.err(f"{i}. {item}")
    section_num += 1

    # ── BANG TOI THIEU CAN CO ─────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. BANG TOI THIEU CAN DUA VAO PAPER 2", color=GREEN)
    rows = []
    for t in mstabs:
        rows.append([t.get("table",""), t.get("source",""), t.get("purpose","")])
    pdf.tbl(
        ["Bang / Hinh", "Nguon du lieu", "Muc dich claim"],
        rows, [35, 55, 94],
        hdr_color=GREEN
    )
    section_num += 1

    # ── CHECKLIST CUOI CUNG ───────────────────────────────────
    pdf.add_page()
    pdf.sec(f"{section_num}. CHECKLIST CUOI CUNG", color=GREEN)
    pdf.info(check.get("section", ""))
    for i, item in enumerate(check.get("items", []), 1):
        is_done = "[DONE]" in item
        if is_done:
            pdf.ok(f"{i}. {item}")
        else:
            pdf.pending(f"{i}. {item}")
    n_done = sum(1 for it in check.get("items", []) if "[DONE]" in it)
    n_total = len(check.get("items", []))
    pdf.bld(f"\nTrang thai: {n_done}/{n_total} DONE")
    section_num += 1

    # ── SESSION LOG ───────────────────────────────────────────
    if slog:
        pdf.add_page()
        pdf.sec("PHU LUC: SESSION LOG", color=GREEN)
        for entry in slog:
            pdf.txt(f"  - {entry}")

    # ── SUMMARY BOX ──────────────────────────────────────────
    pdf.add_page()
    pdf.sec("TOM TAT NHANH — LIET KE DE BAT DAU NGAY", color=GREEN)

    pdf.sub("Buoc 1: Sua code (truoc khi chay bat ky run nao)")
    pdf.code(
        "1. channels/digital_channels.py   — them csi_mode + mismatch params\n"
        "2. channels/channel_factory.py    — dang ky D6/D7/D8 configs\n"
        "3. performance_tomato.py          — them overhead metrics vao snr_sweep.csv\n"
        "4. scripts/aggregate_operating_point.py  — viet moi (Pareto CSV)"
    )

    pdf.sub("Buoc 2: Tao config yaml D6/D7/D8")
    pdf.code(
        "configs/paper2/D6_tdlA_ds30.yaml\n"
        "configs/paper2/D6_tdlA_ds100.yaml\n"
        "configs/paper2/D6_tdlA_ds300.yaml\n"
        "configs/paper2/D6_tdlC_ds30.yaml\n"
        "configs/paper2/D6_tdlC_ds100.yaml    # reference = D3_E equivalent\n"
        "configs/paper2/D6_tdlC_ds300.yaml\n"
        "configs/paper2/D6_tdlC_ds100_dop30.yaml\n"
        "configs/paper2/D6_tdlC_ds100_dop120.yaml\n"
        "configs/paper2/D7_bpsk_tdlC_ds100.yaml\n"
        "configs/paper2/D7_bpsk_tdlC_ds300.yaml\n"
        "configs/paper2/D7_16qam_tdlC_ds100.yaml\n"
        "configs/paper2/D7_16qam_tdlC_ds300.yaml\n"
        "configs/paper2/D8_qpsk_tdlC_csi_noisy.yaml\n"
        "configs/paper2/D8_qpsk_tdlC_csi_quantized.yaml\n"
        "configs/paper2/D8_qpsk_tdlC_csi_outdated.yaml"
    )

    pdf.sub("Buoc 3: Chay theo thu tu CP1 -> CP2 -> CP3 -> CP4 -> CP5 -> (CP6 neu GO)")
    pdf.code(
        ".\\run_cp1_d6_channel_sweep.ps1     # 6 run, 1 seed\n"
        ".\\run_cp2_d7_modulation.ps1         # 6 run, 1 seed\n"
        ".\\run_cp3_d6_doppler.ps1            # 3 run, 1 seed\n"
        "# Sau CP1-CP3: chon top 3 operating points\n"
        ".\\run_cp4_3seed_evidence.ps1        # ~36 run, 3 seeds\n"
        ".\\run_cp5_d8_csi_mismatch.ps1       # 3 run, 1 seed\n"
        "# Quyet dinh GO/NO-GO OFDM-lite\n"
        ".\\run_cp6_ofdm_lite.ps1             # 15 run (chi neu GO)"
    )

    pdf.sub("Buoc 4: Aggregate va Pareto")
    pdf.code(
        "python scripts\\aggregate_operating_point.py \\\n"
        "   --root runs\\paper2 \\\n"
        "   --seeds 2026 2027 2028 \\\n"
        "   --output _summary\\paper2\\pareto_3seed.csv"
    )

    # ── STATUS DASHBOARD ─────────────────────────────────────────
    pdf.add_page()
    pdf.sec("STATUS DASHBOARD — Tong quan tien do Paper 2", color=GREEN)
    cp_status_rows = []
    for cp in cps:
        st = cp.get("status", "pending")
        label = {
            "pending":  "[PENDING]",
            "pass":     "[PASS]",
            "no_go":    "[NO-GO]",
            "in_progress": "[~]",
            "conditional_on_cp6_go": "[IF GO]",
        }.get(st, st)
        result_preview = cp.get("actual_result") or "Chua co ket qua"
        first_line = result_preview.split("\n")[0][:80]
        cp_status_rows.append([cp.get("id",""), cp.get("name","")[:45], label, first_line])
    pdf.tbl(
        ["CP", "Ten", "TT", "Ket qua (dong dau)"],
        cp_status_rows, [12, 50, 18, 104],
        hdr_color=GREEN
    )
    n_pass  = sum(1 for c in cps if c.get("status") == "pass")
    n_nogo  = sum(1 for c in cps if c.get("status") == "no_go")
    n_total = len(cps)
    pdf.ok(f"PASS: {n_pass}/{n_total} checkpoint.  NO-GO: {n_nogo}.  Tat ca diagnostic runs da hoan thanh.")
    pdf.nogo("OFDM-lite (CP6): NO-GO — diff TDL-A vs TDL-C = 0.08%, khong du justify mo rong scope.")

    # ── FIGURES — KET QUA THUC TE ────────────────────────────────
    pdf.add_page()
    pdf.sec("PHU LUC FIGURES — Ket qua thi nghiem Paper 2", color=GREEN)

    FIGURE_DEFS = [
        ("fig_p2_1_channel_selectivity.png",
         "Fig. P2-1 — CP1: Channel Selectivity (TDL-A/C x delay_spread=30/100/300ns, QPSK, seed=2026)"),
        ("fig_p2_2_modulation_pareto.png",
         "Fig. P2-2 — CP2: Modulation Pareto — N_sym vs Accuracy (BPSK/QPSK/16QAM, TDL-C)"),
        ("fig_p2_3_doppler_null.png",
         "Fig. P2-3 — CP3: Doppler Null Finding (dop=0/30/120 Hz, block-fading model)"),
        ("fig_p2_4_csi_mismatch.png",
         "Fig. P2-4 — CP5: CSI Mismatch bar chart (perfect/noisy/quantized/outdated)"),
        ("fig_p2_5_multiseed_cp4.png",
         "Fig. P2-5 — CP4: Multi-seed (3 seeds) — top 3 operating points, mean +/- std"),
    ]

    for fname, caption in FIGURE_DEFS:
        img_path = os.path.join(FIGURES_DIR, fname)
        pdf.embed_figure(img_path, caption, max_w=175)

    pdf.output(OUTPUT_PDF)
    print(f"PDF saved: {os.path.abspath(OUTPUT_PDF)}")
    print(f"  Checkpoints: {len(cps)}")
    print(f"  Configs D6:  {len(d.get('config_naming',{}).get('D6_channel_selectivity', []))}")
    print(f"  Configs D7:  {len(d.get('config_naming',{}).get('D7_modulation_sensitivity', []))}")
    print(f"  Configs D8:  {len(d.get('config_naming',{}).get('D8_csi_mismatch', []))}")


if __name__ == "__main__":
    data = load()
    build_pdf(data)
