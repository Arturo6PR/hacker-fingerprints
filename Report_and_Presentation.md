# Report and presentation outline

## Report

Keep the main text to five pages. Put detailed score grids, the campaign audit and implementation notes in a cited appendix if needed.

| Section | Draft content |
|---|---|
| Title and authors | Hacker Fingerprints: Identifying Cyber Threat Groups Across MITRE ATT&CK Releases. Aman Suraj Chougule, Arturo Rivera, Saket Ram Santhanam, and Satwika Kunapaneni. |
| GitHub | Add the team repository link and copy the finished abstract into README.md. |
| Abstract | Introduce the question, summarize the datasets and methods in plain language, then give the main numeric result, the campaign sample size, and one limitation. |
| Introduction | Define the domain problem as finding which documented groups merit investigation when only a few techniques are observed. Define the analytic problem as clustering binary profiles and ranking candidate groups from a partial set of techniques. |
| Methods | List versions, STIX filters, joins, feature rules, weights, clustering with average linkage, silhouette selection, query sampling, fixed cohorts, tie handling, baselines, campaign eligibility and the sensitivity check using parent techniques. |
| Results | Use the release audit or a chart of how profiles grew, a short clustering result with silhouette scores, and ranking accuracy by query size or release. Include the number of scored campaigns and a small table if their results support a separate finding. |
| Discussion | Explain when a ranked list can help analysts prioritize investigation. Discuss sparse profiles, reporting and curation bias, how the fixed cohort selects groups with more documentation, and the small, retrospective campaign sample. Avoid causal claims about adversary behavior. |
| Contributions | Use each author's full name and describe their actual deliverables after the work is complete. |
| References and appendix | Number references consistently. Cite the source data and the ATT&CK design paper. Move full cluster assignments and campaign exclusions to a referenced appendix if needed. |

### Results prompts

* How did the number of groups, unique links, and median profile size change across releases?
* How strong was the best silhouette score? Did similar groups share specific techniques, or did they mostly share common ones?
* How much did rarity weighting improve or hurt top one and top five accuracy relative to unweighted Jaccard? How much did performance change at fixed query sizes over time?
* How many campaigns qualified? What share had the correct group in the top five, and how does that compare with the campaign baselines?

## Presentation

**Deck title** — Hacker Fingerprints: Identifying Hacker Groups Across ATT&CK Releases

Submit the final slides as a PDF before class. The title and thank-you slides bookend the five content slides below.

| Content slide | Speaker | Focus |
|---|---|---|
| 1. Intro | Aman | Opening example and the three research questions. |
| 2. Data and profiles | Arturo | Seven ATT&CK releases, group and technique profiles, and the release audit. |
| 3. Clustering | Satwika | Whether groups form families based on shared techniques. |
| 4. Ranking | Saket | Whether a few techniques can identify a group, including the campaign check. |
| 5. Changes over time | Aman | Ranking accuracy across releases and the key takeaways. |
