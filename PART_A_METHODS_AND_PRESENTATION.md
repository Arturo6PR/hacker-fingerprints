# Part A: Data processing and presentation plan

## Methods text for the report

We used seven versioned releases of the MITRE Enterprise ATT&CK STIX dataset, spanning January 2021 through October 2026. For each release, we retained active intrusion sets, attack patterns, and campaigns, and created a lookup from each STIX object ID to its short ATT&CK ID. We then kept active `uses` relationships from an intrusion set to an active attack pattern when both endpoints were present, and removed duplicate group-technique pairs. We exported release-specific group, technique, and link tables, then combined them into versioned tables for the project. We represented each group as a binary profile in which 1 indicates a documented group-technique relationship in that release and 0 indicates that ATT&CK did not document that relationship. The primary tables retain sub-techniques; a second set of matrices maps each sub-technique to its parent for a sensitivity comparison. We recorded release counts, empty group profiles, excluded relationships, source URLs, and SHA-256 checksums in an audit table. These profiles describe public ATT&CK documentation and should not be interpreted as a complete record of a group's activity.

## Part A presentation segment

Use the three-slide version when the team has room for a complete explanation of the preprocessing work. If presentation time is very limited, use slide 1 and the APT28 example from slide 2; keep the audit table and campaign export note available for questions.

### Slide 1: Source and processing

Explain the seven MITRE Enterprise ATT&CK STIX snapshots, SHA-256 file checks, bundle validation, active-object filtering, ATT&CK ID mapping, same-release relationship checks, duplicate handling, and release-specific exports. State that checksums verify file integrity, not the completeness of ATT&CK reporting.

### Slide 2: From relationships to profiles

Show one real v20.0 row: APT28 (G0007), with T1059 = 0, T1059.001 = 1, and T1003 = 1. Explain that rows are threat groups, features are ATT&CK techniques, and a zero means no qualifying link was found in that release, not that the group never used the technique. Describe the parent-level matrix as a sensitivity version that maps sub-techniques to their parent while retaining the detailed link table. Note that campaign relationships are parsed, but the current CLI does not export campaign CSVs.

### Slide 3: Audit and handoff

Show the release audit for active groups, active technique records, linked features, unique detailed links, and duplicate pairs. Explain the difference between 706 active technique records and 515 linked features in v20.0, note that four groups have empty profiles, and describe the checks in the combined tables. List the actual handoff files: release-specific tables, combined group/technique/link tables, and detailed and parent-level matrices. Avoid presenting growth in documented links as proof of increased group activity.

## Team handoff checklist

- Place the combined CSVs in `data/processed/` and commit the reproducible combination script.
- Keep the per-release CSVs and `release_audit.csv` available for checking results.
- Share the detailed and parent-collapsed matrices with Member C.
- Ask Member D to independently review duplicate pairs, invalid endpoints, empty profiles, and unusual counts.
- Confirm the agreed role split and the ranking design with the team before final report results are written.
- Use the actual released dates from MITRE's release index in the final report. v8.2 was released on 27 January 2021; v20.0 was released on 13 October 2026.

## Source

MITRE. Enterprise ATT&CK STIX data and release index. https://github.com/mitre-attack/attack-stix-data/blob/master/index.md
