"""Reproduce the descriptive, clustering, and ranking analyses."""
import argparse
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

from download_data import RAW_DIR, VERSIONS
from prepare_data import prepare_releases, write_csv


def weights_for(profiles):
    counts = Counter(t for profile in profiles.values() for t in profile)
    return {t: 1 + math.log((1 + len(profiles)) / (1 + count))
            for t, count in counts.items()}


def weighted_jaccard(a, b, weights):
    union = a | b
    if not union:
        return 0.0
    return sum(weights.get(t, 1) for t in sorted(a & b)) / sum(
        weights.get(t, 1) for t in sorted(union))


def top_k(scores, true_group, k):
    """Expected top-k credit with uniformly randomized ordering within ties."""
    true_score = scores[true_group]
    equal = sum(math.isclose(s, true_score, abs_tol=1e-12) for s in scores.values())
    above = sum(s > true_score and not math.isclose(s, true_score, abs_tol=1e-12)
                for s in scores.values())
    return min(1, max(0, k - above) / equal)


def ranking_reference(profiles):
    weights = weights_for(profiles)
    totals = {gid: sum(weights[t] for t in sorted(p)) for gid, p in profiles.items()}
    return profiles, weights, totals, {gid: len(p) for gid, p in profiles.items()}


def score_query(query, true_group, reference):
    profiles, weights, totals, sizes = reference
    query_weights = [(t, weights.get(t, 1)) for t in sorted(query)]
    query_total = sum(weight for _, weight in query_weights)
    # Largest-group baseline: rank groups by how many query techniques they use,
    # breaking ties by profile size (bigger first). Ranking by size alone ignores
    # the query, so its average equals random when every group is queried equally.
    biggest = max(sizes.values()) + 1
    ranked, unweighted, largest = {}, {}, {}
    for gid, profile in profiles.items():
        shared = [weight for t, weight in query_weights if t in profile]
        shared_weight = sum(shared)
        ranked[gid] = shared_weight / (query_total + totals[gid] - shared_weight)
        unweighted[gid] = len(shared) / (len(query) + sizes[gid] - len(shared))
        largest[gid] = len(shared) * biggest + sizes[gid]
    row = {}
    for k in (1, 5):
        row.update({
            f"weighted_top{k}": top_k(ranked, true_group, k),
            f"unweighted_top{k}": top_k(unweighted, true_group, k),
            f"largest_top{k}": top_k(largest, true_group, k),
            f"random_top{k}": min(k, len(profiles)) / len(profiles),
        })
    return row


