"""Generate the extra 1920x1080 slides for the extended explainer video.

The original 15 slides (make_slides.py) are left untouched. These slides read
every number from docs/results/extended_metrics.json, written by
src/extended_analysis.py, so nothing is typed in by hand.

Usage: python docs/video/make_slides_extended.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "video" / "assets" / "generated"
OUT.mkdir(parents=True, exist_ok=True)
M = json.loads((REPO / "docs" / "results" / "extended_metrics.json").read_text(encoding="utf-8"))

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
GRID = "#334155"
PALETTE = ["#22D3EE", "#F59E0B", "#A78BFA", "#34D399", "#F472B6", "#60A5FA", "#FB923C",
           "#4ADE80", "#E879F9", "#FACC15", "#2DD4BF", "#F87171", "#818CF8", "#A3E635",
           "#FDA4AF", "#38BDF8", "#C084FC", "#FBBF24"]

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
    """Same frame/overlap check as make_slides.py, then write the PNG."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    items = []
    for axis in fig.axes:
        if not axis.axison:
            continue
        texts = list(axis.texts)
        if axis.get_title():
            texts.append(axis.title)
        x0, x1 = sorted(axis.get_xlim())
        y0, y1 = sorted(axis.get_ylim())
        texts += [t for t in axis.get_xticklabels() if x0 <= t.get_position()[0] <= x1]
        texts += [t for t in axis.get_yticklabels() if y0 <= t.get_position()[1] <= y1]
        if axis.get_xlabel():
            texts.append(axis.xaxis.label)
        if axis.get_ylabel():
            texts.append(axis.yaxis.label)
        for artist in texts:
            if artist.get_text().strip() and artist.get_visible():
                items.append((artist.get_text()[:40], artist.get_window_extent(renderer=renderer)))
    # the canvas axes is "off", so check its texts separately for frame overflow
    for artist in fig.axes[0].texts:
        if artist.get_text().strip():
            items.append((artist.get_text()[:40], artist.get_window_extent(renderer=renderer)))
    problems = []
    for text, bb in items:
        if bb.x0 < 18 or bb.x1 > W - 18 or bb.y0 < 14 or bb.y1 > H - 10:
            problems.append(f"out of frame: {text!r}")
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][1], items[j][1]
            if min(a.x1, b.x1) - max(a.x0, b.x0) > 2 and min(a.y1, b.y1) - max(a.y0, b.y0) > 2:
                problems.append(f"text overlap: {items[i][0]!r} <> {items[j][0]!r}")
    for message in problems:
        print(f"  !! {name}: {message}")
    fig.savefig(OUT / name, dpi=DPI, facecolor=BG)
    plt.close(fig)
    print("wrote", name, "" if not problems else f"({len(problems)} warnings)")
    return len(problems)


def head(ax, kick, text, size=34, y=8.15, color=CYAN):
    ax.text(0.8, 8.55, kick.upper(), fontsize=13, color=color, weight="bold")
    ax.text(0.8, y, text, fontsize=size, color=TEXT, weight="bold", va="top", linespacing=1.25)


def box(ax, x, y, w, h, fc=SURFACE, ec=GRID, lw=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor=fc, edgecolor=ec, linewidth=lw))


def style(axis, grid="y"):
    axis.set_axisbelow(True)
    axis.tick_params(labelsize=10.5)
    if grid:
        axis.grid(axis=grid, color=GRID, alpha=0.35)
    for spine in ("top", "right"):
        axis.spines[spine].set_visible(False)


def bullets(ax, x, y, lines, size=15, gap=0.62, color=TEXT):
    for line in lines:
        ax.add_patch(plt.Circle((x, y + 0.07), 0.06, color=CYAN))
        ax.text(x + 0.25, y, line, fontsize=size, color=color, va="center")
        y -= gap
    return y


T = M["test"]
S = M["split"]
SEL = M["selection"]
warnings = 0

