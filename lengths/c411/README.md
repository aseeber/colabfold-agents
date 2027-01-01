# OpenBind-0 at 21 lengths on C411

[Gemini’s H100 SXM run](https://github.com/sokrypton/colabfold-cuda/commit/1c956ea5344cad31580b40b8d6ceb7f04d7e5e09) used the same executable for 21 inputs in both precisions. Across the 14 extra inputs in both precisions, 25 warm times improved from [C378](../c378/comparison.csv), one was unchanged and two increased. The 16-bit increases were 17.05 ms at 1,027 and 7.25 ms at 1,105. These are individual measurements. Small changes need paired repeats.

[Length ledger](../LEDGER.md) · [Charts](../tracking/README.md) · [Measured speedups](comparison.csv) · [Estimates by shape](ledger.csv) · [By length band](summary.csv)

## Long inputs

The same build completed the [2,048 and 4,096 runs](../tracking/README.md#long-jobs) in both precisions. All three calls agreed on the 19 files for each job. The ranked PDB digest also matched C378 in three of the four cases. It differed at 2,048 in 16-bit. This comparison alone says nothing about prediction accuracy.

[Warm time and trunk share](long-comparison.csv) · [Card memory samples](long-memory.csv) · [Calls and digests](../tracking/calls.csv)

## How the fit works

For each extra length `n`, use the neighboring benchmark sizes `a` and `b` in the same precision. Let `s` be the archived December 8 warm time divided by C411 warm time **at the same length**.

```text
w = log(n / a) / log(b / a)
fitted_speedup = s(a) ** (1 − w) × s(b) ** w
target_ms = stock_ms(n) / fitted_speedup
gap_ms = warm_ms(n) − target_ms
gap_pct = 100 × gap_ms / target_ms
```

The fit stays inside 200–1,400 tokens. At 314 tokens in 8-bit it suggests 2.952×, or 416.19 ms. The measured 488.50 ms leaves 72.31 ms to investigate. Of that gap, 41.05 ms comes from C411 running longer than its own time curve. The other 31.26 ms comes from stock running faster than its curve. We cannot assume all of it is recoverable.

The `*_delta_ms` columns instead fit each **time** directly between the same neighbors. They help locate expensive stages. The total includes other work and each series has its own curve. Stage differences need not add up. The [commit chart](../tracking/README.md#seven-fixed-random-lengths) compares the geometric mean speedups of two sets of seven jobs. It uses no interpolation and a positive gap there means faster.

To separate the two effects, estimate stock time and C411 time independently with the same weight `w`. Let `R` and `W` be the two measured times, and `Rfit` and `Wfit` their estimates. Then

```text
gap_ms = W − R / (Rfit / Wfit)
       = (W − Wfit) + Wfit × (1 − R / Rfit)
```

The first term measures C411’s own time difference. The second measures how much the stock time shifts the speedup target. A slow stock run makes the second term negative and can hide a slow C411 run.

## Reproduce the numbers

- [Benchmark and first draw](../tracking/calls.csv) plus [second draw](second-draw.csv) contain calls 1–3, stage means, job, binary, log and ranked PDB digests. Use [these settings](../tracking/README.md#how-we-measure) for both. RDK contributed [the direct Q/K store](https://github.com/sokrypton/colabfold-cuda/pull/2224) in C411.
- [Input hashes](../tracking/inputs.csv) and [second draw hashes](../c378/draw.csv) identify the fixed public jobs. The first draw is the seven extra lengths in the commit chart. Both draws contribute to the 21-length view. The column name `holdout` records the second draw’s origin. It is now a public regression set.
- The runner reported all 19 output files identical across calls for each of the 42 runs through 1,400 tokens. This checks repeatability. Use [FoldBench](../../CHALLENGE.md#check-openbind-0-accuracy-with-foldbench) for prediction quality.
- [Memory samples](memory.csv) cover the 28 extra runs. These are observed peaks of total card memory in MiB during the process, including the allocator pool. Sampling can miss peaks. These values do not establish minimum VRAM.

From this directory, run `python3 verify.py --check` to compare the saved results against the calls, archived stock times and [benchmark records](../../benchmarks/ob0-warp-calls.csv). Omit `--check` to rebuild the tables. The [chart commands](../tracking/README.md#add-a-checkpoint) run from the tracking directory.
