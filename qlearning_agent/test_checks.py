import os
import pickle
import ast

import sumo_setup

import pandas as pd

import qlearning_agent.config as config
from qlearning_agent.evaluate import run_episode


def check_distinct_exploration():
    # Parse the training source to verify the agent loop creates one exploration object.
    path = os.path.join("qlearning_agent", "train_qlearning.py")
    tree = ast.parse(open(path).read())
    count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "EpsilonGreedy":
                count += 1
    assert count == 1
    assert "exploration_strategy=exploration" in open(path).read()
    print("PASS distinct EpsilonGreedy objects")


def check_epsilon_decreases():
    frame = pd.read_csv(os.path.join(config.OUTPUT_DIR, "training_log.csv"))
    assert frame["epsilon"].is_monotonic_decreasing
    print("PASS epsilon decreases during training")


def check_q_tables():
    path = os.path.join(config.OUTPUT_DIR, "q_tables.pkl")
    with open(path, "rb") as handle:
        tables = pickle.load(handle)
    assert len(tables) > 0
    for table in tables.values():
        assert len(table) > 0
        assert any(value != 0 for values in table.values() for value in values)
    print("PASS saved Q-tables are non-empty and contain non-zero values")


def check_fixed_determinism():
    first = run_episode("fixed-time", 100)[0]
    second = run_episode("fixed-time", 100)[0]
    assert first == second
    print("PASS fixed-time baseline is identical across repeated runs")


def check_decision_log():
    frame = pd.read_csv(os.path.join(config.OUTPUT_DIR, "decision_log.csv"))
    state_columns = [column for column in frame.columns if column.startswith("state_")]
    assert frame["action"].notna().all()
    assert frame[state_columns].notna().all().all()
    print("PASS decision_log has no NaN in action or state columns")


if __name__ == "__main__":
    check_distinct_exploration()
    check_epsilon_decreases()
    check_q_tables()
    check_fixed_determinism()
    check_decision_log()