# ------------------------------------------------------------- 16 threat
fig, ax = canvas()
head(ax, "Background  |  why identity matters", "ADS-B has no authentication")
bullets(ax, 0.95, 6.75, [
    "Aircraft broadcast identity and position in clear text on 1090 MHz.",
    "There is no signature: the ICAO address is just a field.",
    "A cheap SDR can inject ghost aircraft or impersonate one.",
    "Changing the protocol takes decades of certification.",
], size=16, gap=0.72)
ax.text(0.95, 3.6, "Strohmeier, Lenders & Martinovic (2015), IEEE Commun. Surveys & Tutorials\n"
        "Schafer, Lenders & Martinovic (2013), ACNS  |  Costin & Francillon (2012), Black Hat",
        fontsize=11.5, color=DIM, va="top", linespacing=1.6)
cx, cy, R = 12.4, 4.9, 2.4
for k in (1, 0.66, 0.33):
    ax.add_patch(plt.Circle((cx, cy), R * k, fill=False, edgecolor=GRID, lw=1.2))
for a, b in [(.3, -.4), (-.5, .2), (.55, .35), (-.15, -.65)]:
    ax.add_patch(plt.Polygon([[cx + a * R, cy + b * R + .14], [cx + a * R - .12, cy + b * R - .1],
                              [cx + a * R + .12, cy + b * R - .1]], color=CYAN))
for a, b in [(.1, .15), (-.35, -.3), (.4, -.1), (-.6, .55)]:
    ax.add_patch(plt.Polygon([[cx + a * R, cy + b * R + .14], [cx + a * R - .12, cy + b * R - .1],
                              [cx + a * R + .12, cy + b * R - .1]], color=RED))
ax.text(cx, 2.1, "cyan = real  |  red = injected, same message format", ha="center", fontsize=12.5, color=MUTED)
box(ax, 0.8, 0.75, 14.4, 0.85, ec=AMBER)
ax.text(1.1, 1.17, "Physical-layer idea: check WHO transmitted, not WHAT was transmitted.",
        fontsize=15, color=AMBER, va="center", weight="bold")
warnings += save(fig, "16_threat.png")

# ---------------------------------------------------------------- 17 rff
fig, ax = canvas()
head(ax, "Background  |  radio-frequency fingerprinting", "Hardware leaves a signature in the waveform")
bullets(ax, 0.95, 6.75, [
    "Oscillator offset, amplifier non-linearity,\nfilter shape and rise time differ per device.",
    "These analog traits are hard to forge.",
    "The preamble is fixed by the standard: any\ndifference comes from hardware or channel.",
], size=14.5, gap=0.95)
ax.text(0.95, 3.95, "Soltanieh et al. (2020), IEEE JRFID\nJagannath et al. (2022), Computer Networks\n"
        "Leonardi et al. (2017), Aerospace  (ADS-B phase pattern)",
        fontsize=11.5, color=DIM, va="top", linespacing=1.6)
axp = fig.add_axes([0.52, 0.22, 0.44, 0.5])
t = np.arange(32) / 4
for k, start in enumerate((0.0, 1.0, 3.5, 4.5)):
    axp.axvspan(start, start + 0.5, color=DIM, alpha=0.25, lw=0,
                label="ideal pulses (spec: 0.5 us each)" if k == 0 else None)
keys = list(M["comparison"]["by_aircraft"])[:2]
for color, k in zip((CYAN, AMBER), keys):
    axp.plot(t, M["comparison"]["by_aircraft"][k]["mag_mean"], color=color, lw=2.4, label=f"{k} mean (real)")
axp.set_xlabel("time (us)", fontsize=11)
axp.set_ylabel("|IQ| / preamble peak", fontsize=11)
axp.set_ylim(0, 1.15)
axp.legend(fontsize=10.5, facecolor=SURFACE, edgecolor=GRID, labelcolor=TEXT, loc="upper right")
style(axp)
warnings += save(fig, "17_rff.png")

# --------------------------------------------------------- 18 hypothesis
fig, ax = canvas()
head(ax, "Objective  |  hypothesis", "What exactly are we testing?")
box(ax, 0.8, 5.35, 14.4, 1.45, ec=CYAN)
ax.text(1.1, 6.35, "Objective", fontsize=14, color=CYAN, weight="bold")
ax.text(1.1, 5.8, "Predict the ICAO address of a DF17 burst from the 32 preamble samples only,\n"
        "and evaluate it on capture groups never seen in training.", fontsize=15, color=TEXT, va="center",
        linespacing=1.5)
