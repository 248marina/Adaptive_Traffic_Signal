"""Member 4: comparison figures.

Reads comparison_analysis/outputs/comparison_by_method.csv and comparison_long.csv (written by
build_comparison.py) and writes the figures used in the report. Nothing here recomputes
a result: every number in the plots comes from those tables.

Run from the repository root:
    python comparison_analysis/make_plots.py

Figures (comparison_analysis/outputs/):
    fig1_train_demand.png   waiting time and halting vehicles on the training demand
    fig2_scenarios.png      the same metrics on the other demand patterns, plus backlog
    fig3_rank_matrix.png    how the ranking changes with the metric, and where it flips
    fig4_paired_diffs.png   the per-seed differences behind the significance test
    fig5_demand_scale.png   PPO under x0.8 / x1.0 / x1.2 traffic (no baseline exists there)
"""

import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(REPO_ROOT, "comparison_analysis", "outputs")
TABLE = os.path.join(OUT_DIR, "comparison_by_method.csv")
LONG = os.path.join(OUT_DIR, "comparison_long.csv")

METHOD_ORDER = [
    "fixed-time", "random", "cyclic-30s", "cyclic-15s", "cyclic-10s", "cyclic-5s",
    "q-learning", "ppo600k-multi", "ppo600k-single", "ppo300k-single",
]

LABELS = {
    "fixed-time": "fixed-time (default program)",
    "random": "random",
    "cyclic-30s": "cyclic 30 s",
    "cyclic-15s": "cyclic 15 s",
    "cyclic-10s": "cyclic 10 s",
    "cyclic-5s": "cyclic 5 s",
    "q-learning": "Q-learning (member 2)",
    "ppo600k-multi": "PPO 600k, multi-demand",
    "ppo600k-single": "PPO 600k, single-demand",
    "ppo300k-single": "PPO 300k, single-demand",
}

SHORT = {
    "fixed-time": "fixed-\ntime",
    "random": "random",
    "cyclic-30s": "cyclic\n30 s",
    "cyclic-15s": "cyclic\n15 s",
    "cyclic-10s": "cyclic\n10 s",
    "cyclic-5s": "cyclic\n5 s",
    "q-learning": "Q-\nlearning",
    "ppo600k-multi": "PPO 600k\nmulti",
    "ppo600k-single": "PPO 600k\nsingle",
    "ppo300k-single": "PPO 300k\nsingle",
}

COLORS = {
    "fixed-time": "#6b7280",
    "random": "#a16207",
    "cyclic-30s": "#bfdbfe",
    "cyclic-15s": "#93c5fd",
    "cyclic-10s": "#60a5fa",
    "cyclic-5s": "#1d4ed8",
    "q-learning": "#ea580c",
    "ppo600k-multi": "#6ee7b7",
    "ppo600k-single": "#10b981",
    "ppo300k-single": "#047857",
}

SCENARIO_LABEL = {
    "train_demand": "training demand\n(4x4c1c2c1c2, x1.0)",
    "c1": "other demand 4x4c1\n(stochastic, x1.0)",
    "c2": "other demand 4x4c2\n(x1.0)",
    "train_x0.8": "x0.8 traffic",
    "train_x1.2": "x1.2 traffic",
}

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})

SOURCE_NOTE = ("Source: qlearning_agent/outputs and ppo_agent/outputs, unified by comparison_analysis/build_comparison.py. "
               "Values are means over evaluation seeds 100-102; error bars are +/- 1 sample sd.")


