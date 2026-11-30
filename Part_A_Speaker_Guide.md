# Part A speaker guide: ATT&CK data preparation

## Your 30-second explanation

I prepared the data that the rest of the project analyzes. I used seven MITRE Enterprise ATT&CK releases, checked each downloaded file against its SHA-256 checksum, and turned the STIX objects into release-specific group, technique, and relationship tables. I kept active group-to-technique `uses` relationships when both objects were present, removed duplicate pairs, and built a binary profile for each group. A 1 means ATT&CK documented that link in that release. A 0 means no qualifying link was documented. It does not prove the group never used the technique. The v20.0 output has 178 active groups, 706 active technique records, 515 linked technique features, and 4,815 unique detailed links.

## The data model

| Item | What it represents | Project role |
|---|---|---|
| STIX bundle | A JSON snapshot of ATT&CK objects and relationships for one release | One input per selected release |
| Intrusion set | An ATT&CK threat group, such as APT28 | One row in a group profile |
| Attack pattern | An ATT&CK technique or sub-technique | A feature column when at least one group links to it |
| `uses` relationship | A documented connection from a group to a technique | Sets that group’s feature to 1 |
| Binary profile | A group-by-technique row of 1s and 0s | Input for the team’s later clustering and ranking work |
| Campaign | A documented campaign that can use techniques and be attributed to a group | Campaign links are parsed, but the current CLI does not export campaign CSVs |

The row is the threat group. The feature is the technique. Parent and child in the sensitivity analysis refer to the ATT&CK technique hierarchy, such as T1059 and T1059.001. They do not describe a hierarchy of threat groups.

## What the pipeline does

### 1. Download and verify each snapshot

`download_data.py` lists seven releases: v8.2, v10.1, v12.1, v14.1, v16.1, v18.1, and v20.0. It saves the JSON files under `data/raw/`. It checks each file against its recorded SHA-256 value. Downloads go to a temporary file first. The script moves a file into place only after its checksum matches. A cached file is checked again before reuse.

The checksum helps establish that the local file matches the expected snapshot. It does not establish that MITRE’s documentation is complete or that every relationship is correct.

### 2. Read active ATT&CK objects

`prepare_data.py` checks that each input is a STIX bundle with an `objects` list. It keeps active intrusion sets, attack patterns, and campaigns. In the code, `is_active()` excludes an object if `revoked` or `x_mitre_deprecated` is true.

ATT&CK records have long STIX identifiers. The `attack_id()` function reads the `external_id` associated with the `mitre-attack` reference. The pipeline builds a mapping from each STIX ID to a readable identifier such as G0007 or T1059.001. It raises an error if it finds a duplicate active identifier within a release. Active entities without a usable ATT&CK ID are counted in the audit. The recorded count is zero for all seven releases.

### 3. Keep and audit the relationships

For the group profiles, the pipeline keeps active `uses` relationships whose source is an intrusion set and whose target is an attack pattern. It keeps the relationship only when both STIX endpoints resolve to active objects in the same release. This prevents a link from a group in one snapshot from being joined to a technique record from another snapshot.

The code counts inactive group-to-technique relationships and relationships whose group or technique endpoint is missing or inactive. It excludes those records from the group profiles. For example, the audit records 101 inactive group-use relationships and 31 relationships with an inactive or missing endpoint in v8.2. These are audit counts, not links retained in the matrix.

The pipeline counts repeated group-technique pairs, then writes each distinct pair once. It raises an error if the prepared tables contain a link whose group or technique is absent from that release’s active entity table. All seven final link tables have zero duplicate pairs after deduplication.

The parser also identifies active campaign-to-technique `uses` relationships and active campaign-to-group `attributed-to` relationships. They are separate from the group-by-technique matrix. The current command-line run does not write those campaign structures to CSV, so a saved campaign handoff still needs an export step if the later evaluation requires it.

### 4. Make the binary profile matrix

For each release, `prepare_data.py` builds a set of linked techniques for every active group. A 1 marks a technique in that set. A 0 means that no qualifying link for that group-technique pair appears in the release after the filters.