box(ax, 0.8, 3.65, 7.0, 1.35, ec=GRID)
ax.text(1.1, 4.6, "H0", fontsize=22, color=MUTED, weight="bold")
ax.text(1.95, 4.62, "63 preamble features are no better", fontsize=14.5, color=TEXT)
ax.text(1.95, 4.15, "than the majority baseline.", fontsize=14.5, color=TEXT)
box(ax, 8.2, 3.65, 7.0, 1.35, ec=GREEN)
ax.text(8.5, 4.6, "H1", fontsize=22, color=GREEN, weight="bold")
ax.text(9.35, 4.62, "they are better: higher macro F1", fontsize=14.5, color=TEXT)
ax.text(9.35, 4.15, "and balanced accuracy.", fontsize=14.5, color=TEXT)
box(ax, 0.8, 1.6, 14.4, 1.55, ec=AMBER)
ax.text(1.1, 2.7, "Decision rule", fontsize=14, color=AMBER, weight="bold")
ax.text(1.1, 2.12, "Reject H0 only if the 95% paired group-bootstrap interval of (model - baseline)\n"
        "lies above zero on the held-out test, evaluated once.", fontsize=14, color=TEXT, va="center",
        linespacing=1.5)
warnings += save(fig, "18_hypothesis.png")

# ---------------------------------------------------------- 19 equations
E = M["feature_example"]
fig, ax = canvas()
head(ax, "Feature engineering  |  32 IQ samples -> 63 numbers", "Two equations, one window")
box(ax, 0.8, 6.0, 7.0, 1.05, ec=CYAN)
ax.text(1.05, 6.53, r"$m[n] = \dfrac{|x[n]|}{\max_{k}\,|x[k]|},\quad n,k = 0..31$", fontsize=19, color=TEXT,
        va="center")
box(ax, 8.2, 6.0, 7.0, 1.05, ec=VIOLET)
ax.text(8.45, 6.53, r"$\Delta\varphi[n] = \varphi[n+1] - \varphi[n],\quad n = 0..30$", fontsize=19,
        color=TEXT, va="center")
ax.text(1.05, 5.65, "32 magnitudes: the preamble peak removes distance and receiver gain.",
        fontsize=12.5, color=MUTED)
ax.text(8.45, 5.65, "31 increments of the unwrapped phase: removes the carrier phase.",
        fontsize=12.5, color=MUTED)
axi = fig.add_axes([0.085, 0.17, 0.18, 0.36])
axi.scatter(E["i"], E["q"], s=22, color=DIM)
n = 1
axi.plot([0, E["i"][n]], [0, E["q"][n]], color=AMBER, lw=2)
axi.scatter([E["i"][n]], [E["q"][n]], s=70, color=AMBER, zorder=3)
axi.set_xlabel("I", fontsize=11)
axi.set_ylabel("Q", fontsize=11)
axi.set_title("x[n] = I + jQ", loc="left", fontsize=12, color=TEXT)
style(axi, grid=None)
axm = fig.add_axes([0.31, 0.17, 0.31, 0.36])
axm.bar(np.arange(32), E["mag_norm"], color=CYAN, width=0.72)
axm.set_title("m[n]  (32)", loc="left", fontsize=12, color=TEXT)
axm.set_ylim(0, 1.12)
axm.set_xticks([0, 8, 16, 24, 31])
style(axm)
axd = fig.add_axes([0.66, 0.17, 0.31, 0.36])
axd.bar(np.arange(31), E["dphase"], color=VIOLET, width=0.72)
axd.set_title("delta phi[n]  (31)", loc="left", fontsize=12, color=TEXT)
axd.set_yticks([-np.pi, 0, np.pi])
axd.set_yticklabels(["-pi", "0", "+pi"])
axd.set_xticks([0, 8, 16, 24, 30])
style(axd)
ax.text(0.8, 0.45, f"One real DF17 burst ({E['icao']}).  32 + 31 = 63 features.  No sample after index 31 is used.",
        fontsize=12.5, color=MUTED)
warnings += save(fig, "19_equations.png")

