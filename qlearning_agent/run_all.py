import os
import subprocess
import sys

import sumo_setup


def main():
    quick = ["--quick"] if "--quick" in sys.argv else []
    steps = [
        ("train_qlearning", ["-m", "qlearning_agent.train_qlearning"]),
        ("evaluate", ["-m", "qlearning_agent.evaluate"]),
        ("explain_xai", ["-m", "qlearning_agent.explain_xai"]),
        ("plot_results", ["-m", "qlearning_agent.plot_results"]),
    ]
    for name, command in steps:
        print("running", name)
        result = subprocess.run([sys.executable] + command + quick)
        if result.returncode != 0:
            raise SystemExit(result.returncode)

    expected = [
        "training_log.csv", "q_tables.pkl", "eval_summary.csv",
        "eval_timeseries.csv", "generalization_summary.csv", "decision_log.csv", "xai_summary.txt",
        "xai_focus_importance.png", "xai_feature_group_heatmap.png",
        "xai_focus_tree.png", "xai_example_q_values.png",
        "training_curves.png", "comparison_bars.png", "queue_timeseries.png", "generalization.png",
    ]
    output_dir = os.path.join(os.getcwd(), "qlearning_agent", "outputs")
    print("output listing:")
    for name in expected:
        path = os.path.join(output_dir, name)
        size = os.path.getsize(path) if os.path.exists(path) else 0
        print(name, size)
        if size == 0:
            raise RuntimeError("Missing or empty output: " + name)


if __name__ == "__main__":
    main()