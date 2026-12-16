"""Member 5: SHAP explanations for the shared PPO policy (ppo_agent models) + built-in tests.

Run from the repository root:
    python -m explainability.shap_ppo --model ppo_agent/models/ppo_4x4_300000_s1.zip --tag single_s1

Targets explained (both are probabilities of the model's own policy):
    switch : P(the light changes to the other green phase)  <- main one, "why change the light?"
    phase1 : P(policy picks green phase 1)

Outputs in explainability/results/shap/<tag>/ : decisions.csv, shap_<target>.csv, importance_<target>.csv,
plots (bar / beeswarm / waterfall / dependence), tests.txt
Uses explainability/np_policy.py (pure numpy, validated to reproduce ppo_agent's eval exactly).
"""
import argparse, os, sys, json
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, REPO); os.chdir(REPO)
ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--tag", required=True)
ap.add_argument("--seeds", type=int, nargs="+", default=[100, 101, 102])
ap.add_argument("--seconds", type=int, default=3600)
ap.add_argument("--route", default=None)
ap.add_argument("--background", type=int, default=50)
ap.add_argument("--explain", type=int, default=400)
ap.add_argument("--nsamples", type=int, default=300)
ap.add_argument("--out", default="explainability/results/shap")
a = ap.parse_args()
os.environ["LIBSUMO_AS_TRACI"] = "1"

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd, shap
from scipy.stats import spearmanr
import sumo_setup  # noqa
import traffic_env
from sumo_rl import SumoEnvironment
from explainability.np_policy import NumpyPolicy

out = os.path.join(a.out, a.tag); os.makedirs(out, exist_ok=True)
pol = NumpyPolicy(a.model)
# Verified on the real env: in all 16 junctions green phase 0 serves lanes 0,1 and green phase 1 serves lanes 2,3.
LN = ["ph0_laneA", "ph0_laneB", "ph1_laneA", "ph1_laneB"]
F = ["phase_is_0", "phase_is_1", "min_green_passed"] + [f"density_{n}" for n in LN] + [f"queue_{n}" for n in LN]
report = []
def say(s=""):
    print(s, flush=True); report.append(s)

def p_phase1(x): return pol.probs(x)[:, 1]
def p_switch(x):
    x = np.asarray(x, dtype=np.float32); p = pol.probs(x)
    cur = (x[:, 1] > 0.5).astype(int)           # current green phase
    return p[np.arange(len(x)), 1 - cur]
TARGETS = {"switch": p_switch, "phase1": p_phase1}

# ---------------- 1) collect decisions of the trained agent in SUMO ----------------
def collect(seed):
    env = SumoEnvironment(net_file=traffic_env.NET_FILE, route_file=a.route or traffic_env.ROUTE_FILE, use_gui=False,
                          num_seconds=a.seconds, min_green=5, delta_time=5, sumo_seed=seed)
    obs = env.reset(seed=seed); obs = obs[0] if isinstance(obs, tuple) else obs
    rows = []
    while True:
        ids = [t for t in env.ts_ids if t in obs]
        B = np.array([obs[t] for t in ids], dtype=np.float32)
        acts = pol.predict(B); p1 = p_phase1(B)
        for t, o, ac, p in zip(ids, B, acts, p1):
            rows.append({"seed": seed, "sim_time": env.sim_step, "agent": t, "action": int(ac), "p_phase1": float(p),
                         **dict(zip(F, o.tolist()))})
        obs, _, d, _ = env.step({t: int(x) for t, x in zip(ids, acts)})
        if d["__all__"]: break
    env.close(); return rows

log = pd.DataFrame([r for s in a.seeds for r in collect(s)])
log["current_phase"] = (log.phase_is_1 > 0.5).astype(int)
log["switched"] = (log.action != log.current_phase).astype(int)
log.to_csv(os.path.join(out, "decisions.csv"), index=False)
real = log[log.min_green_passed == 1].reset_index(drop=True)
say(f"[{a.tag}] decisions logged: {len(log)}  | with min_green passed (decisions that really take effect): {len(real)} ({len(real)/len(log):.1%})")
say(f"  agent asks to switch phase in {real.switched.mean():.1%} of the real decisions")
say(f"  phase_is_0 / phase_is_1 balance: {1-real.current_phase.mean():.1%} / {real.current_phase.mean():.1%}")

# ---------------- 2) SHAP ----------------
rng = np.random.default_rng(0)
Xall = real[F].to_numpy(np.float32)
sp = a.seeds[-1]                                     # held-out seed used for stability test
tr = real[real.seed != sp]; te = real[real.seed == sp]
Xtr, Xte = tr[F].to_numpy(np.float32), te[F].to_numpy(np.float32)
def pick(X, n): return X[rng.choice(len(X), size=min(n, len(X)), replace=False)]
bg = shap.kmeans(Xtr, a.background)
Xexp = pick(Xtr, a.explain)

def importance(f, bgd, X, ns=None):
    e = shap.KernelExplainer(f, bgd)
    sv = np.asarray(e.shap_values(X, nsamples=ns or a.nsamples, silent=True))
    return e, sv

