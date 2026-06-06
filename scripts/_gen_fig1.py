"""Generate redesigned fig1_pipeline_diagram.png in minimalist academic style."""
import os, shutil
os.chdir(r'C:\Users\longt\Desktop\ICNLAB\Leach_C_Main\Vision_tomato_3gpp_code_fixed')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path

OUT = Path('runs/digital_rel19/_summary')
CHECKLIST = Path('runs/digital_rel19/submit_checklist')

# ── palette ───────────────────────────────────────────────────────────────────
FILL  = '#EFEFEF'
BORD  = '#2C2C2C'
TEXT  = '#111111'
ARW   = '#333333'
GRP   = '#999999'
CSI_C = '#884444'
NOTE  = '#666666'
LW    = 0.9
ALW   = 0.85

BW  = 1.75   # standard box width
BH  = 0.68   # box height
GAP = 0.38   # horizontal gap between boxes
YT  = 3.85   # top row y-center
YB  = 2.00   # bottom row y-center

# 6 equally-spaced column x-positions
xs = [0.30 + i * (BW + GAP) for i in range(6)]
# xs ≈ [0.30, 2.43, 4.56, 6.69, 8.82, 10.95] ; right edge last = 12.70

fig, ax = plt.subplots(figsize=(15, 5.5))
ax.set_xlim(0, 15); ax.set_ylim(0, 5.5); ax.axis('off')
fig.patch.set_facecolor('white')
ax.set_facecolor('white')


def box(xl, yc, w=BW, h=BH, text='', fs=8.0):
    p = mpatches.FancyBboxPatch((xl, yc - h / 2), w, h,
                                boxstyle="square,pad=0",
                                linewidth=LW, edgecolor=BORD, facecolor=FILL)
    ax.add_patch(p)
    ax.text(xl + w / 2, yc, text,
            ha='center', va='center', fontsize=fs, color=TEXT, linespacing=1.35)


def harrow(x1, y, x2, color=ARW, lw=ALW):
    ax.annotate('', xy=(x2, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle='->', color=color, lw=lw, mutation_scale=7))


def dashed_rect(x0, y0, x1, y1, label='', label_above=True):
    r = mpatches.FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                boxstyle="square,pad=0",
                                linewidth=0.7, edgecolor=GRP, facecolor='none',
                                linestyle='dashed')
    ax.add_patch(r)
    if label:
        ly = y1 + 0.06 if label_above else y0 - 0.06
        va = 'bottom' if label_above else 'top'
        ax.text((x0 + x1) / 2, ly, label,
                ha='center', va=va, fontsize=6.8, color=GRP, style='italic')


def note(x, y, t, color=NOTE, ha='center', fs=6.8, va='center'):
    ax.text(x, y, t, ha=ha, va=va, fontsize=fs, color=color, style='italic')


# ── TOP ROW: Semantic Encoder (Transmitter) ───────────────────────────────────
top_labels = [
    "Input image\n$x_i$",
    "MobileNetV3-Small\nshared encoder  $f_{\\theta}$",
    "Feature vector\n$u_i$",
    "Gating network\n$\\pi_i$  (CSI-aware)",
    "Top-$k$ selection\n$\\mathcal{K}_i$  $(K{=}24)$",
    "VQ codebook\n$(M{=}256,\\;b{=}8)$",
]
for xl, lbl in zip(xs, top_labels):
    box(xl, YT, text=lbl)
for i in range(5):
    harrow(xs[i] + BW, YT, xs[i+1])

note(xs[5] + BW / 2, YT - BH / 2 - 0.35, "192 source bits  ($K{\\times}b$)")

# ── U-SHAPE CONNECTOR (right side: top -> bottom) ─────────────────────────────
x_r = xs[-1] + BW       # 12.70 — right edge of last top box
x_conn = x_r + 0.48     # 13.18 — outer arm
ax.plot([x_r, x_conn, x_conn, x_r + 0.04],
        [YT,  YT,     YB,    YB],
        color=ARW, lw=ALW, solid_capstyle='round', zorder=2)
