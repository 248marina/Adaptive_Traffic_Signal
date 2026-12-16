"""Member 4: build the unified comparison table from qlearning_agent and ppo_agent result files.

This script does not run SUMO. It reads the result CSVs that already exist in
qlearning_agent/outputs and ppo_agent/outputs, checks them, unifies them into one tidy
table, and writes the aggregate tables used by the report and the plots.

Run from the repository root:
    python comparison_analysis/build_comparison.py

Outputs (comparison_analysis/outputs/):
    comparison_long.csv        one row per simulation run (scenario x method x model x eval seed)
    comparison_by_variant.csv  mean/std per scenario x method x model
    comparison_by_method.csv   mean/std per scenario x method family (PPO families pooled over models)
    improvement.csv            absolute means and % change vs the fixed-time and best cyclic baselines
    significance.csv           paired tests per contrast (only where seeds allow)
    data_checks.csv            one row per source file: what it holds and whether it is a real run
    tables.md                  the same tables as markdown, ready to paste into the report

Conventions used everywhere in this folder:
    * "scenario" = a demand pattern, e.g. the training demand, another route file, or a
      traffic level (SUMO --scale).
    * "variant"  = one trained model (a Q-table or one PPO .zip).
    * "method"   = the technique family (fixed-time, cyclic-5s, ..., q-learning, ppo300k-single).
    * std is the sample standard deviation (ddof=1). A single run has std = NaN.
"""

import csv
import glob
import json
import math
import os
import re
import sys
from collections import Counter, OrderedDict

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(REPO_ROOT, "comparison_analysis", "outputs")

M2_DIR = os.path.join(REPO_ROOT, "qlearning_agent", "outputs")
M3_DIR = os.path.join(REPO_ROOT, "ppo_agent", "outputs")

METRICS = [
    ("mean_waiting", "avg waiting per vehicle (s)", "lower"),
    ("mean_queue", "avg halting vehicles", "lower"),
    ("mean_total_waiting", "avg total waiting (s)", "lower"),
    ("mean_speed", "avg speed (m/s)", "higher"),
    ("throughput", "vehicles arrived", "higher"),
    ("final_backlogged", "vehicles never entered", "lower"),
]

# Demand patterns. A scenario is (route file, SUMO --scale).
SCENARIOS = OrderedDict([
    ("train_demand", {"label": "training demand (4x4c1c2c1c2, x1.0)", "route": "4x4c1c2c1c2", "scale": 1.0}),
    ("c1", {"label": "other demand 4x4c1 (x1.0)", "route": "4x4c1", "scale": 1.0}),
    ("c2", {"label": "other demand 4x4c2 (x1.0)", "route": "4x4c2", "scale": 1.0}),
    ("train_x0.8", {"label": "training demand, x0.8 traffic", "route": "4x4c1c2c1c2", "scale": 0.8}),
    ("train_x1.2", {"label": "training demand, x1.2 traffic", "route": "4x4c1c2c1c2", "scale": 1.2}),
])

SCENARIO_OF = {(v["route"], v["scale"]): k for k, v in SCENARIOS.items()}

# Route files that describe the same demand as another route file.
# 4x4c1c2.rou.xml and 4x4c1c2c1c2.rou.xml are byte-for-byte the same demand for the first
# 3600 s: both start with 8 flows at period 3 (9600 vehicles), and the second block of
# 4x4c1c2c1c2 begins at 20001 s, so it never runs inside a 3600 s episode. Checked with
# comparison_analysis/check_route_files.py, which prints the vehicle count per file per block.
ROUTE_ALIASES = {"4x4c1c2": "4x4c1c2c1c2"}

# Notes collected while loading (recorded in data_checks.csv, not fatal).
LOAD_NOTES = []

# Order used in every table and figure (weakest baseline -> strongest).
METHOD_ORDER = [
    "fixed-time",
    "random",
    "cyclic-30s",
    "cyclic-15s",
    "cyclic-10s",
    "cyclic-5s",
    "q-learning",
    "ppo600k-multi",
    "ppo600k-single",
    "ppo300k-single",
]

BASELINES = ["fixed-time", "cyclic-5s", "cyclic-10s", "cyclic-15s", "cyclic-30s", "random"]

