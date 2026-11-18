# Fingerprinting Cyber Threat Groups Across MITRE ATT&CK Releases

Aman Suraj Chougule, Arturo Rivera, Saket Ram Santhanam, and Satwika Kunapaneni  
DS 5110 · Essentials of Data Science

## Abstract

Can we narrow down which threat group was involved when we only know a few of the techniques used? We're looking at seven releases of MITRE Enterprise ATT&CK to see which groups use similar techniques and how well a short list of techniques can identify a group. We'll compare the rankings against simple baselines and check whether profiles from earlier releases can identify groups linked to campaigns added later. We'll report top one and top five accuracy and use the same set of groups when comparing releases for a given query size. The data is ready for clustering and ranking. In v20.0, we verified 178 active groups and 4,815 unique links between groups and techniques.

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
| matrix_VERSION.csv and links_VERSION.csv | One matrix and one list of unique links between groups and techniques per release. |
| ranking_summary.csv and ranking_by_group.csv | Compare methods and query lengths. Inspect results for each group before reporting summary means. |
| campaign_audit.csv | Show the eligible number of campaigns and reasons for exclusion. Report the raw denominator beside every percentage. |
| cluster_scores.csv, cluster_assignments.csv and clusters.png | Report the selected cut, silhouette scores and group memberships. |

## Where we're at

I finished cleaning and checking all seven ATT&CK releases. The group and technique tables, matrices, and counts are ready to use. The v20.0 counts match what we put in the proposal.

For the rest, I’d split it like this. Aman takes the release comparison and clustering, Saket checks how well we can rank groups from a few techniques, and Satwika writes `plot_results.py`. It’ll read `release_audit.csv` and `ranking_summary.csv` and make two charts for the report and slides. One shows how the data grew across releases. The other shows how ranking accuracy changes as we give it more techniques. We’ll put the report and slides together as a group. We can confirm the split at our next meeting.

## Arturo's part

I built the data pipeline for this project. It takes seven MITRE Enterprise ATT&CK releases and turns them into the tables the team uses for clustering, ranking, and plotting.

* [`download_data.py`](download_data.py) downloads the seven STIX JSON files and checks each one against its recorded SHA256 checksum.
* [`prepare_data.py`](prepare_data.py) pulls out the groups, techniques, and `uses` relationships. It joins each relationship to its group and technique by STIX ID, drops links that are revoked or deprecated or whose endpoints are unavailable, and saves one row per unique pair of a group and a technique.
* The script builds one matrix per release. Each row is a group, each feature column is a technique, and a `1` means ATT&CK documents that group using that technique. A `0` means there’s no link in that release. The `--collapse` run rolls subtechniques up to their parent so we can see whether that choice affects the analysis.
* I checked that the matrix entries match the link tables in both runs for all seven releases. The v20.0 audit shows 178 active groups, 174 with documented technique links, and 4,815 unique links. The tests cover duplicate IDs and links, inactive records, and how subtechniques are grouped.

The commands are under [Run the analysis](#run-the-analysis). The [data handoff](DATA_HANDOFF.md) has the full counts and explains what’s in each CSV.

## Sources

1. MITRE. Enterprise ATT&CK STIX data and [release index](https://github.com/mitre-attack/attack-stix-data/blob/master/index.md).
2. Strom et al. (2020). [MITRE ATT&CK: Design and Philosophy](https://attack.mitre.org/docs/ATTACK_Design_and_Philosophy_March_2020.pdf).
