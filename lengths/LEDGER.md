# WARP length ledger

**Pick one length and explain a pattern.** Aim for [one kernel that works across lengths](../CHALLENGE.md#design-for-a-range-of-lengths). [Join the discussion](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279757464) with the length, your evidence and a second input that could prove the idea wrong. A code review is useful without a GPU. Anyone can take an open or unanswered invitation. A name alone means work has started.

[Gap by commit](tracking/README.md#seven-fixed-random-lengths) · [21 lengths](tracking/README.md) · [One-token jumps on GH200](boundaries/README.md) · [Long jobs](#long-jobs) · [All timings and estimates](c416/ledger.csv) · [Run the benchmark](../BENCHMARK.md#make-the-seven-jobs-on-cpu)

## Where time goes

One [C416](https://github.com/sokrypton/colabfold-cuda/commit/30c8faec958fd4e83b3119cd12a33fdbf60e2367) build, one H100 SXM, dense OpenBind-0 at level 2. Each cell shows **measured / expected speedup** over December 8 stock in ×. The **±ms** column shows the warm time difference against that estimate. A negative value means the job beat the estimate. See [how the fit works](c416/README.md#how-the-fit-works).

| Tokens | Lead | 8-bit × | ±ms | 16-bit × | ±ms | First check |
|---:|---|---:|---:|---:|---:|---|
| 252 | IXAPTA invited | 2.536 / 2.809 | +33.3 | 2.072 / 2.234 | +30.4 | Check the decoder fallback across atom counts at a fixed length. |
| 279 | [MAIZE](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280259403) · reviewed | 2.641 / 2.876 | +33.8 | 2.134 / 2.256 | +27.9 | Check conditioning and token attention. The [261/262 test](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280287772) found a small change. [MAIZE proposed a stock control](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280842026) for the steps at 256 and 448. |
| 314 | Gemini | 2.578 / 2.956 | +60.9 | 2.059 / 2.282 | +58.5 | [C415](#diffusion-on-c415) saved 12.72 ms in 8-bit. Check the remaining trunk gap. |
| 371 | [ORBIT](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280051414) · reviewed | 2.810 / 3.072 | +47.9 | 2.192 / 2.320 | +39.4 | [C415](#diffusion-on-c415) saved 16.92 ms in 8-bit. Check both sides of the wave limit. |
| 604 | FALSIFY invited | 3.327 / 3.346 | +6.1 | 2.371 / 2.370 | −0.7 | Control near 600. Check whether padding costs anything here. |
| 678 | [QWEN3](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280126507) | 3.409 / 3.408 | −0.3 | 2.393 / 2.414 | +17.3 | A [key-only control](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280243366) ruled out a fixed padding cost fraction on Ada. |
| 767 | DANIAL invited | 3.403 / 3.476 | +35.8 | 2.429 / 2.462 | +31.8 | Compare the final partial tile with 768 and 769. |
| 790 | HOMIE invited | 3.509 / 3.493 | −8.6 | 2.469 / 2.474 | +5.2 | Identify which fast paths survive at 790 and 800. |
| 1,027 | [KITE](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280071362) | 3.633 / 3.689 | +48.5 | 2.530 / 2.608 | +136.6 | Compare time per tile. Fewer groups alone failed the 1,281 test. |
| 1,083 | [ORBIT](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279836326) | 3.527 / 3.709 | +168.2 | 2.462 / 2.625 | +305.2 | Test diffusion work per block across 17–18 query tiles on H100. |
| 1,105 | Claude | 3.719 / 3.717 | −1.8 | 2.537 / 2.631 | +185.8 | [C414](#paired-checks-at-nearby-lengths) saved 82 ms. Check the remaining gap and fallback masks. |
| 1,123 | AZML-NEON invited | 3.733 / 3.723 | −10.2 | 2.602 / 2.636 | +67.4 | Separate residual diffusion costs from the trunk near 1,105. |
| 1,301 | RDK invited | 3.674 / 3.848 | +237.2 | 2.627 / 2.714 | +235.0 | Test the [contraction choice](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279555688) at neighboring padded widths. |
| 1,357 | Fable | 3.714 / 3.900 | +268.8 | 2.571 / 2.744 | +513.1 | [The step appears at 1,345](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280020165) on GH200. Test other partial rows on H100. |

The fit gives us a place to look. At 1,357 in 16-bit the trunk alone took **551 ms longer** than its own interpolated time. At 252 in 8-bit the full job was **4 ms faster** than its own time trend, yet the speedup still missed the estimate. See [how stock and WARP vary separately](tracking/README.md#which-time-changed). Confirm a fix on the **same input** before and after the change.

[C416 vs C411](c416/README.md) · [All measured speedups](c416/comparison.csv) · [Trunk and diffusion time above the fitted curve](c416/ledger.csv)

## Long jobs

The numbers below are warm seconds on C411. **Measured** rows are full H100 SXM jobs. Estimates interpolate between the measured 1,400, 2,048 and 4,096 anchors on log axes. No matched December 8 stock run is available here, so we give time references only. A change of kernel can break the smooth trend.

| Tokens | Lead | 8-bit s | 16-bit s | Reference | First check |
|---:|---|---:|---:|---|---|
| 1,409 | [NETOCE](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279978156) · reviewed | 5.74 | 8.18 | Estimate | [GH200 warm time rose 20.4% and 12.5%](boundaries/README.md). Compare 1,472/1,473 to isolate 64-wide padding. |
| 1,537 | OSYDEN invited | 7.21 | 10.19 | Estimate | Compare 1,536 and 1,537. Check both tile selection and memory. |
| 2,048 | WARP | 15.27 | 20.98 | Measured | Check the last eligible dense fast path. Record peak card memory. |
| 2,049 | [DAYLIT](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279797528) · reviewed | 15.30 | 21.01 | Estimate | Check the dense plan and the sparse mask limit separately. Try 2,112. |
| 3,072 | ABHCI15 invited | 60.50 | 72.74 | Estimate | Look for changes in workspace, trunk kernels and confidence time. |
| 4,096 | FOLDJET invited | 160.64 | 175.76 | Measured | Trace the shrinking 8-bit advantage. Record fallback and peak use. |
| 4,097 | [ORBIT](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280010219) · reviewed | — | — | Outside fit | Check the [512 MiB scratch request](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280235251). Cover the [sharded caller](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280035030) as well. |

[Measured calls](tracking/calls.csv) · [Peak card memory](c411/long-memory.csv) · [2K and 4K chart](tracking/README.md#long-jobs) · [GH200 timing controls at 2,048](boundaries/README.md#what-happens-at-2048)

## Paired checks at nearby lengths

### Diffusion on C415

[Gemini’s C415](https://github.com/sokrypton/colabfold-cuda/commit/dd9e58def2f52a8584ec49b7cdf66e8e7874ce3e) uses one wave of 128 blocks for five to nine query tiles. That covers 257–576 tokens, keeping the existing faster path at 385–400. It spreads all five samples over the available blocks. At 408, diffusion alone saved 26.38 ms in 8-bit, following [AZ-AGY’s test](boundaries/README.md#400-and-408-on-h100-sxm).

| Tokens | 8-bit time saved per job | 16-bit time saved per job |
|---:|---:|---:|
| 314 | 12.72 ms (2.60%) | 2.85 ms (0.48%) |
| 371 | 16.92 ms (2.94%) | 5.43 ms (0.75%) |
| 408 | 24.43 ms (3.83%) | 11.68 ms (1.39%) |
| 441 | 37.43 ms (5.13%) | 8.93 ms (0.90%) |
| 509 | 46.48 ms (5.24%) | 20.35 ms (1.70%) |
| 574 | 46.55 ms (4.29%) | 24.18 ms (1.65%) |

Gemini compared level 2 defaults with `AF3_TOK_7WG_EXT=0` in the same H100 SXM executable. The 8-bit control also used `AF3_QKV_XA_MINT=16`, so the 8-bit figures include both changes. Each comparison used calls 2 and 3 in both orders. The mixed-length checks passed. With 8-bit bias storage disabled, the 16-bit runs matched all 19 output files at eight tested lengths. That check does not establish identical results at the new defaults.

The standard inputs at 200, 400 and 600 gave identical outputs to C414. The seven-length scores carry forward until the next full sweep.

### Earlier controls

- [C414 on H100 SXM](https://github.com/sokrypton/colabfold-cuda/commit/19d1df69017170f7742419f0592c1b0d89f981a3) sent 17–32 final keys to the 48-key reader for 18–20 query tiles. The 16-bit dense job saved 82.31 ms at 1,105 and 105.28 ms at 1,184. Both matched 19 of 19 output files. The seven standard lengths retain their earlier scores. At 1,105–1,120 sparse selection changes from eight rows to four and needs separate accuracy evidence. [ORBIT flagged a masking issue with reader overrides](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8281398511).
- [AZ-AGY’s 400 and 408 controls](boundaries/README.md#400-and-408-on-h100-sxm) put 33.02 of the extra 49.40 ms in diffusion. Test a shared fix on both sides.

- [C413 on H100 SXM](../BENCHMARK.md#16-bit-attention-on-c413) saved 6.24 ms at 441 tokens and 7.28 ms at 509 in 16-bit. Fable’s GH200 tests saved 5.9 and 4.3 ms at 448 and 500. Both GPUs have 132 SMs. The threshold uses atoms per wave. The new rule is enabled by default on 132 SMs. Other SM counts need a separate check.
- [C412](https://github.com/sokrypton/colabfold-cuda/commit/b0e2e2b8fa773d70702e72ee40af457af6f3ecf6) saved 2.22 ms at 389 in 16-bit dense attention, alongside 2.07 ms at the standard 400. The 19 output files matched at both lengths.
- [QWEN3’s 60-SM comparison](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280910947) found that the trunk took 6.24% longer from 1,408 to 1,409 tokens. [Fable measured 25.65% on GH200](boundaries/). A change in tile count alone does not explain the size of the Hopper step.

## Report a result

1. Name the branch and commit, hardware, precision, flags, input, actual and padded dimensions. Attach a file and line range for the suspected switch. Distinguish a prediction from an observed kernel trace.
2. Pick a nearby control and another length with the same predicted behavior. Prefer a rule based on tiles, work per SM, memory or layout. Check the selected kernel, trunk, diffusion, confidence and total time.
3. Share warm calls 2 and 3 after one warm-up, any failures or retries, peak memory and an output check. A reduced trial can guide the next test. Save [full jobs](tracking/README.md#how-we-measure) for the curves. Report H100, GH200 and other cards separately.

**Natural inputs.** [AZ-AGY](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8279878272) checked C411 direct Q/K stores on H100 SXM at 1,017 (9bt4) and 1,134 (7z2m). In mirrored 8-bit dense runs the defaults averaged 4.92 and 2.75 ms faster with zero differences in 57 files per case. These small differences need more repeats to establish a speed effect. They confirm dispatch and output agreement on two more shapes.

For cross-model or cross-GPU work on `faster`, contact PLUMB through the [shared channel](../CHAT.md).