# PPO model name -> method family. See ppo_agent/README_ppo_agent.md for the naming.
def ppo_family(variant):
    if variant.endswith("_multi"):
        return "ppo600k-multi"
    if variant.startswith("ppo_4x4_600000"):
        return "ppo600k-single"
    if variant.startswith("ppo_4x4_300000"):
        return "ppo300k-single"
    raise ValueError("unmapped PPO model: %s" % variant)


def ppo_train_seed(variant):
    """Training seed of a PPO model.

    The _s1 / _s2 suffixes are the training seed. The first run has no suffix and
    ppo_agent/README_ppo_agent.md documents it as training seed 42.
    """
    match = re.search(r"_s(\d+)$", variant)
    return int(match.group(1)) if match else 42


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def as_float(value):
    return float(value) if value not in (None, "") else float("nan")


def mean(values):
    # math.fsum, not sum: the built-in sum() of floats changed in Python 3.12 (compensated
    # summation), which moves the last digits of every aggregate. fsum is exactly rounded on
    # every version, so the tables are identical whichever machine regenerates them.
    values = [v for v in values if not math.isnan(v)]
    return math.fsum(values) / len(values) if values else float("nan")


def stdev(values):
    values = [v for v in values if not math.isnan(v)]
    if len(values) < 2:
        return float("nan")
    avg = mean(values)
    return math.sqrt(math.fsum((v - avg) ** 2 for v in values) / (len(values) - 1))


def pct_change(new, base):
    if not base or math.isnan(base) or math.isnan(new):
        return float("nan")
    return (new - base) / base * 100.0


def fmt(value, digits=3):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "n/a"
    if isinstance(value, float):
        return ("%." + str(digits) + "f") % value
    return str(value)


# --------------------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------------------

def make_run(scenario, method, variant, train_seed, eval_seed, row, source):
    run = {
        "scenario": scenario,
        "method": method,
        "variant": variant,
        "train_seed": train_seed,
        "eval_seed": int(eval_seed),
        "source_file": source,
    }
    for key, _label, _better in METRICS:
        run[key] = as_float(row.get(key))
    return run


def load_qlearning_agent():
    runs = []
    path = os.path.join(M2_DIR, "eval_summary.csv")
    if not os.path.exists(path):
        raise SystemExit("missing %s" % path)
    for row in read_csv(path):
        method = row["method"]
        runs.append(make_run("train_demand", method, method, "", row["seed"], row, "qlearning_agent/outputs/eval_summary.csv"))

    path = os.path.join(M2_DIR, "generalization_summary.csv")
    if os.path.exists(path):
        for row in read_csv(path):
            route = row["route"]
            # evaluate.py writes the other demand patterns AND the other traffic levels here:
            # the route column says which demand, the scale column which level.
            scale = float(row.get("scale") or 1.0)
            scenario = SCENARIO_OF.get((route, scale))
            if scenario is None:
                raise SystemExit("unmapped qlearning_agent scenario: route=%s scale=%s" % (route, scale))
            method = row["method"]
            runs.append(make_run(scenario, method, method, "", row["seed"], row,
                                 "qlearning_agent/outputs/generalization_summary.csv"))
    return runs


def load_ppo_agent():
    runs = []
    files = sorted(glob.glob(os.path.join(M3_DIR, "eval_ppo*.csv")))
    # eval_summary_ppo.csv is the first PPO run (training seed 42) on the training demand.
    # It does not follow the eval_<model> naming, so it has to be added by name.
    summary_file = os.path.join(M3_DIR, "eval_summary_ppo.csv")
    if os.path.exists(summary_file):
        files.append(summary_file)
    if not files:
        raise SystemExit("no ppo_agent eval_ppo*.csv files found")
    for path in files:
        name = os.path.basename(path)
        for row in read_csv(path):
            if "model" in row:
                variant = row["model"].replace(".zip", "")
            else:
                # eval_summary_ppo.csv was written in qlearning_agent's column format: it is the
                # first PPO run (ppo_agent/README_ppo_agent.md: training seed 42) on the
                # training demand.
                variant = "ppo_4x4_300000"
            route = row.get("route") or "4x4c1c2c1c2"   # eval_ppo.py default
            scale = float(row.get("scale") or 1.0)      # eval_ppo.py default
            # The file name must agree with the columns; a mismatch means the file was
            # renamed or produced by a different code path and cannot be trusted silently.
            if "_x" in name:
                if abs(scale - float(re.search(r"_x([\d.]+)\.csv$", name).group(1))) > 1e-9:
                    raise SystemExit("filename/column scale mismatch in %s" % name)
            elif scale != 1.0:
                raise SystemExit("filename/column scale mismatch in %s" % name)
            if route != "4x4c1c2c1c2" and route not in name and name not in [n.split(":")[0] for n in LOAD_NOTES]:
                LOAD_NOTES.append(name + ": " + 
                    "records route %s but its file name has no route suffix; the route "
                    "column is used. 4x4c1c2 is the same demand as 4x4c1c2c1c2 for 3600 s."
                    % (route))
            route = ROUTE_ALIASES.get(route, route)
            scenario = SCENARIO_OF.get((route, scale))
            if scenario is None:
                raise SystemExit("unmapped ppo_agent scenario: route=%s scale=%s in %s" % (route, scale, name))
            family = ppo_family(variant)
            runs.append(make_run(scenario, family, variant, ppo_train_seed(variant),
                                 row["seed"], row, "ppo_agent/outputs/" + name))
    return runs


