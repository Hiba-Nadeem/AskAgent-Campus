"""Part D bar chart from eval/results/summary.csv -> docs/results_bar.png

    python eval/plot_results.py

Two panels, because the measures have different scales (one axis per chart):
  left:  LLM-judge scores, 1 to 5
  right: rates, 0 to 100 %
V1 has no retrieval and no sources, so its recall and faithfulness bars are absent (marked n/a).
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "eval" / "results" / "summary.csv"
OUT = ROOT / "docs" / "results_bar.png"

# categorical slots 1-3 of the reference palette (validated all-pairs for colour-blind readers)
COLORS = {"V1": "#257de0", "V2": "#f47230", "V3": "#00b894"}
LABELS = {"V1": "V1 LLM alone", "V2": "V2 AskAgent", "V3": "V3 AskAgent + CRAG"}
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"

PANELS = [
    ("LLM-judge score (1 to 5)", 5, [("correctness", "Correctness"), ("faithfulness", "Faithfulness")], 1),
    ("Rate (%)", 100, [("recall@k", "Recall@k"), ("context_recall", "Context recall"),
                       ("tool_accuracy", "Tool accuracy"), ("refusal_accuracy", "Refusal accuracy")], 100),
]


def main():
    with SUMMARY.open(encoding="utf-8") as f:
        rows = {r["version"]: r for r in csv.DictReader(f)}
    versions = [v for v in ("V1", "V2", "V3") if v in rows]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": TEXT,
                         "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [2, 4]})
    width = 0.26
    for ax, (title, top, metrics, scale) in zip(axes, PANELS):
        for i, v in enumerate(versions):
            for j, (key, _) in enumerate(metrics):
                x = j + (i - (len(versions) - 1) / 2) * width
                raw = rows[v].get(key, "")
                if raw in ("", "None"):
                    ax.text(x, top * 0.02, "n/a", ha="center", va="bottom", fontsize=7, color=MUTED)
                    continue
                val = float(raw) * scale
                # 2px surface-coloured edge keeps adjacent bars visually separate
                ax.bar(x, val, width, color=COLORS[v], edgecolor="white", linewidth=1.5, zorder=3)
                ax.text(x, val + top * 0.015, f"{val:.2f}" if scale == 1 else f"{val:.0f}",
                        ha="center", va="bottom", fontsize=7, color=TEXT)
        ax.set_xticks(range(len(metrics)), [m[1] for m in metrics])
        ax.set_ylim(0, top * 1.1)
        ax.set_title(title, loc="left", fontsize=10, color=TEXT)
        ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(length=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLORS[v]) for v in versions]
    fig.legend(handles, [LABELS[v] for v in versions], loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    OUT.parent.mkdir(exist_ok=True)
    fig.savefig(OUT, dpi=200, facecolor="white")
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
