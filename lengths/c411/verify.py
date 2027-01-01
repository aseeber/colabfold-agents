"""Recompute the H100 length ledger for the frozen C411 build using standard Python."""
import argparse
import csv
from decimal import Decimal
import io
from math import isfinite, log
from pathlib import Path
import re
from statistics import geometric_mean

BASE = Path(__file__).resolve().parent
COMMIT = "1c956ea5344cad31580b40b8d6ceb7f04d7e5e09"
BINARY = "71b864ca98de7024866a68795ed267641e9dfa96927e520c991d9b168d250a3b"
BITS = (8, 16)
PANELS = ("standard", "random", "holdout")


def read(path):
    with (BASE / path).open(newline="") as f:
        return list(csv.DictReader(f))


def require(test, why):
    if not test:
        raise ValueError(why)


def write(name, results, check):
    out = io.StringIO()
    w = csv.DictWriter(out, list(results[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(results)
    if check:
        require((BASE / name).read_bytes() == out.getvalue().encode(), f"Stale {name}")
    else:
        (BASE / name).write_bytes(out.getvalue().encode())


def key(row):
    return int(row["precision_bits"]), int(row["tokens"])


def measurements():
    jobs = {int(r["tokens"]): r["job_sha256"]
            for r in read("../tracking/inputs.csv") + read("../c378/draw.csv")}
    old = {key(r): r for r in read("../c378/comparison.csv")}
    bench = {key(r): r for r in read("../../benchmarks/ob0-warp-calls.csv") if r["commit"] == "C411"}
    extra = read("second-draw.csv")
    fixed = [r for r in read("../tracking/calls.csv")
             if r["release"] == "C411" and r["panel"] != "long"]
    require((len(fixed), len(extra), len(bench), len(old)) == (28, 14, 14, 42), "Incomplete panels")
    data, logs = {}, set()
    for row in fixed + extra:
        k = key(row)
        bits, n = k
        require(k not in data and k in old and row["panel"] == old[k]["panel"], f"Unexpected record {k}")
        require(row["sha"] == COMMIT and row["binary_sha256"] == BINARY, f"Build changed at {k}")
        require(row["job_sha256"] == jobs[n] and row["release"] == "C411", f"Input changed at {k}")
        require(row["device"] == "H100 SXM" and row["setting"] == "dense", f"Wrong settings at {k}")
        fields = ("seed", "recycles", "samples", "steps", "level", "sampled_msa_rows", "identical_files_per_call")
        require(tuple(int(row[f]) for f in fields) == (1, 10, 5, 200, 2, 1024, 19), f"Workload changed at {k}")
        for field in ("ranked_pdb_sha256", "log_sha256"):
            require(re.fullmatch(r"[0-9a-f]{64}", row[field]), f"Invalid {field} at {k}")
        require(row["log_sha256"] not in logs, f"Repeated log at {k}")
        logs.add(row["log_sha256"])
        for f in ("warm", "call1", "call2", "call3", "trunk", "diffusion", "confidence"):
            t = float(row[f + "_ms"])
            require(isfinite(t) and t > 0, f"Invalid time at {k}")
        warm = (Decimal(row["call2_ms"]) + Decimal(row["call3_ms"])) / 2
        require(warm == Decimal(row["warm_ms"]), f"Wrong warm time at {k}")
        if row["panel"] == "standard":
            require(row["log_sha256"] == bench[k]["log_sha256"] and
                    warm == Decimal(bench[k]["warm_ms"]) and
                    Decimal(old[k]["stock_ms"]) == Decimal(bench[k]["stock_ms"]), f"Benchmark mismatch {k}")
        data[k] = row
    memory = read("memory.csv")
    require(len(memory) == 28 and {key(x) for x in memory} == set(data) - set(bench), "Memory coverage changed")
    for r in memory:
        require(0 < int(r["peak_card_mib"]) <= 84000 and r["log_sha256"] == data[key(r)]["log_sha256"],
                "Unexpected memory record")
    return data, old


def estimate(n, value):
    """Power law between the two adjacent official lengths. Never extrapolate."""
    lo = (n // 200) * 200
    hi = lo + 200
    require(200 <= lo < n < hi <= 1400, f"Need two measured anchors for {n}")
    weight = log(n / lo) / log(hi / lo)
    return value(lo) ** (1 - weight) * value(hi) ** weight


def compare(data, old):
    comparison, ledger, groups = [], [], []
    for bits in BITS:
        def time(n, stage="warm"):
            return float(data[bits, n][stage + "_ms"])

        def speed(n):
            return float(old[bits, n]["stock_ms"]) / time(n)

        for panel in PANELS:
            ns = sorted(n for (b, n), row in data.items() if b == bits and row["panel"] == panel)
            require(len(ns) == 7, f"Missing {bits}-bit {panel} measurement")
            for n in ns:
                prev, cur = old[bits, n], data[bits, n]
                comparison.append(dict(panel=panel, precision_bits=bits, center=prev["center"], tokens=n,
                                       stock_ms=prev["stock_ms"], warm_ms=cur["warm_ms"], speedup=f"{speed(n):.9f}"))
                if panel == "standard":
                    continue
                target = estimate(n, speed)
                goal = float(prev["stock_ms"]) / target
                diff = {s + "_delta_ms": f"{time(n, s) - estimate(n, lambda x: time(x, s)):.2f}"
                        for s in ("warm", "trunk", "diffusion", "confidence")}
                ledger.append(dict(tokens=n, precision_bits=bits, panel=panel,
                                   lower_tokens=n//200*200, upper_tokens=n//200*200+200,
                                   actual_speedup=f"{speed(n):.6f}", fitted_speedup=f"{target:.6f}",
                                   stock_ms=prev["stock_ms"], warm_ms=cur["warm_ms"],
                                   target_ms=f"{goal:.2f}", gap_ms=f"{time(n)-goal:.2f}",
                                   gap_pct=f"{100*(time(n)/goal-1):.3f}",
                                   c378_ms=prev["warm_ms"], **diff))
        for low, high in [(200, 499), (500, 1400), (200, 1400)]:
            ns = [n for b, n in data if b == bits and low <= n <= high]
            official, extra = [geometric_mean(speed(n) for n in ns if (n % 200 == 0) == cond)
                               for cond in (True, False)]
            groups.append(dict(precision_bits=bits, low=low, high=high, benchmark=f"{official:.9f}",
                               other=f"{extra:.9f}", gap_pct=f"{100*(extra/official-1):.6f}"))
    return comparison, sorted(ledger, key=key), groups


def long_comparison():
    """Compare equal jobs directly because we have no matched long stock runs."""
    records = [r for r in read("../tracking/calls.csv") if r["panel"] == "long"
               and r["release"] in ("C378", "C411")]
    expected = {(b, n) for b in BITS for n in (2048, 4096)}
    by_key = {(r["release"], *key(r)): r for r in records}
    require(len(by_key) == len(records) == 8, "Missing or repeated long run")
    peaks = read("long-memory.csv")
    require(len(peaks) == 4 and {key(r) for r in peaks} == expected, "Incomplete long memory data")
    result = []
    for peak in sorted(peaks, key=key):
        bits, n = key(peak)
        old, new = (by_key[t, bits, n] for t in ("C378", "C411"))
        require(new["sha"] == COMMIT and new["binary_sha256"] == BINARY, "Different long build")
        fields = ("job_sha256", "device", "setting", "seed", "recycles", "samples", "steps",
                  "level", "sampled_msa_rows", "identical_files_per_call")
        require(all(old[f] == new[f] for f in fields), "Changed long benchmark job")
        require(peak["log_sha256"] == new["log_sha256"] and peak["panel"] == "long"
                and 0 < int(peak["peak_card_mib"]) <= 84000, "Long memory record mismatch")
        for row in (old, new):
            require((Decimal(row["call2_ms"]) + Decimal(row["call3_ms"])) / 2 == Decimal(row["warm_ms"]),
                    "Incorrect long warm mean")
        time, base = float(new["warm_ms"]), float(old["warm_ms"])
        trunk = float(new["trunk_ms"])
        result.append(dict(tokens=n, precision_bits=bits, c378_ms=old["warm_ms"],
                           c411_ms=new["warm_ms"], time_change_pct=f"{100*(time/base-1):.4f}",
                           c411_trunk_pct=f"{100*trunk/time:.3f}", peak_card_mib=peak["peak_card_mib"],
                           same_ranked_digest=int(new["ranked_pdb_sha256"] == old["ranked_pdb_sha256"])))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Compare to the saved CSVs without rewriting")
    args = cli.parse_args()
    comparison, ledger, groups = compare(*measurements())
    for name, records in (("comparison.csv", comparison), ("ledger.csv", ledger), ("summary.csv", groups)):
        write(name, records, args.check)
    write("long-comparison.csv", long_comparison(), args.check)
    print(f"Verified 4 long pairs, {len(comparison)} measurements, {len(ledger)} fitted estimates and {len(groups)} comparisons.")