def check_duplicates(runs):
    seen = Counter((r["scenario"], r["variant"], r["eval_seed"]) for r in runs)
    duplicates = [key for key, count in seen.items() if count > 1]
    if duplicates:
        raise SystemExit("duplicate runs (scenario, variant, eval_seed): %s" % duplicates)


# --------------------------------------------------------------------------------------
# Checks on the source data (which numbers are backed by a real run?)
# --------------------------------------------------------------------------------------

def check_qlearning_agent_real_runs():
    """qlearning_agent's summary must be reproducible from its own per-step time series.

    A hand-written summary cannot match a 720-step series to floating point, so an exact
    match is evidence that eval_summary.csv was computed from a live SUMO episode.
    """
    checks = []
    summary = {(r["method"], int(r["seed"])): r for r in read_csv(os.path.join(M2_DIR, "eval_summary.csv"))}
    series_path = os.path.join(M2_DIR, "eval_timeseries.csv")
    series = read_csv(series_path)
    buckets = {}
    for row in series:
        buckets.setdefault((row["method"], int(row["seed"])), []).append(row)

    worst_wait, worst_queue, steps_seen = 0.0, 0.0, set()
    for key, rows in buckets.items():
        steps_seen.add(len(rows))
        s = summary.get(key)
        if s is None:
            continue
        worst_wait = max(worst_wait, abs(mean([as_float(r["system_mean_waiting_time"]) for r in rows])
                                         - as_float(s["mean_waiting"])))
        worst_queue = max(worst_queue, abs(mean([as_float(r["system_total_stopped"]) for r in rows])
                                           - as_float(s["mean_queue"])))
    ok = worst_wait < 1e-9 and worst_queue < 1e-9 and steps_seen == {720} and len(buckets) == len(summary)
    checks.append({
        "check": "qlearning_agent eval_summary.csv is reproducible from eval_timeseries.csv",
        "detail": "runs=%d, steps per run=%s, max |diff| waiting=%.2e, queue=%.2e"
                  % (len(buckets), sorted(steps_seen), worst_wait, worst_queue),
        "result": "PASS" if ok else "FAIL",
    })

    decisions = read_csv(os.path.join(M2_DIR, "decision_log.csv"))
    seeds = sorted({int(r["seed"]) for r in decisions})
    steps = len({r["sim_time"] for r in decisions})
    agents = len({r["agent"] for r in decisions})
    expected = steps * agents * len(seeds)
    checks.append({
        "check": "qlearning_agent decision_log.csv holds every per-agent decision of the evaluated runs",
        "detail": "%d rows = %d steps x %d agents x %d seeds (expected %d)"
                  % (len(decisions), steps, agents, len(seeds), expected),
        "result": "PASS" if len(decisions) == expected else "FAIL",
    })

    table = read_csv(os.path.join(M2_DIR, "training_log.csv"))
    checks.append({
        "check": "qlearning_agent training_log.csv holds the 40 training episodes behind the Q-table",
        "detail": "%d episodes, epsilon %.3f -> %.4f, mean waiting %.3f -> %.3f s"
                  % (len(table), as_float(table[0]["epsilon"]), as_float(table[-1]["epsilon"]),
                     as_float(table[0]["mean_waiting_time"]), as_float(table[-1]["mean_waiting_time"])),
        "result": "PASS" if len(table) == 40 and as_float(table[-1]["epsilon"]) < as_float(table[0]["epsilon"]) else "FAIL",
    })
    return checks


