import os

import sumo_setup

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import member2.config as config


def main():
    training = pd.read_csv(os.path.join(config.OUTPUT_DIR, "training_log.csv"))
    summary = pd.read_csv(os.path.join(config.OUTPUT_DIR, "eval_summary.csv"))
    timeseries = pd.read_csv(os.path.join(config.OUTPUT_DIR, "eval_timeseries.csv"))

    fig, axes = plt.subplots(3, 1, figsize=(8, 10))
    axes[0].plot(training["episode"], training["total_reward"])
    axes[0].set_title("Training Total Reward")
    axes[0].set_xlabel("Episode")
    axes[0].set_ylabel("Total reward")
    axes[1].plot(training["episode"], training["mean_waiting_time"])
    axes[1].set_title("Training Mean Waiting Time")
    axes[1].set_xlabel("Episode")
    axes[1].set_ylabel("Waiting time (simulated seconds)")
    axes[2].plot(training["episode"], training["epsilon"])
    axes[2].set_title("Training Epsilon")
    axes[2].set_xlabel("Episode")
    axes[2].set_ylabel("Epsilon")
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "training_curves.png"), dpi=150)
    plt.close(fig)

    methods = ["fixed-time", "random", "q-learning"]
    labels = ["Mean waiting time", "Mean queue", "Throughput"]
    fields = ["mean_waiting", "mean_queue", "throughput"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, label, field in zip(axes, labels, fields):
        means = summary.groupby("method")[field].mean().reindex(methods)
        stds = summary.groupby("method")[field].std().reindex(methods).fillna(0)
        ax.bar(methods, means.values, yerr=stds.values, capsize=4)
        ax.set_title(label)
        ax.set_xlabel("Method")
        ax.set_ylabel(field)
        ax.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    fig.savefig(os.path.join(config.OUTPUT_DIR, "comparison_bars.png"), dpi=150)
    plt.close(fig)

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
    print("plots created")


if __name__ == "__main__":
    main()
