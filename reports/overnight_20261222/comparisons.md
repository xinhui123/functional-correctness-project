# Paired development results

Best eligible score by launch count. A dash means no qualifying measurement at that budget or the budget is still in progress. The raw mean includes flagged and unsuccessful measurements. Missing measurements stay missing. Compare only within a task.

[Budget details](budgets.csv) · [Repeat pairs](repeats.csv) · [Vehicle motion](motion.csv) · [Protocol](protocol.md)

| Setting | Arm | Scored | Eligible | Flags | 1 | 2 | 4 | 8 | Raw mean |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| lift_hard | n1/lr | 8 | 2 | 3 | 8,682.40 | 8,682.40 | 8,682.40 | 8,682.40 | 4,202.49 |
| lift_hard | n1/lu | 8 | 0 | 7 | — | — | — | — | 2,879.47 |
| lift_hard | n2/lr | 8 | 2 | 3 | 3,942.64 | 4,210.87 | 4,210.87 | 4,210.87 | 2,737.65 |
| lift_hard | n2/lu | 8 | 0 | 8 | — | — | — | — | 4,286.73 |
| lift_hard | n2/lv | 8 | 3 | 5 | — | — | 4,581.29 | 4,621.69 | 4,264.29 |
| lift_hard | n3/l adaptive | 8 | 5 | 3 | — | — | 4,581.29 | 5,056.65 | 4,535.39 |
| lift_hard | n6/l0a | 8 | 3 | 4 | — | — | 4,612.54 | 4,672.31 | 3,779.33 |
| lift_hard | n6/l0b | 8 | 2 | 5 | — | — | 4,788.16 | 4,788.16 | 3,867.52 |
| lift_hard | n6/l1a | 8 | 4 | 4 | — | — | 4,848.66 | 4,848.66 | 3,730.85 |
| lift_hard | n6/l1b | 8 | 2 | 5 | — | — | 5,109.46 | 5,109.46 | 4,133.92 |
| movement_1 | n4/m1h | 8 | 8 | 0 | 109.10 | 129.90 | 129.90 | 129.90 | 92.34 |
| movement_1 | n4/m1l | 8 | 8 | 0 | 68.30 | 111.70 | 130.10 | 130.10 | 89.09 |
| movement_2 | n4/m2h | 8 | 8 | 0 | 51.50 | 51.50 | 51.50 | 51.50 | 25.35 |
| movement_2 | n4/m2l | 8 | 8 | 0 | 37.10 | 65.20 | 65.20 | 71.10 | 39.45 |
| movement_3 | n4/m3h | 8 | 8 | 0 | 23.50 | 24.90 | 28.40 | 28.40 | 22.18 |
| movement_3 | n4/m3l | 8 | 8 | 0 | 20.50 | 22.50 | 24.90 | 25.40 | 22.57 |
| movement_4 | n4/m4h | 8 | 8 | 0 | 38.00 | 63.30 | 63.30 | 63.30 | 42.23 |
| movement_4 | n4/m4l | 8 | 8 | 0 | 35.40 | 51.60 | 85.30 | 93.80 | 65.56 |
| support_hard | n1/sr | 8 | 1 | 1 | — | — | 1,474.09 | 1,474.09 | 371.76 |
| support_hard | n1/su | 8 | 3 | 0 | 210.31 | 469.45 | 469.45 | 469.45 | 138.17 |
| support_hard | n2/sr | 8 | 3 | 1 | 1,500.00 | 1,500.00 | 1,500.00 | 1,500.00 | 607.98 |
| support_hard | n2/su | 8 | 1 | 0 | — | — | — | 792.37 | 99.05 |
| support_hard | n2/sv | 8 | 6 | 0 | 951.83 | 951.83 | 951.83 | 951.83 | 472.18 |
| support_hard | n3/s adaptive | 8 | 6 | 0 | 951.83 | 951.83 | 951.83 | 951.83 | 622.68 |
| support_hard | n6/s0a | 8 | 7 | 0 | 900.01 | 900.01 | 900.01 | 931.90 | 652.46 |
| support_hard | n6/s0b | 8 | 6 | 0 | 824.26 | 824.26 | 824.26 | 852.17 | 621.18 |
| support_hard | n6/s1a | 8 | 6 | 0 | 824.26 | 911.97 | 911.97 | 947.85 | 508.06 |
| support_hard | n6/s1b | 8 | 6 | 0 | 744.53 | 836.22 | 836.22 | 1,079.41 | 458.23 |

## Same-input sensitivity

For lift_hard, 8 pairs match after normalizing generated identifiers and timestamps. 8 retained the same pass and flag decisions. Mean absolute change was 1,507.91.

For support_hard, 3 pairs match after normalizing generated identifiers and timestamps. 3 retained the same pass and flag decisions. Mean absolute change was 0.00.

An eligible best-of-eight score is a discovery result. It does not estimate success on a new task. The adaptive arm pays for the same four initial evaluations as the fixed arm, even though the native data are shared.
