# Besiege development results and blueprints

Links on numbers open the exact evaluation blueprint, including its instrumentation. Use the original game setup and assigned level. Check the linked ledger for phase, repeats, rejected starts and individual results.

## BuildArena

Each row pools search and guided engineering trials on familiar settings. It excludes equipment checks, sustained-drive diagnostics, model replays and confirmation trials. Eligible means a native pass without a flag. The comparison uses five archived final instructions per setting, reconstructed on this machine. Two historical Transport L2 inputs were unbuildable. The search usually has more launches than the controls. Compare policies separately at fixed budgets.

Lift L1 reports effective propulsion. Lift L2 and L3 report height in metres. Support reports threshold load. Transport reports maximum displacement in metres. Its route column shows eligible arrivals within 2 m and the best distance among those arrivals. L3 requires a subsequent return within 2 m.

| Setting | Eligible / launched | Peak | Parts | Routes · peak | Sol peak |
|---|---:|---:|---:|---:|---:|
| lift_soft | 13/14 | [5.22](../../outputs/fast/n7/radials/machines/lift_soft_mcts_native_0_sim/simulation/mc3252f9051ea943/mc3252f9051ea943_sim.bsg) | 10 | — | [4.70](../../outputs/fast/n8/lift_soft/machines/lift_soft_sol_native_0_sim/simulation/mc0101f8617a6649/mc0101f8617a6649_sim.bsg) |
| lift_medium | 56/76 | [14,858.55](../../outputs/fast/n7/tunem/machines/lift_medium_mcts_native_0_sim/simulation/mcb286c89859d74a/mcb286c89859d74a_sim.bsg) | 10 | — | [3,431.22](../../outputs/fast/n8/lift_medium/machines/lift_medium_sol_native_0_sim/simulation/mcb3c8a90070e745/mcb3c8a90070e745_sim.bsg) |
| lift_hard | 98/176 | [13,783.66](../../outputs/fast/n7/tightenh/machines/lift_hard_mcts_native_0_sim/simulation/mc7861df5e205944/mc7861df5e205944_sim.bsg) | 7 | — | [10,923.10](../../outputs/fast/n8/lift_hard/machines/lift_hard_sol_native_0_sim/simulation/mc9089b932aac14b/mc9089b932aac14b_sim.bsg) |
| support_soft | 12/24 | [1,500.00](../../outputs/fast/n7/girders/machines/support_soft_mcts_native_0_sim/simulation/mc6c84e519d2464b/mc6c84e519d2464b_sim.bsg) | 217 | — | [796.35](../../outputs/fast/n8/support_soft/machines/support_soft_sol_native_0_sim/simulation/mc82c72a1d9fe340/mc82c72a1d9fe340_sim.bsg) |
| support_medium | 16/24 | [1,500.00](../../outputs/fast/n7/scaledm/machines/support_medium_mcts_native_0_sim/simulation/mc4e0e496aa2364d/mc4e0e496aa2364d_sim.bsg) | 228 | — | [581.07](../../outputs/fast/n8/support_medium/machines/support_medium_sol_native_0_sim/simulation/mc710986361c8d45/mc710986361c8d45_sim.bsg) |
| support_hard | 66/100 | [1,500.00](../../outputs/fast/n2/sr/machines/support_hard_mcts_native_0_sim/simulation/mcf4a1c4fe20f247/mcf4a1c4fe20f247_sim.bsg) | 398 | — | [493.37](../../outputs/fast/n8/support_hard/machines/support_hard_sol_native_0_sim/simulation/mcf3cdea0a92ec4e/mcf3cdea0a92ec4e_sim.bsg) |
| transport_soft | 20/29 | [14.92](../../outputs/fast/n7/drives/machines/transport_soft_mcts_native_0_sim/simulation/mcf31d5695de6e4b/mcf31d5695de6e4b_sim_1.bsg) | 16 | 16 · [14.87](../../outputs/fast/n7/drives/machines/transport_soft_mcts_native_0_sim/simulation/mca2b8a820e1334b/mca2b8a820e1334b_sim_1.bsg) | [16.33](../../outputs/fast/n8/transport_soft/machines/transport_soft_sol_native_0_sim/simulation/mc0b17aad9b74446/mc0b17aad9b74446_sim_1.bsg) |
| transport_medium | 13/25 | [41.58](../../outputs/fast/n7/drivem/machines/transport_medium_mcts_native_0_sim/simulation/mc9a144d426f9840/mc9a144d426f9840_sim_1.bsg) | 45 | 10 · [39.68](../../outputs/fast/n7/drivem/machines/transport_medium_mcts_native_0_sim/simulation/mceb44d40a29bf43/mceb44d40a29bf43_sim_1.bsg) | — |
| transport_hard | 24/33 | [38.23](../../outputs/fast/n7/driveh/machines/transport_hard_mcts_native_0_sim/simulation/mc9e2c8379950246/mc9e2c8379950246_sim_1.bsg) | 59 | 14 · [24.66](../../outputs/fast/n7/driveh/machines/transport_hard_mcts_native_0_sim/simulation/mca8c5df31780348/mca8c5df31780348_sim_1.bsg) | [17.33](../../outputs/fast/n8/transport_hard/machines/transport_hard_sol_native_0_sim/simulation/mc7881e05f700f41/mc7881e05f700f41_sim_1.bsg) |

