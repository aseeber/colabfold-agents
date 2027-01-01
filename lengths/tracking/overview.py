"""Check timings at 21 lengths and render the transfer comparison."""

import argparse
import csv
import math
from pathlib import Path
from statistics import geometric_mean

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "c378" / "comparison.csv"
RELEASE = "C378"
BITS = (8, 16)
PANELS = ("standard", "random", "holdout")
CENTERS = range(200, 1401, 200)
INK, SUB, GRID = "#102D43", "#456176", "#DFE8EC"
COLORS = {8: "#007665", 16: "#6537BD"}
BANDS = (("200–499", 200, 499), ("500–1,400", 500, 1400), ("All lengths", 200, 1400))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def points(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    data, jobs, stock = {}, {}, {}
    for r in rows:
        bits, center, n = map(int, (r["precision_bits"], r["center"], r["tokens"]))
        panel = r["panel"]
        key = bits, panel, center
        check(key not in data, f"Repeated measurement {key}")
        check(bits in BITS and center in CENTERS and panel in PANELS, f"Unexpected panel {key}")
        check(200 <= n <= 1400 and -100 <= n - center < 100, f"Outside band {key}")
        check((panel == "standard") == (n == center), f"Unexpected benchmark size {key}")
        check(jobs.setdefault((panel, center), n) == n, f"Unpaired lengths at {key}")
        base, time = float(r["stock_ms"]), float(r["warm_ms"])
        check(math.isfinite(base) and math.isfinite(time) and min(base, time) > 0, f"Bad time {key}")
        check(stock.setdefault(n, base) == base, f"Different stock runs for {n}")
        check(abs(base / time - float(r["speedup"])) <= 1e-8, f"Wrong speedup {key}")
        data[key] = n, base / time
    check(len(data) == 42 and len(stock) == 21, "Need 21 distinct lengths in both precisions")
    return data


def summarize(data):
    summary = {}
    for bits in BITS:
        for label, low, high in BANDS:
            seen, other = [], []
            for (k, panel, center), (n, ratio) in data.items():
                if k == bits and low <= n <= high:
                    (seen if panel == "standard" else other).append(ratio)
            check(len(other) == 2 * len(seen), "Each band needs both draws")
            a, b = geometric_mean(seen), geometric_mean(other)
            summary[bits, label] = a, b, 100 * (b / a - 1)
    return summary


def render(data, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.unicode_minus": False})
    fig = plt.figure(figsize=(13.6, 7.05), facecolor="white")

    def label(x, y, s, size=12, color=SUB, bold=False, align="left"):
        fig.text(x, y, s, va="center", ha=align, color=color, fontsize=size,
                 weight="bold" if bold else "normal")

    label(.045, .931, "OpenBind-0 speedup by input length", 23, INK, True)
    label(.045, .863, f"H100 SXM   ·   {RELEASE}   ·   Dense attention   ·   Relative to Dec 8 stock at each length", 12)
    for x, text, face, edge in [(.684, "Benchmark", "white", SUB), (.835, "Other lengths", INK, INK)]:
        fig.add_artist(Line2D([x], [.931], transform=fig.transFigure, marker="o",
                              markersize=9, markerfacecolor=face, markeredgecolor=edge, markeredgewidth=1.6))
        label(x+.015, .931, text, 12, INK)

    for i, bits in enumerate(BITS):
        color, left = COLORS[bits], .045 + .485 * i
        label(left, .775, f"{bits}-bit", 17, color, True)
        ax = fig.add_axes([left + .047, .408, .375, .308])
        series = sorted((n, y, p == "standard") for (b, p, _), (n, y) in data.items() if b == bits)
        ax.axvspan(175, 500, color=color, alpha=.055, linewidth=0)
        ax.set_axisbelow(True)
        ax.grid(axis="y", linewidth=.9, color=GRID)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.tick_params(length=0, pad=8, labelsize=11, colors=SUB)
        for official in (True, False):
            x, y = zip(*[(n, y) for n, y, std in series if std == official])
            if official:
                ax.plot(x, y, color="#B9C9D2", linewidth=1.6, marker="o", markersize=9,
                        markerfacecolor="white", markeredgewidth=1.55, markeredgecolor="#6B8595")
            else:
                ax.scatter(x, y, color=color, s=60, edgecolors="white", linewidths=1, zorder=4)
        ax.set_xlim(165, 1430)
        ax.margins(y=.085)
        ax.set_xticks(list(CENTERS), labels=[f"{n:,}" for n in CENTERS])
        ax.set_xlabel("Tokens", labelpad=8, fontsize=11, color=SUB)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 4, 5, 10]))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:g}×"))
        for x, name in [(0, "Tokens"), (.206, "Benchmark"), (.332, "Other lengths"), (.425, "Gap")]:
            label(left+x, .267, name, 11, align="right" if x else "left")
        for j, (band, _, _) in enumerate(BANDS):
            a, b, gap = summary[bits, band]
            y = .204 - .065*j
            if j == 2:
                fig.add_artist(Line2D([left, left+.425], [y+.033]*2, transform=fig.transFigure,
                                      color=GRID, linewidth=1.3))
            label(left, y, band, 12, INK, j == 2)
            label(left+.206, y, f"{a:.3f}×", 12, INK, j == 2, "right")
            label(left+.332, y, f"{b:.3f}×", 12, color, True, "right")
            label(left+.425, y, f"{gap:+.1f}%".replace("-", "−"), 12, INK, j == 2, "right")
    fig.savefig(HERE / "ob0-transfer.png", dpi=155, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate and summarize using only standard Python")
    args = parser.parse_args()
    measurements = points(SOURCE)
    report = summarize(measurements)
    for (bits, label), (a, b, gap) in report.items():
        print(f"{bits:2} bit  {label:12}  benchmark {a:.5f}  other {b:.5f}  gap {gap:+.3f}%")
    if not args.check:
        render(measurements, report)