The zeros are about the source’s documentation. They can reflect a technique that was undocumented, a relationship that did not appear in the release, or a relationship removed by the active-record rules. A zero is not proof of non-use. Four active groups in v20.0 have no qualifying links. The pipeline keeps their rows and reports them so the team can audit profile completeness. A downstream analysis that requires at least one feature may need to exclude an empty profile and report the resulting denominator.

The technique table contains 706 active technique records in v20.0. The detailed matrix has 515 feature columns because only 515 distinct technique IDs appear in at least one active group link. Thus 706 is the size of the active technique table, while 515 is the number of group-profile features represented in the detailed matrix.

### 5. Compare detailed and parent-level features

The primary matrix preserves sub-techniques. In the optional `--collapse` run, the code maps a sub-technique ID to the part before the period. T1059.001 therefore maps to T1059. The profile uses a set, so multiple child techniques that map to one parent contribute one parent feature for that group.

For APT28 in v20.0, the detailed profile has T1059 = 0 and T1059.001 = 1. In the parent-collapsed profile, T1059 = 1 because the documented PowerShell child link maps to its parent. The detailed links table retains the child ID for traceability. The collapsed matrix lets the modeling team see whether results change when features use broader parent techniques.

## Verified counts from the release audit

The link count is the number of distinct detailed `(group_id, technique_id)` pairs. “Features” counts the distinct technique IDs that appear in at least one group profile. The duplicate column records repeated pairs before the output is reduced to one row per pair.

| Release | Active groups | Active techniques | Unique detailed links | Linked features | Median links per group | Groups with 0 links | Inactive group-use links | Missing or inactive endpoints |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8.2 | 110 | 530 | 1,898 | 287 | 11 | 6 | 101 | 31 |
| 10.1 | 129 | 566 | 2,680 | 351 | 12 | 4 | 133 | 94 |
| 12.1 | 134 | 594 | 3,040 | 388 | 14.5 | 4 | 340 | 79 |
| 14.1 | 142 | 625 | 3,232 | 405 | 14.5 | 4 | 511 | 0 |
| 16.1 | 160 | 656 | 3,769 | 437 | 16 | 6 | 554 | 0 |
| 18.1 | 172 | 691 | 4,362 | 488 | 16.5 | 4 | 0 | 0 |
| 20.0 | 178 | 706 | 4,815 | 515 | 19 | 4 | 0 | 0 |

In v20.0, 92 of 178 groups have fewer than 20 distinct documented links, about 52%. The range is 0 to 130 links. The count distribution is in the optional backup slide.

For the v20.0 parent-collapsed run, the audit still reports 4,815 unique detailed links because the links table keeps child-level IDs. The collapsed profiles contain 3,842 group-to-parent feature memberships across 204 parent features, with a median of 16 features per active group. The number of groups with no features remains four.

## Validation and what it catches

| Check | What it catches | What the result means |
|---|---|---|
| SHA-256 verification | A missing, incomplete, or changed snapshot | A mismatched snapshot stops the download or preparation step |
| Bundle structure check | An input that is not a STIX bundle with an object list | The pipeline stops instead of parsing an unexpected file |
| Active-ID uniqueness | Two active objects in one category with the same ATT&CK ID, or duplicate active STIX IDs | The pipeline stops instead of silently merging them |
| Endpoint resolution | A group or technique link whose endpoint is absent or inactive | The link is excluded and counted in the audit |
| Duplicate-pair count | Repeated group-technique relationships | Repeated pairs are reduced to one link and their count is recorded |
| Combined-table checks | Duplicate links or links to groups/techniques missing from that release | The combine script stops if it finds one |
| Matrix-link comparison | A mismatch between matrix membership and the links table | The prepared matrices were checked against links across all seven releases |

For v20.0, the release audit records zero duplicate pairs, zero group-use links with missing or inactive endpoints, and zero active entities without an ATT&CK ID. For earlier releases, some inactive and missing-endpoint relationships appear in the audit and are excluded from the model input.

