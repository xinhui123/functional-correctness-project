# Why Gearing L0 and Delivery L9 stalled

This audit uses the [saved RSI attempts](attempts.csv) and an offline check of tabletop placements. No new game or model runs were made. Each level had ten fresh designs with three revisions apiece. A rejected proposal used one of the four attempts. A win required the game's win event. All counts below refer to those main designs unless explicitly stated.

## Gearing L0

30 of 40 proposals failed the overlap check before physics. Each of the ten designs had exactly one simulation. All ten subsequent repairs went back to rejected layouts. Six designs ended with the exact construction tree from their first attempt.

![One of the two layouts, with the powered gear at lower left and target at upper right](../captures/bfr_686bad01a50f/before_top.png)

The gap is visible above the lower right cog. In the ten main simulations the typical angular speeds were 10.69 rad/s for the powered cog (13), 10.69 and 10.72 rad/s for the added cogs (16 and 17), and 0.03 rad/s for the target (14). Each statistic is the median across simulations of that part's median speed over its recorded samples. [Example motion log](../captures/bfr_686bad01a50f/samples.jsonl) · [Other layout](../captures/bfr_eeb6a3927179/before_top.png)

### All 11 accepted placements

The authors' compiler gives a 5 × 5 grid of upward attachment points. Set the powered cog to (0, 0) and the large target to (4, 4) in the tabletop plane. The 23 unused points give 253 unordered pairs. I checked each pair as two type 38 cogs attached directly to the tabletop, using the saved L0 board and the [same validator as the campaign](../../../code/scripts/besiegefield_tasks.py#L51). I verified the point coordinates against the compiler's transforms.

The [released intersection test](../../../baseline/BesiegeField/environments/besiege_tools.py#L954) compares rectangular bounding boxes. For a medium and a large cog the [box widths](../../../baseline/BesiegeField/AgenticCodes/properties/besiege_blocks.json) are 2 and 5. Along at least one tabletop axis, centers must be separated by at least (2 + 5) / 2 = 3.5 units. The next available integer spacing is 4. These boxes approximate the shapes and do not model individual teeth.

| Added position A | Added position B | Distance A to B | Nearest added center to target center | Main simulations |
|---|---|---:|---:|---:|
| (0, 2) | (0, 4) | 2.00 | 4.00 | 6 |
| (0, 2) | (2, 0) | 2.83 | 4.47 | 0 |
| (0, 2) | (3, 0) | 3.61 | 4.12 | 0 |
| (0, 2) | (4, 0) | 4.47 | 4.00 | 0 |
| (0, 3) | (2, 0) | 3.61 | 4.12 | 0 |
| (0, 3) | (3, 0) | 4.24 | 4.12 | 0 |
| (0, 3) | (4, 0) | 5.00 | 4.00 | 0 |
| (0, 4) | (2, 0) | 4.47 | 4.00 | 0 |
| (0, 4) | (3, 0) | 5.00 | 4.00 | 0 |
| (0, 4) | (4, 0) | 5.66 | 4.00 | 0 |
| (2, 0) | (4, 0) | 2.00 | 4.00 | 4 |

Only the first and last rows have a spacing of two units from the powered cog to the first added cog and another two units from there to the second added cog. The earlier [30-level run](../../bf30/20261202_172036_647e6e/results.md) also simulated just these two layouts on L0. The nine other accepted layouts do not have physics results in this audit. Absence of a win does not prove impossibility. Before attributing this result to the model, check whether a known winning L0 board passes the same precheck and triggers the same win condition.

## Delivery L9

Across the earlier six Delivery levels, the numbers of winning designs out of five were 5, 2, 5, 0, 1 and 0 on L1, L2, L3, L4, L8 and L9 respectively. L9 requires the ball to round a 180° turn and pass a low obstacle. The five-second control schedule runs the wheels automatically with no additional steering input. The initial task text gives the turn angle but omits its direction, dimensions and goal coordinates. Later repairs can see screenshots from successful imports.

[Recorded paths](delivery-paths.json) show that of 33 simulated versions, 10 left the ball essentially in place, and only two moved the ball across x = 14.14, halfway from the start lane to the finish lane in the horizontal x direction. This measure helps locate where progress stopped. The game uses a separate trigger to decide wins. The ball starts at (0, 15) in the x–z plane. The finish trigger is centered at (28.285, 2). The reported displacement measures distance from the starting position. Distance to the finish center is a separate diagnostic and can increase during the first part of a correct U-turn.

![End of cycle 28, third repair, with the ball in the return lane](../captures/bfr_58448f678339/after_scene.png)

In cycle 28, repair 3, the ball reached (34.32, 10.99) at 5.00 s. Its recorded endpoint displacement was 34.6 units, the horizontal distance to the finish center was 10.82 units using unrounded coordinates, and the ball was still moving at roughly 12 units/s. The win trigger never fired. [Recorded outcome](../captures/bfr_58448f678339/analysis.json) · [Raw motion](../captures/bfr_58448f678339/samples.jsonl)

### A misleading field in the feedback

In all 33 simulation results and all 30 main repair requests, `target_final` referred to the fixed finish at (28.285, 0.044, 2). The [summary function](../../../code/scripts/besiegefield_tasks.py#L152) takes the last tracked entity, which is the trigger in these records. The [distance calculation](../../../code/scripts/besiegefield_windows_tasks.py#L156) uses the ball separately. The win event is independent of this field.

25 of the 30 requests contained the [motion summary](../../../code/scripts/besiegefield_rsi.py#L249) with the ball under `entity:-3384154052427081208` and the finish under `entity:-5069984004435547123`. Compare [cycle 28's first repair request](../designs/28_m/requests/1/request.json) with the screenshot above from a later repair. The records cannot tell us how the model interpreted these fields. Label the two entities separately and provide progress along the turn alongside the original score in a future comparison.

### Comparison with published results

[BesiegeField, Appendix C.3, Table 4](https://arxiv.org/html/2510.14980v4#A3.T4) gives o3 38 wins in 50 Gearing placements under a repeated placement protocol. The table does not establish the same L0 board and validator. The authors report mean Delivery distance of 29.33 for o3. This statistic cannot establish the fraction that cleared L9.