harrow(x_conn + 0.02, YB, x_r, color=ARW)
note(x_conn + 0.22, (YT + YB) / 2, "192 bits\n-> channel", ha='left', fs=6.8)

# ── BOTTOM ROW: Physical Channel + Receiver (arrows go RIGHT->LEFT) ───────────
# Box order left-to-right: Pred. | bits->idx | Demod | TDL-C | QPSK Mod | Rep.Code
bot_labels = [
    "8-class\nPrediction",
    "bits $\\to$ index\n(lookup)",
    "QPSK\nDemodulator",
    "TR38901 TDL-C\n(3.5 GHz, 100 ns)",
    "QPSK\nModulator",
    "Rep. Code\n$\\rho = 1$",
]
for xl, lbl in zip(xs, bot_labels):
    box(xl, YB, text=lbl)

# arrows pointing LEFT (from right box i+1 to left box i)
for i in range(5):
    harrow(xs[i+1], YB, xs[i] + BW)

# ── CSI FEEDBACK: TDL-C (bot idx 3) -> Gating network (top idx 3) ─────────────
# Both share the same x-center xs[3] + BW/2
x_csi = xs[3] + BW / 2
ax.annotate('', xy=(x_csi, YT - BH / 2 - 0.02),
            xytext=(x_csi, YB + BH / 2 + 0.02),
            arrowprops=dict(arrowstyle='->', color=CSI_C, lw=ALW + 0.15,
                            linestyle='dashed', mutation_scale=7))
note(x_csi + 0.18, (YT + YB) / 2,
     "CSI\n$[\\tau_{rms},\\,K,\\,\\nu_d,\\,\\widehat{SNR}]$",
     color=CSI_C, ha='left', fs=6.5)

# ── GROUP DASHED BORDERS ──────────────────────────────────────────────────────
pad = 0.15
# Semantic Encoder (entire top row)
dashed_rect(xs[0] - pad, YT - BH / 2 - pad,
            xs[-1] + BW + pad, YT + BH / 2 + pad,
            "Semantic Encoder — Transmitter")

# Physical Channel: QPSK Mod (idx 4) + TDL-C (idx 3)
dashed_rect(xs[3] - pad, YB - BH / 2 - pad,
            xs[4] + BW + pad, YB + BH / 2 + pad,
            "Physical Channel (3GPP TR38901 TDL-C)", label_above=False)

# Semantic Decoder: Demod (idx 2) + bits->idx (idx 1)
dashed_rect(xs[1] - pad, YB - BH / 2 - pad,
            xs[2] + BW + pad, YB + BH / 2 + pad,
            "Semantic Decoder — Receiver", label_above=False)

# ── BOTTOM COMPARISON FOOTNOTE ─────────────────────────────────────────────────
y_line = 0.72
ax.plot([0.30, 13.50], [y_line, y_line], color='#CCCCCC', lw=0.7, ls='--')
ax.text(0.30, y_line - 0.18,
        "Baseline:  MobileNetV3-Small + single dense classifier head",
        ha='left', va='top', fontsize=7.0, color='#666666')
ax.text(13.50, y_line - 0.18,
        "Proposed:  shared encoder + CSI-adaptive top-$k$ gate "
        "+ VQ tokens + channel-robust lookup",
        ha='right', va='top', fontsize=7.0, color='#111111')

# ── TITLE ──────────────────────────────────────────────────────────────────────
ax.set_title(
    'Fig. 1  Digital Semantic Communication End-to-End Pipeline\n'
    'Encoder: MobileNetV3-Small + CSI gate + VQ ($M{=}256$) '
    '| Channel: TR38901 TDL-C QPSK | Decoder: bit-index lookup',
    fontsize=9.5, pad=5, color='#111111')

fig.savefig(str(OUT / 'fig1_pipeline_diagram.png'), dpi=180, bbox_inches='tight')
plt.close(fig)

shutil.copy(str(OUT / 'fig1_pipeline_diagram.png'),
            str(CHECKLIST / 'fig1_pipeline_diagram.png'))
print("OK  saved fig1_pipeline_diagram.png  (redesigned)")