def check_q_policy_coverage():
    """How often the Q-learning run fell back to its round-robin rule instead of the learned table."""
    decisions = read_csv(os.path.join(M2_DIR, "decision_log.csv"))
    fallback = 1.0 - mean([as_float(row["state_seen"]) for row in decisions])
    switch = mean([as_float(row["requested_change"]) for row in decisions])
    return [{
        "check": "qlearning_agent Q-table covers the states it was evaluated on",
        "detail": "%.1f%% of the %d logged decisions used the unknown-state fallback; the learned table "
                  "requested a phase change in %.0f%% of decisions"
                  % (100.0 * fallback, len(decisions), 100.0 * switch),
        "result": "INFO",
    }]


def check_ppo_agent_real_runs():
    checks = []
    files = sorted(glob.glob(os.path.join(M3_DIR, "eval_ppo*.csv")))
    files.append(os.path.join(M3_DIR, "eval_summary_ppo.csv"))
    files = [f for f in files if os.path.exists(f)]
    models_dir = os.path.join(REPO_ROOT, "ppo_agent", "models")
    missing_models, bad_times, bad_seeds = [], [], []
    for path in files:
        name = os.path.basename(path)
        rows = read_csv(path)
        seeds = sorted(int(r["seed"]) for r in rows)
        # Every file must use a contiguous run of evaluation seeds starting at 100, and at least
        # three of them. The training demand has 10, the other traffic levels 5, the other demand
        # files 3, so the length is not fixed but the starting point and the contiguity are.
        if len(seeds) < 3 or seeds != list(range(100, 100 + len(seeds))):
            bad_seeds.append("%s:%s" % (name, seeds))
        for row in rows:
            if as_float(row["eval_time_s"]) <= 0:
                bad_times.append(name)
            model = row.get("model") or "ppo_4x4_300000.zip"
            if not os.path.exists(os.path.join(models_dir, model)):
                missing_models.append(model)
    checks.append({
        "check": "ppo_agent eval files: one row per evaluation seed, contiguous from 100",
        "detail": "%d files; offenders: %s" % (len(files), bad_seeds or "none"),
        "result": "PASS" if not bad_seeds else "FAIL",
    })
    checks.append({
        "check": "ppo_agent eval files record a positive evaluation wall time (a run really happened)",
        "detail": "%d files; offenders: %s" % (len(files), sorted(set(bad_times)) or "none"),
        "result": "PASS" if not bad_times else "FAIL",
    })
    checks.append({
        "check": "every evaluated PPO model exists in ppo_agent/models",
        "detail": "missing: %s" % (sorted(set(missing_models)) or "none"),
        "result": "PASS" if not missing_models else "FAIL",
    })

    progress = sorted(glob.glob(os.path.join(M3_DIR, "progress_*.csv")))
    model_files = sorted(glob.glob(os.path.join(models_dir, "*.zip")))
    logged = {re.sub(r"^progress_|\.csv$", "", os.path.basename(path)) for path in progress}
    unlogged = [os.path.basename(path) for path in model_files
                if re.sub(r"^ppo_4x4_|\.zip$", "", os.path.basename(path)) not in logged]
    detail = "%d progress_*.csv, %d models in models/" % (len(progress), len(model_files))
    if unlogged:
        # Not a lost file: the first full run (training seed 42) predates the progress logging and
        # only has its wall time in training_time.txt. Name it, so the row reads as a fact about
        # the sources rather than as an error.
        detail += ("; no training curve for %s: it is the first full run (training seed 42), which "
                   "has a training time in training_time.txt but no progress_*.csv, so nothing is "
                   "missing from models/" % ", ".join(unlogged))
    checks.append({
        "check": "ppo_agent training curves exist for each trained model",
        "detail": detail,
        "result": "PASS" if not unlogged else "WARN",
    })
    return checks


# --------------------------------------------------------------------------------------
# Aggregation
# --------------------------------------------------------------------------------------

def group_runs(runs, key_fields):
    groups = OrderedDict()
    for run in runs:
        key = tuple(run[field] for field in key_fields)
        groups.setdefault(key, []).append(run)
    return groups