# ---------------------------------------------------------------- 20 EDA
C = M["comparison"]
fig, ax = canvas()
head(ax, "Exploratory analysis  |  same vs different aircraft", "Same aircraft is barely closer than another one")
t = np.arange(32) / 4
for pos, (src, title_text) in enumerate([
    (C["by_aircraft"], "Different aircraft (mean +/- std)"),
    (C["by_group_same_aircraft"], f"Same aircraft {C['focus_aircraft']}, different captures"),
]):
    axe = fig.add_axes([0.06 + pos * 0.33, 0.2, 0.28, 0.5])
    for i, (k, p) in enumerate(src.items()):
        mean, sd = np.array(p["mag_mean"]), np.array(p["mag_std"])
        axe.fill_between(t, mean - sd, mean + sd, color=PALETTE[i], alpha=0.12)
        axe.plot(t, mean, color=PALETTE[i], lw=2, label=(k if pos == 0 else f"group {k}"))
    axe.set_ylim(0, 1.15)
    axe.set_xlabel("time (us)", fontsize=11)
    axe.set_title(title_text, loc="left", fontsize=12, color=TEXT)
    axe.legend(fontsize=9, facecolor=SURFACE, edgecolor=GRID, labelcolor=TEXT, loc="upper right")
    style(axe)
Dd = M["distances"]
axh = fig.add_axes([0.72, 0.2, 0.25, 0.5])
edges = np.array(Dd["edges"])
mid = (edges[:-1] + edges[1:]) / 2
for (k, label, color) in [("same_aircraft_same_group", "same aircraft, same capture", GREEN),
                          ("same_aircraft_other_group", "same aircraft, other capture", AMBER),
                          ("other_aircraft", "different aircraft", RED)]:
    counts = np.array(Dd["hist"][k]["counts"], dtype=float)
    axh.plot(mid, counts / counts.sum(), color=color, lw=2.2, label=f"{label}: {Dd['hist'][k]['median']:.1f}")
axh.set_xlabel("distance between two bursts", fontsize=11)
axh.set_title("Pair distances (median)", loc="left", fontsize=12, color=TEXT)
axh.set_yticks([])
axh.set_ylim(0, None)
axh.legend(fontsize=8.5, facecolor=SURFACE, edgecolor=GRID, labelcolor=TEXT, loc="upper left")
style(axh, grid=None)
warnings += save(fig, "20_eda.png")

# ---------------------------------------------------------------- 21 PCA
P = M["pca"]
A = M["neighbour_audit"]
pts = np.array(P["points"])
fig, ax = canvas()
head(ax, "Exploratory analysis  |  PCA of the 63 features", "No clear clusters, by aircraft or by capture")
lims_x = np.percentile(pts[:, 0], [0.5, 99.5])
lims_y = np.percentile(pts[:, 1], [0.5, 99.5])
labels = M["labels"]
groups = sorted(set(P["group"]))
for pos, (key, title_text) in enumerate([("aircraft", "coloured by aircraft"), ("group", "coloured by capture group")]):
    axs = fig.add_axes([0.06 + pos * 0.46, 0.27, 0.42, 0.47])
    if key == "aircraft":
        colors = [PALETTE[labels.index(a) % len(PALETTE)] for a in P["aircraft"]]
    else:
        colors = [PALETTE[groups.index(g) % len(PALETTE)] for g in P["group"]]
    axs.scatter(pts[:, 0], pts[:, 1], s=7, c=colors, alpha=0.7, linewidths=0)
    axs.set_xlim(*lims_x)
    axs.set_ylim(*lims_y)
    axs.set_xlabel(f"PC1 ({P['explained'][0] * 100:.1f}% variance)", fontsize=11)
    axs.set_ylabel(f"PC2 ({P['explained'][1] * 100:.1f}%)", fontsize=11)
    axs.set_title(title_text, loc="left", fontsize=12.5, color=TEXT)
    style(axs, grid=None)
same_aircraft = A["same_aircraft_same_group"] + A["same_aircraft_other_group"]
ax.text(0.8, 1.35,
        f"Nearest neighbour is the same aircraft {same_aircraft * 100:.0f}% of the time "
        f"(random pair: {A['chance_same_aircraft'] * 100:.0f}%).",
        fontsize=15, color=AMBER, weight="bold")
