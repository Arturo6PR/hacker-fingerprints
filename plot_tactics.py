"""Bar chart of the most common tactics (Member D, task 3).

Run from the repo root (after unzipping Part_A_Deliverables.zip):
    python plot_tactics.py
Use --version 18.1 (for example) to draw another release, and --data to point
at a different folder with the combined tables.

For one release (v20.0 by default) it counts how many groups use at least one
technique in each tactic, prints the table, and saves:
    outputs/figures/tactics_v20.0.png   the chart
    outputs/figures/tactics_v20.0.csv   the numbers behind it (use these in the report)
"""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw straight to a file, no window needed
import matplotlib.pyplot as plt


def read_rows(path, version):
    """Rows of one CSV file that belong to the chosen release."""
    with open(path, newline="", encoding="utf-8") as f:
        return [row for row in csv.DictReader(f) if row["version"] == version]


def pretty(tactic):
    """'command-and-control' -> 'Command and Control'."""
    return " ".join(w if w == "and" else w.capitalize() for w in tactic.split("-"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("part_a/data/processed"))
    parser.add_argument("--version", default="20.0")
    parser.add_argument("--output", type=Path, default=Path("outputs/figures"))
    args = parser.parse_args()

    # 1. Each technique's tactics, e.g. T1059 -> ["execution"]
    tactics_of = {row["attack_id"]: json.loads(row["tactics"])
                  for row in read_rows(args.data / "techniques.csv", args.version)}

    # 2. Each group's techniques, from the links table
    techniques_of = defaultdict(set)
    for row in read_rows(args.data / "links.csv", args.version):
        techniques_of[row["group_id"]].add(row["technique_id"])

    # 3. For every group, the set of tactics it touches; count each tactic once per group.
    #    A technique with several tactics counts toward each of them.
    counts = Counter()
    for techniques in techniques_of.values():
        counts.update({t for tech in techniques for t in tactics_of[tech]})
    n_groups = len(techniques_of)  # groups with at least one technique (empty groups are skipped)

    # 4. Print and save the numbers behind the chart, most common first
    table = [(t, c, 100 * c / n_groups) for t, c in counts.most_common()]
    print(f"ATT&CK v{args.version}: {n_groups} groups with at least one technique\n")
    for tactic, count, share in table:
        print(f"  {pretty(tactic):<22} {count:>4} groups  {share:5.1f}%")
    args.output.mkdir(parents=True, exist_ok=True)
    stem = args.output / f"tactics_v{args.version}"
    with open(f"{stem}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["tactic", "groups", "percent_of_groups", "n_groups"])
        writer.writerows([(t, c, round(s, 1), n_groups) for t, c, s in table])

    # 5. Horizontal bar chart in the same style as Part A's histogram
    names = [pretty(t) for t, _, _ in table][::-1]   # reversed so the biggest bar is on top
    shares = [s for _, _, s in table][::-1]
    labels = [f"{s:.0f}% ({c})" for _, c, s in table][::-1]
    fig, ax = plt.subplots(figsize=(9, 6))
    bars = ax.barh(names, shares, color="#2f6690")
    ax.bar_label(bars, labels=labels, padding=4, fontsize=9)
    ax.set_xlim(0, 115)  # room for the labels
    ax.set_xticks(range(0, 101, 20))
    ax.set_title(f"Share of threat groups using each tactic, ATT&CK v{args.version}",
                 loc="left", weight="bold")
    ax.set_xlabel("Groups using at least one technique in the tactic (%)")
    ax.grid(axis="x", alpha=0.22)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, f"n = {n_groups} groups with at least one documented technique. "
             "A technique can belong to several tactics.", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(f"{stem}.png", dpi=220)
    print(f"\nSaved {stem}.png and {stem}.csv")


if __name__ == "__main__":
    main()
