"""Rebuild Fable's GH200 boundary diagnostic. The checks need only standard Python."""
import argparse
import csv
import hashlib
import io
from decimal import Decimal as D
from pathlib import Path
import re
from statistics import median

HERE = Path(__file__).resolve().parent
PINS = {
    8: (54, "edeee7b2655debeaf54a3616e3b9908967508e1684560a874d0b62d3463ef5a7"),
    16: (73, "fc77f54ad925490b06eb53488d850296b28681a5333d9098add075ce35c22d2e"),
}
PHASES = ("trunk", "diffusion", "confidence", "total")


def require(condition, why):
    if not condition:
        raise ValueError(why)


def read(bits):
    source = HERE / f"cost-{bits}bit-dense.csv"
    count, digest = PINS[bits]
    raw = source.read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(raw).hexdigest() == digest, f"Unexpected {bits}-bit source")
    by_length = {}
    for r in csv.DictReader(io.StringIO(raw.decode())):
        n = int(r["tokens"])
        require(r["mode"] == f"{bits}bit_dense" and n > 0 and n not in by_length, f"Unexpected {bits}b {n}")
        require(r["rc"] == r["warnings"] == r["redo"] == "0", f"Check failed run {bits}b {n}")
        require(0 < int(r["peak_MiB"]) <= 97871, f"Memory sample at {n}")
        require(re.fullmatch("[0-9a-f]{8}", r["md5_fold2_pdb"]), f"Digest at {n}")
        times = {}
        for call in (2, 3):
            for stage in PHASES:
                value = D(r[f"fold{call}_{stage}_ms"])
                require(value.is_finite() and value > 0, f"Invalid time at {n}")
                times[call, stage] = value
        for stage in PHASES:
            times[0, stage] = (times[2, stage] + times[3, stage]) / 2
        by_length[n] = times
    require(len(by_length) == count, "Missing lengths")
    return by_length


def change(lo, hi):
    return (hi / lo - 1) * 100


def compare():
    runs = {b: read(b) for b in PINS}
    starts = {b: {n for n in lengths if n + 1 in lengths} for b, lengths in runs.items()}
    common = set.intersection(*starts.values())
    require(len(common) == 20, "Wrong count of shared adjacent pairs")
    result, summary = [], []
    for b, by_length in runs.items():
        for n in sorted(starts[b]):
            before, after = by_length[n], by_length[n + 1]
            r = dict(precision_bits=b, tokens_before=n, tokens_after=n+1, paired_bits=int(n in common),
                     crosses_64=int(n % 64 == 0), crosses_128=int(n % 128 == 0))
            for stage in PHASES:
                lo, hi = before[0, stage], after[0, stage]
                r[stage+"_before_ms"] = f"{lo:.2f}"
                r[stage+"_after_ms"] = f"{hi:.2f}"
                r[stage+"_delta_ms"] = f"{hi-lo:.2f}"
                r[stage+"_change_pct"] = f"{change(lo, hi):.5f}"
            for j in (2, 3):
                r[f"call{j}_change_pct"] = f"{change(before[j, 'total'], after[j, 'total']):.5f}"
            result.append(r)
        for scope, group in (("common", common), ("all", starts[b])):
            for boundary in (True, False):
                ns = sorted(n for n in group if (n % 64 == 0) == boundary)
                r = dict(scope=scope, precision_bits=b, crosses_64=int(boundary), pair_count=len(ns))
                for call, stage in ((0, "total"), (2, "total"), (3, "total"), (0, "trunk"), (0, "diffusion")):
                    key = f"call{call}" if call else stage
                    diff = [change(by_length[n][call,stage], by_length[n+1][call,stage]) for n in ns]
                    r[key+"_median_pct"] = f"{median(diff):.5f}"
                summary.append(r)
    return result, summary


def write(name, data, check):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, list(data[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    if check:
        require((HERE / name).read_text() == buf.getvalue(), f"Stale {name}")
    else:
        (HERE / name).write_text(buf.getvalue())


def render(rows, medians):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import FuncFormatter

    ink, sub, grid = "#102D43", "#456176", "#DFE8EC"
    palette = {8: "#007665", 16: "#6537BD"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.unicode_minus": False})
    fig = plt.figure(figsize=(15.2, 6.8), facecolor="white")

    def label(x, y, text, size=12, color=sub, bold=False, align="left"):
        fig.text(x, y, text, fontsize=size, color=color, va="center", ha=align,
                 weight="bold" if bold else "normal")

    label(.045, .919, "How much does one more token cost?", 24, ink, True)
    label(.046, .847, "OpenBind-0   ·   GH200   ·   Dense attention   ·   Change in warm time from n to n + 1", 13)
    for bits, x in ((8, .793), (16, .881)):
        fig.add_artist(Line2D([x, x+.016], [.918]*2, lw=8, transform=fig.transFigure,
                              color=palette[bits], solid_capstyle="butt"))
        label(x+.023, .918, f"{bits}-bit", 13, palette[bits], True)
    shared = {(r["precision_bits"], r["tokens_before"]): float(r["total_change_pct"])
              for r in rows if r["paired_bits"]}
    stats = {(r["precision_bits"], r["crosses_64"]): float(r["total_median_pct"])
             for r in medians if r["scope"] == "common"}
    for crossing, left, width, heading in ((1, .077, .540, "One past a multiple of 64"),
                                           (0, .669, .292, "Other adjacent pairs")):
        ns = sorted(n for b, n in shared if b == 8 and int(n % 64 == 0) == crossing)
        ax = fig.add_axes([left, .236, width, .427])
        label(left, .751, heading, 16, ink, True)
        ax.set_xlim(-.6, len(ns)-.4)
        ax.set_ylim(-2, 23)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=grid, lw=.95)
        ax.set_yticks(range(0, 21, 5))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:g}%"))
        ax.set_xticks(range(len(ns)), [str(n) for n in ns])
        ax.tick_params(axis="y", colors=sub, labelsize=11, length=0, pad=7)
        ax.tick_params(axis="x", colors=sub, labelsize=10.5, length=0, pad=8)
        ax.axhline(0, color="#8298A4", lw=1)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for b, d in ((8, -.18), (16, .18)):
            ax.bar([i+d for i in range(len(ns))], [shared[b,n] for n in ns],
                   color=palette[b], width=.321, zorder=3)
        label(left, .119, "Median", 12.5, ink, True)
        for b, offset in ((8, .077), (16, .175)):
            label(left+offset, .119, f"{b}-bit  {stats[b,crossing]:+.1f}%", 12.5, palette[b], True)
    label(.49, .045, "Labels give the starting length n. All 20 pairs measured in both precisions. Higher bars mean a longer wait.",
          11.5, align="center")
    fig.savefig(HERE / "one-more-token.png", dpi=155, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the source and tables without rendering")
    args = parser.parse_args()
    changes, medians = compare()
    write("pairs.csv", changes, args.check)
    write("medians.csv", medians, args.check)
    print(f"Verified {len(changes)} adjacent comparisons across both sweeps.")
    if not args.check:
        render(changes, medians)
