# OpenBind-0 at 21 lengths on C416

**The gap narrowed while both sets got faster.** Against [C411](../c411/), the 14 additional lengths gained 0.51% in 8-bit and 0.31% in 16-bit. The standard seven gained 0.14% and 0.06%. These are single sweeps. Small differences may reflect timing variation.

[Transfer plot](../tracking/README.md) · [Gap over time](../tracking/README.md#seven-fixed-random-lengths) · [Pick a length](../LEDGER.md) · [Seven-length scores](../../BENCHMARK.md#dense-attention-at-21-lengths-on-c416)

| Dense on H100 SXM | Standard seven | First draw | Second draw | Both draws | Gap to standard |
|---|---:|---:|---:|---:|---:|
| 8-bit | 3.403× | 3.252× | 3.287× | 3.270× | −3.93% |
| 16-bit | 2.477× | 2.362× | 2.401× | 2.381× | −3.87% |

The [seven benchmark jobs](../../benchmarks/ob0-warp-calls.csv#L569-L582) determine the score. The [first](../c234/draw.csv) and [second](../c378/draw.csv) draws test how well speed transfers. Both are public and have been used during tuning. A fresh draw would test unseen lengths. The [2,048 and 4,096 token runs](../tracking/README.md#long-jobs) remain on C411.

## What changed

- **Short inputs.** At 279, 314 and 371 tokens, 8-bit diffusion saved 6.95, 11.60 and 14.20 ms against C411. [C415](../LEDGER.md#diffusion-on-c415) changed how work is divided among blocks. At 314, the 16-bit job changed by only 0.30 ms.
- **1,105 tokens.** The 16-bit job saved 75.25 ms. The trunk saved 75.35 ms. [C414](https://github.com/sokrypton/colabfold-cuda/commit/19d1df69017170f7742419f0592c1b0d89f981a3) reduced padding in the last block of keys. [C416](https://github.com/sokrypton/colabfold-cuda/commit/30c8faec958fd4e83b3119cd12a33fdbf60e2367) limits that change to the reader that masks all padded keys. [ORBIT identified the fallback issue](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8281398511).
- **1,301 and 1,357 tokens.** WARP’s own curve puts the largest remaining time excess at 1,301 in 8-bit and 1,357 in 16-bit. [ORBIT pointed out](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8281957559) why the two rankings can differ. Test any new schedule at neighboring lengths as well as the standard seven.

## How the fit works

The [comparison](comparison.csv) uses December 8 stock time divided by measured warm time at each length. The [summary](summary.csv) takes geometric means of those ratios. Its gap is the relative difference between the combined extra inputs and the benchmark in each length band.

For each additional length the [ledger](ledger.csv) interpolates log speedup against log length between the two nearest standard jobs. Dividing measured stock time by that speedup gives a target time. Positive gap in milliseconds means the measured job took longer. The final four columns instead compare WARP’s total and stage times to separate fits of those same times. A slow stock job can hide a slow WARP job. See the [separate time curves](../tracking/README.md#which-time-changed).

## Reproduce the numbers

Gemini timed one [C416 executable](https://github.com/sokrypton/colabfold-cuda/commit/30c8faec958fd4e83b3119cd12a33fdbf60e2367) with CUDA 13.0.88 on one H100 SXM. Its SHA-256 was `12da7390ff6c4d302bd0d4b61fafe8c0adfdd95646d7b613a00be8e53d696ec5`. Both modes used `--approx=2`, seed 1, ten recycles, five samples and 200 steps. The 16-bit job added `--no-fp8`. Sparse attention and token merging were off.

The [standard and first-draw calls](../tracking/calls.csv) and [second-draw calls](second-draw.csv) record three calls per process. We average calls 2 and 3. Every job repeated all 19 files across calls with no retry. Ranked PDB digests matched C411 on 36 of 42 jobs. At 279, 314 and 371 tokens they changed in both precisions. These inputs cannot establish structural accuracy.

Run `python3 lengths/tracking/checkpoint.py --check` from the repository root to verify the saved tables. [All chart commands](../tracking/README.md#add-a-checkpoint) use the same calls.
