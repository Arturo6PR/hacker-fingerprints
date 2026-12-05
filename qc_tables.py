"""Quality checks for the Part A tables (Member D).

Run from the repo root (after unzipping Part_A_Deliverables.zip):
    python qc_tables.py
Use --data to point at a different folder with the four CSVs.

It reads groups.csv, techniques.csv, links.csv and release_audit.csv,
runs each check, and prints PASS, PROBLEM or INFO:
    PASS     nothing wrong
    PROBLEM  probably a mistake in the tables -> report to Member A
    INFO     not wrong, but worth knowing (or worth a question)
Every PROBLEM and INFO row is also saved to outputs/qc/qc_issues.csv.
"""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

VERSIONS = ["8.2", "10.1", "12.1", "14.1", "16.1", "18.1", "20.0"]
EXPECTED_COLUMNS = {
    "groups": ["stix_id", "attack_id", "name", "aliases", "version"],
    "techniques": ["stix_id", "attack_id", "name", "tactics", "is_subtechnique", "parent_id", "version"],
    "links": ["group_id", "technique_id", "version"],
}
# Columns that must never be empty (aliases and parent_id are allowed to be empty).
REQUIRED = {
    "groups": ["stix_id", "attack_id", "name", "version"],
    "techniques": ["stix_id", "attack_id", "name", "tactics", "is_subtechnique", "version"],
    "links": ["group_id", "technique_id", "version"],
}
GROUP_ID = re.compile(r"G\d{4}")              # e.g. G0007
TECHNIQUE_ID = re.compile(r"T\d{4}(\.\d{3})?")  # e.g. T1059 or T1059.001

issues = []  # every PROBLEM / INFO found, saved to outputs/qc/qc_issues.csv at the end


def report(level, check, rows):
    """Print one check's result. rows = list of (version, detail) pairs."""
    if not rows:
        print(f"PASS     {check}")
        return
    print(f"{level:<8} {check}: {len(rows)} found")
    for version, detail in rows[:5]:  # show the first 5 so the screen stays readable
        print(f"           v{version}: {detail}")
    if len(rows) > 5:
        print(f"           ... and {len(rows) - 5} more in outputs/qc/qc_issues.csv")
    issues.extend({"level": level, "check": check, "version": v, "detail": d} for v, d in rows)


