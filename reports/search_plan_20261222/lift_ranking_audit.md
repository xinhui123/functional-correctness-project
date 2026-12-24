# Why the ordinary Lift L3 ranking misses tilted designs

22 December 2026 · Read-only check of candidate generation and saved measurements · [Experiment plan](README.md)

**Every one of the 130 layout winners had a zero-degree cannon tilt.** The appearance of an eight-cannon, −4° machine in the physics queue came from a separate branch of the [mixed policy](../../code/scripts/machine_campaign.py#L196). The ordinary ranking cannot currently discover that recipe.

## What the ranker sees

The [Lift grid](../../code/scripts/mechanism_search.py#L49) groups the Hard candidates by number of cannon pairs, spacing, rail radius and ties. Within a group the mass and structural penalty are fixed. The [shortlist](../../code/scripts/mechanism_search.py#L276) retains the highest predicted score in that group before applying its diversity rule.

The angle-dependent part of the score is proportional to `(1.6 + 12.16 × heat) × cos(tilt)`. The estimated heat is at most 1. Every Hard group contains a perfectly aligned neutral option with height parameter 175, offset 0 and tilt 0°. That option has heat 1 and cosine 1. Any nonzero tilt in the grid has a smaller cosine and cannot improve on perfect alignment. The estimate gives no credit for how rotation might affect stability over a 30-second flight.

| Hard grid stage | Total parameter combinations | With nonzero tilt |
|---|---:|---:|
| Before geometry validation | 914,940 | 861,120 |
| Highest priority per layout | 130 | 0 |

Two distinct restrictions matter. The successful design uses heater offset −5, which lies outside the ordinary grid's step of 3. Even adding that offset would leave the neutral option first under the current score.

## What the simulator measured

These [three archived flights](../../outputs/fast/flight/plan.json) all used 44 blocks, the same base layout, the same four tracked IDs and seed 63 in the old flat editor. Heater offset is in the integer units of the program.

| Input | Tilt | Offset | Earlier maximum height |
|---|---:|---:|---:|
| [lh0](../../outputs/fast/flight/lh0/receipt.json) | 0° | 0 | 269.49 m |
| [lh2](../../outputs/fast/flight/lh2/receipt.json) | +4° | +5 | 1,489.37 m |
| [lh3](../../outputs/fast/flight/lh3/receipt.json) | −4° | −5 | 1,489.91 m |

The two tilted flights reversed near the editor ceiling. The [same lh3 export in Barren Expanse](../../outputs/fast/all1/003/receipt.json) reached 7,347.13 m. All three figures in the table are individual trials, with ceiling interference on two. Tilt and heater placement changed together. These runs cannot isolate spin as the cause or rank the two signs fairly. Seed 63 was selected for telemetry coverage.

## How to verify the counts

From the repository's project directory, use the BuildArena Python environment. This only enumerates the cheap scores in memory.

```python
import sys
import numpy as np
from collections import Counter

sys.path.insert(0, "code/scripts")
from mechanism_search import lift_grid, shortlist

result = shortlist("lift", "hard", pool=10000)
tilted = sum(int(np.count_nonzero(columns[2]))
             for _, columns, _ in lift_grid("hard"))
print(result["configurations"], tilted)
print(Counter(r["params"][-1] for r in result["candidates"]))
```

## What to test

First compare neutral and both signed variants in Barren Expanse under the same predeclared tracking schedule. Then compare the existing one-per-layout selection against retaining representatives of neutral, positive and negative tilts within a fixed shortlist size. Use identical candidate pools and physics budgets, with matched heater placements where possible. Record eligible 30-second peak, pass rate, flags and repeat variability. If testing MCTS, give it the same mechanisms and evaluator, and count both cheap evaluations and game launches.

The [earlier MCTS results](../../outputs/mcts/l3_20261211_124238_fc96/reports/final/results.md) diagnose a separate issue. The [construction rules](../../code/scripts/buildarena_mcts_design.py#L118) allowed at most three cannons and quarter-turn mounting choices. The eight-cannon example was unreachable. Each search had only two physical trials. Its best measured Lift height across all L3 arms was 9.23 m, well below the ceiling. Changing the tree policy alone could not generate this example.
