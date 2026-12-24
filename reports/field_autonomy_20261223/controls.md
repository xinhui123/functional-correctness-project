# How the input binding error was isolated

The supplied control sequence asks for O on Fly and M then N for rope payout and contraction on Fetch. The local Besiege 1.90-25333 profile uses U and H then N. The original XML export leaves these actions at their installed defaults. The first runner successfully logged the requested letters even when the corresponding blocks did not respond.

The [input adapter](../../code/scripts/field_input_adapter.py) reads the named control slots from the installed `Besiege_Data/Controls.xml` and translates the letters during compilation. It preserves the original event order, tick numbers, block shapes, default strength, control settings, game physics, level assets and scoring rules. The game installation and its saved controls remain unchanged. Each new result records the actual command and its timing. The [inventory](../../outputs/fast/fa2/inventory.json) includes the profile hash and control mapping. The driver refuses a changed profile.

| Action | Benchmark key | This laptop | Scheduled ticks |
|---|---|---|---|
| Ascend | O | U | On at 100, off at 1100 |
| Approach well | UpArrow | UpArrow | On at 1, off at 100 |
| Detach | V | V | On at 101, off at 102 |
| Unwind | M | H | On at 103, off at 1100 |
| Contract | N | N | On at 1101, off at 2100 |

## Three excluded diagnostic launches

1. A physical O press during the original Lua O command left the [8-block reference](../../outputs/fast/fa1_input_check/diagnostic.json) grounded. The extra key was held for two seconds, between monitor observations at ticks 189 and 398.
2. Changing only the bound letter in the embedded command to U took the [same airframe](../../outputs/fast/fa1_keycheck/A-2-01-c5.result.json) from 1.02 m to 153.81 m peak height. It gained 153.36 m after the command began and drifted 90.74 m horizontally by the end. It missed the target. The height difference is evidence about the adapter.
3. The corrected H command on the [same Fetch crane](../../outputs/fast/fa1_keycheck/A-1-00-c0.result.json) still produced zero ball rise. One case does not establish that the binding correction solves retrieval.

These observations are excluded from all training, promotion and comparison tables. Nothing was tuned to the diagnostic machine. Because the controls differ, flight improvements against the original survey mix the effect of the simulator adapter with the effect of new designs. Evidence for learning must come from matched policy comparisons under the corrected bindings.

## How the experiment resumed

The first version completed Stage A and charged three more Delivery trials at the beginning of B before stopping. All 91 charges have matching observations. A separate, versioned [driver](../../code/scripts/run_field_bound.py) rebuilds every decision from a cold start. It checks each of the 40 unaffected Stage A receipts against the original telemetry and reuses each one only when the same machine is requested. The controls for these levels contain no key events. All 48 observations on the three affected levels and all three trials in the incomplete B group were excluded. No model state was transferred.

The reduced schedule preserves all reserved qualification and audit groups. It drops the first two development parents on the affected levels, one later B and C parent each, and one D parent each on Fetch and Fly L1. It also drops the interrupted Delivery group. The smaller gear pools were preserved. This is a change to the proposed sample sizes. The original 64-launch limit per level counts invalid starts and the diagnostic launches.

| Level | First version | Diagnostic | Reused | Corrected slots at most | Total launches at most |
|---|---:|---:|---:|---:|---:|
| Delivery L9 | 19 | 0 | 16 | 60 | 63 |
| Fetch L1 | 16 | 1 | 0 | 44 | 61 |
| Fly L1 | 16 | 2 | 0 | 44 | 62 |
| Fly L2 | 16 | 0 | 0 | 48 | 64 |
| Gearing L0 | 8 | 0 | 8 | 8 | 8 |
| Gearing L1 | 16 | 0 | 16 | 33 | 33 |
| Total | 91 | 3 | 40 | 237 | 291 |

## Why Gearing needs a separate comparison

The [socket check](gear_check.json) exhausts the 253 upward two-site pairs from the L0 generator. Of those, 43 provide a path whose center distances are within 0.33 units of the sums of assumed radii 1 and 2.5. The supplied overlap validator rejected all 43. It allowed 11 other pairs. The nearest accepted medium cog was 4.0 units from the target center. On L1 none of the 33 prepared designs met this same contact estimate. The L1 generator explores a bounded subset. These calculations are diagnostic, and neither the assumed radii nor the estimated paths prove tooth engagement. The official geometric check remains active. The contact check does not prove either level impossible.
