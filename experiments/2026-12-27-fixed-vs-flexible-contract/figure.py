"""Draw the mean premium per signing year as the cover image for an article about EN-001.

Run from the repository root:
    python experiments/2026-12-27-fixed-vs-flexible-contract/figure.py
Reads results.json and writes research/article-images/en-001-results.png. The text is in Swedish,
because articles on Debatt-AI are written in Swedish.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

plt.rcParams["font.family"] = "DejaVu Sans"  # ships with matplotlib, so the image is the same everywhere

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parents[1] / "research" / "article-images" / "en-001-results.png"
DEARER, CHEAPER, INK, MUTED, GRID = "#dc3c3d", "#2a78d6", "#1a1a1a", "#5c5c5c", "#e6e6e6"


def bars(results):
    """Return (year, premium) for every year from the first to the last; None where a year is left out."""
    by_year = {int(year): value for year, value in results["mean_by_signing_year"].items()}
    return [(year, by_year.get(year)) for year in range(min(by_year), max(by_year) + 1)]


def swedish(value):
    return f"{value:+.1f}".replace(".", ",").replace("-", "−")


def draw(results):
    rows = bars(results)
    figure, axes = plt.subplots(figsize=(12.6, 6.75), dpi=150, facecolor="white")
    figure.subplots_adjust(left=0.075, right=0.965, top=0.70, bottom=0.215)
    for year, value in rows:
        if value is None:
            axes.text(year, 4, "utelämnat", ha="center", va="bottom", rotation=90, color=MUTED, fontsize=10)
            continue
        axes.bar(year, value, width=0.62, color=DEARER if value > 0 else CHEAPER, zorder=2)
        axes.annotate(swedish(value), (year, value), xytext=(0, 5 if value > 0 else -5), color=INK,
                      textcoords="offset points", ha="center", va="bottom" if value > 0 else "top", fontsize=12,
                      bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    axes.axhline(0, color=MUTED, linewidth=1, zorder=3)
    axes.set_ylim(-48, 130)
    axes.set_yticks([-40, 0, 40, 80, 120], ["−40", "0", "40", "80", "120"])
    partial = {rows[0][0], rows[-1][0]}
    axes.set_xticks([year for year, _ in rows], [f"{year}{'*' if year in partial else ''}" for year, _ in rows])
    axes.tick_params(length=0, labelsize=12, labelcolor=MUTED)
    axes.grid(axis="y", color=GRID, linewidth=1, zorder=0)
    axes.set_axisbelow(True)
    axes.spines[:].set_visible(False)

    figure.text(0.04, 0.925, "EN-001  |  OPEN ENERGY SYSTEM LAB", color=MUTED, fontsize=12, weight="bold")
    figure.text(0.04, 0.85, "Fast elpris lönade sig bara vissa år", color=INK, fontsize=23,
                weight="bold")
    figure.text(0.04, 0.795, "Ettårigt fast pris minus snittet av rörligt pris de följande tolv månaderna, "
                "öre/kWh, per teckningsår", color=INK, fontsize=12)
    figure.legend(handles=[Patch(color=DEARER, label="Fast blev dyrare"),
                           Patch(color=CHEAPER, label="Fast blev billigare")],
                  loc="upper left", bbox_to_anchor=(0.033, 0.775), ncols=2, frameon=False, fontsize=12,
                  labelcolor=INK, handlelength=1, handleheight=1)
    figure.text(0.04, 0.105, "Modellerad jämförelse av genomsnittliga erbjudanden till nya kunder, SE1–SE4, "
                "utan elskatt och moms. Inte vad hushåll faktiskt betalade.", color=MUTED, fontsize=10)
    figure.text(0.04, 0.065, "2020 är utelämnat eftersom det rörliga priset för januari 2021 saknas.  "
                "* 2013 från april, 2025 till november.", color=MUTED, fontsize=10)
    figure.text(0.04, 0.025, "Källa: SCB, tabell TAB3819, hämtad 2026-12-27. Egna beräkningar.", color=MUTED,
                fontsize=10)
    return figure


def main():
    results = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    draw(results).savefig(OUTPUT)


if __name__ == "__main__":
    main()
