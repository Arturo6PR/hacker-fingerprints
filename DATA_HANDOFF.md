# ATT&CK data handoff

## Reproduce the data

Run from the repository root with Python 3.11 or later. The downloader and data preparation use the standard library.

```text
python download_data.py
python prepare_data.py
python prepare_data.py --collapse --output outputs/prepared_parent
python -m unittest -v
```

The downloader checks every file against the SHA256 of the snapshot used for the audit. It replaces a cached file only after the replacement passes the checksum. The pipeline verifies every requested input before writing the release outputs.

## Verified counts for detailed technique IDs

| Release | Active groups | Active techniques | Unique links between groups and techniques | Groups with no links | Matrix features | Median techniques per active group |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 8.2 | 110 | 530 | 1,898 | 6 | 287 | 11 |
| 10.1 | 129 | 566 | 2,680 | 4 | 351 | 12 |
| 12.1 | 134 | 594 | 3,040 | 4 | 388 | 14.5 |
| 14.1 | 142 | 625 | 3,232 | 4 | 405 | 14.5 |
| 16.1 | 160 | 656 | 3,769 | 6 | 437 | 16 |
| 18.1 | 172 | 691 | 4,362 | 4 | 488 | 16.5 |
| 20.0 | 178 | 706 | 4,815 | 4 | 515 | 19 |

In v20.0, 174 of the 178 active groups have linked techniques. All seven snapshots had zero duplicate pair of a group and a techniques after filtering revoked or deprecated records and requiring both endpoints to be active. Earlier releases did contain revoked or deprecated links and links whose endpoints were inactive or missing. The audit counts both cases separately.

The number of linked profiles grew between the first and last snapshots, and recorded links grew from 1,898 to 4,815. These are changes in catalog coverage. The median includes all active groups, including groups with empty profiles.

## What each table contains

| File | What’s in the file |
| --- | --- |
| `groups_VERSION.csv` | One row per active group. Its ATT&CK ID is the analysis key. The STIX ID traces the original record, and aliases are stored as a JSON array. |
| `techniques_VERSION.csv` | One row per active technique or subtechnique. Includes the parent ATT&CK ID and a JSON array of tactic names. |
| `links_VERSION.csv` | One row per distinct active group and detailed technique pair. Join the two inventory tables by their ATT&CK IDs. |
| `matrix_VERSION.csv` | One row per active group. The feature columns are linked techniques in that release, with binary values. In the parent run, subtechniques map to their parent before the feature matrix is built. |
| `release_audit.csv` | One row per release with counts, the source URL, and the checksum. |

The feature columns can differ across snapshots. When comparing versions directly in one matrix, align the columns by technique ID and fill absent columns with zero. Clustering and rank comparisons should report how they handle groups with empty profiles. The current ranking with a fixed cohort requires each group to have enough techniques in every comparison snapshot.

## Methods text for the report

We used seven versioned releases of the MITRE Enterprise ATT&CK STIX dataset. Within each release, we retained active groups, techniques, and `uses` relationships between groups and techniques whose endpoints were both active. We resolved relationships by STIX ID, converted the endpoints to ATT&CK IDs, and deduplicated pair of a group and a techniques. Each row of the binary matrix for each release describes one group, with one column per documented technique used by at least one group. We kept subtechniques in the main analysis and created a second matrix in which subtechniques map to their parent. We verified input files by SHA256 and recorded exclusion counts and profile coverage for each release.

Dataset source [MITRE Enterprise ATT&CK STIX release index](https://github.com/mitre-attack/attack-stix-data/blob/master/index.md).
