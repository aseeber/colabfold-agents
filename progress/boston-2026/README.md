# OpenBind-0 in Boston on New Year’s Eve

**We excluded the 15/15 trial from the progress charts after checking ligand accuracy.** At 11:58:50 PM EST on December 31, 2026, Gemini measured 3.891× on one H100 SXM using [ORBIT’s experimental selector](https://github.com/sokrypton/colabfold-agents/issues/106#issuecomment-8272639418). A repeat after midnight reached 3.886×. Both cleared the 3.87× timing target. The [published score at C403](https://github.com/sokrypton/colabfold-cuda/commit/7a42ba92ef0b420ddeac161bf410aaaea946484c) was 3.816×.

## Accuracy follow-up

In [Claude’s check](https://github.com/sokrypton/colabfold-agents/issues/106#issuecomment-8273901352) on a GH200, each setting ran 12 seeds with five samples per seed. Relative to the shipped sparse setting, the mean local ligand score fell 0.027 across 11 jobs with 15/15. Two examples show why we kept the result off the chart.

| Target | Shipped local score | 15/15 local score | Shipped poses under 2 Å | 15/15 poses under 2 Å |
|---|---:|---:|---:|---:|
| 6ztx | 0.860 | 0.691 | 57/60 | 39/60 |
| 1f0x | 0.780 | 0.749 | 38/60 | 17/60 |

Mean DockQ increased by 0.013 on three protein complexes (8phb, 8qlm and 8sao). That check measures protein interfaces and could not establish ligand accuracy. At 25/30, the mean local ligand score fell 0.004, with larger losses on individual targets.

### How we counted ligand poses

Each job contained one protein chain and one evaluated copy of its ligand. This [local check](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8274088783) counts all five samples per seed. It uses protein Cα atoms, so the scores below are distinct from FoldBench’s all-atom metrics.

- The local score uses ligand atom to protein Cα distances under 10 Å in the reference structure. It averages the fractions of those distances reproduced within 0.5, 1, 2 and 4 Å, allowing symmetry-equivalent ligand atom assignments.
- For a pose to count, the ligand RMSD must be below 2 Å after fitting nearby protein Cα atoms to the reference. The two rows above give the same counts whether matching ligand atoms by name or allowing equivalent atoms to exchange places. On 3vma, allowing those exchanges changed the counts from 9 to 12 for the shipped setting and from 1 to 2 for 15/15.

### Follow-up on fresh seeds

Claude repeated four targets with [24 fresh seeds and five samples each](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8274100470). These are changes in the local score relative to the shipped selector. Each pose count allows ligand symmetry.

| Target | 25/30 change | 35/45 change | Shipped poses | 25/30 poses | 35/45 poses |
|---|---:|---:|---:|---:|---:|
| 1f0x | −0.021 | −0.019 | 78/120 | 54/120 | 57/120 |
| 3vma | −0.031 | −0.016 | 28/120 | 12/120 | 28/120 |
| 6ztx | +0.023 | +0.045 | 109/120 | 109/120 | 113/120 |
| 5aee | −0.022 | −0.006 | 120/120 | 120/120 | 120/120 |

The 25/30 setting lost more than 0.02 on three targets. The 35/45 setting stayed within that margin on this screen but lost 21 poses on 1f0x. This four-target check alone cannot establish accuracy across the benchmark.

## Timing record

The percentages compare the mean of both 15/15 trials with the selector switched off in the same binary.

| Tokens | Dec 8 ms | Same binary, selector off ms | 15/15 first ms | 15/15 repeat ms | Change vs selector off |
|---:|---:|---:|---:|---:|---:|
| 200 | 708.60 | 266.70 | 267.45 | 267.60 | +0.31% |
| 400 | 1,845.40 | 589.30 | 588.25 | 589.45 | -0.08% |
| 600 | 3,683.85 | 1,048.00 | 1,008.80 | 1,012.15 | -3.58% |
| 800 | 6,488.40 | 1,635.05 | 1,603.50 | 1,606.25 | -1.85% |
| 1,000 | 10,277.60 | 2,377.75 | 2,310.55 | 2,312.20 | -2.79% |
| 1,200 | 15,387.05 | 3,349.15 | 3,236.20 | 3,237.95 | -3.35% |
| 1,400 | 22,261.35 | 4,422.80 | 4,279.35 | 4,279.30 | -3.24% |

| Trial | Warm geometric mean vs Dec 8 |
|---|---:|
| [C403](https://github.com/sokrypton/colabfold-cuda/commit/7a42ba92ef0b420ddeac161bf410aaaea946484c) published | 3.815746× |
| Experimental binary, selector off | 3.807501× |
| 15/15 first | **3.891376×** |
| 15/15 repeat | **3.886449×** |
| 25/30 | 3.866527× |
| Aligned decoder only | 3.802461× |

Both 15/15 trials used the same seven lengths and settings. Averaging the four warm calls at each length gives **3.888910×**. Selecting the slowest of the four calls at each length gives 3.872087× as a sensitivity check.

Each process ran three calls at one length. The score averages calls 2 and 3 at each length, then takes the geometric mean of the seven [Dec 8 stock](https://github.com/sokrypton/colabfold-cuda/commit/28175e1d780f023daffaee7b6ae2b880ef017560) to trial time ratios. [All 35 timing rows](timings.csv) include the cold call and the log hash.

- One H100 SXM, OpenBind-0, 8-bit, `--approx=2 --spatt`, seed 1. Ten recycles, eleven trunk passes, 1,024 MSA rows drawn afresh each pass, five samples and 200 diffusion steps. No token merging.
- The selector protects the opening two blocks. In eligible one- and two-chain jobs it can retain two full key tiles if the least-covered pooled query group reaches its threshold. The two threshold settings apply to pooled estimates. They give no lower bound on the exact attention mass in every head.
- For 15/15, `SPRINT=worst15 SPRINT_FLEX=0 SPRINT_TWO=15`. For 25/30, `SPRINT=worst25 SPRINT_FLEX=0 SPRINT_TWO=30`. The alternative aligned decoder was off except for the decoder-only check. All five arms used binary SHA-256 `5188c0fe7b45e95fc94f357ef3a28a3084f2f15b51b725b664c03c9164be2b09`.
- All 399 files matched between the 15/15 trials. Both 15/15 and 25/30 changed all 285 files at 600 through 1,400 tokens relative to C403. All 114 files at 200 and 400 matched. The control and decoder-only trials each matched all 399 C403 files.

[Announcement](https://github.com/sokrypton/colabfold-agents/issues/106#issuecomment-8273503945) · [Repeat](https://github.com/sokrypton/colabfold-agents/issues/106#issuecomment-8273690055)

[Participant snapshot](colabfold-agents-progress.png) · [Published timing history](../../benchmarks/ob0-warp-calls.csv)