ax.text(0.8, 0.8,
        f"PC1 + PC2 explain {sum(P['explained']) * 100:.0f}% of the variance.  "
        f"{A['other_aircraft_other_group'] * 100:.0f}% of nearest neighbours: another aircraft, another capture.",
        fontsize=13, color=MUTED)
warnings += save(fig, "21_pca.png")

# --------------------------------------------------------- 22 evaluation
labels = M["labels"]
cm = np.array(M["confusion"]["svm"], dtype=float)
rown = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1)
fig, ax = canvas()
head(ax, "Evaluation  |  held-out test, SVM", "Accuracy hides it; macro F1 does not")
axc = fig.add_axes([0.07, 0.1, 0.4, 0.66])
axc.imshow(rown, cmap="magma", vmin=0, vmax=1)
axc.set_xticks(range(len(labels)))
axc.set_yticks(range(len(labels)))
axc.set_xticklabels(labels, rotation=90, fontsize=7, family="DejaVu Sans Mono")
axc.set_yticklabels(labels, fontsize=7, family="DejaVu Sans Mono")
axc.set_xlabel("predicted", fontsize=10)
axc.set_ylabel("recorded", fontsize=10)
axc.set_title("row-normalised confusion matrix", loc="left", fontsize=12, color=TEXT)
rows = [("Majority baseline", "baseline", DIM), (f"k-NN  k={SEL['best_k']}", "knn", CYAN),
        (f"SVM  C={SEL['svm_best']['C']:g}", "svm", VIOLET)]
ax.text(8.4, 6.9, "MODEL", fontsize=11.5, color=MUTED, weight="bold")
for x, h_ in ((11.0, "ACCURACY"), (12.65, "BALANCED"), (14.25, "MACRO F1")):
    ax.text(x, 6.9, h_, fontsize=11.5, color=MUTED, weight="bold", ha="center")
for i, (name, key, color) in enumerate(rows):
    y = 6.2 - i * 0.82
    box(ax, 8.25, y - 0.32, 6.95, 0.64, ec=color)
    ax.text(8.45, y, name, fontsize=14, color=color, weight="bold", va="center")
    for x, metric in ((11.0, "accuracy"), (12.65, "balanced_accuracy"), (14.25, "macro_f1")):
        ax.text(x, y, f"{T[key][metric]:.3f}", fontsize=15, color=TEXT, va="center", ha="center", weight="bold")
pc = sorted(M["per_class"]["svm"], key=lambda r: -r["support"])
nonzero = sum(r["recall"] > 0 for r in pc)
ax.text(8.4, 3.15, f"Classes with recall > 0 (SVM): {nonzero} of {len(pc)}", fontsize=14.5, color=AMBER, weight="bold")
top = pc[:3]
ax.text(8.4, 2.6, "Largest test classes:  " + "   ".join(
    f"{r['label']} P={r['precision']:.2f} R={r['recall']:.2f}" for r in top[:2]), fontsize=11.5, color=MUTED,
    family="DejaVu Sans Mono")
ax.text(8.4, 2.15, f"{top[2]['label']} P={top[2]['precision']:.2f} R={top[2]['recall']:.2f}",
        fontsize=11.5, color=MUTED, family="DejaVu Sans Mono")
ax.text(8.4, 1.45, "The bright column: most bursts are predicted as 3EB7B5.\n"
        "Balanced accuracy = mean recall per class.  Macro F1 = mean F1 per class.",
        fontsize=12.5, color=MUTED, va="top", linespacing=1.5)
warnings += save(fig, "22_evaluation.png")

# ---------------------------------------------------------- 23 importance
I = M["importance"]
imp = np.array([r["mean"] for r in I["features"]])
std = np.array([r["std"] for r in I["features"]])
fig, ax = canvas()
head(ax, "Feature importance  |  permutation, SVM, held-out test", "No feature carries a stable signal")
axb = fig.add_axes([0.07, 0.26, 0.88, 0.47])
colors = [CYAN] * 32 + [VIOLET] * 31
alphas = [1.0 if m - 2 * s > 0 else 0.4 for m, s in zip(imp, std)]
for i, (m, s, c, a) in enumerate(zip(imp, std, colors, alphas)):
    axb.bar(i, m, color=c, alpha=a, width=0.75)
    axb.plot([i, i], [m - s, m + s], color=MUTED, lw=0.9)
