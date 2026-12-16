"""Where the result files live.

The dashboard reads the repository's committed result files directly. It never
holds its own copy of the numbers, so a rerun of any experiment shows up on the
next request without a rebuild.
"""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(
    os.environ.get("DASHBOARD_REPO_ROOT")
    or Path(__file__).resolve().parents[3]
).resolve()

def _result_folder(integrated: str, per_member: str) -> Path:
    """Result folder for one work package.

    The integrated project names its folders after what they contain; the
    original per-member folders are still in the repository. Use the integrated
    name when it exists and fall back to the per-member one, so the dashboard
    works in either checkout.
    """
    preferred = REPO_ROOT / integrated
    return preferred if preferred.is_dir() else REPO_ROOT / per_member


M2_OUT = _result_folder("qlearning_agent/outputs", "member2/outputs")
M3_OUT = _result_folder("ppo_agent/outputs", "member3/outputs")
M4_OUT = _result_folder("comparison_analysis/outputs", "member4/outputs")
M5_SHAP = _result_folder("explainability/results/shap", "member5/results/shap")

REPO_URL = os.environ.get(
    "DASHBOARD_REPO_URL", "https://github.com/MohammedAhmed-01/Adaptive_Traffic_Signal"
).rstrip("/")