def read_table(folder, name):
    with open(folder / f"{name}.csv", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("part_a/data/processed"))
    folder = parser.parse_args().data

    tables = {}
    # 1-3. Structure: right columns, all seven versions, no blank required cells.
    for name in EXPECTED_COLUMNS:
        header, rows = read_table(folder, name)
        tables[name] = rows
        wrong = [] if header == EXPECTED_COLUMNS[name] else [("all", f"columns are {header}")]
        report("PROBLEM", f"{name}.csv has the agreed columns", wrong)
        found = sorted({r["version"] for r in rows}, key=lambda v: float(v))
        bad = [] if found == VERSIONS else [("all", f"versions found: {found}")]
        report("PROBLEM", f"{name}.csv has exactly the seven versions", bad)
        blanks = [(r["version"], f"blank {col} in row {i + 2}")
                  for i, r in enumerate(rows) for col in REQUIRED[name] if not r[col].strip()]
        report("PROBLEM", f"{name}.csv has no blank required cells", blanks)
    groups, techniques, links = tables["groups"], tables["techniques"], tables["links"]

    # 4. Duplicates: the same key should appear only once per version.
    for name, rows, key in [("groups", groups, "attack_id"), ("groups", groups, "stix_id"),
                            ("techniques", techniques, "attack_id"), ("techniques", techniques, "stix_id")]:
        counts = Counter((r["version"], r[key]) for r in rows)
        dupes = [(v, f"{k} appears {n} times") for (v, k), n in counts.items() if n > 1]
        report("PROBLEM", f"no duplicate {key} in {name}.csv", dupes)
    counts = Counter((r["version"], r["group_id"], r["technique_id"]) for r in links)
    dupes = [(v, f"{g} -> {t} appears {n} times") for (v, g, t), n in counts.items() if n > 1]
    report("PROBLEM", "no duplicate links", dupes)

    # 5. ID formats: short IDs look right, long STIX IDs start with the right type.
    bad = [(r["version"], f"group ID {r['attack_id']!r}") for r in groups
           if not GROUP_ID.fullmatch(r["attack_id"]) or not r["stix_id"].startswith("intrusion-set--")]
    bad += [(r["version"], f"technique ID {r['attack_id']!r}") for r in techniques
            if not TECHNIQUE_ID.fullmatch(r["attack_id"]) or not r["stix_id"].startswith("attack-pattern--")]
    report("PROBLEM", "IDs have the expected format", bad)

    # 6. Valid endpoints: every link must point to a group and a technique
    #    that exist in the SAME version.
    group_ids, technique_ids = defaultdict(set), defaultdict(set)
    for r in groups:
        group_ids[r["version"]].add(r["attack_id"])
    for r in techniques:
        technique_ids[r["version"]].add(r["attack_id"])
    bad = [(r["version"], f"{r['group_id']} -> {r['technique_id']}") for r in links
           if r["group_id"] not in group_ids[r["version"]]
           or r["technique_id"] not in technique_ids[r["version"]]]
    report("PROBLEM", "every link points to a group and technique in the same version", bad)

    # 7. Sub-techniques: a dot in the ID means sub-technique; its parent is the part
    #    before the dot, and that parent should exist in the same version.
    bad = []
    for r in techniques:
        tid, is_sub, parent = r["attack_id"], r["is_subtechnique"], r["parent_id"]
        expected_sub = "1" if "." in tid else "0"
        expected_parent = tid.split(".")[0] if "." in tid else ""
        if is_sub != expected_sub:
            bad.append((r["version"], f"{tid} has is_subtechnique={is_sub!r}"))
        elif parent != expected_parent:
            bad.append((r["version"], f"{tid} has parent_id={parent!r}"))
        elif parent and parent not in technique_ids[r["version"]]:
            bad.append((r["version"], f"{tid}'s parent {parent} is missing from this version"))
    report("PROBLEM", "sub-technique flags and parents are consistent", bad)

    # 8. List columns: aliases and tactics are stored as JSON lists like ["a", "b"].
    bad = []
    for name, rows, col in [("groups", groups, "aliases"), ("techniques", techniques, "tactics")]:
        for r in rows:
            try:
                value = json.loads(r[col]) if r[col] else []
                ok = isinstance(value, list) and (col != "tactics" or len(value) > 0)
            except json.JSONDecodeError:
                ok = False
            if not ok:
                bad.append((r["version"], f"{name}.{col} for {r['attack_id']}: {r[col]!r}"))
    report("PROBLEM", "aliases and tactics are readable lists", bad)

    # 9-10. Counts: compare against Part A's own audit table, and list empty groups.
    _, audit = read_table(folder, "release_audit")
    audit = {r["version"]: r for r in audit}
    links_per_group = Counter((r["version"], r["group_id"]) for r in links)
    empty = [(r["version"], f"{r['attack_id']} {r['name']}") for r in groups
             if links_per_group[(r["version"], r["attack_id"])] == 0]
    report("INFO", "groups with no techniques (expected; methods that need a profile skip them)", empty)
    mismatches = []
    for v in VERSIONS:
        mine = {
            "active_groups": sum(r["version"] == v for r in groups),
            "active_techniques": sum(r["version"] == v for r in techniques),
            "unique_detailed_links": sum(r["version"] == v for r in links),
            "groups_without_features": sum(e[0] == v for e in empty),
        }
        for col, value in mine.items():
            if v not in audit or int(audit[v][col]) != value:
                expected = audit[v][col] if v in audit else "missing"
                mismatches.append((v, f"{col}: tables have {value}, audit says {expected}"))
    report("PROBLEM", "table counts match release_audit.csv", mismatches)

    # 11. Odd values worth a look (not necessarily wrong).
    # Flags leading/trailing spaces, or two or more spaces in a row inside a name.
    # A single space, as in "Soft Cell", is normal and is not flagged.
    spaces = [(r["version"], f"{r['attack_id']} name {r['name']!r}") for r in groups + techniques
              if r["name"] != r["name"].strip() or re.search(r"\s{2,}", r["name"])]
    report("INFO", "names with extra spaces", spaces)
    tactic_versions = defaultdict(set)
    for r in techniques:
        for tactic in json.loads(r["tactics"]):
            tactic_versions[tactic].add(r["version"])
    partial = [(",".join(sorted(vs, key=float)), f"tactic '{t}' only appears in these versions")
               for t, vs in sorted(tactic_versions.items()) if len(vs) < len(VERSIONS)]
    report("INFO", "tactics that are not in every version", partial)
    names = defaultdict(list)
    for r in groups:
        if r["name"] not in [n for _, n in names[r["attack_id"]]]:
            names[r["attack_id"]].append((r["version"], r["name"]))
    renamed = [(history[-1][0], f"{gid}: " + " -> ".join(f"{n} (v{v})" for v, n in history))
               for gid, history in sorted(names.items()) if len(history) > 1]
    report("INFO", "groups renamed between versions (useful for the crosswalk)", renamed)

    # 12. Unusual counts: a group losing half or more of its techniques between
    #     consecutive releases deserves a look (it may be a real ATT&CK revision).
    drops = []
    for before, after in zip(VERSIONS, VERSIONS[1:]):
        for gid in group_ids[before] & group_ids[after]:
            old, new = links_per_group[(before, gid)], links_per_group[(after, gid)]
            if old >= 5 and new <= old / 2:
                drops.append((after, f"{gid}: {old} techniques in v{before} -> {new} in v{after}"))
    report("INFO", "groups that lost half or more of their techniques in one release", drops)

    out = Path("outputs/qc/qc_issues.csv")  # outputs/ is gitignored
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["level", "check", "version", "detail"])
        writer.writeheader()
        writer.writerows(issues)
    problems = sum(i["level"] == "PROBLEM" for i in issues)
    print(f"\nDone: {problems} PROBLEM rows, {len(issues) - problems} INFO rows saved to {out}")


if __name__ == "__main__":
    main()