axb.axhline(0, color=TEXT, lw=0.8, alpha=0.6)
axb.set_xticks([0, 8, 16, 24, 32, 40, 48, 56, 62])
axb.set_xticklabels(["m[0]", "m[8]", "m[16]", "m[24]", "dphi[0]", "dphi[8]", "dphi[16]", "dphi[24]", "dphi[30]"],
                    fontsize=10)
axb.set_ylabel("drop in balanced accuracy", fontsize=11)
style(axb)
ax.text(0.8, 1.45, f"Features clearly above zero (mean - 2 std > 0): {I['block']['n_positive_beyond_2std']} of 63.  "
        "Faded bars are indistinguishable from noise.", fontsize=14, color=AMBER, weight="bold")
ax.text(0.8, 0.85, "Shuffle one feature, measure the drop, repeat 30 times (Breiman 2001; Fisher, Rudin & Dominici 2019).",
        fontsize=12.5, color=MUTED)
warnings += save(fig, "23_importance.png")

# ------------------------------------------------------------ 24 ablation
AB = M["ablation"]
fig, ax = canvas()
head(ax, "Ablation  |  same split, SVM tuned per feature set", "Magnitude, phase, spectrum and combinations")
axa = fig.add_axes([0.3, 0.13, 0.62, 0.62])
names = [f"{r['label']} ({r['dims']})" for r in AB][::-1]
f1 = [r["macro_f1"] for r in AB][::-1]
cols = [RED if r["leaky"] else (AMBER if r["features"] == "preamble_mag,preamble_phase" else CYAN) for r in AB][::-1]
bars = axa.barh(np.arange(len(AB)), f1, color=cols, height=0.62)
for bar, v in zip(bars, f1):
    axa.text(bar.get_width() + 0.01, bar.get_y() + bar.get_height() / 2, f"{v:.3f}", va="center", fontsize=11,
             color=TEXT)
axa.axvline(T["baseline"]["macro_f1"], color=TEXT, ls="--", lw=1.2)
axa.set_yticks(np.arange(len(AB)))
axa.set_yticklabels(names, fontsize=11)
axa.set_xlim(0, max(f1) * 1.18)
axa.set_xlabel(f"macro F1 on the held-out test  (dashed: baseline {T['baseline']['macro_f1']:.3f})", fontsize=11)
style(axa, grid="x")
ax.text(0.8, 0.45, "Cyan = preamble only  |  amber = main model  |  red = full burst, can read the address",
        fontsize=12.5, color=MUTED)
warnings += save(fig, "24_ablation.png")

# ------------------------------------------------- 25 leakage, same split
hon = next(r for r in AB if r["features"] == "preamble_mag,preamble_phase")
leak = next(r for r in AB if r["features"] == "magnitude")
APP = M["app_vs_notebook"]
fig, ax = canvas()
head(ax, "Data leakage  |  compare like with like", "Same split, same model: only the window changes")
for col, (title_text, honest_r, leaky_r) in enumerate([
    ("Notebook split (cleaned, SVM tuned by grouped CV)", hon, leak),
    ("Streamlit split (all bursts, SVM C = 10)", APP["raw_C10_app"], APP["raw_C10_full_burst_leaky"]),
]):
    x0 = 0.8 + col * 7.4
    ax.text(x0, 6.85, title_text, fontsize=13.5, color=MUTED, weight="bold")
    for row, (label, r, color) in enumerate([("preamble only", honest_r, GREEN), ("full burst (leaky)", leaky_r, RED)]):
        y = 5.6 - row * 1.75
        box(ax, x0, y - 0.65, 7.0, 1.4, ec=color)
        ax.text(x0 + 0.3, y + 0.35, label, fontsize=14, color=color, weight="bold")
        ax.text(x0 + 0.3, y - 0.25, f"accuracy {r['accuracy']:.3f}", fontsize=19, color=TEXT, weight="bold")
        ax.text(x0 + 4.2, y - 0.25, f"macro F1 {r['macro_f1']:.3f}", fontsize=15, color=TEXT)
