"""Member 4: check the comparison tables against the source files.

This is a second, independent pass over member2/outputs and member3/outputs. It does not
import build_comparison.py, so a mistake in the builder cannot hide here. It checks:

  1. every run in comparison_long.csv traces back to a row in a source CSV, with the same
     metric values;
  2. every aggregate in comparison_by_method.csv and comparison_by_variant.csv equals the
     mean and sample sd of the long rows it summarises;
  3. the improvement percentages in improvement.csv recompute from the method means;
  4. two of the paired tests in significance.csv recompute with scipy;
  5. every source file in member2/outputs and member3/outputs was used, and no source row
     was dropped.

Run from the repository root:
    python member4/verify_outputs.py

Exit code 0 = all checks passed. Any failure prints the offending row and exits 1.
"""

import csv
import glob
import math
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(REPO_ROOT, "member4", "outputs")
M2_DIR = os.path.join(REPO_ROOT, "member2", "outputs")
M3_DIR = os.path.join(REPO_ROOT, "member3", "outputs")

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
        rows[("member2/outputs/eval_summary.csv", "train_demand", row["method"], int(row["seed"]))] = row
    for row in read(os.path.join(M2_DIR, "generalization_summary.csv")):
        scenario = SCENARIO_OF_ROUTE[(row["route"], 1.0)]
        rows[("member2/outputs/generalization_summary.csv", scenario, row["method"], int(row["seed"]))] = row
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
            rows[("member3/outputs/" + name, scenario, model, int(row["seed"]))] = row
    return rows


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
        row = [r for r in significance if r["contrast"] == contrast and r["metric"] == metric][0]
        check(close(float(result.statistic), num(row["t"]), 1e-6) and close(float(result.pvalue), num(row["p"]), 1e-12),
              "%s / %s: t=%.4f p=%.6f matches significance.csv" % (contrast, metric, result.statistic, result.pvalue))

    print("5. every source file was used")
    used = {r["source_file"] for r in long_rows}
    expected = {"member2/outputs/eval_summary.csv", "member2/outputs/generalization_summary.csv"}
    expected |= {"member3/outputs/" + os.path.basename(p) for p in glob.glob(os.path.join(M3_DIR, "eval_*.csv"))}
    missing = expected - used
    extra = used - expected
    check(not missing, "source files not used: %s" % (sorted(missing) or "none"))
    check(not extra, "rows from unknown sources: %s" % (sorted(extra) or "none"))

    source_row_count = sum(len(read(os.path.join(REPO_ROOT, path))) for path in expected if os.path.exists(os.path.join(REPO_ROOT, path)))
    check(source_row_count == len(long_rows),
          "source rows (%d) == long rows (%d)" % (source_row_count, len(long_rows)))

    print("6. the data checks in data_checks.csv have no FAIL")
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
