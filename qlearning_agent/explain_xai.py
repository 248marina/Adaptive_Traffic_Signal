import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.tree import DecisionTreeClassifier, plot_tree

import qlearning_agent.config as config
from qlearning_agent.common import make_env


def feature_names(env):
    # Names in the same order as the encoded state: (phase, min_green, density bins, queue bins).
    # Keys are strings because traffic light ids are strings; the CSV stores them as numbers.
    names = {}
    for ts in env.ts_ids:
        lanes = env.traffic_signals[ts].lanes
        names[str(ts)] = (
            ["phase_current", "min_green"]
            + ["density_" + lane for lane in lanes]
            + ["queue_" + lane for lane in lanes]
        )
    return names


def split_train_test(frame):
    # Several seeds: hold out the last seed. One seed (quick mode): first 70 percent of time
    # for training, the rest for testing. Never test on the training rows.
    seeds = sorted(frame["seed"].unique())
    if len(seeds) > 1:
        return frame[frame.seed != seeds[-1]], frame[frame.seed == seeds[-1]]
    frame = frame.sort_values("sim_time")
    cut = int(len(frame) * 0.7)
    return frame.iloc[:cut], frame.iloc[cut:]


def tree_path_text(tree, row, names):
    # Plain-English version of the splits the surrogate tree used for this one decision.
    node_ids = tree.decision_path(row.reshape(1, -1)).indices
    parts = []
    for node in node_ids:
        if tree.tree_.children_left[node] == tree.tree_.children_right[node]:
            continue  # leaf node, no test here
        feature = tree.tree_.feature[node]
        threshold = tree.tree_.threshold[node]
        sign = "<=" if row[feature] <= threshold else ">"
        parts.append(names[feature] + " " + sign + " " + format(threshold, ".1f")
                     + " (value " + format(row[feature], "g") + ")")
    return " and ".join(parts) if parts else "single leaf (always the same action)"


