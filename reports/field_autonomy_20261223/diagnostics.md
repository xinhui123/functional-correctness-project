# What moved in Besiege

The historical survey and autonomous run use different machines, trial counts and input bindings. The original O and M controls did not match this laptop’s flight and unwind keys. Each pair of rows compares physical behavior on the same level. Diagnostic quantities are computed retrospectively from raw trajectories. Only the game can award a win. The groups were selected adaptively, so these descriptive numbers cannot establish statistical significance.

| Level | Source | Runs | Wins | Mean score | Peak score | Mean progress | Best progress |
|---|---|---:|---:|---:|---:|---:|---:|
| Delivery L9 | survey | 47 | 0 | 25.21 | 77.70 | 0.3968 | 0.7991 |
| Delivery L9 | pilot | 60 | 0 | 25.84 | 109.90 | 0.3622 | 0.7672 |
| Fetch L1 | survey | 29 | 0 | 1.69 | 6.60 | 0.0917 | 0.2572 |
| Fetch L1 | pilot | 44 | 0 | 0.89 | 5.90 | 0.1063 | 0.5198 |
| Fly L1 | survey | 15 | 0 | 1.49 | 2.02 | 0.0000 | 0.0001 |
| Fly L1 | pilot | 40 | 1 | 31.22 | 241.65 | 0.1581 | 0.9606 |
| Fly L2 | survey | 3 | 0 | 1.02 | 1.02 | 0.0000 | 0.0001 |
| Fly L2 | pilot | 48 | 0 | 22.47 | 117.35 | 0.1516 | 0.6709 |
| Gearing L0 | survey | 2 | 0 | 0.00 | 0.00 | 0.0966 | 0.1025 |
| Gearing L0 | pilot | 8 | 0 | 0.00 | 0.00 | 0.0345 | 0.0603 |
| Gearing L1 | survey | 3 | 0 | 0.00 | 0.00 | 0.2697 | 0.2821 |
| Gearing L1 | pilot | 33 | 0 | 0.00 | 0.00 | 0.3466 | 0.9977 |

## Same machine and schedule with corrected key bindings

These [paired Stage A trials](paired_controls.csv) used identical construction programs on the same supplied level. The comparison uses the original and corrected measurements of those machines. No learned ranking chose these pairs. A single repeat per input also includes simulator variability.

| Level | Pairs | Mean before | Mean after | Higher | Equal | Lower |
|---|---:|---:|---:|---:|---:|---:|
| Fetch L1 | 8 | 0.80 | 0.40 | 0 | 7 | 1 |
| Fly L1 | 8 | 1.40 | 79.05 | 4 | 4 | 0 |
| Fly L2 | 8 | 1.40 | 16.68 | 2 | 6 | 0 |

Distances for Fly use the supplied trigger position as a reference. A trigger has spatial extent. The game determines entry.

## [Delivery L9](trajectory_0.csv)

**Survey** — The highest displacement, 77.7 m, ended at x 69.9, y 2.9, z 49.0 m. The closest sampled approach to the approximate goal center was 13.01 m (msd37ec61d55a4). The largest ordered route fraction was 84.5%. The route measure uses a tolerance around waypoints.

**Pilot** — The highest displacement, 109.9 m, ended at x 33.9, y 2.9, z 119.6 m. The closest sampled approach to the approximate goal center was 13.83 m (A-0-02-c3). The largest ordered route fraction was 84.0%. The route measure uses a tolerance around waypoints.


## [Fetch L1](trajectory_1.csv)

**Survey** — Maximum payload rise was 0.096 m. The closest gripper center came within 3.90 m (mseb2abf93d58b). The lowest recorded gripper height was 0.45 m. 0 trials had a gripper within 3 m of the payload at or after tick 1100.

**Pilot** — Maximum payload rise was 5.729 m. The closest gripper center came within 3.25 m (B-1-04-c1). The lowest recorded gripper height was 0.45 m. 0 trials had a gripper within 3 m of the payload at or after tick 1100.


## [Fly L1](trajectory_2.csv)

**Survey** — The O command was logged at tick 100 in 15/15 trials. The maximum rise from that tick was 0.0002 m (ms8584b577bad7). 0 machines rose more than 20 cm. 0 reached the trigger elevation. The nearest sampled root was 157.98 m from the trigger position. 8 designs included a type 14 local +Z axis pointing up and 7 included one pointing down. A logged command alone does not establish that a block generated thrust.

**Pilot** — The U command was logged at tick 100 in 40/40 trials. The maximum rise from that tick was 241.1953 m (A-2-03-c3). 16 machines rose more than 20 cm. 2 reached the trigger elevation. The nearest sampled root was 5.57 m from the trigger position. 36 designs included a type 14 local +Z axis pointing up and 25 included one pointing down. A logged command alone does not establish that a block generated thrust.


## [Fly L2](trajectory_3.csv)

**Survey** — The O command was logged at tick 100 in 3/3 trials. The maximum rise from that tick was 0.0002 m (msc94591cfdafd). 0 machines rose more than 20 cm. 0 reached the trigger elevation. The nearest sampled root was 138.98 m from the trigger position. 3 designs included a type 14 local +Z axis pointing up and 0 included one pointing down. A logged command alone does not establish that a block generated thrust.

**Pilot** — The U command was logged at tick 100 in 48/48 trials. The maximum rise from that tick was 116.8929 m (B-3-04-c5). 27 machines rose more than 20 cm. 0 reached the trigger elevation. The nearest sampled root was 36.44 m from the trigger position. 45 designs included a type 14 local +Z axis pointing up and 24 included one pointing down. A logged command alone does not establish that a block generated thrust.


## [Gearing L0](trajectory_4.csv)

**Survey** — The largest net drive and target rotation magnitudes relative to the board were 42.20 and 0.11 rad. 0 trials turned the target more than 1 radian. The strongest target movement was ms3fa0fe8a968b. Angles measure motion only.

**Pilot** — The largest net drive and target rotation magnitudes relative to the board were 42.93 and 0.04 rad. 0 trials turned the target more than 1 radian. The strongest target movement was A-4-00-c0. Angles measure motion only.


## [Gearing L1](trajectory_5.csv)

**Survey** — The largest net drive and target rotation magnitudes relative to the board were 42.09 and 0.41 rad. 0 trials turned the target more than 1 radian. The strongest target movement was ms65adb35e4e3f. Angles measure motion only.

**Pilot** — The largest net drive and target rotation magnitudes relative to the board were 43.62 and 2.41 rad. 5 trials turned the target more than 1 radian. The strongest target movement was B-5-05-p. Angles measure motion only.
