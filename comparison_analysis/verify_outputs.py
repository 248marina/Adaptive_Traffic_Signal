"""Member 4: check the comparison tables against the source files.

This is a second, independent pass over qlearning_agent/outputs and ppo_agent/outputs. It does not
import build_comparison.py, so a mistake in the builder cannot hide here. It checks:

  1. every run in comparison_long.csv traces back to a row in a source CSV, with the same
     metric values;
  2. every aggregate in comparison_by_method.csv and comparison_by_variant.csv equals the
     mean and sample sd of the long rows it summarises;
  3. the improvement percentages in improvement.csv recompute from the method means;
  4. two of the paired tests in significance.csv recompute with scipy;
  5. every source file in qlearning_agent/outputs and ppo_agent/outputs was used, and no source row
     was dropped.

Run from the repository root:
    python comparison_analysis/verify_outputs.py

Exit code 0 = all checks passed. Any failure prints the offending row and exits 1.
"""

import csv
import glob
import math
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(REPO_ROOT, "comparison_analysis", "outputs")
M2_DIR = os.path.join(REPO_ROOT, "qlearning_agent", "outputs")
M3_DIR = os.path.join(REPO_ROOT, "ppo_agent", "outputs")

METRICS = ["mean_waiting", "mean_queue", "mean_total_waiting", "mean_speed", "throughput", "final_backlogged"]
TOLERANCE = 1e-9
failures = []


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def num(value):
    return float(value) if value not in ("", "nan", None) else float("nan")


def mean(values):
    values = [v for v in values if not math.isnan(v)]
    return sum(values) / len(values) if values else float("nan")


def stdev(values):
    values = [v for v in values if not math.isnan(v)]
    if len(values) < 2:
        return float("nan")
    avg = mean(values)
    return math.sqrt(sum((v - avg) ** 2 for v in values) / (len(values) - 1))


def check(condition, message):
    if condition:
        print("  ok    %s" % message)
    else:
        print("  FAIL  %s" % message)
        failures.append(message)


def close(a, b, tolerance=TOLERANCE):
    if math.isnan(a) and math.isnan(b):
        return True
    return abs(a - b) <= tolerance


SCENARIO_OF_ROUTE = {("4x4c1c2c1c2", 1.0): "train_demand", ("4x4c1c2", 1.0): "train_demand",
                     ("4x4c1", 1.0): "c1", ("4x4c2", 1.0): "c2",
                     ("4x4c1c2c1c2", 0.8): "train_x0.8", ("4x4c1c2c1c2", 1.2): "train_x1.2"}


def source_rows():
    """Every source row, keyed by (source file, scenario, model/method, seed)."""
    rows = {}
    for row in read(os.path.join(M2_DIR, "eval_summary.csv")):
        rows[("qlearning_agent/outputs/eval_summary.csv", "train_demand", row["method"], int(row["seed"]))] = row
    for row in read(os.path.join(M2_DIR, "generalization_summary.csv")):
        # evaluate.py writes both the other demand patterns and the other traffic levels here,
        # so the key is (route, scale), exactly like member 3's files.
        scenario = SCENARIO_OF_ROUTE[(row["route"], float(row.get("scale") or 1.0))]
        rows[("qlearning_agent/outputs/generalization_summary.csv", scenario, row["method"], int(row["seed"]))] = row
    paths = sorted(glob.glob(os.path.join(M3_DIR, "eval_ppo*.csv")))
    summary_path = os.path.join(M3_DIR, "eval_summary_ppo.csv")
    if os.path.exists(summary_path):
        paths.append(summary_path)
    for path in paths:
        name = os.path.basename(path)
        for row in read(path):
            model = row.get("model", "ppo_4x4_300000.zip").replace(".zip", "")
            route = row.get("route") or "4x4c1c2c1c2"
            scale = float(row.get("scale") or 1.0)
            scenario = SCENARIO_OF_ROUTE[(route, scale)]
            rows[("ppo_agent/outputs/" + name, scenario, model, int(row["seed"]))] = row
    return rows


AGENT_STEPS_PER_EPISODE = 720 * 16


def _improvement_share_90(values):
    """Index of the first point that has covered 90% of start -> mean(last 10).

    Same rule as ppo_agent/plot_learning.py, re-implemented here on purpose: if the rule in
    convergence_and_cost.py drifts, this check has to notice.
    """
    start = values[0]
    final = mean(values[-10:])
    if final <= start:
        return None
    target = start + 0.9 * (final - start)
    for index, value in enumerate(values):
        if value >= target:
            return index
    return None