def read_table():
    with open(TABLE, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    table = {}
    for row in rows:
        for key in ("mean_waiting_mean", "mean_waiting_std", "mean_queue_mean", "mean_queue_std",
                    "throughput_mean", "final_backlogged_mean", "mean_speed_mean"):
            row[key] = float(row[key]) if row[key] not in ("", "nan") else float("nan")
        row["n_runs"] = int(row["n_runs"])
        row["n_models"] = int(row["n_models"])
        table[(row["scenario"], row["method"])] = row
    return table


def get(table, scenario, method):
    return table.get((scenario, method))


def methods_in(table, scenario):
    return [m for m in METHOD_ORDER if (scenario, m) in table]


def footnote(fig, extra="", y=-0.015):
    fig.text(0.01, y, SOURCE_NOTE + (" " + extra if extra else ""),
             fontsize=7.5, color="#4b5563", ha="left", va="top")


# --------------------------------------------------------------------------------------
# Figure 1: the training demand
# --------------------------------------------------------------------------------------

def fig1_train_demand(table):
    methods = methods_in(table, "train_demand")
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.4), gridspec_kw={"width_ratios": [1.2, 1]})
    ypos = list(range(len(methods)))[::-1]

    ax = axes[0]
    for y, method in zip(ypos, methods):
        row = get(table, "train_demand", method)
        ax.plot([row["mean_waiting_mean"]], [y], "o", color=COLORS[method], markersize=9, zorder=3)
        ax.plot([row["mean_waiting_mean"] - row["mean_waiting_std"],
                 row["mean_waiting_mean"] + row["mean_waiting_std"]], [y, y],
                color=COLORS[method], linewidth=2.5, solid_capstyle="butt", zorder=2)
        ax.annotate("%.2f s" % row["mean_waiting_mean"], (row["mean_waiting_mean"], y),
                    textcoords="offset points", xytext=(10, -3), ha="left", fontsize=8.5,
                    color="#111827")
    ax.set_xscale("log")
    ax.set_xlim(0.32, 15.0)
    ax.set_ylim(-0.7, len(methods) - 0.3)
    ax.set_yticks(ypos)
    ax.set_yticklabels([LABELS[m] for m in methods])
    ax.set_xlabel("average waiting time per vehicle (s, log scale)")
    ax.set_title("A. Delay: everything beats the default program", loc="left", pad=10)
    ax.grid(axis="x", color="#e5e7eb", linewidth=0.8)
    ax.set_axisbelow(True)

    ax = axes[1]
    values = [get(table, "train_demand", m)["mean_queue_mean"] for m in methods]
    errors = [get(table, "train_demand", m)["mean_queue_std"] for m in methods]
    ax.barh(ypos, values, xerr=errors, color=[COLORS[m] for m in methods], height=0.62,
            error_kw={"ecolor": "#374151", "elinewidth": 1, "capsize": 2})
    for y, value, error in zip(ypos, values, errors):
        ax.annotate("%.0f" % value, (value + (0 if error != error else error), y),
                    textcoords="offset points", xytext=(5, -3), fontsize=8.5, color="#111827")
    ax.set_yticks(ypos)
    ax.set_yticklabels([])
    ax.set_ylim(-0.7, len(methods) - 0.3)
    ax.set_xlim(0, 165)
    ax.set_xlabel("average number of halting vehicles per step")
    ax.set_title("B. Queueing: PPO is about half the best cyclic plan", loc="left", pad=10)
    ax.grid(axis="x", color="#e5e7eb", linewidth=0.8)
    ax.set_axisbelow(True)

    fig.suptitle("Training demand (4x4c1c2c1c2, x1.0), 3600 s episodes, evaluation seeds 100-102",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", y=1.0)
    footnote(fig, "Lower is better in both panels.", y=0.0)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    path = os.path.join(OUT_DIR, "fig1_train_demand.png")
    fig.savefig(path)
    plt.close(fig)
    return path


# --------------------------------------------------------------------------------------
# Figure 2: other demand patterns
# --------------------------------------------------------------------------------------

def fig2_scenarios(table):
    scenarios = ["train_demand", "c1", "c2"]
    show = ["fixed-time", "cyclic-10s", "q-learning", "ppo300k-single", "ppo600k-multi"]
    fig, axes = plt.subplots(2, 3, figsize=(12.8, 7.6))

    for col, scenario in enumerate(scenarios):
        methods = [m for m in show if (scenario, m) in table]
        xpos = list(range(len(methods)))

        for row_index, (metric, ylabel) in enumerate((
                ("mean_queue_mean", "average halting vehicles"),
                ("final_backlogged_mean", "vehicles that never entered"))):
            ax = axes[row_index][col]
            for x, method in zip(xpos, methods):
                row = get(table, scenario, method)
                single = row["n_runs"] < 2
                ax.bar(x, row[metric], color=COLORS[method], hatch="//" if single else None,
                       edgecolor="white", linewidth=0.6,
                       yerr=row["mean_queue_std"] if (metric == "mean_queue_mean" and not single) else None,
                       error_kw={"ecolor": "#374151", "elinewidth": 1, "capsize": 2})
                if row[metric] > 0:
                    ax.annotate("%.0f" % row[metric], (x, row[metric]), textcoords="offset points",
                                xytext=(0, 3), ha="center", fontsize=8)
            if metric == "final_backlogged_mean" and all(get(table, scenario, m)[metric] == 0 for m in methods):
                ax.text(0.5, 0.55, "no vehicle was left outside the network\n(0 for every method)",
                        transform=ax.transAxes, ha="center", va="center", fontsize=9, color="#6b7280")
            ax.set_xticks(xpos)
            ax.set_xticklabels([SHORT[m] for m in methods], fontsize=8)
            ax.grid(axis="y", color="#e5e7eb", linewidth=0.8)
            ax.set_axisbelow(True)
            if col == 0:
                ax.set_ylabel(ylabel)
            if row_index == 0:
                ax.set_title(SCENARIO_LABEL[scenario], fontsize=10)
            else:
                # 0 to 45 and 0 to 2100 in the same row would flatten the small values,
                # so the bottom row is on a log-like scale with a linear region near zero.
                ax.set_yscale("symlog", linthresh=20)
                ax.set_yticks([0, 20, 100, 500, 2000])
                ax.set_yticklabels(["0", "20", "100", "500", "2000"])
                ax.set_ylim(0, 4000)
                ax.set_ylabel("") if col else None
                if col == 0:
                    ax.set_ylabel("vehicles that never entered\n(symlog scale)")

    handles = [Patch(facecolor=COLORS[m], label=LABELS[m]) for m in show]
    handles.append(Patch(facecolor="#9ca3af", hatch="//", edgecolor="white",
                         label="hatched: one run only, no sd"))
    fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 0.955))
    fig.suptitle("The same controllers on other demand patterns: where a short cycle stops working",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", y=1.0)
    footnote(fig, "The baselines and Q-learning have a single evaluation seed on 4x4c1 / 4x4c2 "
                  "(qlearning_agent GEN_SEED = 100).", y=0.0)
    fig.tight_layout(rect=(0, 0.03, 1, 0.9))
    path = os.path.join(OUT_DIR, "fig2_scenarios.png")
    fig.savefig(path)
    plt.close(fig)
    return path


# --------------------------------------------------------------------------------------
# Figure 3: rank matrix
# --------------------------------------------------------------------------------------

def fig3_rank_matrix(table):
    scenarios = ["train_demand", "c1", "c2"]
    methods = ["fixed-time", "cyclic-10s", "q-learning", "ppo300k-single", "ppo600k-multi"]
    metrics = [("mean_waiting_mean", "avg waiting", "lower"),
               ("mean_queue_mean", "avg halting", "lower"),
               ("throughput_mean", "arrived", "higher")]

    fig, ax = plt.subplots(figsize=(12.6, 5.0))
    n_cols = len(scenarios) * len(metrics)
    ax.set_xlim(0, n_cols)
    ax.set_ylim(0, len(methods))
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.set_yticks([i + 0.5 for i in range(len(methods))])
    ax.set_yticklabels([LABELS[m] for m in methods])
    for spine in ax.spines.values():
        spine.set_visible(False)

    col = 0
    for scenario in scenarios:
        present = [m for m in methods if (scenario, m) in table]
        start = col
        for metric, _label, better in metrics:
            values = {m: get(table, scenario, m)[metric] for m in present}
            order = sorted(values.values(), reverse=(better == "higher"))
            for i, method in enumerate(methods):
                if method not in values:
                    ax.add_patch(Rectangle((col, i), 1, 1, facecolor="#f3f4f6", edgecolor="white"))
                    ax.text(col + 0.5, i + 0.5, "not run", ha="center", va="center",
                            fontsize=7.5, color="#9ca3af")
                    continue
                rank = order.index(values[method]) + 1
                shade = {1: "#15803d", 2: "#4ade80", 3: "#fde68a", 4: "#fb923c", 5: "#dc2626"}[rank]
                ax.add_patch(Rectangle((col, i), 1, 1, facecolor=shade, edgecolor="white", linewidth=2))
                text_color = "white" if rank in (1, 5) else "#111827"
                ax.text(col + 0.5, i + 0.42, "%d" % rank, ha="center", va="center",
                        fontsize=13, fontweight="bold", color=text_color)
                ax.text(col + 0.5, i + 0.75, "%.2f" % values[method] if metric == "mean_waiting_mean"
                        else "%.0f" % values[method], ha="center", va="center",
                        fontsize=7.5, color=text_color)
                if get(table, scenario, method)["n_runs"] < 2:
                    ax.text(col + 0.92, i + 0.15, "*", ha="right", va="center", fontsize=10,
                            color=text_color)
            col += 1
        ax.text((start + col) / 2, -0.55, SCENARIO_LABEL[scenario].replace("\n", " "),
                ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    for index, (metric, label, better) in enumerate(metrics):
        ax.text(index * 3 + 0.5, len(methods) + 0.35, label, ha="center", va="top",
                fontsize=9, color="#374151")
        ax.text(index * 3 + 0.5, len(methods) + 0.62, "lower is better" if better == "lower" else "higher is better",
                ha="center", va="top", fontsize=7.5, color="#6b7280")

    fig.suptitle("Rank by each metric (1 = best). On the training demand the metrics mostly agree;\n"
                 "on 4x4c2 the controllers that left the most vehicles outside still post low waiting times.",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", y=1.02)
    footnote(fig, "* = a single run, so the cell is a number, not an estimate.", y=-0.02)
    fig.tight_layout(rect=(0, 0.02, 1, 0.93))
    path = os.path.join(OUT_DIR, "fig3_rank_matrix.png")
    fig.savefig(path)
    plt.close(fig)
    return path


# --------------------------------------------------------------------------------------
# Figure 4: per-seed differences behind the tests
# --------------------------------------------------------------------------------------

def fig4_paired_diffs():
    with open(LONG, newline="", encoding="utf-8") as handle:
        runs = list(csv.DictReader(handle))
    per_seed = {}
    for run in runs:
        if run["scenario"] != "train_demand":
            continue
        key = (int(run["eval_seed"]), run["method"])
        per_seed.setdefault(key, {"mean_waiting": [], "mean_queue": []})
        for metric in ("mean_waiting", "mean_queue"):
            per_seed[key][metric].append(float(run[metric]))

    def value(seed, method, metric):
        bucket = per_seed.get((seed, method), {}).get(metric, [])
        return sum(bucket) / len(bucket) if bucket else float("nan")

    contrasts = [
        ("q-learning", "ppo300k-single", "Q-learning  -  PPO 300k"),
        ("cyclic-10s", "ppo300k-single", "cyclic 10 s  -  PPO 300k"),
        ("q-learning", "cyclic-10s", "Q-learning  -  cyclic 10 s"),
    ]
    seeds = (100, 101, 102)
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.6))
    for ax, metric, xlabel in ((axes[0], "mean_waiting", "difference in average waiting time (s)"),
                               (axes[1], "mean_queue", "difference in average halting vehicles")):
        for row, (a, b, label) in enumerate(contrasts):
            diffs = [value(seed, a, metric) - value(seed, b, metric) for seed in seeds]
            ax.plot(diffs, [row] * len(diffs), "o", color="#9ca3af", markersize=7, zorder=2)
            avg = sum(diffs) / len(diffs)
            sd = (sum((d - avg) ** 2 for d in diffs) / (len(diffs) - 1)) ** 0.5
            half = 4.303 * sd / (len(diffs) ** 0.5)   # t(0.975, df=2) = 4.303
            ax.plot([avg - half, avg + half], [row, row], color="#111827", linewidth=2.2, zorder=3)
            ax.plot([avg], [row], "D", color="#111827", markersize=7, zorder=4)
            ax.annotate("%+.3f  [%+.3f, %+.3f]" % (avg, avg - half, avg + half),
                        (avg, row), textcoords="offset points", xytext=(0, 15),
                        ha="center", fontsize=8, color="#111827")
        ax.axvline(0, color="#b91c1c", linewidth=1.2, linestyle="--")
        ax.set_yticks(range(len(contrasts)))
        ax.set_yticklabels([c[2] for c in contrasts])
        ax.set_ylim(-0.6, len(contrasts) + 0.1)
        ax.margins(x=0.22)
        ax.set_xlabel(xlabel)
        ax.grid(axis="x", color="#e5e7eb", linewidth=0.8)
        ax.set_axisbelow(True)
    axes[0].set_title("Left of the red line = the first method is better", loc="left")
    axes[1].set_title("Same three seeds, second metric", loc="left")
    fig.suptitle("Per-seed differences on the training demand (grey dots = seeds 100, 101, 102; "
                 "diamond = mean, bar = 95% CI)", x=0.01, ha="left", fontsize=12.5,
                 fontweight="bold", y=1.0)
    footnote(fig, "Brackets are the 95% confidence interval of the mean difference. Three pairs give a "
                  "t interval with 2 degrees of freedom: wide, which is why small differences cannot be "
                  "settled with this data.", y=0.0)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    path = os.path.join(OUT_DIR, "fig4_paired_diffs.png")
    fig.savefig(path)
    plt.close(fig)
    return path


# --------------------------------------------------------------------------------------
# Figure 5: demand level
# --------------------------------------------------------------------------------------

def fig5_demand_scale(table):
    families = ["ppo300k-single", "ppo600k-single", "ppo600k-multi"]
    scales = [("train_x0.8", 0.8), ("train_demand", 1.0), ("train_x1.2", 1.2)]
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.8))
    for ax, metric, ylabel in ((axes[0], "mean_queue_mean", "average halting vehicles"),
                               (axes[1], "final_backlogged_mean", "vehicles that never entered")):
        for family_index, family in enumerate(families):
            xs, ys = [], []
            for scenario, scale in scales:
                row = get(table, scenario, family)
                if row is None:
                    continue
                xs.append(scale)
                ys.append(row[metric])
            if not xs:
                continue
            ax.plot(xs, ys, "-o", color=COLORS[family], linewidth=2, markersize=8, label=LABELS[family])
            offsets = {0: (-10, -10, "right"), 1: (0, 11, "center"), 2: (10, -10, "left")}
            dx, dy, ha = offsets[family_index]
            for x, y in zip(xs, ys):
                ax.annotate("%.0f" % y, (x, y), textcoords="offset points", xytext=(dx, dy),
                            ha=ha, fontsize=8, color=COLORS[family])
        ax.set_xticks([0.8, 1.0, 1.2])
        ax.set_xlim(0.74, 1.26)
        ax.set_xlabel("traffic level (SUMO --scale)")
        ax.set_ylabel(ylabel)
        ax.grid(color="#e5e7eb", linewidth=0.8)
        ax.set_axisbelow(True)
    axes[0].legend(frameon=False, fontsize=8.5, loc="upper left")
    axes[0].set_title("The grid saturates between x1.0 and x1.2", loc="left")
    axes[1].set_title("At x1.2 the single-demand models leave vehicles outside", loc="left")
    fig.suptitle("PPO under a demand shift: the only runs that exist off the training demand level",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", y=1.0)
    footnote(fig, "No fixed-time, cyclic or Q-learning run exists at x0.8 / x1.2, so this figure ranks "
                  "PPO variants only; it is not a comparison between methods.", y=0.0)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    path = os.path.join(OUT_DIR, "fig5_demand_scale.png")
    fig.savefig(path)
    plt.close(fig)
    return path


def main():
    table = read_table()
    for maker in (fig1_train_demand, fig2_scenarios, fig3_rank_matrix, fig5_demand_scale):
        print("wrote", maker(table))
    print("wrote", fig4_paired_diffs())


if __name__ == "__main__":
    main()
