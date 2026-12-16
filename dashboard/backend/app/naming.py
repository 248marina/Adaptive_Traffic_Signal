"""Names, labels and definitions shared by every endpoint.

Method keys are the ones `comparison_analysis/build_comparison.py` writes. Anything not in
the label maps falls back to the raw key, so a new method family shows up
without a code change.
"""
from __future__ import annotations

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

METHOD_LABELS = {
    "fixed-time": "Fixed-time (default program)",
    "random": "Random",
    "cyclic-30s": "Cyclic 30 s",
    "cyclic-15s": "Cyclic 15 s",
    "cyclic-10s": "Cyclic 10 s",
    "cyclic-5s": "Cyclic 5 s",
    "q-learning": "Q-learning (tabular)",
    "ppo600k-multi": "PPO 600k, multi-demand",
    "ppo600k-single": "PPO 600k, single-demand",
    "ppo300k-single": "PPO 300k, single-demand",
}

SCENARIO_ORDER = ["train_demand", "c1", "c2", "train_x0.8", "train_x1.2"]

SCENARIO_LABELS = {
    "train_demand": "Training demand (4x4c1c2c1c2, x1.0)",
    "c1": "Other demand 4x4c1 (stochastic)",
    "c2": "Other demand 4x4c2",
    "train_x0.8": "Training demand at x0.8 traffic",
    "train_x1.2": "Training demand at x1.2 traffic",
}

# What a reader must know before comparing rows in a scenario. Rendered as a
# callout above the table, and only shown for scenarios that have one.
SCENARIO_NOTES = {
    "c1": (
        "Demand here is stochastic (probability-based flows), so two controllers do not see exactly "
        "the same vehicles. Treat these numbers as indicative rather than paired."
    ),
    "c2": (
        "The multi-demand PPO models were trained on this demand file, so their advantage here is not "
        "evidence of generalisation. The short-cycle and Q-learning rows post low waiting times while "
        "leaving thousands of vehicles outside the network: read waiting next to throughput and backlog."
    ),
    "train_x0.8": (
        "Only PPO was run at this traffic level. There is no fixed-time, cyclic or Q-learning row, so "
        "nothing here says whether learning beats a 10 s cycle when traffic is lighter."
    ),
    "train_x1.2": (
        "Only PPO was run at this traffic level. There is no fixed-time, cyclic or Q-learning row, so "
        "nothing here says whether learning beats a 10 s cycle when traffic is heavier."
    ),
}

SCENARIO_SHORT = {
    "train_demand": "Training demand",
    "c1": "4x4c1",
    "c2": "4x4c2",
    "train_x0.8": "x0.8",
    "train_x1.2": "x1.2",
}

METRICS = [
    {
        "key": "mean_waiting",
        "label": "Average waiting per vehicle",
        "short": "Waiting",
        "unit": "s",
        "better": "lower",
        "decimals": 3,
        "definition": (
            "Mean over the episode of the mean, across vehicles inside the network, of SUMO's "
            "getWaitingTime: the time a vehicle has been standing continuously. It resets when the "
            "vehicle moves, so it is a current stop time, not a trip delay."
        ),
        "caveat": "Counts only vehicles already inside the network, so a controller that keeps traffic out can look good on it.",
    },
    {
        "key": "mean_queue",
        "label": "Halting vehicles",
        "short": "Queue",
        "unit": "vehicles",
        "better": "lower",
        "decimals": 1,
        "definition": "Mean number of halting vehicles per simulation step (speed below 0.1 m/s).",
        "caveat": "A snapshot count, not a delay.",
    },
    {
        "key": "mean_total_waiting",
        "label": "Total waiting time",
        "short": "Total wait",
        "unit": "vehicle-s",
        "better": "lower",
        "decimals": 1,
        "definition": "Mean over the episode of the summed waiting time of every vehicle.",
        "caveat": "Grows with the number of vehicles inside, so read it next to throughput.",
    },
    {
        "key": "mean_speed",
        "label": "Average speed",
        "short": "Speed",
        "unit": "m/s",
        "better": "higher",
        "decimals": 2,
        "definition": "Mean vehicle speed over the episode.",
        "caveat": "Falls when the network is congested, so it moves with queue length.",
    },
    {
        "key": "throughput",
        "label": "Throughput",
        "short": "Throughput",
        "unit": "vehicles",
        "better": "higher",
        "decimals": 0,
        "definition": "Vehicles that arrived during the 3600 s episode.",
        "caveat": "Of 9600 released; the difference to 9600 is what never entered.",
    },
    {
        "key": "final_backlogged",
        "label": "Vehicles never entered",
        "short": "Backlog",
        "unit": "vehicles",
        "better": "lower",
        "decimals": 0,
        "definition": "Vehicles still waiting to enter the network at the end of the episode.",
        "caveat": "The check on every waiting-time result: a policy that blocks entry drops out of the waiting metric.",
    },
]

METRIC_BY_KEY = {m["key"]: m for m in METRICS}


def method_label(method: str) -> str:
    return METHOD_LABELS.get(method, method)


def method_kind(method: str) -> str:
    if method.startswith("ppo"):
        return "ppo"
    if method == "q-learning":
        return "q"
    return "baseline"


def method_sort_key(method: str) -> tuple[int, str]:
    if method in METHOD_ORDER:
        return (METHOD_ORDER.index(method), method)
    return (len(METHOD_ORDER), method)


def scenario_label(key: str) -> str:
    return SCENARIO_LABELS.get(key, key)


def scenario_sort_key(key: str) -> tuple[int, str]:
    if key in SCENARIO_ORDER:
        return (SCENARIO_ORDER.index(key), key)
    return (len(SCENARIO_ORDER), key)