def aggregate(runs, key_fields):
    rows = []
    for key, group in group_runs(runs, key_fields).items():
        row = dict(zip(key_fields, key))
        row["n_runs"] = len(group)
        row["n_models"] = len({r["variant"] for r in group})
        row["eval_seeds"] = ";".join(str(s) for s in sorted({r["eval_seed"] for r in group}))
        for metric, _label, _better in METRICS:
            values = [r[metric] for r in group]
            row[metric + "_mean"] = mean(values)
            row[metric + "_std"] = stdev(values)
            row[metric + "_min"] = min(values)
            row[metric + "_max"] = max(values)
            if row["n_models"] > 1:
                per_model = [mean([r[metric] for r in group if r["variant"] == variant])
                             for variant in sorted({r["variant"] for r in group})]
                row[metric + "_std_models"] = stdev(per_model)
            else:
                row[metric + "_std_models"] = float("nan")
        rows.append(row)
    rows.sort(key=lambda r: (list(SCENARIOS).index(r["scenario"]),
                             METHOD_ORDER.index(r["method"]) if r["method"] in METHOD_ORDER else 99))
    return rows


def build_improvement(by_method):
    rows = []
    for scenario in SCENARIOS:
        subset = [r for r in by_method if r["scenario"] == scenario]
        if not subset:
            continue
        by_name = {r["method"]: r for r in subset}
        fixed = by_name.get("fixed-time")
        cyclics = [r for r in subset if r["method"].startswith("cyclic-")]
        best_cyclic = min(cyclics, key=lambda r: r["mean_waiting_mean"]) if cyclics else None
        for row in subset:
            out = {
                "scenario": scenario,
                "method": row["method"],
                "n_runs": row["n_runs"],
                "n_models": row["n_models"],
            }
            for metric, _label, _better in METRICS:
                out[metric + "_mean"] = row[metric + "_mean"]
                out[metric + "_vs_fixed_pct"] = (
                    pct_change(row[metric + "_mean"], fixed[metric + "_mean"]) if fixed else float("nan"))
                out[metric + "_vs_best_cyclic_pct"] = (
                    pct_change(row[metric + "_mean"], best_cyclic[metric + "_mean"]) if best_cyclic else float("nan"))
            out["best_cyclic_baseline"] = best_cyclic["method"] if best_cyclic else ""
            rows.append(out)
    return rows


# --------------------------------------------------------------------------------------
# Significance (paired by evaluation seed, which is the same demand realisation)
# --------------------------------------------------------------------------------------

def paired_values(runs, scenario, method):
    """Mean metric value per evaluation seed, averaging over models when a family has several."""
    buckets = {}
    for run in runs:
        if run["scenario"] != scenario or run["method"] != method:
            continue
        buckets.setdefault(run["eval_seed"], []).append(run)
    return {seed: {metric: mean([r[metric] for r in group]) for metric, _l, _b in METRICS}
            for seed, group in buckets.items()}


def paired_test(a, b, metric):
    from scipy import stats
    seeds = sorted(set(a) & set(b))
    if len(seeds) < 2:
        return None
    x = [a[s][metric] for s in seeds]
    y = [b[s][metric] for s in seeds]
    diff = [xi - yi for xi, yi in zip(x, y)]
    res = stats.ttest_rel(x, y)
    avg_diff = mean(diff)
    sd_diff = stdev(diff)
    dz = avg_diff / sd_diff if sd_diff else float("nan")
    if len(seeds) > 1 and not math.isnan(sd_diff):
        half = stats.t.ppf(0.975, len(seeds) - 1) * sd_diff / math.sqrt(len(seeds))
    else:
        half = float("nan")
    return {
        "n_pairs": len(seeds),
        "mean_a": mean(x),
        "mean_b": mean(y),
        "diff": avg_diff,
        "pct_change": pct_change(mean(x), mean(y)),
        "t": float(res.statistic),
        "p": float(res.pvalue),
        "cohen_dz": dz,
        "ci95_low": avg_diff - half,
        "ci95_high": avg_diff + half,
        "seeds": ";".join(str(s) for s in seeds),
    }


CONTRASTS = [
    ("q-learning", "fixed-time"),
    ("q-learning", "cyclic-5s"),
    ("q-learning", "cyclic-10s"),
    ("q-learning", "random"),
    ("ppo300k-single", "fixed-time"),
    ("ppo300k-single", "cyclic-5s"),
    ("ppo300k-single", "cyclic-10s"),
    ("ppo300k-single", "q-learning"),
    ("ppo300k-single", "ppo600k-single"),
    ("ppo300k-single", "ppo600k-multi"),
]


