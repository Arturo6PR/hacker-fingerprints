import csv
import json
import tempfile
import unittest
from pathlib import Path

from prepare_data import export_release, read_release


def entity(kind, identifier, attack_id, **extra):
    return {
        "type": kind, "id": f"{kind}--{identifier}", "name": attack_id,
        "external_references": [{"source_name": "mitre-attack", "external_id": attack_id}],
        **extra,
    }


def relationship(source, target, kind="uses", **extra):
    return {
        "type": "relationship", "source_ref": source["id"], "target_ref": target["id"],
        "relationship_type": kind, **extra,
    }


class PrepareDataTests(unittest.TestCase):
    def test_filters_deduplicates_and_tracks_profile_coverage(self):
        group = entity("intrusion-set", "a", "G0001")
        empty_group = entity("intrusion-set", "b", "G0002")
        parent = entity("attack-pattern", "a", "T1001")
        child = entity("attack-pattern", "b", "T1001.001")
        retired = entity("attack-pattern", "c", "T1002", x_mitre_deprecated=True)
        campaign = entity("campaign", "a", "C0001")
        bundle = {"type": "bundle", "objects": [
            group, empty_group, parent, child, retired, campaign,
            relationship(group, parent), relationship(group, parent),
            relationship(group, child), relationship(group, retired),
            relationship(empty_group, parent, revoked=True),
            relationship(campaign, child), relationship(campaign, group, "attributed-to"),
        ]}
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            raw = directory / "fixture.json"
            raw.write_text(json.dumps(bundle), encoding="utf-8")
            detailed = read_release(raw)
            collapsed = read_release(raw, collapse=True)
            self.assertEqual(detailed.profiles, {"G0001": {"T1001", "T1001.001"}, "G0002": set()})
            self.assertEqual(collapsed.profiles, {"G0001": {"T1001"}, "G0002": set()})
            self.assertEqual(detailed.campaign_labels, {"C0001": {"G0001"}})
            self.assertEqual(collapsed.campaign_profiles, {"C0001": {"T1001"}})
            self.assertEqual(detailed.audit["inactive_group_use_links"], 1)
            self.assertEqual(detailed.audit["group_use_links_with_inactive_or_missing_endpoint"], 1)
            self.assertEqual(detailed.group_links["G0001", "T1001"], 2)

            export_release(directory, "20.0", detailed)
            with (directory / "links_20.0.csv").open(newline="", encoding="utf-8") as output:
                self.assertEqual(list(csv.reader(output)), [
                    ["group_id", "technique_id"], ["G0001", "T1001"], ["G0001", "T1001.001"],
                ])

    def test_rejects_duplicate_active_attack_ids(self):
        duplicate_ids = [
            entity("intrusion-set", "a", "G0001"),
            entity("intrusion-set", "b", "G0001"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "duplicate.json"
            path.write_text(json.dumps({"type": "bundle", "objects": duplicate_ids}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate active identifier"):
                read_release(path)


if __name__ == "__main__":
    unittest.main()