## Exact-input confirmation

The median and range use eligible repeats only. The discovery run is excluded. Identical numerical traces can occur under distinct launch IDs.

Transport checks count eligible routes ending within 2 m of the requested endpoint. Support checks count eligible repeats that never dropped below 4 m. The load can reach 1,500 before the end of the run.

| Setting | Source | Discovery | Valid repeats | Median | Range | Distinct traces | Additional check |
|---|---|---:|---:|---:|---:|---:|---|
| lift_hard | [n7/tightenh/lh6](../../outputs/fast/n7/tightenh/machines/lift_hard_mcts_native_0_sim/simulation/mc7861df5e205944/mc7861df5e205944_sim.bsg) | 13,783.66 | 5/5 | 13,779.66 | 13,777.41 – 13,784.25 | 5 | — |
| lift_hard | [n7/compacth/lh7](../../outputs/fast/n7/compacth/machines/lift_hard_mcts_native_0_sim/simulation/mc27f0725d81924b/mc27f0725d81924b_sim.bsg) | 8,873.37 | 3/3 | 8,036.09 | 8,000.29 – 8,321.28 | 3 | — |
| lift_hard | [n7/transferh/lh2](../../outputs/fast/n7/transferh/machines/lift_hard_mcts_native_0_sim/simulation/mce5c891068a6941/mce5c891068a6941_sim.bsg) | 9,780.50 | 3/3 | 9,121.76 | 8,586.28 – 9,374.40 | 3 | — |
| lift_hard | [n1/lr/lh0](../../outputs/fast/n1/lr/machines/lift_hard_mcts_native_0_sim/simulation/mc6cc1131a671a47/mc6cc1131a671a47_sim.bsg) | 8,682.40 | 3/3 | 9,358.86 | 8,981.07 – 9,358.86 | 2 | — |
| lift_hard | [n7/microh/lh4](../../outputs/fast/n7/microh/machines/lift_hard_mcts_native_0_sim/simulation/mc19ea9a1db1b248/mc19ea9a1db1b248_sim.bsg) | 11,764.14 | 5/5 | 11,758.74 | 11,754.84 – 11,764.49 | 4 | — |
| lift_hard | [n7/spacerh/lh4](../../outputs/fast/n7/spacerh/machines/lift_hard_mcts_native_0_sim/simulation/mc5da5531ec05e4a/mc5da5531ec05e4a_sim.bsg) | 12,343.30 | 5/5 | 12,328.79 | 12,324.15 – 12,354.49 | 5 | — |
| support_hard | [n1/sr/sh2](../../outputs/fast/n1/sr/machines/support_hard_mcts_native_0_sim/simulation/mcf98c0e54985046/mcf98c0e54985046_sim.bsg) | 1,474.09 | 3/5 | 1,482.06 | 1,450.17 – 1,500.00 | 5 | 0 held throughout |
| support_hard | [n2/sr/sh0](../../outputs/fast/n2/sr/machines/support_hard_mcts_native_0_sim/simulation/mcf4a1c4fe20f247/mcf4a1c4fe20f247_sim.bsg) | 1,500.00 | 2/3 | 1,489.03 | 1,478.07 – 1,500.00 | 3 | 0 held throughout |
| support_hard | [n7/scaledh/sh6](../../outputs/fast/n7/scaledh/machines/support_hard_mcts_native_0_sim/simulation/mc3dffd573affe46/mc3dffd573affe46_sim.bsg) | 1,500.00 | 3/3 | 1,326.58 | 1,322.59 – 1,330.57 | 3 | 0 held throughout |
| support_hard | [n7/bearingh/sh3](../../outputs/fast/n7/bearingh/machines/support_hard_mcts_native_0_sim/simulation/mc710b84e48aa34c/mc710b84e48aa34c_sim.bsg) | 1,346.51 | 3/3 | 1,434.22 | 1,314.62 – 1,500.00 | 3 | 0 held throughout |
| support_hard | [n7/girderh/sh5](../../outputs/fast/n7/girderh/machines/support_hard_mcts_native_0_sim/simulation/mcfa6a52360f7a48/mcfa6a52360f7a48_sim.bsg) | 1,500.00 | 3/3 | 1,482.06 | 1,470.10 – 1,500.00 | 3 | 1 held throughout |
| lift_soft | [n5/eng/ls0](../../outputs/fast/n5/eng/machines/lift_soft_mcts_native_0_sim/simulation/mc463f640e134a42/mc463f640e134a42_sim.bsg) | 4.96 | 3/3 | 4.96 | 4.96 – 4.96 | 2 | — |
| lift_soft | [n7/radials/ls0](../../outputs/fast/n7/radials/machines/lift_soft_mcts_native_0_sim/simulation/mc3252f9051ea943/mc3252f9051ea943_sim.bsg) | 5.22 | 3/3 | 5.22 | 5.22 – 5.22 | 3 | — |
| lift_medium | [n7/tunem/lm3](../../outputs/fast/n7/tunem/machines/lift_medium_mcts_native_0_sim/simulation/mcb286c89859d74a/mcb286c89859d74a_sim.bsg) | 14,858.55 | 5/5 | 14,841.48 | 14,788.43 – 14,850.45 | 5 | — |
| lift_medium | [n7/gpma/lm1](../../outputs/fast/n7/gpma/machines/lift_medium_mcts_native_0_sim/simulation/mc2963f0bdff5a4c/mc2963f0bdff5a4c_sim.bsg) | 9,553.71 | 3/3 | 7,815.53 | 7,573.64 – 7,987.25 | 3 | — |
| lift_medium | [n7/radialm/lm1](../../outputs/fast/n7/radialm/machines/lift_medium_mcts_native_0_sim/simulation/mccd54588af1ea4e/mccd54588af1ea4e_sim.bsg) | 14,301.78 | 5/5 | 14,255.79 | 14,164.80 – 14,393.04 | 5 | — |
| lift_medium | [n7/shorter/lm0](../../outputs/fast/n7/shorter/machines/lift_medium_mcts_native_0_sim/simulation/mcadf08f6e40f14a/mcadf08f6e40f14a_sim.bsg) | 7,311.81 | 3/3 | 6,271.85 | 5,115.64 – 7,910.97 | 3 | — |
| transport_hard | [n7/brakeh/th2](../../outputs/fast/n7/brakeh/machines/transport_hard_mcts_native_0_sim/simulation/mc3e49027f700d4c/mc3e49027f700d4c_sim_1.bsg) | 15.20 | 3/3 | 15.22 | 15.02 – 15.48 | 3 | 3 end in zone · worst error 1.46 m |
| transport_medium | [n7/brakem/tm2](../../outputs/fast/n7/brakem/machines/transport_medium_mcts_native_0_sim/simulation/mc5b1288ec71444a/mc5b1288ec71444a_sim_1.bsg) | 14.59 | 3/3 | 14.75 | 14.51 – 14.95 | 3 | 3 end in zone · worst error 0.42 m |
| transport_soft | [n7/brakes/ts1](../../outputs/fast/n7/brakes/machines/transport_soft_mcts_native_0_sim/simulation/mc2f1662eacd8d49/mc2f1662eacd8d49_sim_1.bsg) | 14.04 | 3/3 | 14.04 | 13.76 – 14.04 | 3 | 3 end in zone · worst error 0.42 m |
| support_medium | [n7/scaledm/sm7](../../outputs/fast/n7/scaledm/machines/support_medium_mcts_native_0_sim/simulation/mcf34748b344cb4a/mcf34748b344cb4a_sim.bsg) | 1,500.00 | 2/3 | 1,500.00 | 1,500.00 – 1,500.00 | 3 | 0 held throughout |
| support_medium | [n7/bearingm/sm2](../../outputs/fast/n7/bearingm/machines/support_medium_mcts_native_0_sim/simulation/mc09d1c7167ef547/mc09d1c7167ef547_sim.bsg) | 1,362.46 | 3/3 | 1,306.65 | 549.18 – 1,342.53 | 3 | 0 held throughout |
| support_medium | [n7/scaledm/sm0](../../outputs/fast/n7/scaledm/machines/support_medium_mcts_native_0_sim/simulation/mc4e0e496aa2364d/mc4e0e496aa2364d_sim.bsg) | 1,500.00 | 3/3 | 1,500.00 | 1,500.00 – 1,500.00 | 3 | 0 held throughout |
| support_medium | [n7/bearingm/sm4](../../outputs/fast/n7/bearingm/machines/support_medium_mcts_native_0_sim/simulation/mca5e896ca9f7c44/mca5e896ca9f7c44_sim.bsg) | 1,398.34 | 3/3 | 1,290.70 | 1,226.91 – 1,398.34 | 3 | 0 held throughout |
| support_soft | [n7/scaleds/ss3](../../outputs/fast/n7/scaleds/machines/support_soft_mcts_native_0_sim/simulation/mc1f1ceb6df85c4c/mc1f1ceb6df85c4c_sim.bsg) | 1,500.00 | 0/3 | — | — – — | 3 | 0 held throughout |
| support_soft | [n7/scaleds/ss0](../../outputs/fast/n7/scaleds/machines/support_soft_mcts_native_0_sim/simulation/mc9c19f2ec64ce49/mc9c19f2ec64ce49_sim.bsg) | 1,500.00 | 1/3 | 1,500.00 | 1,500.00 – 1,500.00 | 3 | 0 held throughout |
| support_soft | [n7/bearings/ss5](../../outputs/fast/n7/bearings/machines/support_soft_mcts_native_0_sim/simulation/mc6e83f536ff7e46/mc6e83f536ff7e46_sim.bsg) | 1,438.21 | 1/3 | 1,500.00 | 1,500.00 – 1,500.00 | 3 | 0 held throughout |
| support_soft | [n7/girders/ss7](../../outputs/fast/n7/girders/machines/support_soft_mcts_native_0_sim/simulation/mc6c84e519d2464b/mc6c84e519d2464b_sim.bsg) | 1,500.00 | 1/3 | 1,500.00 | 1,500.00 – 1,500.00 | 3 | 0 held throughout |

