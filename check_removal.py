"""What happens if we remove the sampled techniques from the true group's profile?

Run from the repo root (it uses analysis.py's own scoring code):
    python check_removal.py

For v20.0 it samples k techniques from each group exactly like analysis.py
(same seeds), then scores each query twice:
    now      the way analysis.py does it today
    removed  after deleting the sampled techniques from the true group's profile
"""

import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path

from analysis import ranking_reference, score_query


def without(reference, group, query):
    """The same reference, but with the query removed from one group's profile.
    The rarity weights stay the same. That can't change the result here: after
    removal the true group shares nothing with the query, so it scores 0 anyway."""
    profiles, weights, totals, sizes = reference
    reduced = profiles[group] - query
    return ({**profiles, group: reduced}, weights,
            {**totals, group: sum(weights[t] for t in reduced)},
            {**sizes, group: len(reduced)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("part_a/data/processed"))
    parser.add_argument("--version", default="20.0")
    parser.add_argument("--repeats", type=int, default=25)
    args = parser.parse_args()

    profiles = defaultdict(set)
    with open(args.data / "links.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["version"] == args.version:
                profiles[row["group_id"]].add(row["technique_id"])

    print(f"ATT&CK v{args.version}, rarity-weighted score, {args.repeats} samples per group\n")
    print(f"{'k':>3} {'groups':>7} {'now top-1':>10} {'removed top-1':>14} {'random top-1':>13}")
    for k in range(1, 11):
        # The same groups for both: each needs at least one technique left after removal
        cohort = {g: p for g, p in profiles.items() if len(p) > k}
        reference = ranking_reference(cohort)
        now = removed = 0.0
        for g in sorted(cohort):
            rng = random.Random(f"5110-{g}-{k}")  # same seeds as analysis.py
            for _ in range(args.repeats):
                query = set(rng.sample(sorted(cohort[g]), k))
                now += score_query(query, g, reference)["weighted_top1"]
                removed += score_query(query, g, without(reference, g, query))["weighted_top1"]
        n = len(cohort) * args.repeats
        print(f"{k:>3} {len(cohort):>7} {now / n:>10.1%} {removed / n:>14.1%} "
              f"{1 / len(cohort):>13.1%}")


if __name__ == "__main__":
    main()
