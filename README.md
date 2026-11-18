# Fingerprinting Cyber Threat Groups Across MITRE ATT&CK Releases

Aman Suraj Chougule, Arturo Rivera, Saket Ram Santhanam, and Satwika Kunapaneni  
DS 5110 · Essentials of Data Science

## Draft abstract

This project studies how well documented technique profiles distinguish cyber threat groups across seven versions of MITRE Enterprise ATT&CK. We construct group-by-technique matrices, cluster the latest profiles, and compare group rankings based on small samples of documented techniques. We also examine whether earlier profiles can recover the group associated with a campaign first observed in a later sampled release. The evaluation uses top-1 and top-5 accuracy, simple baselines, and a fixed cohort for comparisons across releases. Add the principal quantitative findings after the team runs and verifies the analysis.

## Run the analysis

Use Python 3.11 or later. From this directory, download and prepare the seven snapshots:

```text
python download_data.py
python prepare_data.py
python prepare_data.py --collapse --output outputs/prepared_parent
python -m unittest -v
```

The data pipeline uses the Python standard library. See [the data handoff](DATA_HANDOFF.md) for the verified counts and CSV schemas. Install the analysis dependencies for clustering and ranking:

```text
python -m pip install -r requirements.txt
python analysis.py
python analysis.py --collapse --output outputs/parent_only
```

On the first pass, `python analysis.py --versions 20.0 --skip-clustering` checks the v20.0 data and matching design without running clustering. Use the full run for comparisons across releases. Keep the versions in chronological order when overriding the defaults. `--repeats` sets the number of repeated samples per group, release, and query length. For the report, record the Python and package versions and the exact command used. Keep the raw STIX files out of Git.

| Output | Use |
|---|---|
| release_audit.csv | Verify active groups, techniques, unique links, duplicates and groups with no documented techniques. |
| matrix_VERSION.csv and links_VERSION.csv | Give the modeling team traceable binary matrices and deduplicated detailed group–technique links. |
| ranking_summary.csv and ranking_by_group.csv | Compare methods and query lengths. Inspect group-level results before reporting summary means. |
| campaign_audit.csv | Show the eligible number of campaigns and reasons for exclusion. Report the raw denominator beside every percentage. |
| cluster_scores.csv, cluster_assignments.csv and clusters.png | Report the selected cut, silhouette scores and group memberships. |

## Team handoff

Confirm these proposed assignments with the group before listing them as final contributions.

| Person | Owns | Handoff |
|---|---|---|
| Arturo Rivera | Data ingestion, cleanup, validation and repository setup | Deliver matrices, link tables and an audit versus the proposal's preliminary counts. Explain any discrepancies with explicit filters. |
| Aman Suraj Chougule | Descriptive analysis and clustering | Deliver one figure on profile growth, the silhouette score table, and one interpretable clustering result. |
| Saket Ram Santhanam | Matching evaluation | Deliver the fixed-cohort top-1 and top-5 comparisons, baseline table and campaign audit. |
| Satwika Kunapaneni | Report and presentation integration | Assemble the draft, verify figures against source outputs, maintain references and coordinate the presentation. |

1. **Agree on the data definition.** Run v20.0 first. Reconcile the preliminary counts before sharing the tables. Resolve STIX relationships inside each snapshot before translating to ATT&CK IDs. Preserve sub-techniques for the primary analysis and rerun with parent IDs to check sensitivity.
2. **Run descriptive and clustering work alongside ranking.** For each release, show active groups, link counts, and median techniques per group. For clustering, review silhouette scores and inspect representative shared techniques. Weak cluster separation is a result.
3. **Evaluate two different ranking tasks.** Same-release queries are samples from documented profiles and measure distinguishability. For each query length the candidate cohort is fixed over time. The campaign check uses profiles from the preceding sampled release, considers single-label campaigns with usable technique data, and accounts for exclusions. First appearance in a sampled release means first catalog observation in this dataset. Some campaigns may have happened before that release.
4. **Finish the submission.** Run the project from a clean clone. Choose two or three figures that address the research questions. Complete the report and slides using the outline. Each author writes and verifies their own contribution statement.

## Sources

1. MITRE. Enterprise ATT&CK STIX data and [release index](https://github.com/mitre-attack/attack-stix-data/blob/master/index.md).
2. Strom et al. (2020). [MITRE ATT&CK: Design and Philosophy](https://attack.mitre.org/docs/ATTACK_Design_and_Philosophy_March_2020.pdf).