## BesiegeField

Attempted 30 of 30 settings. Of the 19 supplied levels with win or progress triggers, search has wins on 13 (13 excluding exact archive matches). Archived Sol has wins on 9. Movement L1–4 and Catapult L1–7 lack win triggers. A dash in the win column marks these score-only levels.

Review [Catapult L9 through L11](rings.csv) separately. These levels produced native wins, but the trajectories do not confirm a centered forward crossing at every ring before the capture ends. Excluding these levels leaves 10 winning settings.

Each Sol sample allowed repairs. The Sol peak uses all measured revisions. A peak score can occur on a failed run. Win counts link to an actual scene win. A down arrow indicates that a smaller value is better. An asterisk marks a design also present in the archive. Confirmation launches are excluded from discovery scores.

| Level | Launches | Wins | Peak | Sol peak | Sol samples with win |
|---|---:|---:|---:|---:|---:|
| car_level1 | 32 | — | [130.10](../../outputs/fast/n4/m1l/m13/mscfc4d3f43c74.bsg) | 118.10 | — |
| car_level2 | 32 | — | [76.10](../../outputs/fast/field/roadprior__car_level2/3/ms9fd377815d10.bsg) | 67.70 | — |
| car_level3 | 32 | — | [70.40](../../outputs/fast/field/roadprior__car_level3/2/ms33afac3a08eb.bsg) | 38.90 | — |
| car_level4 | 32 | — | [93.80](../../outputs/fast/n4/m4l/m47/ms50226496cba0.bsg) | 84.80 | — |
| car_level5 | 3 | [3](../../outputs/fast/field/car_level5/1/ms2b234faf58e9.bsg) | [175.20](../../outputs/fast/field/car_level5/1/ms2b234faf58e9.bsg) | 174.70 | 2/5 |
| catapult_level1 | 99 | — | [90.34](../../outputs/fast/field/pivot1__catapult_level1/12/ms9bfe2bb4f3b8.bsg) | 55.16 | — |
| catapult_level2 | 10 | — | [66.15](../../outputs/fast/field/aim2__catapult_level2/1/ms76184bb3f28b.bsg) | 79.48 | — |
| catapult_level3 | 6 | — | [61.75](../../outputs/fast/field/aim1__catapult_level3/0/ms852f4cb7dcd1.bsg) | 39.41 | — |
| catapult_level4 | 6 | — | [69.83](../../outputs/fast/field/aim1__catapult_level4/1/msfee77044c5f1.bsg) | 28.50 | — |
| catapult_level5 | 10 | — | [67.50](../../outputs/fast/field/aim2__catapult_level5/1/ms412ee48b1edc.bsg) | 56.40 | — |
| catapult_level6 | 6 | — | [67.27](../../outputs/fast/field/aim1__catapult_level6/1/msa1cf0330b91b.bsg) | 63.13 | — |
| catapult_level7 | 10 | — | [59.80](../../outputs/fast/field/aim2__catapult_level7/1/msa59efec91989.bsg) | 62.44 | — |
| catapult_level8 ↓ | 6 | [2](../../outputs/fast/field/aim1__catapult_level8/0/ms85e34c80d576.bsg) | [9.70](../../outputs/fast/field/aim1__catapult_level8/0/ms85e34c80d576.bsg) | 10.30 | 2/5 |
| catapult_level9 ↓ | 10 | [2](../../outputs/fast/field/aim1__catapult_level9/0/ms297ba6ff373a.bsg) | [10.60](../../outputs/fast/field/aim1__catapult_level9/0/ms297ba6ff373a.bsg) | 12.80 | 0/5 |
| catapult_level10 ↓ | 10 | [1](../../outputs/fast/field/aim2__catapult_level10/1/ms2ddf1de2a884.bsg) | [11.30](../../outputs/fast/field/aim2__catapult_level10/1/ms2ddf1de2a884.bsg) | 19.00 | 0/5 |
| catapult_level11 ↓ | 10 | [4](../../outputs/fast/field/aim2__catapult_level11/0/ms8b8ca4f65271.bsg) | [16.20](../../outputs/fast/field/aim2__catapult_level11/0/ms8b8ca4f65271.bsg) | 25.70 | 0/5 |
| delivery_level1 | 10 | [9](../../outputs/fast/field/roads2__delivery_level1/0/ms5a3d9f82557e.bsg) | [46.40](../../outputs/fast/field/roads2__delivery_level1/0/ms5a3d9f82557e.bsg) | 46.30 | 5/5 |
| delivery_level2 | 10 | [3](../../outputs/fast/field/roads2__delivery_level2/1/msaa1d274a2c1b.bsg) | [60.80](../../outputs/fast/field/roads2__delivery_level2/2/ms624722b3cdd3.bsg) | 46.40 | 2/5 |
| delivery_level3 | 15 | [10](../../outputs/fast/field/drive1__delivery_level3/1/ms9d46a42bedc4.bsg) | [46.20](../../outputs/fast/field/drive1__delivery_level3/1/ms9d46a42bedc4.bsg) | 46.40 | 5/5 |
| delivery_level4 | 34 | [2](../../outputs/fast/field/hill1__delivery_level4/22/msd1822d6a1801.bsg) | [67.50](../../outputs/fast/field/hill1__delivery_level4/14/ms74fced9d006b.bsg) | 38.20 | 0/5 |
| delivery_level8 | 34 | [3](../../outputs/fast/field/hill1__delivery_level8/5/ms9e0f9ecbe233.bsg) | [44.90](../../outputs/fast/field/hill1__delivery_level8/16/msb41a506b26bb.bsg) | 41.90 | 1/5 |
| delivery_level9 | 47 | 0 | [77.70](../../outputs/fast/field/turn1__delivery_level9/6/msfa45cda708a0.bsg) | 19.80 | 0/5 |
| fetch_level1 | 29 | 0 | [6.60](../../outputs/fast/field/well1__fetch_level1/9/ms0b61b75d8626.bsg) | 0.00 | 0/5 |
| jump_level1 | 15 | [2](../../outputs/fast/field/air1__jump_level1/8/ms25026f81db31.bsg) | [512.97](../../outputs/fast/field/air1__jump_level1/4/msab516b968133.bsg) | 539.60 | 4/5 |
| lift_level1 | 27 | [20](../../outputs/fast/field/crowns1__lift_level1/7/ms739d5810d8a0.bsg) | [14.00](../../outputs/fast/field/crowns1__lift_level1/7/ms739d5810d8a0.bsg) | 27.60 | 5/5 |
| lift_level5 | 15 | [5](../../outputs/fast/field/air1__lift_level5/0/ms4f897ce55fb8.bsg) | [8.05](../../outputs/fast/field/air1__lift_level5/0/ms4f897ce55fb8.bsg) | 7.27 | 2/5 |
| fly_level1 | 15 | 0 | [2.02](../../outputs/fast/field/air1__fly_level1/0/msde1a211c5bb4.bsg) | 2.02 | 0/5 |
| fly_level2 | 3 | 0 | [1.02](../../outputs/fast/field/fly_level2/0/ms49ef0b0ebd95.bsg) | 9.02 | 0/5 |
| cogplate_level0 | 2 | 0 | [0.00](../../outputs/fast/field/cogplate_level0/0/msae977eddcdbd.bsg) * | 0.00 | 0/5 |
| cogplate_level1 | 3 | 0 | [0.00](../../outputs/fast/field/cogplate_level1/0/ms65adb35e4e3f.bsg) | 0.00 | 0/5 |

[Per-setting CSV](best.csv) · [Repeats](confirmations.csv) · [Field CSV](field_best.csv) · [Comparisons](comparisons.md) · [Trial ledger](trials.csv) · [Protocol](protocol.md)