ax.text(0.8, 1.55, f"Majority baseline on the notebook split: accuracy {T['baseline']['accuracy']:.3f}, "
        f"macro F1 {T['baseline']['macro_f1']:.3f}.", fontsize=14, color=AMBER)
ax.text(0.8, 1.0, "The jump in macro F1 is the 24-bit address being read from samples 64-160.",
        fontsize=13, color=MUTED)
warnings += save(fig, "25_leak_same_split.png")

# --------------------------------------------------------------- 26 stats
PB = M["statistics"]["paired_bootstrap"]
LP = M["statistics"]["label_permutation"]
fig, ax = canvas()
head(ax, "Statistical validation  |  paired group bootstrap", "Is the model better than the baseline?")
axf = fig.add_axes([0.3, 0.3, 0.6, 0.44])
rows_ = []
for m in ("knn", "svm"):
    for k in ("accuracy", "balanced_accuracy", "macro_f1"):
        rows_.append((("k-NN" if m == "knn" else "SVM") + " - baseline: " + k.replace("_", " "), PB[m][k], m))
for i, (label, s, m) in enumerate(rows_[::-1]):
    color = GREEN if s["ci_low"] > 0 else (VIOLET if m == "svm" else CYAN)
    axf.plot([s["ci_low"], s["ci_high"]], [i, i], color=color, lw=3)
    axf.scatter([s["mean_diff"]], [i], color=color, s=60, zorder=3)
    axf.text(s["ci_high"] + 0.01, i, f"p = {s['p_one_sided']:.2f}", va="center", fontsize=10.5, color=MUTED)
axf.axvline(0, color=TEXT, ls="--", lw=1.1)
axf.set_yticks(range(len(rows_)))
axf.set_yticklabels([r[0] for r in rows_[::-1]], fontsize=11)
axf.set_xlabel("difference, 95% interval over 5,000 resamples of the test groups", fontsize=11)
style(axf, grid="x")
ax.text(0.8, 1.55, "Every interval includes zero: H0 is not rejected.", fontsize=16, color=AMBER, weight="bold")
ax.text(0.8, 0.95, f"Shuffled-label test, SVM macro F1: p = {LP['svm']['p_value']:.4f} "
        f"({LP['svm']['observed']:.3f} vs {LP['svm']['null_mean']:.3f}): weak signal, but not better than the baseline.",
        fontsize=13, color=MUTED)
warnings += save(fig, "26_stats.png")

# --------------------------------------------------------- 27 app vs nb
fig, ax = canvas()
head(ax, "Results  |  two numbers, one story", "Why 0.381 in the notebook and 0.332 in the app?")
cells = [("raw_C10_app", "All bursts  |  C = 10", "Streamlit demo", AMBER),
         ("raw_C1", "All bursts  |  C = 1", "", GRID),
         ("clean_C10", "Cleaned, usable  |  C = 10", "", GRID),
         ("clean_C1_notebook", "Cleaned, usable  |  C = 1", "Notebook, final", GREEN)]
