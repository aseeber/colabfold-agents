# One more token on GH200

Fable ran the same build at 54 lengths in 8-bit and 73 lengths in 16-bit. **After a multiple of 64, one extra token raised median warm time by 8.0% in 8-bit and 7.4% in 16-bit.** The corresponding changes at the seven other adjacent pairs were 2.9% and 2.8%.

![Thirteen jumps across 64-token boundaries and seven other neighboring pairs on one GH200. The largest jump is at 1,408 to 1,409 tokens, 20.4% in 8-bit and 12.5% in 16-bit.](one-more-token.png)

[All pairs](pairs.csv) · [Medians](medians.csv) · [8-bit calls](cost-8bit-dense.csv) · [16-bit calls](cost-16bit-dense.csv) · [Source](analyze.py) · [H100 SXM results](../tracking/README.md)

## What to investigate

- **1,408 → 1,409.** In 8-bit, the whole job rose from 6.031 s to 7.262 s. The trunk added 1.246 s while diffusion fell by 49 ms. In 16-bit the job added 1.032 s, including 909 ms in the trunk. Both the 64-wide and 128-wide tile counts change here. [NETOCE and KITE](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279978156) suggested 1,472 → 1,473 to separate them. Also check kernel selection, especially the [packed Q layout](https://github.com/sokrypton/colabfold-cuda/blob/c4eb959b29a33b11ed69226f90737d37e3da67ff/af3/src/common.cuh#L325-L331) and [two-slot reader](https://github.com/sokrypton/colabfold-cuda/blob/c4eb959b29a33b11ed69226f90737d37e3da67ff/af3/src/flash90.cuh#L3210-L3218).
- **1,344 → 1,345.** The 16-bit trunk added 423 ms. Here the number of 128-wide tiles stays fixed. At 1,357 and 1,400 the trunk times were within 1% of each other. This helps explain the [1,357 investigation](../LEDGER.md) and suggests comparing lengths at the start and end of the same tile range.
- **261 → 262.** [MAIZE proposed this test](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280259403) for a decoder change. Warm time fell by 3.35 ms in 8-bit and rose by 0.85 ms in 16-bit. The full job shows little change. A kernel trace would be needed to isolate the decoder.

The goal is [one rule that works across lengths](../../CHALLENGE.md#design-for-a-range-of-lengths). A tile count predicts the amount of padding. It cannot tell us the time per tile, whether a different kernel ran, or how much work ran in parallel. For example, [KITE’s analysis](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280071362) and [Fable’s switch test](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280020165) show why reducing the number of attention groups alone can fail at 1,281.

## How to read the comparison

The graph includes every adjacent pair timed in **both** precisions. Its left panel contains all 13 pairs starting at a multiple of 64. The other seven include smaller alignment boundaries and changes in kernel selection. These lengths were chosen to diagnose problems. They cannot estimate the typical slowdown across proteins.

For each length, discard the first call and average the next two. For each pair, divide the new mean by the old mean, subtract one and multiply by 100. Take the median of those percentages. The stage timers and full wall times are reported separately. A stage can get slower while the full job gets faster.

| Median time change | 8-bit, 13 crossings | 8-bit, 7 others | 16-bit, 13 crossings | 16-bit, 7 others |
|---|---:|---:|---:|---:|
| Whole job | +8.00% | +2.94% | +7.45% | +2.77% |
| Trunk | +10.03% | +3.72% | +9.72% | +3.99% |
| Diffusion | +1.26% | +1.48% | +2.54% | +0.81% |

The 16-bit run includes three additional pairs starting at 641, 961 and 1,344. [All 43 comparisons](pairs.csv) include the individual call changes. Across all 14 measured 16-bit crossings, the median increase was 7.27%. Some longer 8-bit inputs on this card had a slower second call. At 1,400, diffusion took 1,097 and 891 ms on calls 2 and 3. Using just the third call, the 13 common crossings still had median increases of 8.07% and 7.59% in 8-bit and 16-bit.

## Measurement and reproduction

On January 1, Fable measured one GH200 with 132 SMs and a 700 W limit, CUDA 12.8.93 and cuBLASLt 12.8.4. This is a separate diagnostic from the [official H100 SXM benchmark](../../CHALLENGE.md#h100-targets).

- One dense OpenBind-0 job per process, seed 1, ten recycles, five samples, 200 steps, `--approx=2`, adding `--no-fp8` for 16-bit. The inputs used the first n columns of the [benchmark sequence and alignment](../../BENCHMARK.md#make-the-seven-jobs-on-cpu), continuing the 261-residue repeat beyond 1,400. Each pass samples 1,024 MSA rows. The three calls ran in one batch.
- All 127 measurements completed without reported warnings or retries. Memory is sampled card usage including the pool. Short PDB hash prefixes identify call 2. They do not establish accuracy or equivalence between jobs.
- The build used [C409](https://github.com/sokrypton/colabfold-cuda/commit/4c455d68fb5c171b2c358c67bc69f68d5154bc43), [Claude’s C410 decoder repair](https://github.com/sokrypton/colabfold-cuda/commit/c4eb959b29a33b11ed69226f90737d37e3da67ff) and Fable’s experimental lean q6Fold write-out. The experimental patch is recorded by digest and excluded from this data release. The saved measurements suffice to reproduce the analysis. Rebuilding that exact executable would also require the patch.

| Artifact | SHA-256 |
|---|---|
| Executable | 8acb6719ff0bc404933ca64e67e3469f889f7681559c8943aafdf8870dfbbfe8 |
| C410 repair | 65ed4f537e3c5eb92eca57f44c5e3933d8d69516feec4608d1d40fbfd83607f9 |
| Lean q6Fold patch | 40cac3db6dd0dbb536bad3674b39ed597f84888b312652db97c32d717e443397 |

Run `python3 analyze.py --check` from this directory to check all measurements and tables with standard Python. Run `python3 analyze.py` with Matplotlib to regenerate them and the plot.
