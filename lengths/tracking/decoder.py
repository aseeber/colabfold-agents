"""Plot the observed OpenBind-0 decoder checks. No GPU is needed."""

import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = {
    "8bit_dense": "8-bit dense",
    "16bit_dense": "16-bit dense",
    "8bit_spatt": "8-bit sparse",
    "default": "Default",
    "exact": "Exact",
}


def load():
    with (HERE / "decoder-c410.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    lengths = sorted({int(row["tokens"]) for row in rows})
    cells = {(row["mode"], int(row["tokens"])): row for row in rows}
    expected = {(mode, n) for mode in NAMES for n in lengths}
    if len(lengths) != 21 or len(rows) != len(cells) or cells.keys() != expected:
        raise ValueError("Expected the same 21 distinct lengths in all five settings")
    for r in rows:
        if r["c407"] not in ("FAIL", "ok") or r["c407_orbit_dec_0"] != "ok" or r["c409_plus_fix"] != "ok":
            raise ValueError(f"Unexpected outcome at {r['mode']} and {r['tokens']} tokens")
        if len(r["md5_c409_plus_fix"]) != 6 or r["md5_c407_orbit_dec_0"] != r["md5_c409_plus_fix"]:
            raise ValueError("The reported ATOM digest prefixes differ")
    return lengths, cells


def render(lengths, cells):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, sub, red, green = "#102D43", "#456176", "#BF452A", "#007665"
    fig = plt.figure(figsize=(14.4, 4.35), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def text(x, y, s, pt, color=ink, bold=False, align="left"):
        ax.text(x, y, s, fontsize=pt, color=color, ha=align, va="center",
                weight="bold" if bold else "normal")

    def dot(x, y, ok):
        ax.scatter(x, y, s=65 if ok else 95, c=green if ok else red,
                   marker="o" if ok else "x", linewidths=0 if ok else 2.6)

    text(.037, .889, "The decoder failure between benchmark lengths", 22, bold=True)
    text(.037, .778, "OpenBind-0   ·   GH200   ·   21 short checks per setting   ·   Each column is one token count", 12, sub)
    dot(.765, .885, True)
    text(.778, .885, "Completed", 12)
    dot(.883, .885, False)
    text(.896, .885, "Exited", 12)
    x = [.18 + i*.031 for i in range(len(lengths))]
    for px, n in zip(x, lengths):
        text(px, .644, f"{n}", 10.5, sub, align="center")
    text(.037, .644, "C407 by length", 12, sub, True)
    text(.869, .644, "Before", 11.5, sub, True, "center")
    text(.951, .644, "Patched", 11.5, sub, True, "center")
    for j, mode in enumerate(NAMES):
        y = .537 - j*.103
        ax.axhline(y+.052, xmin=.037, xmax=.978, color="#DFE8EC", lw=1)
        text(.037, y, NAMES[mode], 12.5, bold=True)
        result = [cells[mode, n]["c407"] == "ok" for n in lengths]
        for px, ok in zip(x, result):
            dot(px, y, ok)
        text(.869, y, f"{sum(result)} / 21", 12.5, ink, False, "center")
        good = sum(cells[mode, n]["c409_plus_fix"] == "ok" for n in lengths)
        text(.951, y, f"{good} / 21", 12.5, green, True, "center")
    fig.savefig(HERE / "decoder-coverage.png", dpi=155, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the table using only standard Python")
    args = parser.parse_args()
    lengths, cells = load()
    for k in ("c407", "c407_orbit_dec_0", "c409_plus_fix"):
        print(k, sum(r[k] == "ok" for r in cells.values()), "of", len(cells))
    if not args.check:
        render(lengths, cells)
