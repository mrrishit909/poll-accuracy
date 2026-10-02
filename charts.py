"""Step 6: charts.   ./venv/bin/python charts.py -> charts/01_vs_moe.png, 02_sample_size.png, 03_variance.png, 04_cycles.png, 05_averaging.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).parent
R = HERE / "results"
INK, DIM, GRID, BG, BLUE, ORANGE, GRAY = "#f2f2f0", "#8a8a87", "#1d1d1d", "#0b0b0b", "#3987e5", "#d95926", "#9a9a96"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": INK,
                     "axes.edgecolor": "#3a3a3a", "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": DIM,
                     "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13,
                     "axes.titlelocation": "left", "axes.titlepad": 12})


def save(fig, name):
    fig.tight_layout(); fig.savefig(HERE / "charts" / name, dpi=150); plt.close(fig)


def main():
    (HERE / "charts").mkdir(exist_ok=True)
    d = pd.read_csv(R / "polls.csv")
    s = pd.read_csv(R / "summary.csv").iloc[0]
    z = (d["error"] / d["sampling_se"]).clip(-8, 8)
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.hist(z, bins=np.arange(-8, 8.25, 0.25), density=True, color=GRAY, label="actual polls")
    x = np.linspace(-8, 8, 400)
    ax.plot(x, stats.norm.pdf(x), color=BLUE, linewidth=2, label="if sampling were the only error")
    for v in (-1.96, 1.96):
        ax.axvline(v, color=ORANGE, linestyle="--", linewidth=1)
    ax.text(2.1, 0.3, f"{s['pct_outside_stated_moe']:.0f}% of polls miss by more\nthan their own margin of error\n(5% expected)", color=INK, fontsize=10)
    ax.set_xlabel("poll error in units of the poll's own sampling error (clipped at ±8)")
    ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="upper left"); ax.grid(axis="x", visible=False)
    ax.set_title(f"{int(s['polls']):,} polls, 1998-2022: errors are about {s['ratio']:.1f} times what sampling alone explains")
    save(fig, "01_vs_moe.png")

    ss = pd.read_csv(R / "sample_size.csv")
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.plot(ss["median_n"], ss["rmse"], color=ORANGE, marker="o", linewidth=2, label="actual error (RMSE)")
    ax.plot(ss["median_n"], ss["rmse_if_only_sampling"], color=BLUE, marker="o", linewidth=2, label="sampling error alone")
    nn = np.linspace(300, 1500, 100)
    ax.plot(nn, np.sqrt(ss["floor_rmse_from_fit"][0] ** 2 + ss["fit_k"][0] / nn), color=DIM, linestyle="--", label="fit: floor + k / n")
    ax.axhline(ss["floor_rmse_from_fit"][0], color=DIM, linewidth=1)
    ax.text(1310, ss["floor_rmse_from_fit"][0] + 0.15, f"floor {ss['floor_rmse_from_fit'][0]:.1f} pts: no sample size removes it", color=INK, fontsize=9, ha="right")
    ax.set_xlabel("poll sample size (median of each sixth of polls)"); ax.set_ylabel("error in the margin (points)")
    ax.set_ylim(0, 10); ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="upper right")
    ax.set_title("Bigger samples help less than the formula says")
    save(fig, "02_sample_size.png")

    v = pd.read_csv(R / "variance.csv")
    fig, ax = plt.subplots(figsize=(10, 2.6))
    left = 0
    for (_, r), col in zip(v.iterrows(), [ORANGE, BLUE, GRAY]):
        ax.barh([0], [100 * r["share"]], left=left, color=col, height=0.5)
        short = {"election cycle (every race that year)": "election year", "race (every poll of one contest)": "the race (all its polls)", "the individual poll": "the single poll"}[r["level"]]
        ax.text(left + 100 * r["share"] / 2, 0, f"{short}\n{100 * r['share']:.0f}%\nSD {r['sd_points']:.1f} pts", ha="center", va="center", color=BG if col != BLUE else INK, fontsize=9.5)
        left += 100 * r["share"]
    ax.set_xlim(0, 100); ax.set_yticks([]); ax.grid(False); ax.set_xlabel("share of the variance of poll errors (mixed model)")
    ax.set_title("Half of a poll's error is shared by every poll of the same race")
    save(fig, "03_variance.png")

    c = pd.read_csv(R / "by_cycle.csv")
    fig, ax = plt.subplots(figsize=(10, 3.8))
    col = [BLUE if m > 0 else ORANGE for m in c["mean_error"]]
    ax.bar(c["cycle"].astype(str), c["mean_error"], color=col, width=0.6)
    ax.errorbar(range(len(c)), c["mean_error"], yerr=[c["mean_error"] - c["lo95"], c["hi95"] - c["mean_error"]], fmt="none", ecolor=DIM, capsize=3)
    ax.axhline(0, color=DIM, linewidth=1)
    ax.set_ylabel("average error (points, + = Democrat overstated)"); ax.grid(axis="x", visible=False)
    ax.set_title("The direction of the miss changes from year to year (95% CI, clustered by race)")
    save(fig, "04_cycles.png")

    a = pd.read_csv(R / "averaging.csv")
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.plot(a["polls_averaged"], a["mean_abs_error"], color=ORANGE, marker="o", linewidth=2, label="actual: average of k polls of the same race")
    ax.plot(a["polls_averaged"], a["mean_abs_error"][0] / np.sqrt(a["polls_averaged"]), color=BLUE, marker="o", linewidth=2, label="if errors were independent (1/√k)")
    for k, e in zip(a["polls_averaged"], a["mean_abs_error"]):
        ax.text(k, e + 0.2, f"{e:.1f}", ha="center", color=INK, fontsize=9)
    ax.set_xticks(a["polls_averaged"]); ax.set_xlabel("polls averaged"); ax.set_ylabel("average miss (points)"); ax.set_ylim(0, 6.2)
    ax.legend(frameon=False, labelcolor=INK, fontsize=9)
    ax.set_title(f"Averaging helps, then stops: {int(a['races'][0])} races with 10 or more polls")
    save(fig, "05_averaging.png")
    print("charts written")


if __name__ == "__main__":
    main()
