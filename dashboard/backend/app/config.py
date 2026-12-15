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

M2_OUT = REPO_ROOT / "member2" / "outputs"
M3_OUT = REPO_ROOT / "member3" / "outputs"
M4_OUT = REPO_ROOT / "member4" / "outputs"
M5_SHAP = REPO_ROOT / "member5" / "results" / "shap"

REPO_URL = "https://github.com/248marina/Adaptive_Traffic_Signal"
