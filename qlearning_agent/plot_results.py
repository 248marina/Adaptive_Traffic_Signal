import os

import sumo_setup

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import qlearning_agent.config as config


def main():
    training = pd.read_csv(os.path.join(config.OUTPUT_DIR, "training_log.csv"))
    summary = pd.read_csv(os.path.join(config.OUTPUT_DIR, "eval_summary.csv"))
    timeseries = pd.read_csv(os.path.join(config.OUTPUT_DIR, "eval_timeseries.csv"))
    methods = [m for m in config.MAIN_METHODS if m in set(summary["method"])]

    # ---- Training curves (raw + moving average, with evaluation reference lines) ----
    window = 5
    fig, axes = plt.subplots(3, 1, figsize=(8, 10))
    axes[0].plot(training["episode"], training["total_reward"], alpha=0.4, label="raw")
    axes[0].plot(training["episode"], training["total_reward"].rolling(window, min_periods=1).mean(),
                 label="moving average (" + str(window) + ")")
    axes[0].set_title("Training Total Reward")
    axes[0].set_xlabel("Episode")
    axes[0].set_ylabel("Total reward")
    axes[0].legend()

    axes[1].plot(training["episode"], training["mean_waiting_time"], alpha=0.4, label="raw")
    axes[1].plot(training["episode"], training["mean_waiting_time"].rolling(window, min_periods=1).mean(),
                 label="moving average (" + str(window) + ")")
    for method, style in [("fixed-time", "--"), ("q-learning", ":")]:
        if method in methods:
            value = summary[summary.method == method]["mean_waiting"].mean()
            axes[1].axhline(value, linestyle=style, color="gray", label=method + " (evaluation)")
    axes[1].set_title("Training Mean Waiting Time")
    axes[1].set_xlabel("Episode")
    axes[1].set_ylabel("Waiting time (simulated seconds)")
    axes[1].legend()

    axes[2].plot(training["episode"], training["epsilon"])
    axes[2].set_title("Training Epsilon")
    axes[2].set_xlabel("Episode")
    axes[2].set_ylabel("Epsilon")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "training_curves.png"), dpi=150)
    plt.close(fig)

    # ---- Method comparison on the main route ----
    labels = ["Mean waiting time", "Mean queue (stopped vehicles)", "Total waiting time", "Throughput"]
    fields = ["mean_waiting", "mean_queue", "mean_total_waiting", "throughput"]
    fig, axes = plt.subplots(1, 4, figsize=(18, 4))
    for ax, label, field in zip(axes, labels, fields):
        means = summary.groupby("method")[field].mean().reindex(methods)
        stds = summary.groupby("method")[field].std().reindex(methods).fillna(0)
        ax.bar(methods, means.values, yerr=stds.values, capsize=4)
        ax.set_title(label)
        ax.set_xlabel("Method")
        ax.set_ylabel(field)
        ax.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "comparison_bars.png"), dpi=150)
    plt.close(fig)

    # ---- Stopped vehicles over time ----
    fig, ax = plt.subplots(figsize=(8, 5))
    for method in methods:
        frame = timeseries[timeseries.method == method]
        grouped = frame.groupby("sim_time")["system_total_stopped"].agg(["mean", "std"])
        ax.plot(grouped.index, grouped["mean"], label=method)
    ax.set_title("Stopped Vehicles over Simulation Time")
    ax.set_xlabel("Simulation time (seconds)")
    ax.set_ylabel("System stopped vehicles")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "queue_timeseries.png"), dpi=150)
    plt.close(fig)

    # ---- Generalization to other demand patterns ----
    gen_path = os.path.join(config.OUTPUT_DIR, "generalization_summary.csv")
    gen = pd.read_csv(gen_path) if os.path.exists(gen_path) else pd.DataFrame()
    fig, ax = plt.subplots(figsize=(9, 5))
    if len(gen):
        table = gen.groupby(["route", "method"])["mean_queue"].mean().unstack("method")
        table = table[[m for m in config.GEN_METHODS if m in table.columns]]
        table.plot(kind="bar", ax=ax)
        ax.set_title("Generalization: Mean Queue on Unseen Demand Patterns")
        ax.set_xlabel("Route file")
        ax.set_ylabel("Mean stopped vehicles")
        ax.tick_params(axis="x", rotation=0)
    else:
        ax.text(0.5, 0.5, "no generalization data", ha="center", va="center")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "generalization.png"), dpi=150)
    plt.close(fig)
    print("plots created")


if __name__ == "__main__":
    main()