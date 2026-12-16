"""Run every check in the repository and print one pass/fail table.

    python run_checks.py            # the fast checks (about a minute)
    python run_checks.py --full     # also runs the unified evaluation (a few minutes)

Each check is a separate process, so a crash in one is reported as a failure instead of
stopping the rest. Exit code is 0 only when everything passed.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

CHECKS = [
    ("environment starts (16 agents, state 11, 2 phases)", [sys.executable, "check_obs.py"]),
    ("role 2 setup verification", [sys.executable, "-m", "qlearning_agent.verify_setup"]),
    ("role 2 test gates", [sys.executable, "-m", "qlearning_agent.test_checks"]),
    ("role 4 re-derives every table number", [sys.executable, "-m", "comparison_analysis.verify_outputs"]),
]

FULL_CHECKS = [
    ("unified evaluation, all methods", [sys.executable, "evaluate_all.py", "--libsumo",
                                         "--seeds", "100", "--seconds", "900", "--out", "results/check"]),
]

FILES = [
    "requirements.txt",
    "traffic_env.py",
    "evaluate_all.py",
    "demo/index.html",
    "demo/data/network.js",
    "demo/data/results.js",
    "results/comparison_summary.csv",
    "report/Adaptive_Traffic_Signal_Report.pdf",
    "slides/Adaptive_Traffic_Signal_Presentation.pptx",
]


def run(name, command):
    print("running:", name, flush=True)
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=1800)
    except Exception as error:                     # noqa: BLE001 - report anything as a failure
        return False, str(error).splitlines()[0][:80]
    if result.returncode == 0:
        return True, "exit 0"
    tail = (result.stderr or result.stdout).strip().splitlines()
    return False, (tail[-1][:80] if tail else "no output")


def main():
    checks = CHECKS + (FULL_CHECKS if "--full" in sys.argv else [])
    rows = []
    for name, command in checks:
        ok, note = run(name, command)
        rows.append((name, ok, note))

    for path in FILES:
        rows.append(("file exists: " + path, os.path.exists(path),
                     "present" if os.path.exists(path) else "MISSING"))

    print("\n" + "=" * 78)
    print("{:<52} {:<6} {}".format("check", "result", "note"))
    print("-" * 78)
    failed = 0
    for name, ok, note in rows:
        print("{:<52} {:<6} {}".format(name[:52], "PASS" if ok else "FAIL", note))
        failed += 0 if ok else 1
    print("=" * 78)
    print("{}/{} checks passed".format(len(rows) - failed, len(rows)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
