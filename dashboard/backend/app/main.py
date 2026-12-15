"""FastAPI service over the repository's result files.

Run from the `dashboard/backend` folder:

    python -m uvicorn app.main:app --reload --port 8000

The API reads the CSVs and JSON on every request (with an mtime cache), so a
rerun of any experiment is visible without restarting the server.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .data import comparison_rows, runs, significance
from .learning import cost, learning
from .naming import METRICS
from .overview import overview
from .provenance import git_commit, provenance
from .xai import xai

app = FastAPI(
    title="Adaptive Traffic Signal, results API",
    version="1.0.0",
    description=(
        "Serves the committed result files of the SUMO traffic-signal RL study: "
        "the method comparison, paired significance tests, learning curves, compute "
        "cost and the explainability findings."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "repo_root": str(config.REPO_ROOT)}


@app.get("/api/meta")
def meta() -> dict:
    table = comparison_rows()
    return {
        "repo": {"url": config.REPO_URL, "root": str(config.REPO_ROOT), "commit": git_commit()},
        "scenarios": table["scenarios"],
        "methods": sorted({m["method"] for m in comparison_rows()["methods"]}),
        "freshness": provenance()["freshness"],
        "metrics": METRICS,
    }


@app.get("/api/overview")
def get_overview() -> dict:
    return overview()


@app.get("/api/comparison")
def get_comparison(scenario: str | None = Query(default=None)) -> dict:
    table = comparison_rows(scenario)
    if scenario and not table["methods"]:
        raise HTTPException(status_code=404, detail=f"unknown scenario: {scenario}")
    return table


@app.get("/api/runs")
def get_runs(scenario: str | None = Query(default=None)) -> dict:
    return runs(scenario)


@app.get("/api/significance")
def get_significance(
    metric: str | None = Query(default=None),
    scenario: str | None = Query(default=None),
) -> dict:
    if metric and metric not in {m["key"] for m in METRICS}:
        raise HTTPException(status_code=400, detail=f"unknown metric: {metric}")
    return significance(metric=metric, scenario=scenario)


@app.get("/api/learning")
def get_learning() -> dict:
    return learning()


@app.get("/api/cost")
def get_cost() -> dict:
    return cost()


@app.get("/api/xai")
def get_xai() -> dict:
    return xai()


@app.get("/api/provenance")
def get_provenance() -> dict:
    return provenance()


# --------------------------------------------------------------------------- #
# optional: serve the built frontend from the same server
# --------------------------------------------------------------------------- #

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "not found"}, status_code=404)
        candidate = DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(DIST / "index.html")
