"""Generate 1920x1080 slides for the LUMINAi explainer video.

All numbers come from the verified notebook / README results; the class
distribution and the example preamble are recomputed from the local dataset.
Run with the LUMINAi venv (matplotlib available).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "video" / "assets" / "generated"
OUT.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(REPO / "src"))
from luminai.dataset import address_group_counts, load_dataset  # noqa: E402
from luminai.bursts import read_burst  # noqa: E402
from luminai.features import preamble_magnitude, preamble_phase_increments  # noqa: E402

RECORDINGS = REPO / "iq_recordings"

W, H, DPI = 1920, 1080, 120
BG = "#0F172A"
SURFACE = "#1E293B"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"
DIM = "#64748B"
CYAN = "#22D3EE"
VIOLET = "#7C3AED"
AMBER = "#F59E0B"
GREEN = "#10B981"
RED = "#EF4444"
BLUE = "#3B82F6"
GRID = "#334155"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "text.color": TEXT,
    "axes.labelcolor": TEXT,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.edgecolor": GRID,
    "figure.facecolor": BG,
    "axes.facecolor": BG,
})


def canvas():
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis("off")
    fig.patch.set_facecolor(BG)
    return fig, ax


def save(fig, name):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    def boxes():
        found = []
        for axis in fig.axes:
            if not axis.axison:
                continue
            texts = list(axis.texts)
            if axis.get_title():
                texts.append(axis.title)
            x0, x1 = axis.get_xlim()
            y0, y1 = axis.get_ylim()
            for tick in axis.get_xticklabels():
                if x0 <= tick.get_position()[0] <= x1:
                    texts.append(tick)
            for tick in axis.get_yticklabels():
                if y0 <= tick.get_position()[1] <= y1:
                    texts.append(tick)
            if axis.get_xlabel():
                texts.append(axis.xaxis.label)
            if axis.get_ylabel():
                texts.append(axis.yaxis.label)
            for artist in texts:
                if artist.get_text().strip() and artist.get_visible():
                    found.append((artist.get_text()[:40], artist.get_window_extent(renderer=renderer)))
        return found

    problems = []
    items = boxes()
    for text, bb in items:
        if bb.x0 < 18 or bb.x1 > W - 18 or bb.y0 < 14 or bb.y1 > H - 10:
            problems.append(f"out of frame: {text!r} x=({bb.x0:.0f},{bb.x1:.0f}) y=({bb.y0:.0f},{bb.y1:.0f})")
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][1], items[j][1]
            overlap_w = min(a.x1, b.x1) - max(a.x0, b.x0)
            overlap_h = min(a.y1, b.y1) - max(a.y0, b.y0)
            if overlap_w > 2 and overlap_h > 2:
                problems.append(f"text overlap: {items[i][0]!r} <> {items[j][0]!r}")
    for message in problems:
        print(f"  !! {name}: {message}")

    fig.savefig(OUT / name, dpi=DPI, facecolor=BG)
    plt.close(fig)
    print("wrote", name, "" if not problems else f"({len(problems)} warnings)")


def kicker(ax, text, color=CYAN, y=8.55):
    ax.text(0.8, y, text.upper(), fontsize=13, color=color, weight="bold")


def title(ax, text, y=8.15, size=36, color=TEXT):
    ax.text(0.8, y, text, fontsize=size, color=color, weight="bold", va="top", linespacing=1.25)


def head(ax, kick, text, size=36, y=8.15):
    kicker(ax, kick)
    title(ax, text, y=y, size=size)


def box(ax, x, y, w, h, fc=SURFACE, ec=GRID, lw=1.2, radius=0.12):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(patch)
    return patch


def footnote(ax, text, y=0.7, color=MUTED, size=14):
    ax.text(0.8, y, text, fontsize=size, color=color)


def draw_runs(ax, x, y, runs, size=26, highlight=AMBER):
    """Draw monospace text runs left to right; highlight one run with a box."""
    fig = ax.figure
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    scale = 16.0 / W  # data units per pixel (axes span 0..16 over 1920 px)
    cursor = x
    for text, color, weight, is_highlight in runs:
        obj = ax.text(cursor, y, text, fontsize=size, family="DejaVu Sans Mono",
                      color=color, weight=weight, va="center")
        width = obj.get_window_extent(renderer=renderer).width * scale
        if is_highlight:
            ax.add_patch(Rectangle((cursor - 0.04, y - 0.34), width + 0.08, 0.68,
                                   facecolor=highlight, alpha=0.26, edgecolor=highlight, lw=1.0))
            obj.set_zorder(5)
        cursor += width
    return cursor


# ------------------------------------------------------------------ 01 title
fig, ax = canvas()
ax.add_patch(Rectangle((0, 0), 0.16, 9, facecolor=CYAN))
kicker(ax, "LUMINAi challenge  |  ADS-B transmitter identification")
ax.text(0.8, 7.45, "Can a radio fingerprint\nan aircraft?", fontsize=54,
        color=TEXT, weight="bold", va="top", linespacing=1.25)
ax.text(0.8, 4.85,
        "Predicting the 24-bit ICAO address from a 120 us IQ burst,\nwithout reading the message payload.",
        fontsize=23, color=MUTED, va="top", linespacing=1.55)
ax.text(0.8, 2.95, "Receive only.  Never transmit on 1090 MHz.",
        fontsize=21, color=AMBER, weight="bold")
ax.text(0.8, 2.25, "Friday presentation  |  reproducible notebook, honest evaluation",
        fontsize=15, color=DIM)
save(fig, "01_title.png")

# --------------------------------------------------------- 02 burst anatomy
fig, ax = canvas()
head(ax, "Definition  |  one ADS-B burst", "480 samples = 120 us", size=34)

x0, x1 = 0.9, 15.1
ybot, ytop = 4.85, 5.85
ax.add_patch(Rectangle((x0, ybot), x1 - x0, ytop - ybot, facecolor="#0B1220", edgecolor=GRID, lw=1.2))
pre_end = x0 + (x1 - x0) * 32 / 480
a0 = x0 + (x1 - x0) * 64 / 480
a1 = x0 + (x1 - x0) * 160 / 480
ax.add_patch(Rectangle((x0, ybot), pre_end - x0, ytop - ybot, facecolor=CYAN, alpha=0.92))
ax.add_patch(Rectangle((pre_end, ybot), x1 - pre_end, ytop - ybot, facecolor=GRID, alpha=0.6))
ax.add_patch(Rectangle((a0, ybot), a1 - a0, ytop - ybot, facecolor=RED, alpha=0.85))

# preamble label sits above the bar, with a leader line: the bar is only 32/480 wide
ax.plot([(x0 + pre_end) / 2, (x0 + pre_end) / 2], [ytop + 0.06, 6.22], color=CYAN, lw=1.1)
ax.text(x0, 6.38, "PREAMBLE  |  32 samples  |  8 us", fontsize=16, color=CYAN, weight="bold", va="bottom")

ax.text((a0 + a1) / 2, (ytop + ybot) / 2, "ICAO", ha="center", va="center",
        fontsize=11, weight="bold", color="white")
ax.text((a1 + x1) / 2, (ytop + ybot) / 2, "DATA BLOCK  |  448 samples  |  112 bits",
        ha="center", va="center", fontsize=16, weight="bold", color=TEXT)

for xv, lab in [(x0, "0"), (pre_end, "32"), (a0, "64"), (a1, "160"), (x1, "480")]:
    ax.plot([xv, xv], [ybot - 0.12, ybot], color=MUTED, lw=1)
    ax.text(xv, ybot - 0.36, lab, ha="center", fontsize=12, color=MUTED)
ax.text(0.9, 4.12, "samples 64-160 can carry the 24-bit address",
        fontsize=13, color=RED)
ax.text(9.3, 4.12, "sample index  |  4 samples per microsecond", fontsize=13, color=MUTED)

box(ax, 0.9, 1.55, 6.9, 1.35, fc=SURFACE, ec=CYAN)
ax.text(1.2, 2.58, "PREAMBLE FEATURES", fontsize=14, color=CYAN, weight="bold")
ax.text(1.2, 2.06, "32 magnitudes + 31 phase increments", fontsize=15, color=TEXT)
ax.text(1.2, 1.74, "used by the honest model", fontsize=12.5, color=MUTED)

box(ax, 8.2, 1.55, 6.9, 1.35, fc=SURFACE, ec=RED)
ax.text(8.5, 2.58, "DATA BLOCK", fontsize=14, color=RED, weight="bold")
ax.text(8.5, 2.06, "excluded from honest features", fontsize=15, color=TEXT)
ax.text(8.5, 1.74, "it can contain the label", fontsize=12.5, color=MUTED)

footnote(ax, "A burst is 480 complex samples: 120 microseconds at 4 samples per microsecond.", y=0.85, size=13)
save(fig, "02_burst_anatomy.png")

# ----------------------------------------------------------- 03 label card
fig, ax = canvas()
head(ax, "Definition  |  the label",
     "The label is the ICAO address,\nnot the aircraft model", size=34)

draw_runs(ax, 0.9, 5.95, [
    ("8D ", MUTED, "normal", False),
    ("3F54D2", CYAN, "bold", True),
    (" 9924080C405015D8DD3F", MUTED, "normal", False),
], size=26)

ax.text(0.9, 5.05,
        "8D marks a DF17 frame.  The next six hex digits are the 24-bit ICAO address.",
        fontsize=16, color=TEXT)
ax.text(0.9, 4.62,
        "The rest is position, velocity or status payload, plus parity.",
        fontsize=14, color=MUTED)

box(ax, 0.9, 2.75, 6.6, 1.3, fc=SURFACE, ec=CYAN)
ax.text(1.2, 3.75, "3F54D2", fontsize=28, color=CYAN, weight="bold", family="DejaVu Sans Mono")
ax.text(1.2, 3.12, "one of 40 addresses in the dataset", fontsize=13, color=MUTED)

box(ax, 7.9, 2.75, 7.2, 1.3, fc=SURFACE, ec=AMBER)
ax.text(8.2, 3.75, "Boeing / Airbus?", fontsize=25, color=AMBER, weight="bold")
ax.text(8.2, 3.12, "not present in the IQ data", fontsize=13, color=MUTED)

footnote(ax, "Label rule: DF17 only  |  message[2:8] as hexadecimal", y=1.9, size=14)
save(fig, "03_label.png")

# --------------------------------------------------------------- 04 groups
fig, ax = canvas()
head(ax, "Definition  |  leakage control",
     "Split whole capture groups, not individual bursts", size=33)

rows = [
    ("recording A", 1.0, 3.2, "Group 1"),
    ("recording B", 2.0, 3.9, "Group 1"),
    ("recording C", 3.5, 5.2, "Group 1"),
    ("recording D", 6.0, 8.3, "Group 2"),
    ("recording E", 7.1, 9.0, "Group 2"),
]
GX, GSCALE = 4.5, 1.12
for i, (name, s, e, group) in enumerate(rows):
    y = 6.05 - i * 0.62
    color = CYAN if group == "Group 1" else VIOLET
    ax.add_patch(Rectangle((GX + s * GSCALE, y), (e - s) * GSCALE, 0.34,
                           facecolor=color, alpha=0.88))
    ax.text(GX - 0.2, y + 0.17, name, ha="right", va="center", fontsize=12, color=MUTED)

boundary = GX + 5.2 * GSCALE + 0.28
ax.plot([boundary, boundary], [3.42, 6.55], color=RED, lw=1.5, ls="--")
ax.text(boundary + 0.15, 6.62, "group boundary", fontsize=12, color=RED)
ax.text(GX, 3.42, "time  |  overlapping recordings share a receiver session",
        fontsize=13, color=MUTED, va="top")

box(ax, 0.9, 1.35, 6.9, 1.35, fc=SURFACE, ec=CYAN)
ax.text(1.2, 2.4, "TRAIN  |  34 groups", fontsize=19, color=CYAN, weight="bold")
ax.text(1.2, 1.85, "1,300 bursts", fontsize=16, color=TEXT)

box(ax, 8.2, 1.35, 6.9, 1.35, fc=SURFACE, ec=VIOLET)
ax.text(8.5, 2.4, "TEST  |  13 groups", fontsize=19, color=VIOLET, weight="bold")
ax.text(8.5, 1.85, "307 bursts  |  untouched until the end", fontsize=16, color=TEXT)
save(fig, "04_groups.png")

# ------------------------------------------------------------- 05 pipeline
fig, ax = canvas()
head(ax, "Solution  |  the pipeline",
     "From IQ recording to one honest test score", size=33)

steps = [
    ("1", "Load IQ", "140 recordings"),
    ("2", "Detect bursts", "3,005 detections"),
    ("3", "DF17 filter", "2,265 frames, 40 ICAO addresses"),
    ("4", "Preamble features", "63 numbers, no data block"),
    ("5", "Group-disjoint split", "1,300 train / 307 test"),
    ("6", "Grouped cross-validation", "select k and C on train only"),
    ("7", "One test run", "accuracy, macro F1, audit"),
]
y = 6.35
for i, (num, label, detail) in enumerate(steps):
    color = CYAN if i < 6 else GREEN
    box(ax, 0.9, y, 14.1, 0.54, fc=SURFACE, ec=color, lw=1.1)
    ax.add_patch(plt.Circle((1.28, y + 0.27), 0.18, color=color))
    ax.text(1.28, y + 0.27, num, ha="center", va="center", fontsize=11, weight="bold", color=BG)
    ax.text(1.7, y + 0.27, label, fontsize=15.5, weight="bold", va="center", color=TEXT)
    ax.text(14.85, y + 0.27, detail, fontsize=13, va="center", ha="right", color=MUTED)
    y -= 0.71

ax.text(0.9, 1.15, "Hyperparameters never see the test groups.", fontsize=15, color=AMBER)
save(fig, "05_pipeline.png")

# ------------------------------------------------------------- 06 features
fig, ax = canvas()
head(ax, "Solution  |  the honest fingerprint",
     "63 preamble features, zero payload", size=34)

recordings, detections = load_dataset(RECORDINGS, df17_only=True)
example = next(d for d in detections if d.icao == "3F54D2")
burst = read_burst(example, root=RECORDINGS)
magnitudes = preamble_magnitude(burst)
phase = preamble_phase_increments(burst)

ax_mag = fig.add_axes([0.085, 0.555, 0.865, 0.225])
ax_mag.bar(np.arange(32), magnitudes, color=CYAN, width=0.72)
ax_mag.set_xlim(-0.7, 31.7)
ax_mag.set_ylim(0, 1.12)
ax_mag.set_xticks([])
ax_mag.set_yticks([0, 0.5, 1.0])
ax_mag.tick_params(labelsize=10)
ax_mag.grid(axis="y", color=GRID, alpha=0.35)
for spine in ("top", "right"):
    ax_mag.spines[spine].set_visible(False)
ax_mag.set_title("32 preamble magnitudes, normalised by the preamble peak",
                 loc="left", fontsize=14, color=TEXT, pad=8)
ax_mag.text(31.6, 1.03, "peak = 1.0", ha="right", fontsize=10.5, color=MUTED)

ax_phase = fig.add_axes([0.085, 0.245, 0.865, 0.20])
ax_phase.bar(np.arange(31), phase, color=AMBER, width=0.72)
ax_phase.set_xlim(-0.7, 30.7)
ax_phase.set_ylim(-np.pi - 0.2, np.pi + 0.2)
ax_phase.set_xticks([])
ax_phase.set_yticks([-np.pi, 0, np.pi])
ax_phase.set_yticklabels(["-\u03c0", "0", "+\u03c0"])
ax_phase.tick_params(labelsize=10)
ax_phase.grid(axis="y", color=GRID, alpha=0.35)
for spine in ("top", "right"):
    ax_phase.spines[spine].set_visible(False)
ax_phase.set_title("31 phase increments between consecutive samples (radians)",
                   loc="left", fontsize=14, color=TEXT, pad=8)

figure_text = ("32 + 31 = 63 features  |  one real DF17 burst (3F54D2)  |  "
               "normalised by the preamble peak, so data-block amplitude cannot leak in")
ax.text(0.9, 0.95, figure_text, fontsize=13, color=MUTED)
save(fig, "06_features.png")

# ------------------------------------------------------------ 07 selection
fig, ax = canvas()
head(ax, "Solution  |  selection on train only",
     "Grouped 5-fold CV picks the model", size=34)

ax_cv = fig.add_axes([0.095, 0.30, 0.50, 0.44])
names = ["k-NN\nk = 21", "RBF SVM\nC = 1, gamma = scale"]
values = [0.052, 0.069]
bars = ax_cv.bar(names, values, color=[CYAN, VIOLET], width=0.48)
for bar, value in zip(bars, values):
    ax_cv.text(bar.get_x() + bar.get_width() / 2, value + 0.0025, f"{value:.3f}",
               ha="center", fontsize=19, weight="bold", color=TEXT)
ax_cv.set_ylim(0, 0.095)
ax_cv.set_ylabel("macro F1 (cross-validation)", fontsize=12)
ax_cv.tick_params(labelsize=12)
ax_cv.grid(axis="y", color=GRID, alpha=0.35)
for spine in ("top", "right"):
    ax_cv.spines[spine].set_visible(False)
ax_cv.set_title("score on the training groups only", loc="left", fontsize=12, color=MUTED, pad=8)

box(ax, 9.3, 2.95, 5.8, 2.85, fc="#111C33", ec=AMBER, lw=1.3)
ax.text(9.65, 5.35, "Test set", fontsize=18, color=AMBER, weight="bold")
ax.text(9.65, 4.92, "evaluated once.", fontsize=15, color=TEXT)
ax.text(9.65, 4.35, "Choosing the model by", fontsize=12.5, color=MUTED)
ax.text(9.65, 4.02, "its test score", fontsize=12.5, color=MUTED)
ax.text(9.65, 3.69, "is cheating.", fontsize=12.5, color=RED, weight="bold")

ax.text(0.9, 1.55, "k = 21 and C = 1 come from grouped CV, never from the 307 test bursts.",
        fontsize=14, color=MUTED)
save(fig, "07_selection.png")

# --------------------------------------------------------------- 08 results
fig, ax = canvas()
head(ax, "Results  |  held-out test",
     "Accuracy with grouped-bootstrap 95% CIs", size=33)

ax_acc = fig.add_axes([0.10, 0.30, 0.82, 0.44])
models = ["Majority\nbaseline", "k-NN\nk = 21", "RBF SVM\nC = 1"]
acc = [0.368, 0.326, 0.381]
lo = [0.000, 0.000, 0.000]
hi = [0.743, 0.548, 0.678]
colors = [MUTED, CYAN, VIOLET]
xp = np.arange(len(models))
ax_acc.bar(xp, acc, color=colors, width=0.5, zorder=2)
for i, (a, l, h) in enumerate(zip(acc, lo, hi)):
    ax_acc.plot([i, i], [l, h], color=TEXT, lw=2, zorder=3)
    ax_acc.plot([i - 0.10, i + 0.10], [h, h], color=TEXT, lw=2, zorder=3)
    ax_acc.plot([i - 0.10, i + 0.10], [l, l], color=TEXT, lw=2, zorder=3)
    ax_acc.text(i, h + 0.022, f"{a:.3f}", ha="center", fontsize=19, weight="bold", color=TEXT)
ax_acc.set_xticks(xp)
ax_acc.set_xticklabels(models, fontsize=13)
ax_acc.set_ylim(0, 0.86)
ax_acc.set_ylabel("accuracy", fontsize=12)
ax_acc.grid(axis="y", color=GRID, alpha=0.35, zorder=0)
for spine in ("top", "right"):
    ax_acc.spines[spine].set_visible(False)

ax.text(0.9, 1.55, "The intervals overlap: no conclusive difference with 13 test groups.",
        fontsize=15, color=AMBER)
save(fig, "08_results.png")

# -------------------------------------------------------------- 09 overfit
fig, ax = canvas()
head(ax, "Results  |  overfitting check",
     "Training accuracy is not evidence", size=34)

ax_gap = fig.add_axes([0.13, 0.30, 0.70, 0.42])
groups = ["k-NN  k = 21", "RBF SVM  C = 1"]
train = [0.391, 0.581]
val = [0.165, 0.234]
xp = np.arange(2)
w = 0.30
b1 = ax_gap.bar(xp - w / 2, train, w, label="train accuracy", color=VIOLET)
b2 = ax_gap.bar(xp + w / 2, val, w, label="validation accuracy", color=CYAN)
for bars in (b1, b2):
    for bar in bars:
        ax_gap.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.012,
                    f"{bar.get_height():.3f}", ha="center", fontsize=15,
                    weight="bold", color=TEXT)
ax_gap.set_xticks(xp)
ax_gap.set_xticklabels(groups, fontsize=12.5)
ax_gap.set_ylim(0, 0.72)
ax_gap.set_ylabel("accuracy", fontsize=12)
ax_gap.legend(fontsize=11.5, facecolor=SURFACE, edgecolor=GRID, labelcolor=TEXT, loc="upper right")
ax_gap.grid(axis="y", color=GRID, alpha=0.35)
for spine in ("top", "right"):
    ax_gap.spines[spine].set_visible(False)
ax_gap.set_title("same model, two different numbers", loc="left", fontsize=12, color=MUTED, pad=8)

ax.text(0.9, 1.55, "High training accuracy with low validation accuracy is memorisation.",
        fontsize=14, color=MUTED)
save(fig, "09_overfit.png")

# -------------------------------------------------------------- 10 leakage
fig, ax = canvas()
head(ax, "The trap  |  data leakage",
     "Why 0.912 accuracy is not fingerprinting", size=32, y=8.1)

x0, x1 = 0.9, 15.1
ybot, ytop = 4.95, 5.95
ax.add_patch(Rectangle((x0, ybot), x1 - x0, ytop - ybot, facecolor="#0B1220", edgecolor=GRID, lw=1.2))
pre_end = x0 + (x1 - x0) * 32 / 480
a0 = x0 + (x1 - x0) * 64 / 480
a1 = x0 + (x1 - x0) * 160 / 480
ax.add_patch(Rectangle((x0, ybot), pre_end - x0, ytop - ybot, facecolor=CYAN, alpha=0.92))
ax.add_patch(Rectangle((pre_end, ybot), x1 - pre_end, ytop - ybot, facecolor=GRID, alpha=0.6))
ax.add_patch(Rectangle((a0, ybot), a1 - a0, ytop - ybot, facecolor=RED, alpha=0.9))
ax.text(x0, 6.35, "preamble: safe", fontsize=14, color=CYAN, weight="bold")
ax.text((a0 + a1) / 2, 6.9, "samples 64-160: can carry the address",
        fontsize=14, color=RED, weight="bold", ha="center")
ax.text((a1 + x1) / 2, (ytop + ybot) / 2, "rest of the data block",
        ha="center", va="center", fontsize=13, color=TEXT)

box(ax, 0.9, 2.15, 6.9, 1.6, fc=SURFACE, ec=RED)
ax.text(1.2, 3.35, "Full burst + SVM", fontsize=15, color=MUTED)
ax.text(1.2, 2.85, "0.912 accuracy", fontsize=27, color=RED, weight="bold")
ax.text(1.2, 2.38, "reads the address, so it is leakage", fontsize=12.5, color=MUTED)

box(ax, 8.2, 2.15, 6.9, 1.6, fc=SURFACE, ec=GREEN)
ax.text(8.5, 3.35, "Preamble only + SVM", fontsize=15, color=MUTED)
ax.text(8.5, 2.85, "0.381 accuracy", fontsize=27, color=GREEN, weight="bold")
ax.text(8.5, 2.38, "honest test: at the baseline", fontsize=12.5, color=MUTED)

ax.text(0.9, 1.35, "Proof: zeroing all 448 data samples leaves the 63 preamble features unchanged (difference 0.0).",
        fontsize=14, color=AMBER)
save(fig, "10_leakage.png")

# ----------------------------------------------------------- 11 demo table
fig, ax = canvas()
head(ax, "Demo  |  Streamlit, test fraction 0.3, seed 0", "Three regimes, three lessons", size=34)

rows = [
    ("Ideal (leaky)", "full magnitude + SVM C=10", "0.912", "0.724", "#1412  3F54D2  OK", RED),
    ("Average", "preamble mag + phase + SVM", "0.332", "0.059", "#1854 OK   #2313 wrong", AMBER),
    ("Bad", "preamble phase + k-NN k=1", "0.182", "0.076", "#371  3D1FBB -> 4D03C0", GREEN),
]
xs = [0.95, 3.55, 8.15, 10.05, 11.55]
headers = ["REGIME", "FEATURES / MODEL", "ACCURACY", "MACRO F1", "EXAMPLE BURST"]
for x, h in zip(xs, headers):
    ax.text(x, 6.55, h, fontsize=11, color=MUTED, weight="bold")
for i, (name, feats, acc, f1, ex, color) in enumerate(rows):
    yc = 5.75 - i * 1.25
    box(ax, 0.8, yc - 0.48, 14.4, 0.96, fc=SURFACE, ec=color, lw=1.3)
    ax.text(xs[0], yc, name, fontsize=15, color=color, weight="bold", va="center")
    ax.text(xs[1], yc, feats, fontsize=12, color=TEXT, va="center")
    ax.text(xs[2], yc, acc, fontsize=18, color=TEXT, weight="bold", va="center")
    ax.text(xs[3], yc, f1, fontsize=18, color=TEXT, weight="bold", va="center")
    ax.text(xs[4], yc, ex, fontsize=10.5, color=MUTED, va="center", family="DejaVu Sans Mono")

ax.text(0.9, 1.9, "Baseline accuracy: 0.368.  A high score with k = 1 or with the full burst is not evidence.",
        fontsize=14, color=AMBER)
save(fig, "11_demo.png")

# ------------------------------------------------------------ 12 conclusion
fig, ax = canvas()
head(ax, "Conclusion  |  what the numbers say", "An honest negative result", size=36)

items = [
    ("The preamble alone does not identify the transmitter.",
     "Performance sits at the majority baseline."),
    ("Not a bug.",
     "The preamble is identical by specification; transmitter differences are weak against noise."),
    ("The high score was leakage.",
     "The data block carries the 24-bit address, so we exclude it."),
]
y = 6.7
for number, (head_text, sub) in enumerate(items, 1):
    ax.add_patch(plt.Circle((1.12, y + 0.06), 0.11, color=CYAN))
    ax.text(1.12, y + 0.06, str(number), ha="center", va="center", fontsize=9, color=BG, weight="bold")
    ax.text(1.5, y + 0.06, head_text, fontsize=19, color=TEXT, weight="bold", va="center")
    ax.text(1.5, y - 0.42, sub, fontsize=13.5, color=MUTED, va="center")
    y -= 1.35

box(ax, 0.8, 1.35, 14.4, 0.95, fc=SURFACE, ec=AMBER)
ax.text(1.1, 1.82, "Next: spectral features | per-pulse energy | relative phase | correlation with the ideal preamble.",
        fontsize=13, color=AMBER, va="center")
save(fig, "12_conclusion.png")

# ---------------------------------------------------------------- 13 outro
fig, ax = canvas()
ax.add_patch(Rectangle((0, 0), 0.16, 9, facecolor=CYAN))
kicker(ax, "Reproduce it")
ax.text(0.8, 7.9, "Notebook, app and docs\nare in the repository",
        fontsize=38, color=TEXT, weight="bold", va="top", linespacing=1.3)

ax.text(0.8, 5.55,
        "github.com/HaroldVaHe/LUMINAi-Challenge\n\n"
        "notebooks/preamble_fingerprint.ipynb\n"
        "app/streamlit_app.py\n"
        "src/README.md",
        fontsize=16, color=MUTED, va="top", linespacing=1.85, family="DejaVu Sans Mono")

box(ax, 11.0, 3.9, 4.1, 3.0, fc=SURFACE, ec=CYAN, lw=1.3)
ax.text(11.35, 6.5, "CHECK IT", fontsize=13, color=CYAN, weight="bold")
ax.text(11.35, 5.95, "1,300 train bursts", fontsize=12.5, color=TEXT)
ax.text(11.35, 5.5, "307 test bursts", fontsize=12.5, color=TEXT)
ax.text(11.35, 5.05, "grouped 5-fold CV", fontsize=12.5, color=TEXT)
ax.text(11.35, 4.6, "leakage audit", fontsize=12.5, color=TEXT)
ax.text(11.35, 4.15, "bootstrap 95% CIs", fontsize=12.5, color=TEXT)

ax.text(0.8, 1.7, "Thank you.", fontsize=23, color=TEXT, weight="bold")
save(fig, "13_outro.png")

# ------------------------------------------------------- 14 dataset summary
fig, ax = canvas()
head(ax, "Dataset  |  overview", "40 addresses, 18 usable", size=34)

counts = address_group_counts(detections)
rows = sorted(((icao, sum(g.values()), len(g)) for icao, g in counts.items()),
              key=lambda r: (-r[1], r[0]))

kpis = [
    ("140", "recordings"),
    ("3,005", "detections"),
    ("2,265", "DF17 frames"),
    ("75", "capture groups"),
    ("4,184 s", "of recordings"),
]
kx = 0.9
for value, label in kpis:
    box(ax, kx, 6.55, 2.72, 0.95, fc=SURFACE, ec=GRID)
    ax.text(kx + 0.18, 7.18, value, fontsize=21, color=TEXT, weight="bold")
    ax.text(kx + 0.18, 6.75, label, fontsize=11, color=MUTED)
    kx += 2.88

ax_dist = fig.add_axes([0.47, 0.16, 0.48, 0.44])
top = rows[:12]
labels = [r[0] for r in top][::-1]
values = [r[1] for r in top][::-1]
usable = [r[2] > 1 for r in top][::-1]
colors = [CYAN if u else DIM for u in usable]
bars = ax_dist.barh(np.arange(len(top)), values, color=colors, height=0.66)
ax_dist.set_yticks(np.arange(len(top)))
ax_dist.set_yticklabels(labels, fontsize=9.5, family="DejaVu Sans Mono")
ax_dist.set_xlim(0, 620)
ax_dist.tick_params(axis="x", labelsize=9.5)
ax_dist.grid(axis="x", color=GRID, alpha=0.35)
for spine in ("top", "right"):
    ax_dist.spines[spine].set_visible(False)
for bar, value in zip(bars, values):
    ax_dist.text(bar.get_width() + 8, bar.get_y() + bar.get_height() / 2,
                 f"{value}", va="center", fontsize=9, color=MUTED)
ax_dist.set_title("DF17 bursts per address (top 12 of 40)", loc="left",
                  fontsize=12.5, color=TEXT, pad=8)

ax.text(0.9, 5.9, "18 addresses appear in two or more\ncapture groups: the only ones that can\nbe evaluated with a group-disjoint split.",
        fontsize=14, color=TEXT, va="top", linespacing=1.6)
ax.text(0.9, 4.2, "The other 22 appear in a single group.\n3EB7B5 alone is 550 of 2,265 frames.\n3EB7B5 + 3CCE71 are 38% of all frames.",
        fontsize=13, color=MUTED, va="top", linespacing=1.65)
ax.text(0.9, 2.6, "cyan = usable (2+ groups)\ngrey = single group", fontsize=11.5, color=MUTED,
        va="top", linespacing=1.6)
footnote(ax, "Counts recomputed from recordings.sqlite3 (DF17 only).", y=0.9, size=11.5)
save(fig, "14_dataset.png")

# ---------------------------------------------------------- 15 cleaning audit
fig, ax = canvas()
head(ax, "Cleaning  |  leakage audit", "Cleaning never touches the test score", size=33)

checks = [
    ("Group overlap between train and test", "0", GREEN),
    ("Duplicate (address, timestamp) pairs", "0", GREEN),
    ("Identical waveforms in both splits", "0", GREEN),
    ("Bursts dropped for estimated SNR < 10 dB", "3 of 2,265", AMBER),
    ("Repeated messages kept as retransmissions", "60", CYAN),
]
y = 6.3
for label, value, color in checks:
    box(ax, 0.9, y - 0.35, 14.2, 0.72, fc=SURFACE, ec=GRID)
    ax.add_patch(plt.Circle((1.35, y + 0.01), 0.13, color=color))
    ax.text(1.35, y + 0.01, "OK", ha="center", va="center", fontsize=8, color=BG, weight="bold")
    ax.text(1.75, y + 0.01, label, fontsize=14.5, color=TEXT, va="center")
    ax.text(14.8, y + 0.01, value, fontsize=15, color=color, va="center", ha="right", weight="bold")
    y -= 0.9

ax.text(0.9, 1.75, "The audit runs before the split: the test set is not used to choose anything.",
        fontsize=14, color=AMBER)
ax.text(0.9, 1.3, "Repeated messages are not duplicates: they are real retransmissions by the same aircraft.",
        fontsize=12.5, color=MUTED)
save(fig, "15_audit.png")

print("DONE")
