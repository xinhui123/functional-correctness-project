# Shared top-two selections

These are the best eligible machines per setting from the first two choices of both the unedited updater and the two-edit research copy. Settings without a successful pick are omitted. All measurements used Windows Besiege 1.90-25333.

| Setting | Evaluated machine | Blocks | Original score |
|---|---|---:|---:|
| delivery-l2 | [msf19a47a2738c.bsg](delivery-l2/msf19a47a2738c.bsg) | 34 | 46.20 m |
| delivery-l4 | [mse494e6dc9c88.bsg](delivery-l4/mse494e6dc9c88.bsg) | 42 | 46.10 m |
| delivery-l8 | [msc8a66ee37102.bsg](delivery-l8/msc8a66ee37102.bsg) | 40 | 30.40 m |
| lift-l3 | [mcf1c45ea036a949_sim.bsg](lift-l3/mcf1c45ea036a949_sim.bsg) | 11 | 14,533.69 m |
| lift-l2 | [mc98b7ca8698c749_sim.bsg](lift-l2/mc98b7ca8698c749_sim.bsg) | 10 | 14,863.74 m |

Each Lift folder includes the original construction JSON, ordinary BSG, and instrumented BSG ending in _sim.bsg. The latter was tested in Barren Expanse for 30 seconds using the benchmark observer, water strength 4 and tracking seed 20261222. The confirmation file records five additional launches. The original measurement is excluded from their median. The game slider can change the benchmark strength if edited manually.

Delivery folders contain the machine with embedded controls and its program. Scores are payload endpoint displacement on the named released level. Only a game-confirmed win can appear here. These are single observations.

Use the existing project runner for instrumented files, which contain Lua and identifiers used by the scorer. To avoid reusing measurement identifiers, start fresh trials from copies. Reading a BSG alone does not reproduce these metrics. The evidence files include checksums and original receipt paths relative to the research checkout.
