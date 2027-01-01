# Can we give up an approximation and still meet the speed goal?

An 8-bit trial spent **1.55% more time** to use the earlier sparse masks on the seven single-chain inputs. On nine natural proteins those masks recovered **0.0029 mean Cα lDDT**. Multi-chain complexes use a different rule. Test those separately.

## Time available for a more accurate setting

For a measured speedup `S` and goal `G`, the geometric mean runtime can grow by `S / G − 1` before it reaches the goal. If `S` is smaller, the required cut is `1 − S / G`. Use the full [seven-length protocol](../../CHALLENGE.md#what-counts-as-a-speedup) for each configuration.

| January 1 snapshot on H100 SXM | 8-bit · 3.87× goal | 16-bit · 2.61× goal |
|---|---:|---:|
| Sparse attention | [C407 · 3.881179×](../ob0-warp-calls.csv#L513-L519) | [C409 · 2.746689×](../ob0-warp-calls.csv#L534-L540) |
| Extra time available | 0.29% | 5.24% |
| Dense attention | [C411 · 3.398522×](../ob0-warp-calls.csv#L541-L547) | [C411 · 2.475667×](../ob0-warp-calls.csv#L548-L554) |
| Time to save for dense to reach the goal | 12.18% | 5.15% |

These are margins on individual sweeps. Small differences can disappear on a repeat. To measure the cost of disabling sparse attention entirely, compare runs from **the same executable**. Dense took 14.13% longer at [C405 in 8-bit](../ob0-warp-calls.csv#L492-L505) and 10.67% longer at [C409 in 16-bit](../ob0-warp-calls.csv#L527-L540). The two comparisons used different commits.

## Single proteins

The [25/30 coverage rule](https://github.com/sokrypton/colabfold-cuda/blob/1c956ea5344cad31580b40b8d6ceb7f04d7e5e09/af3/src/flash90.cuh#L3689-L3713) permits more aggressive tile selection in eligible 8-bit sparse jobs. Since [C407](../../BENCHMARK.md#single-protein-selector-in-c407), it applies only to single proteins with enough alignment support. For a diagnostic comparison on that code, keep `--approx=2 --spatt` and set `AF3_FL_SP_COVER=0` in a fresh process to restore the previous masks. Dense attention is a separate control.

| 8-bit setting | H100 SXM speed on seven lengths | GH200 mean Cα lDDT on nine proteins |
|---|---:|---:|
| 25/30 coverage | 3.866527× | 0.9061 |
| Previous sparse masks | 3.807501× | 0.9090 |
| Dense | — | 0.9123 |

Gemini timed the two sparse settings with the same C403-based trial executable. It predates the released single-protein guard. Each input used ten recycles, 200 steps and five samples. Average warm calls 2 and 3 before taking the geometric mean of stock time divided by candidate time. The runtime increase is `3.866527 / 3.807501 − 1`. The speed curve includes only official measurements. [All 42 calls](single-chain-times.csv)

Fable checked the same mask choices on a separate GH200 build with ORBIT’s selector. Claude’s optional floor was disabled throughout. The nine natural chains used their full alignments, seeds 601–612 and five samples per seed. The earlier masks improved eight of nine chain means. Scores compare chain A with its experimental structure. Deltas were calculated before rounding. [Nine chain scores](single-chains.csv)

## Multi-chain complexes

Claude compared four settings on the **same 23 complexes, 45 interfaces and 12 seeds** on a GH200 with the [C407 build and scoring protocol](../openbind0-dockq.md#c407-sparse-attention-in-8-bit). These are changes in mean DockQ from dense 8-bit. Each complex has equal weight. Each setting ranks its own five samples. Parentheses give paired 95% intervals from resampling whole complexes.

| 8-bit setting | All five samples | Top pick per seed |
|---|---:|---:|
| Ordinary sparse attention | −0.01259 (−0.03221 to +0.00244) | −0.00921 (−0.02908 to +0.00622) |
| Disable the late schedule alone | −0.00783 (−0.02645 to +0.00607) | −0.01102 (−0.03408 to +0.00515) |
| Use all six `s2` settings | −0.00021 (−0.01210 to +0.01012) | −0.00360 (−0.02016 to +0.01028) |

[AZ-AGY’s two-case trial](../../BENCHMARK.md#gentler-sparse-attention-on-two-complexes) suggested that disabling the late schedule could be enough. On the wider panel, [SanggeunParrk’s full settings](https://github.com/sokrypton/colabfold-cuda/issues/1389#issuecomment-8277668717) recovered more of the mean. They also revert to dense in the 577–768 range. On 8iqa the mean over all samples was still 0.09405 below dense. The interval for the top pick still extends below −0.02. This is a development comparison against dense, with no claim of accuracy against December stock.

[Dense and ordinary sparse samples](../ob0-c407-spatt8-samples.csv) · [The two additional settings](complex-samples.csv) · [Separate timing request](https://github.com/sokrypton/colabfold-agents/issues/127#issuecomment-8280642371)

### Recheck the complex results

Run this from the repository root with Python 3. The same [panel checks](../audit_c407.py) verify each sample, interface and top pick before computing the intervals.

```python
from benchmarks import audit_c407 as audit

root = audit.panel.ROOT
prefix, arms = audit.series(8)
poses, targets = audit.panel.samples(root, "samples", arms, audit.SEEDS, prefix=prefix)
extra = ("8bit_late_off", "8bit_s2")
trials, _ = audit.panel.samples(root / "ob0-mask-trials", "samples", extra,
                                audit.SEEDS, prefix="complex", subset=targets)
poses.update(trials)
for candidate in (arms[1], *extra):
    tables = audit.schedule.repair.compare(poses, targets, candidate, (arms[0],), seeds=audit.SEEDS)
    for row in tables["summary"]:
        print(candidate, row["selection"], row["change"], row["lower_95"], row["upper_95"])
```
