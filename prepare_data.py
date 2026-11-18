"""Normalize ATT&CK STIX bundles and export validated matrices for modeling."""
import argparse
import csv
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median

from download_data import BASE_URL, RAW_DIR, VERSIONS, snapshot_name, verify_snapshot


def is_active(record):
    return not (record.get("revoked") or record.get("x_mitre_deprecated"))


def attack_id(record):
    return next((ref["external_id"] for ref in record.get("external_references", [])
                 if ref.get("source_name") == "mitre-attack" and ref.get("external_id")), None)


@dataclass
class Snapshot:
    groups: dict
    techniques: dict
    profiles: dict
    group_links: Counter
    campaign_profiles: dict
    campaign_labels: dict
    audit: Counter = field(default_factory=Counter)


def read_release(path, collapse=False):
    with path.open(encoding="utf-8") as source:
        bundle = json.load(source)
    if bundle.get("type") != "bundle" or not isinstance(bundle.get("objects"), list):
        raise ValueError(f"{path.name} must contain a STIX bundle with an objects array.")
    objects = bundle["objects"]

    types = {record["id"]: record["type"] for record in objects if "id" in record}
    records = {kind: {} for kind in ("intrusion-set", "attack-pattern", "campaign")}
    by_stix = {}
    audit = Counter(stix_objects=len(objects))
    for record in objects:
        kind = record["type"]
        if kind not in records or not is_active(record):
            continue
        aid = attack_id(record)
        if aid is None:
            audit["active_entities_without_attack_id"] += 1
            continue
        if aid in records[kind] or record["id"] in by_stix:
            raise ValueError(f"{path.name} has a duplicate active identifier for {kind} {aid}.")
        records[kind][aid] = record
        by_stix[record["id"]] = aid

    groups = records["intrusion-set"]
    techniques = records["attack-pattern"]
    campaigns = records["campaign"]
    profiles = {gid: set() for gid in groups}
    campaign_profiles = {cid: set() for cid in campaigns}
    labels = {cid: set() for cid in campaigns}
    links = Counter()

    for record in objects:
        if record["type"] != "relationship":
            continue
        source, target = record["source_ref"], record["target_ref"]
        relation = record["relationship_type"]
        source_kind = types.get(source, source.partition("--")[0])
        target_kind = types.get(target, target.partition("--")[0])
        group_link = (relation == "uses" and source_kind == "intrusion-set"
                      and target_kind == "attack-pattern")
        if not is_active(record):
            if group_link:
                audit["inactive_group_use_links"] += 1
            continue
        if source not in by_stix or target not in by_stix:
            if group_link:
                audit["group_use_links_with_inactive_or_missing_endpoint"] += 1
            continue

        source_id, target_id = by_stix[source], by_stix[target]
        if relation == "uses" and target_kind == "attack-pattern":
            feature = target_id.partition(".")[0] if collapse else target_id
            if group_link:
                links[source_id, target_id] += 1
                profiles[source_id].add(feature)
            elif source_kind == "campaign":
                campaign_profiles[source_id].add(feature)
        elif relation == "attributed-to" and source_kind == "campaign" and target_kind == "intrusion-set":
            labels[source_id].add(target_id)

    return Snapshot(groups, techniques, profiles, links, campaign_profiles, labels, audit)


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(header)
        writer.writerows(rows)


AUDIT_HEADER = (
    "version", "active_groups", "active_techniques", "unique_detailed_links",
    "duplicate_detailed_links", "groups_without_features", "feature_links", "features",
    "median_features_per_active_group", "stix_objects", "inactive_group_use_links",
    "group_use_links_with_inactive_or_missing_endpoint", "active_entities_without_attack_id",
    "sha256", "source_url",
)


def export_release(output, version, snapshot, sha256=""):
    groups = snapshot.groups
    techniques = snapshot.techniques
    profiles = snapshot.profiles
    links = snapshot.group_links

    group_rows = []
    for group_id, group in sorted(groups.items()):
        aliases = json.dumps(group.get("aliases", []), ensure_ascii=False)
        group_rows.append([group_id, group["id"], group["name"], aliases])
    write_csv(output / f"groups_{version}.csv",
              ["group_id", "stix_id", "name", "aliases"], group_rows)

    technique_rows = []
    for technique_id, technique in sorted(techniques.items()):
        is_subtechnique = "." in technique_id
        parent_id = technique_id.split(".")[0] if is_subtechnique else ""
        tactics = set()
        for phase in technique.get("kill_chain_phases", []):
            tactics.add(phase["phase_name"])
        technique_rows.append([
            technique_id, technique["id"], technique["name"],
            int(is_subtechnique), parent_id, json.dumps(sorted(tactics)),
        ])
    write_csv(output / f"techniques_{version}.csv",
              ["technique_id", "stix_id", "name", "is_subtechnique", "parent_id", "tactics"],
              technique_rows)

    unique_links = sorted(links)
    write_csv(output / f"links_{version}.csv", ["group_id", "technique_id"], unique_links)

    feature_ids = set()
    profile_sizes = []
    for profile in profiles.values():
        feature_ids.update(profile)
        profile_sizes.append(len(profile))
    features = sorted(feature_ids)

    matrix_rows = []
    for group_id, profile in sorted(profiles.items()):
        row = [group_id, groups[group_id]["name"]]
        for technique_id in features:
            row.append(1 if technique_id in profile else 0)
        matrix_rows.append(row)
    write_csv(output / f"matrix_{version}.csv", ["group_id", "name"] + features, matrix_rows)

    unique_link_count = len(unique_links)
    duplicate_link_count = links.total() - unique_link_count
    groups_without_features = profile_sizes.count(0)
    feature_link_count = sum(profile_sizes)
    median_profile_size = median(profile_sizes) if profile_sizes else ""
    source_url = BASE_URL + snapshot_name(version)

    return (
        version, len(groups), len(techniques), unique_link_count, duplicate_link_count,
        groups_without_features, feature_link_count, len(features), median_profile_size,
        snapshot.audit["stix_objects"],
        snapshot.audit["inactive_group_use_links"],
        snapshot.audit["group_use_links_with_inactive_or_missing_endpoint"],
        snapshot.audit["active_entities_without_attack_id"], sha256, source_url,
    )


def prepare_releases(raw, output, versions, collapse=False, verify=False):
    paths = {version: raw / snapshot_name(version) for version in versions}
    hashes = {version: verify_snapshot(path, version) if verify else ""
              for version, path in paths.items()}
    releases = {version: read_release(path, collapse) for version, path in paths.items()}
    output.mkdir(parents=True, exist_ok=True)
    rows = [export_release(output, version, snapshot, hashes[version])
            for version, snapshot in releases.items()]
    write_csv(output / "release_audit.csv", AUDIT_HEADER, rows)
    return releases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=RAW_DIR)
    parser.add_argument("--output", type=Path, default=Path("outputs/prepared"))
    parser.add_argument("--versions", nargs="+", choices=VERSIONS, default=VERSIONS)
    parser.add_argument("--collapse", action="store_true")
    args = parser.parse_args()
    try:
        prepare_releases(args.raw, args.output, args.versions, args.collapse, verify=True)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Data preparation failed: {error}\n")
    print(f"Prepared {len(args.versions)} releases in {args.output}")


if __name__ == "__main__":
    main()
