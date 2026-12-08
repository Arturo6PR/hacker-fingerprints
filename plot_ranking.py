"""Ranking accuracy chart for slide 4 and the report (Member D).

Run from the repo root after ranking_stats.py:
    python plot_ranking.py

It reads outputs/stats/accuracy_ci.csv and draws top-1 and top-5 accuracy
against k (the number of techniques in the query) for the latest release,
with 95% confidence bands. Use --version 8.2 (for example) for another release.
Saves outputs/figures/ranking_accuracy_v20.0.png
"""

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw straight to a file, no window needed
import matplotlib.pyplot as plt

STYLE = {  # method: (label, colour, line style)
    "weighted": ("Rarity-weighted score", "#2f6690", "-"),
    "largest": ("Largest-group baseline", "#d1495b", "-"),
    "random": ("Random guess", "#888888", "--"),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stats", type=Path, default=Path("outputs/stats/accuracy_ci.csv"))
    parser.add_argument("--version", default=None, help="release to plot (default: the latest)")
    parser.add_argument("--output", type=Path, default=Path("outputs/figures"))
    args = parser.parse_args()

    with open(args.stats, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    version = args.version or rows[-1]["version"]  # the file lists releases in order
    rows = [r for r in rows if r["version"] == version]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    for ax, metric, title in [(axes[0], "top1", "Top-1: true group ranked first"),
                              (axes[1], "top5", "Top-5: true group in the top five")]:
        for method, (label, colour, style) in STYLE.items():
            points = sorted((int(r["k"]), 100 * float(r["mean"]), 100 * float(r["ci_low"]),
                             100 * float(r["ci_high"])) for r in rows
                            if r["method"] == method and r["metric"] == metric)
            ks = [p[0] for p in points]
            ax.plot(ks, [p[1] for p in points], style, color=colour, marker="o",
                    markersize=4, linewidth=2, label=label)
            if method != "random":  # random has no uncertainty, so no band
                ax.fill_between(ks, [p[2] for p in points], [p[3] for p in points],
                                color=colour, alpha=0.15, linewidth=0)
        # Show how many groups were tested at each k under the tick label
        groups = {int(r["k"]): r["groups"] for r in rows}
        ax.set_xticks(sorted(groups))
        ax.set_xticklabels([f"{k}\n({groups[k]})" for k in sorted(groups)])
        ax.set_xlabel("k = techniques in the query\n(groups tested)")
        ax.set_title(title, loc="left", weight="bold")
        ax.set_ylim(0, 100)
        ax.grid(axis="y", alpha=0.22)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Accuracy (%)")
    axes[0].legend(frameon=False, loc="lower right")
    fig.suptitle(f"Identifying a group from k of its techniques, ATT&CK v{version}",
                 x=0.01, ha="left", weight="bold")
    fig.text(0.01, 0.01, "Shaded bands: 95% bootstrap intervals over groups. Groups present in "
             "all seven releases with at least k techniques.", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))

    args.output.mkdir(parents=True, exist_ok=True)
    out = args.output / f"ranking_accuracy_v{version}.png"
    fig.savefig(out, dpi=220)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