## What you can say about the results

You can say that the cleaned ATT&CK documentation contains more groups, technique records, and group-technique links in the later sampled releases. You can describe the profile sizes and show how the feature matrix was built.

Do not say the counts prove that threat groups used more techniques over time. The snapshots show what ATT&CK documented in each release. Growth can reflect new reporting, reclassification, or changes to the ATT&CK knowledge base as well as changes in what researchers know about groups.

Your part prepares reproducible data for the team’s later analyses. It does not by itself establish that a model can identify a group from a short technique list. Clustering and ranking results need to come from the team’s model outputs.

## A speaking script for the three-slide Part A section

### Slide 1: source and processing

“We used seven MITRE Enterprise ATT&CK STIX releases, from v8.2 through v20.0. The download script checks each release against its recorded SHA-256 hash. The preparation script checks the bundle structure, filters out revoked or deprecated objects, maps STIX IDs to ATT&CK IDs, and keeps active group-to-technique links only when both endpoints exist in that release. It counts excluded and repeated links in the audit.”

### Slide 2: profile construction

“Each row is a threat group and each feature column is a technique or sub-technique. A one means the release contains a qualifying active link. A zero means no such link was found after our filters, so it does not prove the group never used that technique. For APT28 in v20.0, T1059 is zero while its child T1059.001, PowerShell, is one. In the parent-level matrix, that child maps to T1059. We also parse campaign links, but the current command-line output does not yet save campaign tables.”

### Slide 3: audit and handoff

“The v20.0 detailed output contains 178 active groups, 706 active technique records, 515 linked feature columns, and 4,815 unique group-technique pairs. The 706 and 515 counts differ because the matrix includes only techniques linked to at least one group. All seven link tables have zero duplicate pairs. Four active groups have no qualifying links and remain in the audit. The outputs give the rest of the team release tables, combined tables, and detailed and parent-level matrices. These counts describe ATT&CK documentation, so increases across releases do not prove that groups used more techniques.”

## Questions you may get

**What does STIX mean here?** It is the structured format MITRE uses to distribute ATT&CK objects and relationships. This project reads the JSON bundle for each selected Enterprise release.

**Why map the STIX IDs?** STIX identifiers connect the records inside a bundle. ATT&CK IDs such as G0007 and T1059.001 are easier to interpret and use in matrices, and the code can join relationships to their endpoints reliably.

**Why keep only `uses` relationships?** The profile feature means “this group is documented as using this technique.” Other relationship types do not express that same claim.

**What does an empty group row mean?** The group is active in that release, but the pipeline found no qualifying group-to-technique links. We keep the row in the audit; a later method may have to handle an all-zero profile specially.

**Why do you have 706 active techniques but 515 features?** The technique table lists every active technique record. Only 515 of those appear in at least one active group link, so only those 515 become columns in the detailed group matrix.

**Why collapse sub-techniques to parents?** It is a sensitivity check. It tests whether the later analysis changes when specific child behaviors count as broader parent techniques. It can increase a parent feature from 0 to 1 when a child link is documented.

**Does zero mean a threat group did not use that technique?** No. It means no qualifying link was documented in that snapshot after the project’s filters. The dataset measures ATT&CK documentation, not every action a group performed.

**What do the campaign records do?** The parser identifies campaign-to-technique and campaign-to-group attribution links. They are separate from the group matrix. The current command-line run does not export campaign CSVs, so those files must be added if the separate evaluation needs a saved input.

**What is the main limitation in your part?** The output inherits ATT&CK’s documentation and curation limits. A clean, validated relationship table can still be incomplete as a record of real-world activity.

## Sources

1. MITRE. *Enterprise ATT&CK STIX data and release index.* https://github.com/mitre-attack/attack-stix-data/blob/master/index.md
2. Strom, B. E., et al. (2020). *MITRE ATT&CK: Design and Philosophy.* https://attack.mitre.org/docs/ATTACK_Design_and_Philosophy_March_2020.pdf
