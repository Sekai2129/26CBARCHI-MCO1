#!/usr/bin/env python3
"""Generate the charts used in the presentation from results/summary.csv."""

import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS = os.path.join(os.path.dirname(__file__), "..", "results")
OUT = os.path.abspath(RESULTS)

COLORS = {
    "asm": "#1b4f72",
    "c": "#d35400",
    "py": "#7d3c98",
    "gray": "#7f8c8d",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
})


def read_summary():
    with open(os.path.join(OUT, "summary.csv")) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for key in r:
            if key not in ("match",):
                r[key] = float(r[key]) if "." in r[key] else int(r[key])
    rows.sort(key=lambda r: r["n"])
    return rows


def chart_time(rows):
    fig, ax = plt.subplots(figsize=(10, 4.0), dpi=220)

    xs = [r["n"] for r in rows]
    series = [
        ("Assembly (branchless)", "asm_ms", COLORS["asm"], "o", "ASM"),
        ("C (-O2)", "c_ms", COLORS["c"], "s", "C"),
        ("Python 3 (CPython)", "python_ms", COLORS["py"], "^", "Python"),
    ]

    offsets = {"asm_ms": -14, "c_ms": 10, "python_ms": 12}

    for label, key, color, marker, short in series:
        ys = [r[key] for r in rows]
        ax.plot(xs, ys, marker=marker, color=color, linewidth=2.2,
                markersize=7, label=label)
        for x, y in zip(xs, ys):
            ax.annotate(f"{y:,.0f}" if y >= 10 else f"{y:.2f}",
                        (x, y), textcoords="offset points",
                        xytext=(0, offsets[key]), ha="center",
                        fontsize=8.5, color=color)

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(xs)
    ax.set_xticklabels(["1 million", "10 million", "100 million"])
    ax.minorticks_off()
    ax.set_xlabel("Array length n (elements)")
    ax.set_ylabel("Execution time (ms, log scale)")
    ax.set_title("Execution time grows linearly with n for all three implementations")
    ax.grid(True, which="major", axis="both", alpha=0.25)
    ax.grid(True, which="minor", axis="y", alpha=0.12)
    ax.legend(frameon=False, loc="upper left")
    ax.set_ylim(0.22, 9000)

    fig.tight_layout()
    path = os.path.join(OUT, "chart_time.png")
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path)


def chart_relative(rows):
    r = rows[-1]
    fig, ax = plt.subplots(figsize=(9.2, 3.2), dpi=220)

    names = ["Assembly\n(branchless)", "C\n(-O2)", "Python 3\n(CPython)"]
    rel = [1.0, r["c_over_asm"], r["python_over_asm"]]
    absolute = [r["asm_ms"], r["c_ms"], r["python_ms"]]
    colors = [COLORS["asm"], COLORS["c"], COLORS["py"]]
    ypos = [2, 1, 0]

    bars = ax.barh(ypos, rel, color=colors, height=0.55)
    ax.set_yticks(ypos)
    ax.set_yticklabels(names)
    ax.set_xscale("log")
    ax.set_xlim(0.8, 120)
    ax.set_xlabel("Execution time relative to assembly (log scale)")
    ax.set_title("Relative cost at 100,000,000 elements (lower is better)")
    ax.grid(True, axis="x", which="major", alpha=0.2)

    for bar, ratio, ms in zip(bars, rel, absolute):
        tx = ratio * 1.12
        ax.text(tx, bar.get_y() + bar.get_height() / 2,
                f"{ratio:.2f}×   ({ms:,.1f} ms)",
                va="center", fontsize=10.5, fontweight="bold",
                color="#2c3e50")

    ax.set_xlim(0.8, 150)
    fig.tight_layout()
    path = os.path.join(OUT, "chart_relative.png")
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path)


def chart_branchless():
    # Means of three independent 7-run measurements of
    # tests/branchless_bench at 100M.
    labels = ["C\nbranchy\n(submitted)",
              "C\nbranchless\nrewrite",
              "Assembly\nbranchless"]
    values = [136.774, 50.621, 48.824]
    colors = [COLORS["gray"], COLORS["c"], COLORS["asm"]]

    fig, ax = plt.subplots(figsize=(9.2, 3.6), dpi=220)
    bars = ax.bar(range(3), values, color=colors, width=0.55)
    ax.set_xticks(range(3))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Execution time (ms)")
    ax.set_title("Removing the data-dependent branch recovers most of the gap (100M)")
    ax.grid(True, axis="y", alpha=0.2)
    ax.set_ylim(0, 180)

    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 4,
                f"{v:.1f} ms", ha="center", fontsize=11, fontweight="bold")

    ax.annotate("", xy=(0.88, 160), xytext=(0.12, 160),
                arrowprops=dict(arrowstyle="->", color="#2c3e50", lw=1.4))
    ax.text(0.50, 165, "2.7× faster", fontsize=11, fontweight="bold",
            color="#2c3e50", ha="center")
    ax.text(2, 65, "3.6% faster\nthan C", fontsize=9.5,
            color="#2c3e50", ha="center")

    fig.tight_layout()
    path = os.path.join(OUT, "chart_branchless.png")
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path)


if __name__ == "__main__":
    rows = read_summary()
    chart_time(rows)
    chart_relative(rows)
    chart_branchless()
