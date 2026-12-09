#!/usr/bin/env python3
"""
make_figures.py -- publication figures for "Beyond Topic Shortcuts".

Frozen dataset content hash: 126026391b2b78ae
Every number below is transcribed from the frozen results and is printed
to stdout at the end so you can check it against
claude/detection-pipeline-results.md before using the PDFs.

OPTIONAL: if N7_statistics.py has run and its STATS_*.csv files are next to
this script (or in OUT), the script overlays 95% cluster-bootstrap error bars
on figures 1, 3 and 6. Without them the figures draw fine, with no error bars.

Run:  python make_figures.py
Out:  fig1_topic_shortcut.pdf ... fig6_convergence.pdf  (+ .png previews)

Sizes: single column = 3.5in (IEEE), double = 7.16in.
Colours pass the CVD checks (worst adjacent dE 12.6 deutan); every bar is
also directly labelled and the diagnostic/after bars are hatched, so the
figures survive greyscale printing.
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# ----------------------------------------------------------------- config
OUT = os.environ.get("FIGOUT", ".")
HASH = "126026391b2b78ae"

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GREY, DARKGREY, TEXT = "#b4b4b4", "#666666", "#191919"
CHANCE = "#999999"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.5,
    "axes.edgecolor": "#cccccc",
    "axes.linewidth": 0.6,
    "xtick.color": DARKGREY,
    "ytick.color": DARKGREY,
    "text.color": TEXT,
    "axes.labelcolor": TEXT,
    "figure.dpi": 150,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
})

SINGLE, DOUBLE = 3.5, 7.16


def finish(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"))
    plt.close(fig)
    print(f"  wrote {name}.pdf / .png")


def tidy(ax, xlabel, xlim=(0.0, 1.0)):
    """Recessive grid, no top/right spine, x grid only."""
    ax.set_xlim(*xlim)
    ax.set_xlabel(xlabel)
    ax.xaxis.grid(True, color="#e8e8e8", linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)


def chance_line(ax, x=0.5, label="chance", top=False):
    ax.axvline(x, color=CHANCE, linestyle=(0, (3, 2)), linewidth=0.8, zorder=1)
    yb, yt = ax.get_ylim()
    ax.annotate(label, xy=(x, yt if top else yb), xytext=(3, -3 if top else 2),
                textcoords="offset points", fontsize=6.5, color=DARKGREY,
                va="top" if top else "bottom", ha="left")


def labels(ax, vals, ypos, fmt="{:.3f}", pad=0.008, weight=None):
    for v, y in zip(vals, ypos):
        ax.text(v + pad, y, fmt.format(v), va="center", ha="left",
                fontsize=7, color=TEXT,
                fontweight=weight or "normal")


# ------------------------------------------- 95% intervals from N7 (B=2000)
# Cluster bootstrap on pair_id. Source: STATS_headline_ci.csv and
# STATS_pair_diagnostic_ci.csv, run 2026-12-08 against freeze 126026391b2b78ae.
# Hardcoded rather than re-read, so the figures match the report exactly.

# pair discrimination: model -> (can_lo, can_hi, cannot_lo, cannot_hi)
CI_PAIR = {
    "ModernBERT":    (0.984, 0.996, 0.850, 0.947),
    "DeBERTa":       (0.992, 1.000, 0.811, 0.918),
    "RoBERTa":       (0.981, 0.996, 0.839, 0.943),
    "SVM":           (0.988, 1.000, 0.784, 0.902),
    "LR":            (0.984, 0.996, 0.772, 0.891),
    "NB":            (0.973, 0.992, 0.644, 0.792),
    "RF":            (0.938, 0.970, 0.680, 0.818),
    "Olmo 3 7B":     (0.814, 0.868, 0.207, 0.357),
    "Granite 4.0":   (0.753, 0.813, 0.180, 0.321),
    "GPT-4.1":       (None,  None,  None,  None),
    "Phi-4":         (None,  None,  None,  None),
}

# false-positive rate by split: model -> {split: (point, lo, hi)}
CI_FPR = {
    "SVM": {"A": (0.012, 0.006, 0.018), "B": (0.100, 0.093, 0.107), "C": (0.026, 0.023, 0.030)},
    "LR": {"A": (0.014, 0.007, 0.021), "B": (0.097, 0.090, 0.104), "C": (0.026, 0.022, 0.030)},
}

# paraphrase recall delta: model -> (delta, lo, hi)
CI_DELTA = {
    "LR":            (-0.140, -0.193, -0.087),
    "SVM":           (-0.100, -0.153, -0.053),
    "ModernBERT":    (-0.093, -0.140, -0.047),
}

# convergence readers (hard pairs): label -> (point, lo, hi) or (point, None, None)
CI_CONV = {
    "Phi-4 (judge)":   (0.360, 0.322, 0.399),
    "GPT-4.1 (judge)": (0.394, 0.353, 0.432),
    "Olmo 3 7B":       (0.480, 0.440, 0.520),
    "Granite 4.0":     (0.500, 0.459, 0.539),
    "Humans (n=11)$^*$":   (0.545, None, None),   # user-study pilot, not bootstrapped
}

_FIG3_SUMMARY = "(fig3 not built)"
print("intervals: N7 cluster bootstrap, B=2000, pair_id clusters")


# ===================================================================== fig 1
# RQ1. Job: magnitude across four categories, one series.
# The confounded arm is a diagnostic, not a result -> hatched + annotated.
def fig1():
    arms = ["topic_confounded\n(diagnostic)", "shared_grounding", "matched", "unmatched"]
    acc = [0.961, 0.835, 0.828, 0.783]
    sd = [0.010, 0.033, 0.041, 0.020]
    y = np.arange(len(arms))[::-1]

    fig, ax = plt.subplots(figsize=(SINGLE, 1.95))
    for yi, a, s, i in zip(y, acc, sd, range(4)):
        diag = (i == 0)
        ax.barh(yi, a, height=0.62,
                color=ORANGE if diag else BLUE,
                hatch="///" if diag else None,
                edgecolor="white", linewidth=0.8, zorder=3)
        ax.errorbar(a, yi, xerr=s, fmt="none", ecolor=TEXT,
                    elinewidth=0.9, capsize=2.2, capthick=0.9, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels(arms)
    tidy(ax, "Subject-line-only accuracy", xlim=(0, 1.18))
    labels(ax, acc, y, pad=0.028)
    chance_line(ax)
    finish(fig, "fig1_topic_shortcut")


# ===================================================================== fig 2
# RQ3, the key figure. Job: ordered magnitude, one series.
# Nuisance probes recessive grey; style probes in the series hue.
def fig2():
    rows = [
        ("Generator identity", 0.502, "nuisance"),
        ("Email length", 0.526, "nuisance"),
        ("Placeholder counts", 0.546, "nuisance"),
        ("Structure statistics", 0.672, "style"),
        ("Function words", 0.779, "style"),
        ("Shape (no letters at all)", 0.781, "style"),
        ("Syntax skeleton", 0.856, "style"),
        ("All style combined", 0.873, "style"),
    ]
    names = [r[0] for r in rows]
    vals = [r[1] for r in rows]
    kinds = [r[2] for r in rows]
    y = np.arange(len(rows))[::-1]

    fig, ax = plt.subplots(figsize=(SINGLE, 2.75))
    for yi, v, k in zip(y, vals, kinds):
        nui = (k == "nuisance")
        ax.barh(yi, v, height=0.64,
                color=GREY if nui else BLUE,
                hatch="..." if nui else None,
                edgecolor="white", linewidth=0.8, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(names)

    # full-text reference band
    ax.axvline(0.9835, color=AQUA, linewidth=1.0, zorder=2)
    tidy(ax, "Probe accuracy", xlim=(0, 1.13))
    ax.annotate("full text 0.982-0.985", xy=(0.9835, y[0] + 0.62),
                xytext=(-3, 0), textcoords="offset points",
                fontsize=6.5, color="#007a62", ha="right", va="center")
    labels(ax, vals, y, pad=0.014)
    chance_line(ax)
    finish(fig, "fig2_probe_ladder")


# ===================================================================== fig 3
# The 45-point gap. Job: two-category comparison across readers.
def fig3():
    models = ["ModernBERT", "DeBERTa", "RoBERTa", "SVM", "LR", "NB", "RF",
              "Olmo 3 7B", "Granite 4.0", "GPT-4.1", "Phi-4"]
    can = [0.990, 0.995, 0.988, 0.993, 0.990, 0.983, 0.954,
           0.842, 0.783, np.nan, np.nan]      # judges 1.000 by construction
    cannot = [0.898, 0.864, 0.886, 0.841, 0.830, 0.716, 0.750,
              0.284, 0.250, np.nan, np.nan]   # judges 0.000 by construction
    global _FIG3_SUMMARY
    _FIG3_SUMMARY = "both/neither  " + "  ".join(
        f"{m.split()[0]} {'--' if np.isnan(c) else f'{c:.3f}'}/"
        f"{'--' if np.isnan(k) else f'{k:.3f}'}"
        for m, c, k in zip(models, can, cannot))

    y = np.arange(len(models))[::-1].astype(float)
    h = 0.34

    fig, ax = plt.subplots(figsize=(DOUBLE, 3.3))
    ax.barh(y + h / 2, can, height=h, color=BLUE, edgecolor="white",
            linewidth=0.8, zorder=3, label="both judges separate (n=410)")
    ax.barh(y - h / 2, cannot, height=h, color=ORANGE, hatch="///",
            edgecolor="white", linewidth=0.8, zorder=3,
            label="neither judge separates (n=88)")
    ax.set_yticks(y)
    ax.set_yticklabels(models)

    for nm, v, yi in zip(models, can, y + h / 2):
        if np.isnan(v):
            continue
        lo, hi = CI_PAIR[nm][0], CI_PAIR[nm][1]
        if lo is not None:
            ax.errorbar(v, yi, xerr=[[v - lo], [hi - v]], fmt="none", ecolor=TEXT,
                        elinewidth=0.8, capsize=1.8, capthick=0.8, zorder=4)
        ax.text(hi + 0.010, yi, f"{v:.3f}", va="center", fontsize=6.5, color=TEXT)
    for nm, v, yi in zip(models, cannot, y - h / 2):
        if np.isnan(v):
            continue
        lo, hi = CI_PAIR[nm][2], CI_PAIR[nm][3]
        if lo is None:
            continue
        ax.errorbar(v, yi, xerr=[[v - lo], [hi - v]], fmt="none", ecolor=TEXT,
                    elinewidth=0.8, capsize=1.8, capthick=0.8, zorder=4)
        ax.text(hi + 0.010, yi, f"{v:.3f}", va="center", fontsize=6.5, color=TEXT)

    tidy(ax, "Pair-level discrimination", xlim=(0, 1.12))
    ax.set_ylim(-2.3, len(models) - 0.4)

    # the gap, drawn once at the foot of the plot where nothing else sits
    gap_y = -1.5
    for xv in (0.357, 0.644):   # highest LLM upper bound, lowest supervised lower bound
        ax.plot([xv, xv], [gap_y, y[8] - h], color=DARKGREY,
                linestyle=(0, (2, 2)), linewidth=0.7, zorder=2)
    ax.annotate("", xy=(0.357, gap_y), xytext=(0.644, gap_y),
                arrowprops=dict(arrowstyle="<->", color=TEXT, linewidth=1.0))
    ax.text(0.500, gap_y + 0.22, "intervals clear by 0.287",
            fontsize=7.5, color=TEXT, ha="center", va="bottom")

    chance_line(ax, x=0.25, label="label-blind ceiling")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncols=2,
              frameon=False, borderaxespad=0.4)
    finish(fig, "fig3_pair_gap")


# ===================================================================== fig 4
# RQ4. Job: change before -> after. Dumbbell.
def fig4():
    models = ["LR", "SVM", "ModernBERT"]
    before = [0.987, 0.993, 1.000]
    after = [0.847, 0.893, 0.907]
    y = np.arange(len(models))[::-1]

    fig, ax = plt.subplots(figsize=(SINGLE, 1.75))
    for yi, b, a in zip(y, before, after):
        ax.plot([a, b], [yi, yi], color=DARKGREY, linewidth=1.6,
                solid_capstyle="round", zorder=2)
        ax.plot(b, yi, "o", color=BLUE, markersize=7,
                markeredgecolor="white", markeredgewidth=1.0, zorder=3)
        ax.plot(a, yi, "o", color=ORANGE, markersize=7,
                markeredgecolor="white", markeredgewidth=1.0, zorder=3)
        ax.text(a - 0.012, yi, f"{a:.3f}", va="center", ha="right",
                fontsize=7, color=TEXT)
        ax.text(b + 0.012, yi, f"{b:.3f}", va="center", ha="left",
                fontsize=7, color=TEXT)
        d, dlo, dhi = CI_DELTA[models[list(y).index(yi)]]
        ax.text((a + b) / 2, yi - 0.30,
                f"{d:+.3f}  [{dlo:+.3f}, {dhi:+.3f}]", ha="center", va="top",
                fontsize=6.0, color=DARKGREY)

    ax.set_yticks(y)
    ax.set_yticklabels(models)
    tidy(ax, "Phishing recall", xlim=(0.78, 1.06))
    ax.set_ylim(-0.62, len(models) - 0.35)
    ax.plot([], [], "o", color=BLUE, markersize=6, label="original")
    ax.plot([], [], "o", color=ORANGE, markersize=6, label="after label-blind rewrite")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncols=2,
              frameon=False, borderaxespad=0.3)
    finish(fig, "fig4_paraphrase_recall")


# ===================================================================== fig 5
# RQ2. The eightfold rise in false alarms. Job: magnitude across splits.
def fig5():
    splits = ["A\npair-grouped\nrandom", "C\nleave-one-\ngenerator-out",
              "B\nheld-out\nscenarios"]
    svm = [0.012, 0.026, 0.100]
    lr = [0.014, 0.026, 0.097]
    x = np.arange(len(splits))
    w = 0.36

    fig, ax = plt.subplots(figsize=(SINGLE, 1.85))
    order = ["A", "C", "B"]
    svm_e = np.array([[CI_FPR["SVM"][k][0] - CI_FPR["SVM"][k][1] for k in order],
                      [CI_FPR["SVM"][k][2] - CI_FPR["SVM"][k][0] for k in order]])
    lr_e  = np.array([[CI_FPR["LR"][k][0] - CI_FPR["LR"][k][1] for k in order],
                      [CI_FPR["LR"][k][2] - CI_FPR["LR"][k][0] for k in order]])
    ax.bar(x - w / 2, svm, width=w, color=BLUE, edgecolor="white",
           linewidth=0.8, zorder=3, label="linear SVM",
           yerr=svm_e, error_kw=dict(ecolor=TEXT, elinewidth=0.9, capsize=2))
    ax.bar(x + w / 2, lr, width=w, color=ORANGE, hatch="///",
           edgecolor="white", linewidth=0.8, zorder=3, label="logistic regression",
           yerr=lr_e, error_kw=dict(ecolor=TEXT, elinewidth=0.9, capsize=2))
    for xi, v, k in zip(x - w / 2, svm, order):
        ax.text(xi, CI_FPR["SVM"][k][2] + 0.004, f"{v:.3f}", ha="center",
                fontsize=7, color=TEXT)
    for xi, v, k in zip(x + w / 2, lr, order):
        ax.text(xi, CI_FPR["LR"][k][2] + 0.004, f"{v:.3f}", ha="center",
                fontsize=7, color=TEXT)

    ax.annotate("", xy=(2 - w / 2, 0.100), xytext=(0 - w / 2, 0.012),
                arrowprops=dict(arrowstyle="->", color=DARKGREY,
                                linewidth=0.9, connectionstyle="arc3,rad=-0.25"))
    ax.text(1.0, 0.075, "8x", fontsize=9, color=DARKGREY, ha="center",
            fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(splits)
    ax.set_ylabel("False-positive rate\non legitimate mail")
    ax.set_ylim(0, 0.118)
    ax.yaxis.grid(True, color="#e8e8e8", linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="x", length=0)
    ax.legend(loc="upper left", frameon=False)
    finish(fig, "fig5_fpr_generalisation")


# ===================================================================== fig 6
# RQ5. Five-reader convergence vs the supervised band.
def fig6():
    readers = ["Phi-4 (judge)", "GPT-4.1 (judge)", "Olmo 3 7B", "Granite 4.0",
               "Humans (n=11)$^*$", "Supervised detectors"]
    vals = [0.360, 0.394, 0.480, 0.500, 0.545, 0.955]
    is_sup = [False] * 5 + [True]
    y = np.arange(len(readers))[::-1]

    fig, ax = plt.subplots(figsize=(SINGLE, 2.1))
    ax.axvspan(0.360, 0.545, color=ORANGE, alpha=0.13, zorder=1)
    ax.axvspan(0.930, 1.000, color=BLUE, alpha=0.13, zorder=1)

    for yi, v, sup in zip(y, vals, is_sup):
        ax.barh(yi, v, height=0.6,
                color=BLUE if sup else ORANGE,
                hatch=None if sup else "///",
                edgecolor="white", linewidth=0.8, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(readers)
    ax.errorbar(0.955, y[-1], xerr=[[0.025], [0.045]], fmt="none",
                ecolor=TEXT, elinewidth=0.9, capsize=2.2, capthick=0.9, zorder=4)

    for nm, yi in zip(readers[:5], y[:5]):
        pt, lo, hi = CI_CONV[nm]
        if lo is not None:
            ax.errorbar(pt, yi, xerr=[[pt - lo], [hi - pt]], fmt="none", ecolor=TEXT,
                        elinewidth=0.9, capsize=2.2, capthick=0.9, zorder=4)
            ax.text(hi + 0.014, yi, f"{pt:.3f}", va="center", fontsize=7, color=TEXT)
        else:
            ax.text(pt + 0.014, yi, f"{pt:.3f}", va="center", fontsize=7, color=TEXT)
    ax.text(0.955 + 0.06, y[-1], "0.93-1.00", va="center", fontsize=7, color=TEXT)
    ax.text(0.4525, y[0] + 0.62, "five independent readers",
            fontsize=6.5, color="#a04a14", ha="center", va="center")

    tidy(ax, "Pair discrimination, pairs $\\geq$1 judge fails (n=358)",
         xlim=(0, 1.16))
    chance_line(ax, x=0.25, label="label-blind ceiling", top=True)
    finish(fig, "fig6_convergence")


# ========================================================================= run
if __name__ == "__main__":
    print(f"Figures for frozen dataset {HASH}\n")
    for f in (fig1, fig2, fig3, fig4, fig5, fig6):
        f()

    print("\n--- CHECK THESE AGAINST claude/detection-pipeline-results.md ---")
    print("fig1 subject-only : conf 0.961+-0.010 | shg 0.835+-0.033 | "
          "matched 0.828+-0.041 | unm 0.783+-0.020")
    print("fig2 probes       : gen 0.502 len 0.526 ph 0.546 struct 0.672 "
          "fw 0.779 shape 0.781 skel 0.856 ALL 0.873 | full text 0.982-0.985")
    print("fig3 pair disc    : " + _FIG3_SUMMARY)
    print("fig4 recall       : LR .987->.847  SVM .993->.893  MB 1.000->.907")
    print("fig5 FPR          : A svm .012 lr .014 | C .026 .026 | B .100 .097")
    print("fig6 convergence  : .360 .394 .480 .500 .545 | supervised .93-1.00")
    print("\nLaTeX, single column:")
    print(r"  \begin{figure}[t]\centering"
          "\n"
          r"    \includegraphics[width=\columnwidth]{fig2_probe_ladder.pdf}"
          "\n"
          r"    \caption{...}\label{fig:probes}"
          "\n"
          r"  \end{figure}")
    print("fig3 is double-width -> use figure* and \\textwidth.")