def check_convergence_and_cost():
    checks = []

    # ---- convergence.csv, Q-learning row, from qlearning_agent/outputs/training_log.csv
    log = read(os.path.join(M2_DIR, "training_log.csv"))
    q_values = [-num(row["mean_waiting_time"]) for row in log]
    q_index = _improvement_share_90(q_values)
    q_steps = (q_index + 1) * AGENT_STEPS_PER_EPISODE if q_index is not None else None
    convergence = {row["run"]: row for row in read(os.path.join(OUT_DIR, "convergence.csv"))}
    written = convergence.get("q-learning", {}).get("agent_steps_to_90pct")
    checks.append({
        "check": "convergence.csv: Q-learning 90% point recomputed from training_log.csv",
        "detail": "%d episodes, recomputed %s, file says %s" % (len(log), q_steps, written),
        "result": "PASS" if str(q_steps) == str(written) else "FAIL",
    })

    # ---- convergence.csv, PPO rows, from ppo_agent/outputs/progress_*.csv
    m3_summary = {row["run"]: row["timesteps_to_90pct_of_improvement"]
                  for row in read(os.path.join(M3_DIR, "convergence_summary.csv"))}
    bad = []
    compared = 0
    for path in sorted(glob.glob(os.path.join(M3_DIR, "progress_*.csv"))):
        tag = os.path.basename(path)[len("progress_"):-len(".csv")]
        if "multi" in tag:
            continue
        rows = [row for row in read(path) if row.get("ep_rew_mean") not in (None, "", "nan")]
        if len(rows) < 12:
            continue
        steps = _improvement_share_90([num(row["ep_rew_mean"]) for row in rows])
        value = int(num(rows[steps]["timesteps"])) if steps is not None else None
        compared += 1
        in_file = convergence.get("ppo_" + tag, {}).get("agent_steps_to_90pct")
        if str(value) != str(in_file):
            bad.append("%s: recomputed %s, convergence.csv %s" % (tag, value, in_file))
        if str(value) != str(m3_summary.get(tag)):
            bad.append("%s: recomputed %s, ppo_agent convergence_summary %s"
                       % (tag, value, m3_summary.get(tag)))
    checks.append({
        "check": "convergence.csv: PPO 90% points recomputed from progress_*.csv and matched to ppo_agent's own summary",
        "detail": "%d curves compared; %s" % (compared, bad or "all agree"),
        "result": "PASS" if not bad else "FAIL",
    })

    # ---- compute_cost.csv, training time, from ppo_agent/outputs/training_time.txt
    timing = {}
    with open(os.path.join(M3_DIR, "training_time.txt")) as handle:
        for line in handle:
            fields = dict(part.split("=", 1) for part in line.strip().split(",") if "=" in part)
            if "tag" in fields:
                timing[fields["tag"]] = (int(fields["timesteps"]), float(fields["train_time_s"]))
            elif fields.get("timesteps") == "300000" and fields.get("seed") == "42":
                timing["300000"] = (300000, float(fields["train_time_s"]))
    cost = {row["model"].replace("ppo_4x4_", ""): row
            for row in read(os.path.join(OUT_DIR, "compute_cost.csv")) if row["technique"] == "PPO"}
    bad = []
    for tag, (steps, seconds) in timing.items():
        row = cost.get(tag)
        if row is None:
            bad.append("%s missing from compute_cost.csv" % tag)
            continue
        if int(row["training_agent_steps"]) != steps or abs(num(row["training_time_s"]) - seconds) > 1e-9:
            bad.append("%s: %s vs %s" % (tag, (row["training_agent_steps"], row["training_time_s"]),
                                         (steps, seconds)))
    checks.append({
        "check": "compute_cost.csv: PPO training times and step counts recomputed from training_time.txt",
        "detail": "%d tagged runs; %s" % (len(timing), bad or "all agree"),
        "result": "PASS" if not bad else "FAIL",
    })

    # ---- compute_cost.csv, evaluation time, from the eval files themselves
    bad = []
    for path in glob.glob(os.path.join(M3_DIR, "eval_ppo_4x4_*.csv")):
        rows = read(path)
        if "route" in rows[0] and any(row["route"] not in ("4x4c1c2c1c2", "4x4c1c2") for row in rows):
            continue
        if "scale" in rows[0] and any(num(row["scale"]) != 1.0 for row in rows):
            continue
        tag = rows[0]["model"].replace(".zip", "").replace("ppo_4x4_", "")
        expected = round(mean([num(row["eval_time_s"]) for row in rows]), 1)
        row = cost.get(tag)
        if row is None or abs(num(row["eval_time_per_episode_s"]) - expected) > 1e-9:
            bad.append("%s: expected %s, file says %s"
                       % (tag, expected, row["eval_time_per_episode_s"] if row else "missing"))
    checks.append({
        "check": "compute_cost.csv: evaluation time per episode recomputed from the eval files",
        "detail": "%s" % (bad or "all agree"),
        "result": "PASS" if not bad else "FAIL",
    })

    # ---- the first model's evaluation lives in eval_summary_ppo.csv, not in an eval_ppo_* file
    summary_path = os.path.join(M3_DIR, "eval_summary_ppo.csv")
    base = cost.get("300000")
    expected_base = round(mean([num(row["eval_time_s"]) for row in read(summary_path)]), 1)
    base_ok = base is not None and abs(num(base["eval_time_per_episode_s"]) - expected_base) <= 1e-9
    checks.append({
        "check": "compute_cost.csv: the first model's evaluation time comes from eval_summary_ppo.csv",
        "detail": "ppo_4x4_300000: expected %s, compute_cost.csv says %s"
                  % (expected_base, base["eval_time_per_episode_s"] if base else "missing"),
        "result": "PASS" if base_ok else "FAIL",
    })

    # ---- Q-learning's missing wall time is a fact about the sources, not an omission
    has_q_timing = any("q-learning" in line.lower() or "q_table" in line.lower()
                       for line in open(os.path.join(M3_DIR, "training_time.txt")).read().splitlines())
    q_row = [row for row in read(os.path.join(OUT_DIR, "compute_cost.csv")) if row["technique"] == "Q-learning"]
    ok = bool(q_row) and q_row[0]["training_time_s"] == "not recorded" and not has_q_timing
    checks.append({
        "check": "compute_cost.csv: Q-learning's wall time is reported as not recorded because no source records it",
        "detail": "ppo_agent/outputs/training_time.txt has no Q-learning line; compute_cost.csv says %r"
                  % (q_row[0]["training_time_s"] if q_row else "no row"),
        "result": "PASS" if ok else "FAIL",
    })
    return checks