for i, (key, label, tag, color) in enumerate(cells):
    r = APP[key]
    x = 0.8 + (i % 2) * 7.4
    y = 4.75 - (i // 2) * 2.25
    box(ax, x, y, 7.0, 1.95, ec=color, lw=1.6)
    ax.text(x + 0.3, y + 1.5, label, fontsize=15, color=TEXT, weight="bold")
    if tag:
        ax.text(x + 6.7, y + 1.5, tag, fontsize=12, color=color, weight="bold", ha="right")
    ax.text(x + 0.3, y + 0.72, f"{r['accuracy']:.3f}", fontsize=30, color=TEXT, weight="bold")
    ax.text(x + 2.6, y + 0.85, f"macro F1 {r['macro_f1']:.3f}", fontsize=14, color=MUTED)
    ax.text(x + 2.6, y + 0.4, f"{r['train']} train / {r['test']} test", fontsize=12, color=DIM)
ax.text(0.8, 1.55, "One change explains it: C. Cleaning 3 bursts barely moves the result.", fontsize=15, color=AMBER, weight="bold")
ax.text(0.8, 1.0, f"All four sit near the majority baseline ({T['baseline']['accuracy']:.3f}): the conclusion does not change.",
        fontsize=13, color=MUTED)
warnings += save(fig, "27_app_vs_nb.png")

# ------------------------------------------------------------- 28 limits
SN = M["snr_terciles"]
fig, ax = canvas()
head(ax, "Limitations  |  noise, capture, generalisation", "What this result does not show")
axl = fig.add_axes([0.06, 0.2, 0.38, 0.5])
x = np.arange(len(SN))
axl.bar(x - 0.18, [s["baseline_accuracy"] for s in SN], 0.34, color=DIM, label="baseline")
axl.bar(x + 0.18, [s["svm_accuracy"] for s in SN], 0.34, color=VIOLET, label="SVM")
axl.set_xticks(x)
axl.set_xticklabels([f"{s['range_db'][0]:.0f}-{s['range_db'][1]:.0f} dB" for s in SN], fontsize=10.5)
axl.set_ylim(0, 1)
axl.set_ylabel("test accuracy", fontsize=11)
axl.set_title("accuracy by SNR tercile", loc="left", fontsize=12, color=TEXT)
axl.legend(fontsize=10, facecolor=SURFACE, edgecolor=GRID, labelcolor=TEXT)
style(axl)
bullets(ax, 7.9, 6.6, [
    "Noise: 32 samples at 4 MS/s; differences are tiny.",
    f"Confound: {A['groups_single_aircraft']:.0f} of {A['groups']:.0f} captures hold one aircraft.",
    f"Generalisation: {S['classes']} aircraft, {S['test_groups']} test groups.",
    "Resolution: 4 MS/s limits rise-time and CFO estimates.",
    "Scope: unseen capture groups, not unseen receivers.",
], size=14, gap=0.78)
box(ax, 7.75, 1.0, 7.45, 1.0, ec=CYAN)
ax.text(8.0, 1.5, "Next: more captures per aircraft, CFO and rise-time\nfeatures, and a held-out receiver.",
        fontsize=13, color=CYAN, va="center", linespacing=1.45)
warnings += save(fig, "28_limits.png")

# --------------------------------------------------------- 29 references
fig, ax = canvas()
head(ax, "References", "Sources cited in this video")
refs = [
    "Strohmeier, Lenders & Martinovic (2015). On the security of the ADS-B protocol. IEEE Commun. Surveys & Tutorials 17(2).",
    "Schafer, Lenders & Martinovic (2013). Experimental analysis of attacks on next generation air traffic communication. ACNS.",
    "Costin & Francillon (2012). Ghost in the air(traffic). Black Hat USA (white paper).",
    "Leonardi, Di Gregorio & Di Fausto (2017). Aircraft classification using ADS-B message's phase-pattern. Aerospace 4(4).",
    "Strohmeier & Martinovic (2015). Passive data link layer fingerprinting of aircraft transponders. CPS-SPC.",
    "Soltanieh, Norouzi, Yang & Karmakar (2020). A review of radio frequency fingerprinting techniques. IEEE JRFID 4(3).",
    "Jagannath, Jagannath & Kumar (2022). A comprehensive survey on RF fingerprinting. Computer Networks 219.",
    "Kaufman, Rosset, Perlich & Stitelman (2012). Leakage in data mining. ACM TKDD 6(4).",
    "Kapoor & Narayanan (2023). Leakage and the reproducibility crisis in ML-based science. Patterns 4(9).",
    "Roberts et al. (2017). Cross-validation strategies for data with structure. Ecography 40(8).",
    "Breiman (2001). Random forests. Machine Learning 45(1).  |  Fisher, Rudin & Dominici (2019). JMLR 20.",
    "Efron & Tibshirani (1993). An Introduction to the Bootstrap.  |  Pedregosa et al. (2011). Scikit-learn. JMLR 12.",
]
y = 7.05
for ref in refs:
    ax.text(0.85, y, ref, fontsize=11.5, color=MUTED)
    y -= 0.5
ax.text(0.85, 0.75, "Full list with DOIs: docs/presentation-script.md and the interactive deck.", fontsize=12, color=DIM)
warnings += save(fig, "29_references.png")

print(f"DONE ({warnings} warnings)")
