"""Confidence intervals and tests for the ranking and campaign results (Member D).

Run from the repo root after analysis.py:
    python ranking_stats.py

It reads outputs/detailed/ranking_by_group.csv and campaign_audit.csv, prints a
short summary, and writes four tables to outputs/stats/:
    accuracy_ci.csv         every accuracy with a 95% confidence interval
    method_differences.csv  weighted vs unweighted, and weighted vs largest
    change_over_time.csv    first vs last release, for the same groups
    campaign_ci.csv         campaign test results with 95% intervals

How it works, in plain words:
- The unit is the GROUP. analysis.py already averaged each group's 25 random
  queries, so we treat each group as one data point.
- Bootstrap: resample the groups with replacement 2,000 times, recompute the
  average each time, and keep the middle 95% of those averages as the interval.
- Paired test: two methods (or two releases) are scored on the same groups, so
  we compare them group by group with a Wilcoxon signed-rank test.
- Many tests at once: Holm's adjustment raises the p-values so that, within each
  family of tests, the chance of any false "significant" result stays at 5%.
"""

import argparse
import csv
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

METHODS = ("weighted", "unweighted", "largest", "random")
COMPARISONS = (("weighted", "unweighted"), ("weighted", "largest"))
RESAMPLES = 2000


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows([round(x, 4) if isinstance(x, float) else x for x in row] for row in rows)


def interval(values, picks):
    """95% bootstrap interval for the mean. picks holds the resampled row numbers."""
    low, high = np.percentile(values[picks].mean(axis=1), [2.5, 97.5])
    return float(low), float(high)


def paired_p(differences):
    """Wilcoxon signed-rank test: are the group-by-group differences centred on zero?"""
    if np.all(differences == 0):
        return 1.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # scipy warns about ties; the p-value is still fine
        return float(wilcoxon(differences).pvalue)


