"""Reproduce documentation charts from the existing saved training report.

This script reads report metadata only. It does not train models or evaluate rows.
Run from any directory with the project virtual environment's Python.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "documentation" / "assets"
REPORT = json.loads((ROOT / "training_report.json").read_text(encoding="utf-8"))

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9.5,
        "svg.fonttype": "none",
        "savefig.facecolor": "white",
    }
)

GREEN = "#235B4E"
SLATE = "#6F7F86"
INK = "#172D35"
LIGHT = "#EDF3F1"


def save(figure, name):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "svg"):
        figure.savefig(OUTPUT / f"{name}.{extension}", dpi=320)
    plt.close(figure)


def comparison():
    rows = sorted(REPORT["candidates"], key=lambda row: row["cv_rmse"])
    labels = [row["model"].replace("Histogram Gradient Boosting", "Histogram Gradient\nBoosting") for row in rows]
    values = [row["cv_rmse"] for row in rows]
    deviations = [row["cv_rmse_std"] for row in rows]
    fig, ax = plt.subplots(figsize=(5.7, 3.65))
    fig.subplots_adjust(left=0.30, right=0.97, top=0.81, bottom=0.22)
    ax.barh(
        range(len(rows)), values, xerr=deviations,
        color=[GREEN] + [SLATE] * (len(rows) - 1), height=0.57,
        error_kw={"ecolor": INK, "elinewidth": 0.9, "capsize": 2.5, "capthick": 0.9},
    )
    ax.set_yticks(range(len(rows)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 0.26)
    ax.set_xticks([0, 0.05, 0.10, 0.15, 0.20, 0.25])
    ax.set_xlabel("RMSE (Burn Rate score units)")
    ax.set_axisbelow(True)
    ax.grid(axis="x", linewidth=0.5, color="#D6DEDC")
    ax.tick_params(axis="y", length=0, pad=6)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#8D9D98")
    for index, (value, sd) in enumerate(zip(values, deviations)):
        ax.text(value + sd + 0.005, index, f"{value:.4f}", ha="left", va="center", color=INK, fontsize=9.5)
    fig.text(0.03, 0.95, "Model comparison: five-fold grouped validation", fontsize=12, fontweight="bold", color=INK)
    fig.text(0.03, 0.895, "Lower mean RMSE is better; error bars show ±1 sample SD across folds.", fontsize=9.3, color=INK)
    fig.text(0.03, 0.075, "Source: saved training report, release 20260916T150447407352Z.", fontsize=8.3, color=INK)
    fig.text(0.03, 0.035, "Reported training results; models were not retrained for this figure.", fontsize=8.3, color=INK)
    save(fig, "model_comparison")


def data_flow():
    fig, ax = plt.subplots(figsize=(5.7, 4.25))
    fig.subplots_adjust(left=0.025, right=0.975, top=0.85, bottom=0.18)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def box(x, y, width, height, lines, *, facecolor=LIGHT, edgecolor=GREEN):
        ax.add_patch(FancyBboxPatch(
            (x-width/2, y-height/2), width, height,
            boxstyle="round,pad=0.007,rounding_size=0.015",
            linewidth=1, edgecolor=edgecolor, facecolor=facecolor,
        ))
        ax.text(x, y, lines, ha="center", va="center", fontsize=10, linespacing=1.5, color=INK)

    def arrow(start, end):
        ax.annotate("", xy=end, xytext=start, arrowprops={"arrowstyle": "-|>", "color": SLATE, "lw": 1.2})

    box(0.50, 0.88, 0.52, 0.19, f"Raw employee dataset\n{REPORT['raw_rows']:,} rows; 9 columns")
    arrow((0.50, 0.78), (0.50, 0.61))
    ax.text(0.545, 0.695, f"Exclude {REPORT['unlabeled_rows_excluded']:,} rows\nwith missing Burn Rate", fontsize=9.2, color=INK, va="center")
    box(0.50, 0.50, 0.52, 0.20, f"Labeled rows retained\n{REPORT['labeled_rows']:,} rows")
    arrow((0.40, 0.39), (0.25, 0.24))
    arrow((0.60, 0.39), (0.75, 0.24))
    box(0.25, 0.125, 0.44, 0.22, f"Training partition: {REPORT['train_rows']:,} rows\nFive-fold grouped CV", facecolor="#E4F0E9")
    box(0.75, 0.125, 0.44, 0.22, f"Held-out test: {REPORT['test_rows']:,} rows\nSelected model evaluation", facecolor="#F1F4F6", edgecolor=SLATE)
    fig.text(0.03, 0.955, "Dataset preparation and evaluation partitions", fontsize=12, fontweight="bold", color=INK)
    fig.text(0.03, 0.902, "80/20 split by identical raw predictor groups; random seed 42.", fontsize=9.4, color=INK)
    fig.text(0.03, 0.103, "Missing input values are imputed within each training fold.", fontsize=9.1, color=INK)
    fig.text(0.03, 0.065, "The 80/20 ratio applies to groups, so row counts are not exactly 80/20.", fontsize=9.1, color=INK)
    fig.text(0.03, 0.022, "Source: saved training report; no retraining was performed for this figure.", fontsize=8.5, color=INK)
    save(fig, "dataset_flow")


if __name__ == "__main__":
    comparison()
    data_flow()
    print("Created model_comparison and dataset_flow in PNG and SVG formats.")
