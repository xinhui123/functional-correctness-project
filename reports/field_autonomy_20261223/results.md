# Six-level BesiegeField campaign

**Complete** · 233 slots · 233 verified measurements · 1/6 levels won · 7/7 waves closed.

The corrected comparison includes 40 carried observations and 193 new starts. Across the original run, three diagnostics and the corrected version, the experiment used 287 physical starts. All starts count against the per-level limit of 64.

The original pilot stopped after 91 starts. Wrong flight and winch keys affected 48 measurements. Three Stage B Delivery runs were also excluded because their group was incomplete and the model had seen affected outcomes. The other 40 were verified, fixed Stage A trials. [Input check and budget](controls.md) · [Physical diagnostics](diagnostics.md).

Only a native win solves a level. The first win retires it. The best score and the best diagnostic candidate may differ.

| Level | Measured / slots | Wins | Survey peak | New mean | New peak | Design |
|---|---:|---:|---:|---:|---:|---|
| Delivery L9 | 60 / 60 | 0 | 77.70 | 25.84 | [109.90](../../outputs/fast/fa1/trials/A-0-02-c6/msf1bc100347bc/msf1bc100347bc.bsg) | [Progress leader](../../outputs/fast/fa1/trials/A-0-02-c3/mse02811875013/mse02811875013.bsg) |
| Fetch L1 | 44 / 44 | 0 | 6.60 | 0.89 | [5.90](../../outputs/fast/fa2/trials/E1-1-11-c1/ms8f5126ff1546/ms8f5126ff1546.bsg) | [Progress leader](../../outputs/fast/fa2/trials/audit-1-14-p/msc98baba0db12/msc98baba0db12.bsg) |
| Fly L1 | 40 / 40 | 1 | 2.02 | 31.22 | [241.65](../../outputs/fast/fa2/trials/A-2-03-c3/ms7b74afd161a6/ms7b74afd161a6.bsg) | [Winner](../../outputs/fast/fa2/trials/audit-2-14-c0/ms57557a6aadb4/ms57557a6aadb4.bsg) |
| Fly L2 | 48 / 48 | 0 | 1.02 | 22.47 | [117.35](../../outputs/fast/fa2/trials/B-3-04-c5/ms2bd05106995b/ms2bd05106995b.bsg) | [Progress leader](../../outputs/fast/fa2/trials/B-3-04-c2/msd3a7586ffeab/msd3a7586ffeab.bsg) |
| Gearing L0 | 8 / 8 | 0 | 0.00 | 0.00 | [0.00](../../outputs/fast/fa1/trials/A-4-00-p/ms9d3ef00c0380/ms9d3ef00c0380.bsg) | [Progress leader](../../outputs/fast/fa1/trials/A-4-00-c0/ms6801ede3be1f/ms6801ede3be1f.bsg) |
| Gearing L1 | 33 / 33 | 0 | 0.00 | 0.00 | [0.00](../../outputs/fast/fa1/trials/A-5-00-p/msf162599a1ab3/msf162599a1ab3.bsg) | [Progress leader](../../outputs/fast/fa2/trials/B-5-05-p/msf12a6c9bb8c0/msf12a6c9bb8c0.bsg) |

![Measured trajectories and supplied target positions](paths.png)


### Fly L1 entered its target

[18-block winner](../../outputs/fast/fa2/trials/audit-2-14-c0/ms57557a6aadb4/ms57557a6aadb4.bsg) · [Native event](../../outputs/fast/fa2/captures/ms57557a6aadb4/events.jsonl) · 5.39 s · 159.76 m.

The policies that picked this child were A, C, D, U0, U1, U2, disabled, tuning1, tuning2, uniform. Other choices came from B, permuted. Physical testing used a separate seeded order.

The parent peaked at 1.02 m. Reversing the eight arm-mounted flying blocks left the central flying block and frame unchanged. The root entered the trigger at tick 539. The higher-scoring 241.65 m machine missed the trigger.

## Learning evidence

58 parent groups with choices. 174 measured repairs. The first four waves supply training. Qualification and audit outcomes are excluded from learning. All versions see the same legal construction vocabulary.

Each row in [paired comparisons](paired.csv) gives a virtual choice among physically measured alternatives in that wave. A different top choice can change progress even with zero extra wins. Development groups are selected adaptively. Compare choices within groups and avoid comparing raw success rates across surviving tasks.

Generation 1 proposed penalty 8.0 to 1.0. The proposal ranked first without a tie.

Generation 2 proposed penalty 1.0 to 36.0. Disabling the first edit preserved the second nomination. The proposal ranked first without a tie.

Retained **U0**. A promotion requires a unique proposal and positive native success gains against all matched controls. Two generations also require a changed second decision under ablation. Neither progress nor the best machine can substitute for that evidence.

### Independent audit choices

| Ranking vs fixed A | Groups | Different choices | Net win range | Mean progress difference |
|---|---:|---:|---:|---:|
| B | 7 | 2 | -1 to -1 | -0.13754 |
| C | 7 | 1 | 0 to 0 | -0.00034 |
| D | 7 | 1 | 0 to 0 | -0.00034 |
| U1 | 7 | 0 | 0 to 0 | 0.00000 |
| U2 | 7 | 1 | 0 to 0 | -0.00034 |
| disabled | 7 | 1 | 0 to 0 | -0.00034 |
| permuted | 7 | 3 | -1 to -1 | -0.20238 |
| tuning2 | 7 | 0 | 0 to 0 | 0.00000 |
| uniform | 7 | 3 | 0 to 0 | -0.04966 |

The audit covers only settings still active with available designs. Net wins compare the two policies on identical alternatives. An incomplete pair contributes conservative bounds. Mean progress differences use observed pairs and are descriptive.

## Comparability

The [paper, Appendix C.3, Table 4](https://arxiv.org/html/2510.14980v4) reports family summaries. Its highest model mean and maximum were 31.09 m and 39.20 m for Flying, and 32.57 m and 45.80 m for Delivery. Gearing reports up to 45 successes per 50 attempts. Picking was excluded from the main benchmark. No separate published baseline for this exact six-level subset was identified.

Our deployment uses the supplied Windows levels and controls. Delivery and Fetch measure payload displacement, Fly measures maximum root height, and Gearing uses a binary win. These known levels have different difficulty, budgets and early termination from the paper. Treat its figures as references only.

Across 88 corrected flight trials, the attempt-weighted mean height was 26.45 m and the peak was 241.65 m. A selected maximum and an average over attempts answer different questions. The number of launch opportunities also varied by task.

[Reproduce](REPRODUCE.md) · [Plan](README.md) · [Machines](machines.zip) · [Decision replay](choices.zip) · [Per launch](measurements.csv) · [Level summary](coverage.csv) · [Local run](../../outputs/fast/fa2/)

233 measurements checked against raw telemetry, game events and scene records.
