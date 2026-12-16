"""Compare SHAP results of several PPO models (reads explainability/results/shap/<tag>/). Run: python -m explainability.compare_models"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
TAGS = ["single_s1", "single_s2", "multi_s1", "multi_s2"]; R = "explainability/results/shap"
grp = lambda f: "phase" if f.startswith("phase") else ("density" if f.startswith("density") else ("queue" if f.startswith("queue") else "min_green"))
rows = []
for t in TAGS:
    j = json.load(open(f"{R}/{t}/tests.json"))
    for tgt in ["phase1", "switch"]:
        s = pd.read_csv(f"{R}/{t}/importance_{tgt}.csv", index_col=0).iloc[:, 0]
        g = s.groupby(grp).sum(); tot = g.sum()
        rows.append(dict(model=t, target=tgt, **{f"share_{k}": g.get(k, 0) / tot for k in ["density", "queue", "phase"]},
                         switch_rate=j["switch_rate"], rule_agreement=j.get("rule_agreement", np.nan),
                         faith_ratio=j[tgt]["top_over_low"], rank_spearman_seed=j[tgt]["spearman_seed"]))
df = pd.DataFrame(rows); df.round(3).to_csv(f"{R}/compare_models.csv", index=False); print(df.round(3).to_string(index=False))
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for a, tgt in zip(ax, ["phase1", "switch"]):
    d = df[df.target == tgt].set_index("model")[["share_density", "share_queue", "share_phase"]]
    d.plot.bar(stacked=True, ax=a, rot=0, color=["#4c78a8", "#f58518", "#54a24b"]); a.set_title(f"share of total |SHAP|: {tgt}")
    a.set_ylabel("share"); a.legend(["density", "queue", "current phase"], fontsize=8)
plt.tight_layout(); plt.savefig(f"{R}/compare_models.png", dpi=140)