def add_holm(rows, family_of, p_column):
    """Append a Holm-adjusted p-value to each row, adjusting within each family."""
    families = defaultdict(list)
    for i, row in enumerate(rows):
        families[family_of(row)].append(i)
    for members in families.values():
        members.sort(key=lambda i: rows[i][p_column])  # smallest p first
        running = 0.0
        for rank, i in enumerate(members):
            running = max(running, (len(members) - rank) * rows[i][p_column])
            rows[i].append(min(1.0, running))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("outputs/detailed"))
    parser.add_argument("--output", type=Path, default=Path("outputs/stats"))
    args = parser.parse_args()
    rng = np.random.default_rng(5110)  # fixed seed, so the intervals are the same every run

    # Collect each group's results by (release, k)
    cells = defaultdict(list)
    for row in read_csv(args.input / "ranking_by_group.csv"):
        cells[(row["version"], int(row["query_size"]))].append(row)
    versions = list(dict.fromkeys(v for v, _ in cells))  # releases in file (chronological) order
    first, last = versions[0], versions[-1]

    # 1-2. Accuracy intervals, and method-vs-method differences on the same groups
    accuracy, differences = [], []
    for (version, k), rows in cells.items():
        n = len(rows)
        picks = rng.integers(0, n, size=(RESAMPLES, n))  # same resamples for every metric
        for top in (1, 5):
            values = {m: np.array([float(r[f"{m}_top{top}"]) for r in rows]) for m in METHODS}
            for m in METHODS:
                accuracy.append([version, k, n, m, f"top{top}", values[m].mean(),
                                 *interval(values[m], picks)])
            for a, b in COMPARISONS:
                diff = values[a] - values[b]
                differences.append([version, k, n, f"{a} - {b}", f"top{top}", diff.mean(),
                                    *interval(diff, picks), paired_p(diff)])
    add_holm(differences, family_of=lambda r: (r[3], r[4]), p_column=8)

    # 3. Change from the first to the last release, for the same groups
    changes = []
    for k in sorted({k for _, k in cells}):
        before = {r["group_id"]: r for r in cells[(first, k)]}
        after = {r["group_id"]: r for r in cells[(last, k)]}
        groups = sorted(before.keys() & after.keys())
        picks = rng.integers(0, len(groups), size=(RESAMPLES, len(groups)))
        for top in (1, 5):
            for m in ("weighted", "largest"):
                col = f"{m}_top{top}"
                diff = np.array([float(after[g][col]) - float(before[g][col]) for g in groups])
                changes.append([k, len(groups), m, f"top{top}", first, last, diff.mean(),
                                *interval(diff, picks), paired_p(diff)])
    add_holm(changes, family_of=lambda r: (r[2], r[3]), p_column=9)

    # 4. Campaign test: one data point per scored campaign
    scored = [r for r in read_csv(args.input / "campaign_audit.csv") if r["status"] == "scored"]
    campaigns = []
    if scored:
        picks = rng.integers(0, len(scored), size=(RESAMPLES, len(scored)))
        for top in (1, 5):
            for m in METHODS:
                values = np.array([float(r[f"{m}_top{top}"]) for r in scored])
                campaigns.append([m, f"top{top}", len(scored), values.mean(), *interval(values, picks)])

    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "accuracy_ci.csv",
              ["version", "k", "groups", "method", "metric", "mean", "ci_low", "ci_high"], accuracy)
    write_csv(args.output / "method_differences.csv",
              ["version", "k", "groups", "comparison", "metric", "mean_difference",
               "ci_low", "ci_high", "p_value", "p_holm"], differences)
    write_csv(args.output / "change_over_time.csv",
              ["k", "groups", "method", "metric", "from", "to", "mean_change",
               "ci_low", "ci_high", "p_value", "p_holm"], changes)
    write_csv(args.output / "campaign_ci.csv",
              ["method", "metric", "campaigns", "mean", "ci_low", "ci_high"], campaigns)

    # Short summary: the last release, top-1. * means Holm-adjusted p < 0.05
    pct = lambda x: f"{100 * x:5.1f}"
    acc = {(r[0], r[1], r[3], r[4]): r for r in accuracy}
    diff = {(r[0], r[1], r[3], r[4]): r for r in differences}
    print(f"Top-1 accuracy in v{last}, with 95% intervals (* = significant after Holm):\n")
    print("  k  weighted              largest               weighted - largest")
    for k in sorted({k for _, k in cells}):
        w, l = acc[(last, k, "weighted", "top1")], acc[(last, k, "largest", "top1")]
        d = diff[(last, k, "weighted - largest", "top1")]
        star = "*" if d[9] < 0.05 else " "
        print(f" {k:2d}  {pct(w[5])} [{pct(w[6])},{pct(w[7])}]  {pct(l[5])} [{pct(l[6])},{pct(l[7])}]"
              f"  {100 * d[5]:+5.1f} [{100 * d[6]:+5.1f},{100 * d[7]:+5.1f}] {star}")
    print(f"\nChange in top-1 from v{first} to v{last} (same groups):\n")
    print("  k  weighted               largest")
    for k in sorted({k for _, k in cells}):
        w = next(r for r in changes if r[0] == k and r[2] == "weighted" and r[3] == "top1")
        l = next(r for r in changes if r[0] == k and r[2] == "largest" and r[3] == "top1")
        print(f" {k:2d}  {100 * w[6]:+5.1f} [{100 * w[7]:+5.1f},{100 * w[8]:+5.1f}] {'*' if w[10] < 0.05 else ' '}"
              f"  {100 * l[6]:+5.1f} [{100 * l[7]:+5.1f},{100 * l[8]:+5.1f}] {'*' if l[10] < 0.05 else ' '}")
    if campaigns:
        print(f"\nCampaign test ({len(scored)} scored campaigns), with 95% intervals:\n")
        for m, metric, _, mean, low, high in campaigns:
            if m != "unweighted":
                print(f"  {m:<9} {metric}  {pct(mean)}% [{pct(low)}, {pct(high)}]")
    print(f"\nSaved four tables to {args.output}")


if __name__ == "__main__":
    main()
