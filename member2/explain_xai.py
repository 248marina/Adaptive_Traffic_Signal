import os
import pickle

import sumo_setup

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.tree import DecisionTreeClassifier, plot_tree

import member2.config as config
from member2.common import make_env


def feature_names(env):
    names = {}
    for ts in env.ts_ids:
        signal = env.traffic_signals[ts]
        count = signal.num_green_phases
        lanes = signal.lanes
        names[ts] = (
            ["phase_" + str(i) for i in range(count)]
            + ["min_green"]
            + ["density_" + lane for lane in lanes]
            + ["queue_" + lane for lane in lanes]
        )
    return names


def split_by_seed(frame):
    seeds = sorted(frame["seed"].unique())
    if len(seeds) == 1:
        test = frame
        train = frame
    else:
        test_seeds = set(seeds[-1:])
        test = frame[frame.seed.isin(test_seeds)]
        train = frame[~frame.seed.isin(test_seeds)]
    return train, test


def main():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    env = make_env(fixed_ts=False, seed=100,
                   num_seconds=config.EPISODE_SECONDS)
    names = feature_names(env)
    env.close()

    log_path = os.path.join(config.OUTPUT_DIR, "decision_log.csv")
    frame = pd.read_csv(log_path)
    state_columns = sorted(
        [column for column in frame.columns
         if column.startswith("state_") and column[6:].isdigit()],
        key=lambda column: int(column.split("_")[1]),
    )
    q_columns = sorted(
        [column for column in frame.columns if column.startswith("q_")],
        key=lambda column: int(column.split("_")[1]),
    )
    results = {}
    summary_lines = ["XAI SURROGATE SUMMARY", ""]
    all_fidelity = []

    for ts in sorted(frame["agent"].unique()):
        agent_frame = frame[frame.agent == ts].copy()
        train, test = split_by_seed(agent_frame)
        if len(train) < 2 or len(test) < 1:
            continue
        x_train = train[state_columns].fillna(0).values
        y_train = train["action"].fillna(0).astype(int).values
        x_test = test[state_columns].fillna(0).values
        y_test = test["action"].fillna(0).astype(int).values
        surrogate = DecisionTreeClassifier(max_depth=4, random_state=0)
        surrogate.fit(x_train, y_train)
        fidelity = float(surrogate.score(x_test, y_test))
        majority = float(np.mean(y_test == np.bincount(y_test).argmax()))

        perm = permutation_importance(
            surrogate, x_test, y_test, n_repeats=10, random_state=0
        )
        agent_names = names.get(ts, state_columns)
        if len(agent_names) < len(state_columns):
            agent_names = list(agent_names) + state_columns[len(agent_names):]
        perm_values = perm.importances_mean
        top_ids = np.argsort(perm_values)[::-1][:3]
        top_features = [
            (agent_names[index] if index < len(agent_names) else state_columns[index],
             float(perm_values[index]))
            for index in top_ids
        ]

        change_train = (train["requested_change"].values == 1).astype(int)
        change_test = (test["requested_change"].values == 1).astype(int)
        change_surrogate = DecisionTreeClassifier(max_depth=4, random_state=0)
        change_surrogate.fit(train[state_columns].fillna(0).values, change_train)
        change_fidelity = float(change_surrogate.score(
            test[state_columns].fillna(0).values, change_test
        ))
        low = " LOW-FIDELITY" if fidelity < 0.8 else ""
        summary_lines.append(
            str(ts) + ": fidelity=" + format(fidelity, ".3f")
            + " majority=" + format(majority, ".3f")
            + " change_fidelity=" + format(change_fidelity, ".3f") + low
        )
        summary_lines.append(
            "  top_3=" + ", ".join(
                feature + ":" + format(value, ".4f")
                for feature, value in top_features
            )
        )
        all_fidelity.append((ts, fidelity))
        results[ts] = {
            "surrogate": surrogate,
            "x_test": x_test,
            "perm": perm_values,
            "names": agent_names,
            "state_columns": state_columns,
            "frame": agent_frame,
            "change_surrogate": change_surrogate,
        }

    summary_lines += [
        "",
        "Caveats:",
        "- A surrogate explains the policy approximately.",
        "- Permutation importance is not causal.",
        "- Tabular states are discretized.",
    ]
    with open(os.path.join(config.OUTPUT_DIR, "xai_summary.txt"), "w") as handle:
        handle.write("\n".join(summary_lines))

    if not results:
        print("No XAI decisions available")
        return

    focus = max(
        results,
        key=lambda ts: int(results[ts]["frame"]["requested_change"].sum()),
    )
    focus_result = results[focus]
    focus_frame = focus_result["frame"]
    changed = focus_frame[focus_frame["requested_change"] == 1].head(5)
    summary_lines.append("")
    summary_lines.append("Focus agent: " + str(focus))
    for _, row in changed.iterrows():
        state = [row[column] for column in state_columns]
        q_values = [float(row[column]) for column in q_columns if column in row]
        summary_lines.append(
            "Local decision at sim_time=" + str(row["sim_time"])
            + ": chose phase " + str(int(row["action"]))
            + " from current phase " + str(int(row["current_phase"]))
            + "; Q-values=" + str([round(value, 4) for value in q_values])
        )
        node = focus_result["surrogate"].tree_.feature[0]
        if node >= 0:
            summary_lines.append(
                "  tree path starts at " + state_columns[node]
                + " with encoded value " + str(state[node])
            )
    with open(os.path.join(config.OUTPUT_DIR, "xai_summary.txt"), "w") as handle:
        handle.write("\n".join(summary_lines))

    importance = np.array([focus_result["perm"]])
    fig, ax = plt.subplots(figsize=(12, 5))
    order = np.argsort(importance[0])[::-1]
    names_focus = np.array(focus_result["names"])
    ax.bar(
        [names_focus[index] if index < len(names_focus) else state_columns[index]
         for index in order],
        importance[0][order],
    )
    ax.set_title("Focus Agent Permutation Importance")
    ax.set_xlabel("Encoded feature")
    ax.set_ylabel("Importance")
    plt.xticks(rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "xai_focus_importance.png"), dpi=150)
    plt.close(fig)

    groups = ["phase", "min_green", "density", "queue"]
    heatmap = np.zeros((len(results), len(groups)))
    for row_index, ts in enumerate(sorted(results)):
        agent_names = results[ts]["names"]
        values = results[ts]["perm"]
        for col_index, group in enumerate(groups):
            selected = []
            for index, name in enumerate(agent_names):
                if index < len(values):
                    if group == "min_green" and name == "min_green":
                        selected.append(values[index])
                    elif group != "min_green" and name.startswith(group + "_"):
                        selected.append(values[index])
            heatmap[row_index, col_index] = np.sum(selected)
    fig, ax = plt.subplots(figsize=(8, max(4, len(results))))
    ax.imshow(heatmap, aspect="auto", cmap="viridis")
    ax.set_xticks(range(len(groups)), groups)
    ax.set_yticks(range(len(results)), sorted(results))
    ax.set_title("Agent x Feature-Group Permutation Importance")
    ax.set_xlabel("Feature group")
    ax.set_ylabel("Traffic signal agent")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "xai_feature_group_heatmap.png"), dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 7))
    plot_tree(
        focus_result["surrogate"],
        feature_names=focus_result["names"],
        filled=True,
        ax=ax,
        fontsize=8,
    )
    ax.set_title("Focus Agent Decision Tree Surrogate")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "xai_focus_tree.png"), dpi=150)
    plt.close(fig)

    if len(changed):
        row = changed.iloc[0]
        q_values = [float(row[column]) for column in q_columns if column in row]
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(range(len(q_values)), q_values)
        ax.set_title("Example Q-values for Focus Agent")
        ax.set_xlabel("Action")
        ax.set_ylabel("Q-value")
        fig.tight_layout()
        fig.savefig(os.path.join(config.OUTPUT_DIR, "xai_example_q_values.png"), dpi=150)
        plt.close(fig)

    print("XAI fidelity:")
    for ts, fidelity in all_fidelity:
        print(ts, format(fidelity, ".3f"))
    print("focus agent:", focus)


if __name__ == "__main__":
    main()
