# Hacker Fingerprints: Identifying Cyber Threat Groups Across MITRE ATT&CK Releases

Aman Suraj Chougule, Arturo Rivera, Saket Ram Santhanam, and Satwika Kunapaneni

DS 5110 · Essentials of Data Science

## Abstract

When a cyberattack happens, security teams often try to figure out who did it by comparing the attacker's techniques with the techniques of known hacker groups. In this project, we used seven releases of MITRE ATT&CK, from v8.2 to v20.0, to study three questions. Do groups form families with similar techniques? Can a group be identified from only a few of its techniques? And has this become easier as ATT&CK has grown? We turned each release into clean tables of groups, techniques and links, compared groups using a similarity score that gives more weight to rare techniques, and tested how often the correct group could be picked out from small sets of techniques. We found that groups do not form clear families. A few documented techniques identified the right group much better than random guessing, but results on later campaigns were weaker. Surprisingly, the same groups became harder to identify over time, even though their profiles grew.

## Research questions and key findings

1. **Do groups form distinct families based on their documented techniques?** The best silhouette score in v20.0 was 0.058. Restricting the analysis to groups with at least 10 techniques still gave weak separation. See [clustering results](results/cluster_scores_v20.csv).
2. **Can a few techniques identify a group?** In the v20.0 within release experiment, weighted Jaccard achieved 34% top one accuracy with one technique and 89% with ten. Overlap count achieved 7% and 93%, respectively. The campaign test was substantially weaker. After excluding two campaigns with possible overlap from reused documentation, weighted Jaccard ranked the correct group first in 3 of 17 cases, and overlap count did so in 5 of 17.
3. **Did groups get easier to identify across releases?** For the same eligible groups at each query size, top one accuracy fell from v8.2 to v20.0 for both methods at all ten tested sizes. The weighted score fell by 7.2 to 11.7 percentage points for query sizes 5 through 10, with statistically significant declines after Holm adjustment. See [release comparison results](results/accuracy_change_v8_to_v20.csv).

The release audit also found that active groups grew from 110 to 178 and unique group and technique links grew from 1,898 to 4,815. The [crosswalk](results/crosswalk_groups.csv) records 13 removals, including three merges. These counts describe coverage in ATT&CK.

## Run the project

1. Clone the repository using the GitHub **Code** menu and open a terminal in the repository root. Use Python 3.11 or later.

   ```sh
   python -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt jupyterlab
   ```

   On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` in place of the `source` command.

2. Download and prepare the seven snapshots, then run the unit tests.

   ```sh
   python download_data.py
   python prepare_data.py
   python prepare_data.py --collapse --output outputs/prepared_parent
   python -m unittest -v
   ```

3. Generate the ranking and campaign outputs, then run the ranking statistics and chart.

   ```sh
   python analysis.py --skip-clustering
   python explore_campaigns.py
   python ranking_stats.py
   python plot_ranking.py
   ```

   Run `python analysis.py` for the full script workflow with clustering. See [the data handoff](DATA_HANDOFF.md) for the processed CSV schemas and counts.

4. Start Jupyter with `python -m jupyter lab`. Select the environment created above and run each notebook from the first cell through the last. Keep `Part_A_Deliverables.zip` at the repository root for the crosswalk setup, which extracts the processed tables into `part_a` when needed.

   1. [02_crosswalk_and_growth.ipynb](notebooks/02_crosswalk_and_growth.ipynb)
   2. [03_clustering.ipynb](notebooks/03_clustering.ipynb)
   3. [04_accuracy_over_time.ipynb](notebooks/04_accuracy_over_time.ipynb), after generating the ranking outputs and statistics in step 3.

## Run the supplementary checks and tactics chart

From the repository root, use the same Python environment as above. Run the setup cell in the crosswalk notebook first so it extracts `Part_A_Deliverables.zip` into `part_a`. These scripts read the processed tables in `part_a/data/processed` by default.

```sh
python qc_tables.py --data part_a/data/processed
python check_removal.py --data part_a/data/processed --version 20.0 --repeats 25
python plot_tactics.py --data part_a/data/processed --version 20.0 --output outputs/figures
```

The quality check writes `outputs/qc/qc_issues.csv`. The removal check prints its results, and the tactics script writes charts under `outputs/figures`.

## Repository structure

| Path | Contents |
| --- | --- |
| Repository root | Download, preparation, analysis, quality checks, plotting scripts, and unit tests |
| `notebooks` | Release crosswalk, clustering, and ranking accuracy over time |
| `figures` and `results` | Selected charts and result tables |
| `Part_A_Deliverables.zip` | Processed tables, binary matrices, and audit outputs |
| `data/raw` and `outputs` | Local raw downloads and generated outputs |

## Raw data and references

Raw STIX JSON files are excluded from the repository. Run `python download_data.py` from the repository root to fetch versions 8.2, 10.1, 12.1, 14.1, 16.1, 18.1, and 20.0 into `data/raw`. The downloader checks each snapshot against a recorded SHA-256 checksum.

1. MITRE. [Enterprise ATT&CK STIX data and release index](https://github.com/mitre-attack/attack-stix-data/blob/master/index.md).
2. Strom et al. (2020). [MITRE ATT&CK: Design and Philosophy](https://attack.mitre.org/docs/ATTACK_Design_and_Philosophy_March_2020.pdf).