tests = {}
for tname, f in TARGETS.items():
    e, sv = importance(f, bg, Xexp); base = float(np.ravel(e.expected_value)[0])
    imp = pd.Series(np.abs(sv).mean(0), index=F).sort_values(ascending=False)
    pd.DataFrame(sv, columns=F).assign(p_target=f(Xexp)).to_csv(os.path.join(out, f"shap_{tname}.csv"), index=False)
    imp.rename("mean_abs_shap").to_csv(os.path.join(out, f"importance_{tname}.csv"))
    say(f"\n=== target = {tname} ===  base value (avg prediction on background) = {base:.3f}")
    say("global importance (mean |SHAP|, in probability units):")
    for k, v in imp.items(): say(f"  {k:18s} {v:.4f}")

    # TEST A: additivity  sum(shap) + base == prediction
    gap = np.abs(sv.sum(1) + base - f(Xexp)).max()
    # TEST B: stability of the ranking: other background size, other nsamples, and the held-out seed
    e2, sv2 = importance(f, shap.kmeans(Xtr, 15), Xexp, ns=150)
    imp2 = pd.Series(np.abs(sv2).mean(0), index=F)
    r_bg = spearmanr(imp.sort_index(), imp2.sort_index()).statistic
    e3, sv3 = importance(f, bg, pick(Xte, a.explain))
    imp3 = pd.Series(np.abs(sv3).mean(0), index=F)
    r_seed = spearmanr(imp.sort_index(), imp3.sort_index()).statistic
    top3 = lambda s: set(s.sort_values(ascending=False).index[:3])
    ov_bg, ov_seed = len(top3(imp) & top3(imp2)), len(top3(imp) & top3(imp3))
    # TEST C: faithfulness. Shuffle the top-3 features (breaks their link to the row) vs the 3 least important:
    # if SHAP is right, shuffling the important ones must change the policy far more.
    Xp = pick(Xtr, 2000); base_pred = f(Xp)
    def shuffle_effect(cols):
        eff = []
        for rep in range(20):
            Z = Xp.copy()
            for c in cols: Z[:, F.index(c)] = rng.permutation(Z[:, F.index(c)])
            eff.append(np.mean(np.abs(f(Z) - base_pred)))
        return float(np.mean(eff))
    ordered = list(imp.index); top_eff = shuffle_effect(ordered[:3]); low_eff = shuffle_effect(ordered[-3:])
    # TEST D: direction. correlation between feature value and its SHAP value
    dirs = {k: float(spearmanr(Xexp[:, F.index(k)], sv[:, F.index(k)]).statistic) for k in F if Xexp[:, F.index(k)].std() > 0}
    say(f"\ntests for target={tname}:")
    say(f"  A additivity: max |sum(SHAP)+base-pred| = {gap:.4f}  -> {'PASS' if gap < 0.03 else 'CHECK'}")
    say(f"  B ranking stability: Spearman vs smaller background = {r_bg:.2f} (top-3 overlap {ov_bg}/3); vs held-out seed {sp} = {r_seed:.2f} (top-3 overlap {ov_seed}/3) -> {'PASS' if min(r_bg, r_seed) > 0.8 else 'CHECK'}")
    say(f"  C faithfulness: shuffling top-3 features changes the output by {top_eff:.3f} on average, bottom-3 by {low_eff:.3f}  (ratio {top_eff/max(low_eff,1e-9):.1f}x) -> {'PASS' if top_eff > 3*low_eff else 'CHECK'}")
    say("  D direction (Spearman feature value vs its SHAP): " + ", ".join(f"{k}:{v:+.2f}" for k, v in sorted(dirs.items(), key=lambda kv: -abs(kv[1]))[:6]))
    if tname == "phase1":
        # TEST E: simple human rule "give green to the pair of lanes with more traffic" -> does the policy follow it?
        d0 = real.density_ph0_laneA + real.density_ph0_laneB; d1 = real.density_ph1_laneA + real.density_ph1_laneB
        rule = (d1 > d0).astype(int); diff = (d1 - d0).abs()
        big = diff > diff.quantile(0.75)
        say(f"  E rule 'green to the busier pair of lanes' (by density): policy agrees in {(rule == real.action).mean():.1%} of decisions, "
            f"{(rule[big] == real.action[big]).mean():.1%} when the density gap is large (top 25%)  [chance = 50%]")
        tests["rule_agreement"] = float((rule == real.action).mean()); tests["rule_agreement_big_gap"] = float((rule[big] == real.action[big]).mean())
    tests[tname] = dict(additivity_gap=float(gap), spearman_bg=float(r_bg), spearman_seed=float(r_seed), top_over_low=float(top_eff / max(low_eff, 1e-9)))

    # ---- plots ----
    ex = shap.Explanation(values=sv, base_values=np.full(len(sv), base), data=Xexp, feature_names=F)
    for kind, fn in [("bar", shap.plots.bar), ("beeswarm", shap.plots.beeswarm)]:
        plt.figure(); fn(ex, show=False); plt.title(f"{kind}: {tname}"); plt.tight_layout()
        plt.savefig(os.path.join(out, f"shap_{kind}_{tname}.png"), dpi=140, bbox_inches="tight"); plt.close()
    pr = f(Xexp)
    for nm, i in {"most_likely": int(np.argmax(pr)), "least_likely": int(np.argmin(pr)), "uncertain": int(np.argmin(np.abs(pr - 0.5)))}.items():
        plt.figure(); shap.plots.waterfall(ex[i], show=False); plt.tight_layout()
        plt.savefig(os.path.join(out, f"shap_waterfall_{tname}_{nm}.png"), dpi=140, bbox_inches="tight"); plt.close()
    for k in list(imp.index[:2]):
        plt.figure(); shap.plots.scatter(ex[:, k], show=False); plt.tight_layout()
        plt.savefig(os.path.join(out, f"shap_dependence_{tname}_{k}.png"), dpi=140, bbox_inches="tight"); plt.close()

tests["switch_rate"] = float(real.switched.mean()); tests["n_real"] = int(len(real))
json.dump(tests, open(os.path.join(out, "tests.json"), "w"), indent=1)
open(os.path.join(out, "tests.txt"), "w").write("\n".join(report))
say(f"\nsaved in {out}/")
