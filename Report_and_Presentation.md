# Report and presentation outline

## Report

Keep the main text to five pages. Put detailed score grids, the campaign audit and implementation notes in a cited appendix if needed.

| Section | Draft content |
|---|---|
| Title and authors | Fingerprinting Cyber Threat Groups Across MITRE ATT&CK Releases. Aman Suraj Chougule, Arturo Rivera, Saket Ram Santhanam, and Satwika Kunapaneni. |
| GitHub | Add the team repository link and copy the finished abstract into README.md. |
| Abstract | Introduce the question, summarize the datasets and methods in plain language, then give the main numeric result, the campaign sample size, and one limitation. |
| Introduction | Define the domain problem as finding which documented groups merit investigation when only a few techniques are observed. Define the analytic problem as clustering binary profiles and ranking candidate groups from a partial set of techniques. |
| Methods | List versions, STIX filters, joins, feature rules, weights, average-linkage clustering, silhouette selection, query sampling, fixed cohorts, tie handling, baselines, campaign eligibility and the parent-technique sensitivity run. |
| Results | Show the release audit or a profile-growth chart, a short clustering result with silhouette scores, and ranking accuracy by query size or release. Include the number of scored campaigns and a small table if their results support a separate finding. |
| Discussion | Explain when a ranked list can help analysts prioritize investigation. Discuss sparse profiles, reporting and curation bias, how the fixed cohort selects better-documented groups, and the small, retrospective campaign sample. Avoid causal claims about adversary behavior. |
| Contributions | Use each author's full name and describe their actual deliverables after the work is complete. |
| References and appendix | Number references consistently. Cite the source data and the ATT&CK design paper. Move full cluster assignments and campaign exclusions to a referenced appendix if needed. |

### Results prompts

- How did the number of groups, unique links, and median profile size change across releases?
- How strong was the best silhouette score? Did similar groups share specific techniques, or did they mostly share common ones?
- How much did rarity weighting improve or hurt top-1 and top-5 accuracy relative to unweighted Jaccard? How much did performance change at fixed query sizes over time?
- How many campaigns qualified? What share had the correct group in the top five, and how does that compare with the campaign baselines?

## Presentation

Export a PDF before class. Match the pacing to the instructor's announcement and give each author a speaking segment.

| Slide | Speaker | Show |
|---|---|---|
| 1. Can a few techniques distinguish threat groups? | Satwika | The research question and why it matters to security analysts. |
| 2. Building group profiles across seven releases | Arturo | A simple illustration of STIX groups and technique links becoming rows in a binary matrix. Explain duplicate checks and sub-techniques. |
| 3. How the profiles changed | Aman | Release audit chart and the strongest clustering result with its silhouette score. |
| 4. How many techniques does ranking need? | Saket | Top-1 and top-5 results against baselines. State the fixed cohort size and explain the campaign check. |
| 5. What the results support | Satwika | The clearest finding, its practical interpretation and the main limitation. |

Use the proposed speaker assignments as a starting point. Rotate or shorten segments when the time limit is set.
