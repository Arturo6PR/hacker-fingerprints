"""Explore ATT&CK campaigns and how they link to groups (Member D, task 1).

Run from the repo root after downloading the data with download_data.py:
    python explore_campaigns.py

It uses the project's own cleaning rules (read_release in prepare_data.py),
prints a summary for each release, and saves one row per campaign per
release to outputs/campaigns/campaigns.csv.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import median

from download_data import RAW_DIR, VERSIONS, snapshot_name
from prepare_data import attack_id, is_active, read_release


def campaign_names(path):
    """Short campaign ID (like C0001) -> campaign name, for active campaigns."""
    with path.open(encoding="utf-8") as source:
        objects = json.load(source)["objects"]
    return {attack_id(r): r.get("name", "") for r in objects
            if r.get("type") == "campaign" and is_active(r) and attack_id(r)}


def check_status(previous, groups, techniques, earlier_profiles):
    """The same rules analysis.py uses to decide whether a campaign gets scored."""
    if previous is None:
        return "no_earlier_release"
    if len(groups) != 1:
        return "missing_or_multiple_group_labels"
    if not techniques:
        return "no_documented_techniques"
    if not earlier_profiles.get(next(iter(groups))):
        return "group_unavailable_in_prior_release"
    return "scored"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=RAW_DIR)
    parser.add_argument("--output", type=Path, default=Path("outputs/campaigns"))
    parser.add_argument("--versions", nargs="+", choices=VERSIONS, default=VERSIONS)
    args = parser.parse_args()

    rows = []
    seen = set()            # campaigns already met in an earlier release
    previous = None         # the release before the current one
    earlier_profiles = {}   # group profiles from that earlier release
    for version in args.versions:
        path = args.raw / snapshot_name(version)
        snapshot = read_release(path)  # the team's cleaning rules
        names = campaign_names(path)
        campaigns, labels = snapshot.campaign_profiles, snapshot.campaign_labels

        for cid, techniques in sorted(campaigns.items()):
            groups = labels.get(cid, set())
            group = next(iter(groups)) if len(groups) == 1 else ""
            new = cid not in seen
            rows.append({
                "version": version,
                "campaign_id": cid,
                "name": names.get(cid, ""),
                "group_ids": ";".join(sorted(groups)),
                "techniques": len(techniques),
                "new_in_this_release": new,
                # analysis.py only scores a campaign in the first release it appears in
                "check_status": check_status(previous, groups, techniques, earlier_profiles)
                                if new else "already_seen",
                # How many of the campaign's techniques its group ALREADY had,
                # in this release and in the release before it
                "already_in_group_now": len(techniques & snapshot.profiles.get(group, set())),
                "already_in_group_before": len(techniques & earlier_profiles.get(group, set())),
            })

        attributed = Counter(min(len(labels.get(c, ())), 2) for c in campaigns)
        sizes = [len(t) for t in campaigns.values()]
        print(f"v{version}: {len(campaigns)} campaigns ({len(set(campaigns) - seen)} new) | "
              f"one group: {attributed[1]}, no group: {attributed[0]}, several: {attributed[2]} | "
              f"median techniques: {median(sizes) if sizes else 0}")
        seen.update(campaigns)
        previous, earlier_profiles = version, snapshot.profiles

    # Summary of the campaign check: which campaigns can be scored, and how much
    # of each scored campaign its group already had in the release before.
    firsts = [r for r in rows if r["new_in_this_release"]]
    print("\nCampaign check, first appearance of each campaign:")
    for status, count in Counter(r["check_status"] for r in firsts).most_common():
        print(f"  {status}: {count}")
    scored = [r for r in firsts if r["check_status"] == "scored"]
    if scored:
        shares = [r["already_in_group_before"] / r["techniques"] for r in scored]
        print(f"Scored campaigns: on average {sum(shares) / len(shares):.0%} of a campaign's "
              f"techniques were already in its group's profile one release earlier.")

    args.output.mkdir(parents=True, exist_ok=True)
    out = args.output / "campaigns.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["version"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSaved {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()
