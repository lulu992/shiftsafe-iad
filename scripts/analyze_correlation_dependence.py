#!/usr/bin/env python3
"""Dependence-aware view of the feasibility correlations."""
import json, sys
from collections import defaultdict
import numpy as np
from scipy.stats import spearmanr

src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src))
pairs = d["pairs"]
groups = defaultdict(list)
for p in pairs:
    groups[(p["detector"], p["category"], p["shift"])].append(p)
def seed_of(run_id):
    return run_id.split("seed")[1].split("-")[0]
res = {"pair_level": d["correlations"], "n_pairs": len(pairs), "n_groups": len(groups)}
A, N, C = [], [], []
for v in groups.values():
    A.append(float(np.mean([x["domain_auc"] for x in v])))
    N.append(float(np.median([x["n_min_median"] for x in v])))
    C.append(float(np.sum([x["resolution_coverage"] * x["images"] for x in v]) / np.sum([x["images"] for x in v])))
res["group_level"] = {"auc_vs_nmin": spearmanr(A, N)[0], "nmin_vs_resolution_coverage": spearmanr(N, C)[0]}
per_seed = {}
bys = defaultdict(list)
for p in pairs:
    bys[seed_of(p["run_id"])].append(p)
for s, v in sorted(bys.items()):
    per_seed[s] = {"pairs": len(v),
                   "auc_vs_nmin": spearmanr([x["domain_auc"] for x in v], [x["n_min_median"] for x in v])[0],
                   "nmin_vs_resolution_coverage": spearmanr([x["n_min_median"] for x in v], [x["resolution_coverage"] for x in v])[0]}
res["per_seed"] = per_seed
rng = np.random.default_rng(20260719)
keys = list(groups)
b1, b2 = [], []
for _ in range(10000):
    rows = [x for i in rng.integers(0, len(keys), len(keys)) for x in groups[keys[i]]]
    a = [x["domain_auc"] for x in rows]; n = [x["n_min_median"] for x in rows]; c = [x["resolution_coverage"] for x in rows]
    b1.append(spearmanr(a, n)[0]); b2.append(spearmanr(n, c)[0])
res["group_cluster_bootstrap_95"] = {"auc_vs_nmin": list(np.nanpercentile(b1, [2.5, 97.5])),
                                     "nmin_vs_resolution_coverage": list(np.nanpercentile(b2, [2.5, 97.5])),
                                     "replicates": 10000, "seed": 20260719, "cluster": "detector-category-shift group"}
json.dump(res, open(out, "w"), indent=2, default=float)
print(json.dumps(res, indent=1, default=float))