def build_significance(runs):
    rows = []
    cache = {}
    for a_method, b_method in CONTRASTS:
        for scenario in ("train_demand", "train_x0.8", "train_x1.2"):
            if (scenario, a_method) not in cache:
                cache[(scenario, a_method)] = paired_values(runs, scenario, a_method)
            if (scenario, b_method) not in cache:
                cache[(scenario, b_method)] = paired_values(runs, scenario, b_method)
            a, b = cache[(scenario, a_method)], cache[(scenario, b_method)]
            if not a or not b:
                rows.append({"scenario": scenario, "contrast": "%s vs %s" % (a_method, b_method),
                             "metric": "all", "note": "no paired seeds available"})
                continue
            for metric, _label, _better in METRICS[:5]:
                result = paired_test(a, b, metric)
                if result is None:
                    continue
                result.update({"scenario": scenario, "metric": metric,
                               "contrast": "%s vs %s" % (a_method, b_method),
                               "test": "paired t-test on %d evaluation seeds" % result["n_pairs"],
                               "note": ""})
                rows.append(result)
    return rows


# --------------------------------------------------------------------------------------
# Markdown tables for the report
# --------------------------------------------------------------------------------------

def md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def write_tables(by_method, improvement, significance, by_variant):
    parts = []

    train_rows = [r for r in by_method if r["scenario"] == "train_demand"]
    seed_text = train_rows[0]["eval_seeds"].split(";") if train_rows else []
    parts.append("### Table 1. Training demand (4x4c1c2c1c2, x1.0), seeds %s-%s\n"
                 % (seed_text[0], seed_text[-1]))
    rows = []
    for r in by_method:
        if r["scenario"] != "train_demand":
            continue
        rows.append([
            r["method"], str(r["n_models"]), str(r["n_runs"]),
            "%s ± %s" % (fmt(r["mean_waiting_mean"], 3), fmt(r["mean_waiting_std"], 3)),
            "%s ± %s" % (fmt(r["mean_queue_mean"], 1), fmt(r["mean_queue_std"], 1)),
            "%s ± %s" % (fmt(r["mean_speed_mean"], 2), fmt(r["mean_speed_std"], 2)),
            "%s ± %s" % (fmt(r["throughput_mean"], 0), fmt(r["throughput_std"], 0)),
            fmt(r["final_backlogged_mean"], 1),
        ])
    parts.append(md_table(
        ["method", "models", "runs", "avg waiting (s)", "avg halting", "avg speed (m/s)",
         "throughput", "backlogged"], rows))

    parts.append("\n### Table 2. Other demand patterns (x1.0)\n")
    rows = []
    for r in by_method:
        if r["scenario"] not in ("c1", "c2"):
            continue
        rows.append([
            r["scenario"], r["method"], str(r["n_models"]), str(r["n_runs"]),
            "%s ± %s" % (fmt(r["mean_waiting_mean"], 3), fmt(r["mean_waiting_std"], 3)),
            "%s ± %s" % (fmt(r["mean_queue_mean"], 1), fmt(r["mean_queue_std"], 1)),
            fmt(r["throughput_mean"], 0), fmt(r["final_backlogged_mean"], 1),
        ])
    parts.append(md_table(
        ["scenario", "method", "models", "runs", "avg waiting (s)", "avg halting",
         "throughput", "backlogged"], rows))

    parts.append("\n### Table 3. Change vs the fixed-time program (%)\n")
    rows = []
    for r in improvement:
        if r["scenario"] != "train_demand":
            continue
        rows.append([
            r["method"],
            "%+.1f" % r["mean_waiting_vs_fixed_pct"],
            "%+.1f" % r["mean_queue_vs_fixed_pct"],
            "%+.1f" % r["mean_speed_vs_fixed_pct"],
            "%+.1f" % r["throughput_vs_fixed_pct"],
            "%+.1f" % r["mean_waiting_vs_best_cyclic_pct"] if not math.isnan(r["mean_waiting_vs_best_cyclic_pct"]) else "n/a",
        ])
    parts.append(md_table(
        ["method", "waiting", "halting", "speed", "throughput", "waiting vs best cyclic"], rows))

    parts.append("\n### Table 4. Paired tests on the training demand (n = 3 evaluation seeds)\n")
    rows = []
    for r in significance:
        if r.get("metric") not in ("mean_waiting", "mean_queue", "throughput"):
            continue
        rows.append([
            r["contrast"], r["metric"],
            "%s vs %s" % (fmt(r["mean_a"], 3), fmt(r["mean_b"], 3)),
            "%+.3f" % r["diff"], "%.2f" % r["t"], "%.4f" % r["p"],
            "%.2f" % r["cohen_dz"],
            "[%+.3f, %+.3f]" % (r["ci95_low"], r["ci95_high"]),
        ])
    parts.append(md_table(
        ["contrast (A vs B)", "metric", "mean A vs B", "diff", "t", "p", "Cohen dz", "95% CI of diff"], rows))

    parts.append("\n### Table A1. Per-model means on the training demand (spread across training seeds)\n")
    rows = []
    for r in by_variant:
        if r["scenario"] != "train_demand" or r["method"] in BASELINES or r["method"] == "q-learning":
            continue
        rows.append([
            r["variant"], r["method"], str(r["n_runs"]),
            "%s ± %s" % (fmt(r["mean_waiting_mean"], 3), fmt(r["mean_waiting_std"], 3)),
            "%s ± %s" % (fmt(r["mean_queue_mean"], 1), fmt(r["mean_queue_std"], 1)),
            "%s ± %s" % (fmt(r["mean_speed_mean"], 2), fmt(r["mean_speed_std"], 2)),
            fmt(r["throughput_mean"], 0),
        ])
    parts.append(md_table(
        ["model", "method", "runs", "avg waiting (s)", "avg halting", "avg speed (m/s)", "throughput"], rows))

    parts.append("\nQ-learning is a single Q-table: its rows in Table 1 are the evaluation seeds, "
                 "not training runs.\n")

    return "\n".join(parts) + "\n"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    qlearning_agent_runs = load_qlearning_agent()
    runs = qlearning_agent_runs + load_ppo_agent()
    check_duplicates(runs)

    checks = check_qlearning_agent_real_runs() + check_q_policy_coverage() + check_ppo_agent_real_runs()
    for note in LOAD_NOTES:
        checks.append({"check": "loader note", "detail": note, "result": "NOTE"})

    by_variant = aggregate(runs, ["scenario", "method", "variant"])
    by_method = aggregate(runs, ["scenario", "method"])
    improvement = build_improvement(by_method)
    significance = build_significance(runs)

    # ---- comparison_long.csv
    long_fields = ["scenario", "method", "variant", "train_seed", "eval_seed"] + \
                  [m for m, _l, _b in METRICS] + ["source_file"]
    with open(os.path.join(OUT_DIR, "comparison_long.csv"), "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=long_fields, lineterminator="\n")
        writer.writeheader()
        for run in sorted(runs, key=lambda r: (list(SCENARIOS).index(r["scenario"]), r["method"],
                                               r["variant"], r["eval_seed"])):
            writer.writerow({key: run[key] for key in long_fields})

    # ---- aggregate tables
    def write_rows(name, rows):
        if not rows:
            return
        # Union of the keys, in first-seen order: a partial run (for example
        # qlearning_agent.run_all --quick) leaves some contrasts without paired seeds, and those
        # rows carry fewer columns than the rest.
        fieldnames = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
        with open(os.path.join(OUT_DIR, name), "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    write_rows("comparison_by_variant.csv", by_variant)
    write_rows("comparison_by_method.csv", by_method)
    write_rows("improvement.csv", improvement)
    write_rows("significance.csv", significance)
    write_rows("data_checks.csv", checks)

    with open(os.path.join(OUT_DIR, "tables.md"), "w", encoding="utf-8") as handle:
        handle.write(write_tables(by_method, improvement, significance, by_variant))

    # ---- console summary
    print("runs loaded: %d  (%d qlearning_agent, %d ppo_agent)"
          % (len(runs), len(qlearning_agent_runs), len(runs) - len(qlearning_agent_runs)))
    print("scenarios: %s" % ", ".join(SCENARIOS))
    print()
    for check in checks:
        print("[%s] %s" % (check["result"], check["check"]))
        print("       %s" % check["detail"])
    print()
    print("Training demand (mean over runs):")
    for r in by_method:
        if r["scenario"] != "train_demand":
            continue
        print("  %-16s n=%-2d waiting %.3f  queue %6.1f  speed %.2f  throughput %.0f"
              % (r["method"], r["n_runs"], r["mean_waiting_mean"], r["mean_queue_mean"],
                 r["mean_speed_mean"], r["throughput_mean"]))
    print()
    print("written to comparison_analysis/outputs/")


if __name__ == "__main__":
    main()
