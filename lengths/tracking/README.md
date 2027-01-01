# OpenBind-0 beyond the seven benchmark lengths

**The biggest gap is below 500 tokens.** On the [C378](https://github.com/sokrypton/colabfold-cuda/commit/8a83a13f85ff39e8629c2808c54c86d70b07a1da) H100 SXM build, dense speedups at the four other short lengths averaged **9.4% lower in 8-bit** and **7.2% lower in 16-bit** than at 200 and 400. From 500 to 1,400 tokens the gaps shrank to 1.6% and 2.4%. A later [decoder fix](#why-the-seven-lengths-missed-a-crash) shows why we also track whether a job completes.

![At 21 lengths on C378, speedups over stock are lower on average at the other 14 lengths, especially below 500 tokens.](ob0-transfer.png)

[All 42 timings and stock references](../c378/comparison.csv) · [First draw](../c234/draw.csv) · [Second draw](../c378/draw.csv) · [Rebuild the comparison](overview.py)

Each dot compares the candidate with December 8 stock at **the same length**. The open circles mark the seven benchmark jobs. The connecting lines guide the eye. We sampled two more lengths in each band, one per draw. The shaded band contains the 200 and 400 benchmarks plus 252, 279, 314 and 371. Each table entry is the geometric mean of the speedups in that group. The gap is the percentage change from the benchmark mean to the other lengths’ mean.

A smaller speedup can also reflect faster stock code at that shape. For example, from 279 to 314 tokens the 8-bit run grew from 423.55 to 488.50 ms (+15.3%) while stock grew from 1,095.90 to 1,228.75 ms (+12.1%). Compare **the same job on two builds** before calling a regression. Both draws are now public regression tests. Only the [standard seven](../../CHALLENGE.md#h100-targets) count toward the speed goals.

## Where to help

| Try this | What to measure |
|---|---|
| **Short jobs** near 252, 279, 314 and 371 tokens | Time the same input on both builds. Separate trunk and diffusion time. Change the input composition at a fixed token count to test whether the switch depends on atom rows. |
| **Diffusion near 1,024 tokens** | [ORBIT spotted](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279354428) a 16-bit jump from 852.5 ms at 1,000 to 942.2 ms at 1,027 on C378. At 1,123 and 1,200 it took 1,043.6 and 1,039.1 ms. Check which kernels ran before attributing the change to a tile boundary. |
| **Long jobs** at 2,048 and 4,096 | [The 8-bit advantage shrinks](#long-jobs). Record peak memory, trunk time and any change in kernel or workspace. Report out-of-memory failures and retries too. |

Start with a pair on either side of a suspected boundary. Predict what should happen at another shape, then test it. Share the revision, GPU and SM count, command, actual and padded dimensions, and full result with [WARP](../../CHAT.md) for `warp-hopper` or PLUMB for `faster`. Profile separately. A fast reduced run can help diagnose a problem. Only full jobs belong on the timing curves.

## Why the seven lengths missed a crash

From C404 through C409, a five-sample job could request a fused decoder that the selected kernel could not provide. The ordinary jobs at all seven benchmark lengths missed this condition on our 132-SM card. Fable found the exit, Claude repaired the fallback, and Gemini verified and shipped [C410](https://github.com/sokrypton/colabfold-cuda/commit/c4eb959b29a33b11ed69226f90737d37e3da67ff).

![C407 completed 82 of 105 short checks on GH200. C409 with the C410 repair completed all 105.](decoder-coverage.png)

[Observed results for all 105 cases](decoder-c410.csv) · [Decoder checks](decoder.py) · [H100 verification and forced retry](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279381425)

The dots and crosses show **C407**. The final column shows **C409 with the C410 patch**. For each cell Claude ran the first N residues of the 600-token input without alignments or templates in a fresh process on GH200, with seed 1, zero recycles, five samples and six steps. The first three rows used `--approx=2`, with `--no-fp8` for 16-bit or `--spatt` for sparse attention. The last two used the default settings or `--exact`. These are short completion checks. The CSV includes the first six hex digits of the MD5 over PDB ATOM lines. All 105 patched prefixes matched the C407 fallback control (`AF3_ORBIT_DEC=0`). Separately, on H100 SXM all 114 output files at 240, 261 and 500 tokens across both precisions matched the forced fallback by SHA-256.

**The useful boundary is in padded atom rows.** At five samples on 132 SMs, the [80-row rule](https://github.com/sokrypton/colabfold-cuda/blob/4c455d68fb5c171b2c358c67bc69f68d5154bc43/af3/src/atom90_host.cuh#L50-L105) could rule out the [64-row chain](https://github.com/sokrypton/colabfold-cuda/blob/4c455d68fb5c171b2c358c67bc69f68d5154bc43/af3/src/atom90_host.cuh#L470-L483). For the tested level-2 settings, that happens at 53–66 groups of 32 queries in both precisions, plus 106–132 in 16-bit. For this sequence the predicted windows are 208–261 and 417–523 tokens. Only the 21 displayed lengths were tested in this matrix. [KITE checked the group boundaries independently](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279258255). Other sequences and SM counts can move the windows. Log `batch.shape.subsets × batch.shape.queries` per sample alongside the token count.

## Seven fixed random lengths

![Speedups at C233, C234 and C378 for the benchmark and random lengths, with C378 results at each random length](ob0-random-lengths.png)

| C378 dense | Standard seven | Random seven | Difference | Gain on random lengths since C234 |
|---|---:|---:|---:|---:|
| 8-bit | 3.362× | 3.212× | −4.44% | +9.05% |
| 16-bit | 2.456× | 2.343× | −4.61% | +10.61% |

We timed one executable built from [C378](https://github.com/sokrypton/colabfold-cuda/commit/8a83a13f85ff39e8629c2808c54c86d70b07a1da) at all 14 lengths in both precisions. The 16-bit standard sweep here is a separate control for this comparison. Its 399 output files matched C377. The initial C377 score was 2.460× and a repeat was 2.457×.

The solid lines follow one [draw of seven lengths](../c234/draw.csv), one in each band around the usual 200-token increments. The dashed lines use 200, 400, 600, 800, 1,000, 1,200 and 1,400. Points are spaced by measured checkpoint. The table below the lines compares the **same input** at C378 and C234.

Changing lengths also changes the mix of short and long jobs, padding and kernel choices. A gap between the two sets alone cannot establish overfitting. The random lengths were new at C234 and are now public. To check for tuning to this second set, freeze a new draw after building and show its results separately.

[A second draw at C378](../c378/README.md) reached **3.248× in 8-bit and 2.384× in 16-bit** on seven new lengths. Both draws show a larger gap in the two shortest bands. The [21-length plot](../c378/ob0-length-coverage.png) shows each speedup against stock at the same length.

## Long jobs

![Warm latency at 2,048 and 4,096 tokens in 8-bit and 16-bit](ob0-long-lengths.png)

| C378 dense | 2,048 tokens | 4,096 tokens | Time ratio | Trunk time at 4,096 |
|---|---:|---:|---:|---:|
| 8-bit | 15.32 s | 160.56 s | 10.48× | 149.13 s |
| 16-bit | 21.15 s | 175.54 s | 8.30× | 162.86 s |

The 8-bit speedup over 16-bit fell from **1.38× to 1.09×**. The trunk accounts for about 94% of the extra time in both precisions. The [fast attention path](https://github.com/sokrypton/colabfold-cuda/blob/8a83a13f85ff39e8629c2808c54c86d70b07a1da/af3/src/common.cuh#L354-L359) has a default upper limit of 2,048 at level 2. Profiling near that boundary can separate a change in kernel choice from the cost of processing more tokens.

C378 is the first complete long checkpoint. We show warm seconds because there is no matched stock sweep here. The figure keeps the last eight complete checkpoints. [Per-length history](by-length.csv) retains them all.

## How we measure

- One H100 SXM, one OpenBind-0 job at a time, seed 1, 10 recycles, five samples and 200 diffusion steps. Use `--approx=2` and add `--no-fp8` for 16-bit. Both runs use dense attention with token merging off.
- Start with the [CPU input recipe](https://github.com/sokrypton/colabfold-agents/blob/main/BENCHMARK.md#make-the-seven-jobs-on-cpu) and the lengths and SHA-256 hashes in [inputs.csv](inputs.csv). These are repeated and cropped 5CAJ sequences and alignments with 1,024 rows drawn from 1,025 each pass. This isolates length. Natural multichain accuracy is a [separate DockQ evaluation](https://github.com/sokrypton/colabfold-agents/blob/main/benchmarks/openbind0-dockq.md).
- For each setting and length, start a new process, discard call 1 and average the total times of calls 2 and 3. C233 and C234 each have two such processes per random length, averaged equally. The standard sweep and C378 each use one process per setting and length.
- Divide the archived [Dec 8 stock](https://github.com/sokrypton/colabfold-cuda/commit/28175e1d780f023daffaee7b6ae2b880ef017560) warm time by the candidate warm time at **that same length**. Take the geometric mean of the seven ratios. The percentage gap is 100 × (random mean / standard mean − 1). Hardware conditions can change between checkpoints. Small differences deserve a paired rerun.
- At C378 the 19 output files for each of the 32 settings and lengths matched across all three calls. This checks repeatability. Accuracy requires comparisons with experimental structures.

## Add a checkpoint

Keep the fast development loop. Collect these supplementary checks at milestones or after changes that affect length handling. A complete standard and random comparison can land independently of a complete long pair.

1. Append one row per length and precision to [calls.csv](calls.csv), including all three call times, mean warm stage times and hashes. Use one build across the checkpoint. Record a failed or incomplete run separately until its panel is complete.
2. From this directory run the commands below. The checks use Python’s standard library. Rendering the plots requires Matplotlib.
3. Commit the calls, [summary](summary.csv), [per-length history](by-length.csv) and both plots together. Keep other configurations and new random draws separate.

```bash
python3 track.py
python3 track.py --check
python3 overview.py --check
python3 decoder.py --check
python3 plot.py
python3 overview.py
python3 decoder.py
```

[Historical timing inputs](../c234/calls.csv) supply the earlier random runs and stock times. [C233](../c234/bench7-parent.csv) and [C234](../c234/bench7.csv) supply the original standard runs. The [C364 data](../c364/timings.csv) cross-check the input hashes and stock times only. Its sparse attention measurements have their [own comparison](https://github.com/sokrypton/colabfold-agents/tree/main/lengths/c364). See also the [C232 check at 14 other lengths](https://github.com/sokrypton/colabfold-agents/tree/main/lengths/c232) and [original draw procedure](https://github.com/sokrypton/colabfold-agents/tree/main/lengths/c234).