def main():
    long_rows = read(os.path.join(OUT_DIR, "comparison_long.csv"))
    by_method = read(os.path.join(OUT_DIR, "comparison_by_method.csv"))
    by_variant = read(os.path.join(OUT_DIR, "comparison_by_variant.csv"))
    improvement = read(os.path.join(OUT_DIR, "improvement.csv"))
    significance = read(os.path.join(OUT_DIR, "significance.csv"))
    checks = read(os.path.join(OUT_DIR, "data_checks.csv"))

    print("1. every run traces to a source row")
    sources = source_rows()
    unmatched = 0
    for row in long_rows:
        source = sources.get((row["source_file"], row["scenario"], row["variant"], int(row["eval_seed"])))
        if source is None:
            unmatched += 1
            continue
        for metric in METRICS:
            if not close(num(row[metric]), num(source[metric])):
                failures.append("%s %s %s seed %s: %s differs from source (%s vs %s)"
                                % (row["scenario"], row["variant"], row["method"], row["eval_seed"],
                                   metric, row[metric], source[metric]))
                unmatched += 1
                break
    check(unmatched == 0, "%d long rows, %d with no exact source match" % (len(long_rows), unmatched))
    check(len(long_rows) == len({(r["source_file"], r["scenario"], r["variant"], r["eval_seed"]) for r in long_rows}),
          "no duplicated (source, scenario, model, seed) run")

    print("2. aggregates equal the mean and sd of the long rows")
    bad = 0
    for row in by_method:
        subset = [r for r in long_rows if r["scenario"] == row["scenario"] and r["method"] == row["method"]]
        if len(subset) != int(row["n_runs"]):
            bad += 1
            continue
        for metric in METRICS:
            if not close(mean([num(r[metric]) for r in subset]), num(row[metric + "_mean"])):
                bad += 1
            if not close(stdev([num(r[metric]) for r in subset]), num(row[metric + "_std"])):
                bad += 1
    check(bad == 0, "%d method rows, %d mismatched cells" % (len(by_method), bad))

    bad = 0
    for row in by_variant:
        subset = [r for r in long_rows if r["scenario"] == row["scenario"]
                  and r["method"] == row["method"] and r["variant"] == row["variant"]]
        if len(subset) != int(row["n_runs"]):
            bad += 1
            continue
        for metric in METRICS:
            if not close(mean([num(r[metric]) for r in subset]), num(row[metric + "_mean"])):
                bad += 1
    check(bad == 0, "%d variant rows, %d mismatched cells" % (len(by_variant), bad))

    print("3. improvement percentages recompute")
    bad = 0
    for row in improvement:
        if row["scenario"] != "train_demand":
            continue
        fixed = [r for r in by_method if r["scenario"] == "train_demand" and r["method"] == "fixed-time"][0]
        for metric in METRICS:
            base = num(fixed[metric + "_mean"])
            if base == 0:
                if not math.isnan(num(row[metric + "_vs_fixed_pct"])):
                    bad += 1
                continue
            expected = (num(row[metric + "_mean"]) - base) / base * 100.0
            if not close(expected, num(row[metric + "_vs_fixed_pct"]), 1e-7):
                bad += 1
    check(bad == 0, "%d mismatched percentages" % bad)

    print("4. two paired tests recompute")
    from scipy import stats
    per_seed = {}
    for row in long_rows:
        if row["scenario"] != "train_demand":
            continue
        per_seed.setdefault((int(row["eval_seed"]), row["method"]), []).append(row)
    for contrast, metric in (("ppo300k-single vs q-learning", "mean_waiting"),
                             ("ppo300k-single vs cyclic-10s", "mean_queue")):
        a_name, b_name = contrast.split(" vs ")
        seeds = sorted({s for (s, m) in per_seed if m == a_name} & {s for (s, m) in per_seed if m == b_name})
        a = [mean([num(r[metric]) for r in per_seed[(s, a_name)]]) for s in seeds]
        b = [mean([num(r[metric]) for r in per_seed[(s, b_name)]]) for s in seeds]
        result = stats.ttest_rel(a, b)
        matches = [r for r in significance if r["contrast"] == contrast and r["metric"] == metric]
        if not matches:
            check(False, "%s / %s: significance.csv has no row for this contrast, so it cannot be re-derived. "
                         "The analysis outputs were probably rebuilt from a smaller run: restore them with "
                         "git checkout -- comparison_analysis/outputs qlearning_agent/outputs" % (contrast, metric))
            continue
        row = matches[0]
        check(close(float(result.statistic), num(row["t"]), 1e-6) and close(float(result.pvalue), num(row["p"]), 1e-12),
              "%s / %s: t=%.4f p=%.6f matches significance.csv" % (contrast, metric, result.statistic, result.pvalue))

    print("5. every source file was used")
    used = {r["source_file"] for r in long_rows}
    expected = {"qlearning_agent/outputs/eval_summary.csv", "qlearning_agent/outputs/generalization_summary.csv"}
    expected |= {"ppo_agent/outputs/" + os.path.basename(p) for p in glob.glob(os.path.join(M3_DIR, "eval_*.csv"))}
    missing = expected - used
    extra = used - expected
    check(not missing, "source files not used: %s" % (sorted(missing) or "none"))
    check(not extra, "rows from unknown sources: %s" % (sorted(extra) or "none"))

    source_row_count = sum(len(read(os.path.join(REPO_ROOT, path))) for path in expected if os.path.exists(os.path.join(REPO_ROOT, path)))
    check(source_row_count == len(long_rows),
          "source rows (%d) == long rows (%d)" % (source_row_count, len(long_rows)))

    print("6. convergence.csv and compute_cost.csv recompute from the training logs")
    for check_row in check_convergence_and_cost():
        check(check_row["result"] == "PASS", "%s (%s)" % (check_row["check"], check_row["detail"]))

    print("7. the data checks in data_checks.csv have no FAIL")
    failing = [c["check"] for c in checks if c["result"] == "FAIL"]
    check(not failing, "failing checks: %s" % (failing or "none"))

    print()
    if failures:
        print("%d CHECK(S) FAILED" % len(failures))
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