def cluster_latest(output, profiles, names):
    import numpy as np
    from scipy.cluster.hierarchy import cut_tree, dendrogram, linkage
    from scipy.spatial.distance import squareform
    from sklearn.metrics import silhouette_score
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ids = sorted(gid for gid, profile in profiles.items() if profile)
    if len(ids) < 3:
        return
    weights = weights_for({gid: profiles[gid] for gid in ids})
    matrix = np.zeros((len(ids), len(ids)))
    for i, gid in enumerate(ids):
        for j in range(i):
            matrix[i, j] = matrix[j, i] = 1 - weighted_jaccard(
                profiles[gid], profiles[ids[j]], weights)
    tree = linkage(squareform(matrix), method="average")
    scores = {}
    for k in range(2, min(10, len(ids) - 1) + 1):
        labels = cut_tree(tree, n_clusters=k).ravel()
        if len(set(labels)) == k:
            scores[k] = silhouette_score(matrix, labels, metric="precomputed")
    if not scores:
        return
    best_k = max(scores, key=scores.get)
    labels = cut_tree(tree, n_clusters=best_k).ravel()
    write_csv(output / "cluster_scores.csv", ["clusters", "silhouette"], sorted(scores.items()))
    write_csv(output / "cluster_assignments.csv", ["group_id", "group", "cluster"],
              ((gid, names[gid], int(label) + 1) for gid, label in zip(ids, labels)))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    dendrogram(tree, no_labels=True, ax=ax)
    ax.set(title="Similarity of documented technique profiles", ylabel="Weighted Jaccard distance",
           xlabel="ATT&CK groups")
    fig.tight_layout()
    fig.savefig(output / "clusters.png", dpi=200)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=RAW_DIR)
    parser.add_argument("--output", type=Path, default=Path("outputs/detailed"))
    parser.add_argument("--versions", nargs="+", choices=VERSIONS, default=VERSIONS)
    parser.add_argument("--collapse", action="store_true", help="Use parent techniques as features")
    parser.add_argument("--repeats", type=int, default=25)
    parser.add_argument("--skip-clustering", action="store_true")
    args = parser.parse_args()
    if (args.repeats < 1 or len(set(args.versions)) != len(args.versions)
            or list(args.versions) != sorted(args.versions, key=VERSIONS.index)):
        parser.error("Use positive repeats and distinct versions in chronological order.")
    try:
        releases = prepare_releases(args.raw, args.output, args.versions, args.collapse, verify=True)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Data preparation failed: {error}\n")

    metrics = [f"{method}_top{k}" for k in (1, 5)
               for method in ("weighted", "unweighted", "largest", "random")]
    shared = set.intersection(*(set(r.profiles) for r in releases.values()))
    ranking = []
    for query_size in range(1, 11):
        cohort = sorted(g for g in shared
                        if all(len(r.profiles[g]) >= query_size for r in releases.values()))
        if not cohort:
            continue
        for version, release in releases.items():
            profiles = {g: release.profiles[g] for g in cohort}
            reference = ranking_reference(profiles)
            for g in cohort:
                rng = random.Random(f"5110-{g}-{query_size}")
                totals = Counter()
                for _ in range(args.repeats):
                    query = set(rng.sample(sorted(profiles[g]), query_size))
                    totals.update(score_query(query, g, reference))
                ranking.append((version, query_size, len(cohort), g,
                                *(totals[m] / args.repeats for m in metrics)))
    write_csv(args.output / "ranking_by_group.csv",
              ["version", "query_size", "cohort_size", "group_id", *metrics], ranking)
    summaries = defaultdict(list)
    for version, size, count, _, *scores in ranking:
        summaries[(version, size, count)].append(scores)
    write_csv(args.output / "ranking_summary.csv", ["version", "query_size", "cohort_size", *metrics],
              ((*key, *(sum(column) / len(rows) for column in zip(*rows)))
               for key, rows in summaries.items()))

    results = []
    previous, seen = None, set()
    for version, release in releases.items():
        campaigns, labels = release.campaign_profiles, release.campaign_labels
        for cid, query in sorted(campaigns.items()):
            if cid in seen:
                continue
            label = labels.get(cid, set())
            group = next(iter(label)) if len(label) == 1 else ""
            status = "scored"
            scores = {}
            if previous is None:
                status = "no_earlier_release"
            elif len(label) != 1:
                status = "missing_or_multiple_group_labels"
            elif not query:
                status = "no_documented_techniques"
            else:
                candidates = {g: p for g, p in releases[previous].profiles.items() if p}
                if group not in candidates:
                    status = "group_unavailable_in_prior_release"
                else:
                    scores = score_query(query, group, ranking_reference(candidates))
            results.append((cid, version, previous or "", group, len(query), status,
                            *(scores.get(m, "") for m in metrics)))
        seen.update(campaigns)
        previous = version
    write_csv(args.output / "campaign_audit.csv",
              ["campaign_id", "first_sampled_release", "reference_release", "group_id",
               "query_size", "status", *metrics], results)
    if not args.skip_clustering:
        latest = releases[args.versions[-1]]
        cluster_latest(args.output, latest.profiles, {gid: g["name"] for gid, g in latest.groups.items()})


if __name__ == "__main__":
    main()