def main():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    env = make_env(fixed_ts=False, seed=100, num_seconds=config.EPISODE_SECONDS)
    names = feature_names(env)
    env.close()

    frame = pd.read_csv(os.path.join(config.OUTPUT_DIR, "decision_log.csv"))
    state_columns = sorted(
        [c for c in frame.columns if c.startswith("state_") and c[6:].isdigit()],
        key=lambda c: int(c.split("_")[1]),
    )
    q_columns = sorted([c for c in frame.columns if c.startswith("q_") and c[2:].isdigit()],
                       key=lambda c: int(c.split("_")[1]))

    results = {}
    lines = ["XAI SURROGATE SUMMARY", ""]
    for ts in sorted(frame["agent"].unique()):
        agent_frame = frame[frame.agent == ts].copy()
        train, test = split_train_test(agent_frame)
        if len(train) < 2 or len(test) < 1:
            continue
        agent_names = names.get(str(ts), state_columns)
        x_train = train[state_columns].fillna(0).values
        x_test = test[state_columns].fillna(0).values
        y_train = train["action"].astype(int).values
        y_test = test["action"].astype(int).values

        # Surrogate: a small tree that imitates the Q-policy from the encoded state.
        surrogate = DecisionTreeClassifier(max_depth=4, random_state=0).fit(x_train, y_train)
        fidelity = float(surrogate.score(x_test, y_test))
        majority = float(np.mean(y_test == np.bincount(y_test).argmax()))
        # Reference: a deeper tree shows how much of the policy a bigger (less readable) tree can copy.
        deep_fidelity = float(DecisionTreeClassifier(max_depth=8, random_state=0)
                              .fit(x_train, y_train).score(x_test, y_test))
        perm = permutation_importance(surrogate, x_test, y_test, n_repeats=10, random_state=0)

        # Second surrogate: why does the signal ask for a phase CHANGE (change vs keep).
        change_tree = DecisionTreeClassifier(max_depth=4, random_state=0).fit(
            x_train, train["requested_change"].astype(int).values)
        change_fidelity = float(change_tree.score(x_test, test["requested_change"].astype(int).values))

        top = np.argsort(perm.importances_mean)[::-1][:3]
        flag = ""
        if fidelity < 0.8:
            flag += " LOW-FIDELITY (do not trust)"
        if fidelity - majority < 0.02:
            flag += " NO-GAIN-OVER-MAJORITY (tree is no better than always guessing the common action)"
        lines.append(str(ts) + ": fidelity=" + format(fidelity, ".3f") + " majority=" + format(majority, ".3f")
                     + " depth8_fidelity=" + format(deep_fidelity, ".3f")
                     + " change_fidelity=" + format(change_fidelity, ".3f") + flag)
        lines.append("  top_3=" + ", ".join(agent_names[i] + ":" + format(perm.importances_mean[i], ".4f")
                                            for i in top))
        results[ts] = {"surrogate": surrogate, "change_tree": change_tree, "perm": perm.importances_mean,
                       "names": agent_names, "frame": agent_frame,
                       "fidelity": fidelity, "majority": majority}

    if results:
        mean_fid = np.mean([r["fidelity"] for r in results.values()])
        mean_maj = np.mean([r["majority"] for r in results.values()])
        lines += ["", "Mean held-out fidelity over agents: " + format(float(mean_fid), ".3f")
                  + " (majority baseline " + format(float(mean_maj), ".3f") + ")"]

    lines += ["", "Caveats:",
              "- The explanations describe a surrogate tree, which only approximates the policy.",
              "- Fidelity is measured on held-out data; low fidelity means the explanation is unreliable.",
              "- The held-out seed has almost the same traffic demand as the training seeds, so fidelity is optimistic.",
              "- Permutation importance is not causal.",
              "- Tabular states are discretized (coarse bins)."]

    if not results:
        with open(os.path.join(config.OUTPUT_DIR, "xai_summary.txt"), "w") as handle:
            handle.write("\n".join(lines))
        print("No XAI decisions available")
        return

    # Focus agent = the one that asks for the most phase changes (most to explain).
    focus = max(results, key=lambda ts: int(results[ts]["frame"]["requested_change"].sum()))
    focus_result = results[focus]
    focus_frame = focus_result["frame"]
    focus_names = focus_result["names"]
    changed = focus_frame[focus_frame["requested_change"] == 1].head(5)
    lines += ["", "Focus agent: " + str(focus)]
    for _, row in changed.iterrows():
        x_row = np.array([row[c] for c in state_columns], dtype=float)
        q_values = [round(float(row[c]), 4) for c in q_columns]
        predicted = int(focus_result["surrogate"].predict(x_row.reshape(1, -1))[0])
        agree = "agrees" if predicted == int(row["action"]) else "DISAGREES"
        lines.append("Decision at sim_time=" + str(row["sim_time"]) + ": switched phase "
                     + str(int(row["current_phase"])) + " -> " + str(int(row["action"]))
                     + "; Q-values=" + str(q_values) + "; state_known=" + str(int(row["state_seen"])))
        lines.append("  surrogate (" + agree + "): "
                     + tree_path_text(focus_result["surrogate"], x_row, focus_names))
    with open(os.path.join(config.OUTPUT_DIR, "xai_summary.txt"), "w") as handle:
        handle.write("\n".join(lines))

    # Plot 1: permutation importance of the focus agent.
    order = np.argsort(focus_result["perm"])[::-1]
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.bar([focus_names[i] for i in order], focus_result["perm"][order])
    ax.set_title("Focus Agent " + str(focus) + ": Permutation Importance (held-out data)")
    ax.set_xlabel("Encoded feature")
    ax.set_ylabel("Drop in surrogate accuracy")
    plt.xticks(rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "xai_focus_importance.png"), dpi=150)
    plt.close(fig)

    # Plot 2: importance summed per feature group, for every agent.
    groups = ["phase", "min_green", "density", "queue"]
    heatmap = np.zeros((len(results), len(groups)))
    for r, ts in enumerate(sorted(results)):
        for c, group in enumerate(groups):
            heatmap[r, c] = sum(v for n, v in zip(results[ts]["names"], results[ts]["perm"])
                                if n.startswith(group))
    fig, ax = plt.subplots(figsize=(8, max(4, len(results) * 0.4)))
    image = ax.imshow(heatmap, aspect="auto", cmap="viridis")
    fig.colorbar(image, ax=ax, label="Summed importance")
    ax.set_xticks(range(len(groups)), groups)
    ax.set_yticks(range(len(results)), [str(t) for t in sorted(results)])
    ax.set_title("Agent x Feature-Group Permutation Importance")
    ax.set_xlabel("Feature group")
    ax.set_ylabel("Traffic signal agent")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "xai_feature_group_heatmap.png"), dpi=150)
    plt.close(fig)

    # Plot 3: the surrogate tree of the focus agent.
    fig, ax = plt.subplots(figsize=(14, 7))
    plot_tree(focus_result["surrogate"], feature_names=focus_names, filled=True, ax=ax, fontsize=8)
    ax.set_title("Focus Agent " + str(focus) + ": Decision Tree Surrogate")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "xai_focus_tree.png"), dpi=150)
    plt.close(fig)

    # Plot 4: Q-values of one real decision where the phase changed.
    row = changed.iloc[0] if len(changed) else focus_frame.iloc[0]
    q_values = [float(row[c]) for c in q_columns]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar([str(i) for i in range(len(q_values))], q_values)
    ax.set_title("Q-values of Agent " + str(focus) + " at sim_time=" + str(row["sim_time"]))
    ax.set_xlabel("Action (next green phase)")
    ax.set_ylabel("Q-value")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "xai_example_q_values.png"), dpi=150)
    plt.close(fig)

    print("XAI fidelity per agent (HELD-OUT data, depth-4 surrogate) vs majority baseline:")
    for ts in sorted(results):
        print(ts, format(results[ts]["fidelity"], ".3f"), "majority", format(results[ts]["majority"], ".3f"))
    print("focus agent:", focus)


if __name__ == "__main__":
    main()