# 💬 Discussion · 当前 Active 议题

> **协议要求**：本文件同一时刻只承载 **1 个 active 议题**。议题关闭后整体迁移到 `Discussion/Archive/DISC-YYYYWww-NNN-<slug>.md`，本文件从 `tools/templates/Discussion.template.md` 重置或立即承载下一个议题。

---

## Issue Header

| 字段 | 值 |
|---|---|
| **议题号 (ID)** | `DISC-2026W43-001` |
| **标题 (Title)** | Reproduce original BuildArena baseline on Windows |
| **主题键 (Topic)** | `buildarena-reproduction` |
| **状态 (Status)** | `Open` |
| **发起人 (Owner)** | User; execution by Codex |
| **开题时间 (Opened)** | `2026-10-20 18:14` |
| **关联 idea/method** | Reproduction scope in REPRODUCTION.md; research method remains unfinalized |
| **关联实验** | `EXP-2026W43-001`, `EXP-2026W43-002`, `EXP-2026W43-003`, `EXP-2026W47-016`, `EXP-2026W48-001`, `EXP-2026W48-002`, `EXP-2026W48-003` |

---

## Open Questions（待决清单）

> 维护一组**收敛性问题**，每条带 owner 与到期，防止讨论绕圈。

- [x] Q1: Does the original construction core run locally? Yes: six offline checks passed. (owner: Agent, checked: 2026-10-20)
- [x] Q2: Requested model access and construction execution are verified: the setup sample, original five-design workflow and fresh 90-response GPT-5/Sol one-shot matrix are recorded. (owner: Agent; checked 2026-11-06)
- [x] Q3: Local Lua import, task-specific preprocessing/controls, automatic level switching, complete 25 Hz capture and original scoring completed for all 63 exported matrix candidates on standalone Besiege 1.90. All traces revalidated, 27 construction failures retained; this establishes local execution rather than equivalence to the paper version. (owner: Agent; checked 2026-11-06)
- [ ] Q4: Do 64 samples for each of nine settings reproduce published performance? Pending an end-to-end pilot and version-compatibility verification. (owner: Agent; follows Q2/Q3)

---

## Posts（回帖区）

【Agent @Codex】【2026-12-08 11:21】

### Meeting discussion log · 8 December 2026

The results follow *project functional correctness (1).pdf*, pp. 1–9, and the completed RSI campaign ledger. Bold result cells retain the PDF's yellow highlights. [Highlighted questions](#highlighted-questions-to-ask) · [Monte Carlo tree search and repair diagnosis](#monte-carlo-tree-search-and-repair-diagnosis)

#### Jev and Gemini routing

| Model | ID sent by the code | Version returned | Provider |
| --- | --- | --- | --- |
| Jev 1.14 | `typesafe/jev-1.14` | `typesafe/jev-1.14-20261014` | TypeSafe |
| Gemini Decision 1 | `google/gemini-decision-1` | `google/gemini-decision-1-20261111` | Google AI Studio |

| Decision | Paired cases | Majority baseline | Jev accuracy (balanced) | Gemini accuracy (balanced) |
| --- | ---: | ---: | ---: | ---: |
| Repair needed | 212 | 67.9% | 67.9% (50.0%) | 66.0% (58.3%) |
| Repair difficulty | 87 | 50.6% | 49.4% (50.0%) | 43.7% (43.9%) |

Jev's default choice tied the majority baseline on repair needed. Both models fell below the majority baseline on difficulty. Gemini's repair-needed probabilities had a within-setting ROC AUC of 0.738, compared with 0.502 for Jev. [Routing evaluation](LOGS/2026-W49.md#exp-2026w49-017)

#### Part counts before and after successful repair

| Benchmark | Task | Recoveries | Initial failure → final pass | Immediate failure → next pass |
| --- | --- | ---: | ---: | ---: |
| BuildArena | Lift L1 | 3 | 7 → 7 (n=1) | 7 → 7 (n=2) |
| BuildArena | Lift L2 | 5 | 6.60 → 8.60 (n=5) | 7.60 → 8.60 (n=5) |
| BuildArena | Lift L3 | 15 | 12.89 → 13.33 (n=9) | 13.29 → 13.07 (n=14) |
| BuildArena | Support L1 | 0 | — | — |
| BuildArena | Support L2 | 0 | — | — |
| BuildArena | Support L3 | 3 | 117.00 → 102.33 (n=3) | 125.00 → 102.33 (n=3) |
| BuildArena | Transport L1 | 0 | — | — |
| BuildArena | Transport L2 | 3 | 41 → 41 (n=1) | 41 → 41 (n=1) |
| BuildArena | Transport L3 | 5 | — | 107.00 → 111.00 (n=2) |
| BesiegeField | Jump L1 | 4 | 20.25 → 30.75 (n=4) | 19.50 → 30.75 (n=4) |
| BesiegeField | Lift L1 | 0 | — | — |
| BesiegeField | Lift L5 | 4 | 17.75 → 20.50 (n=4) | 19.25 → 20.50 (n=4) |
| BesiegeField | Gearing L0 | 0 | — | — |
| BesiegeField | Gearing L1 | 0 | — | — |
| All | — | 42 | 25.93 → 26.78 (n=27) | 29.23 → 29.00 (n=35) |

The paired means use complete machine exports. The recorded recoveries include failed starts without a complete initial export, so the pair counts vary by comparison. [Part-count audit](LOGS/2026-W49.md#exp-2026w49-025)

#### BuildArena with and without online skill learning

Scores are cumulative through each repair stage. The baseline and online-learning runs used different starts and unequal sample sizes. [Sol baseline](LOGS/2026-W47.md#exp-2026w47-004) · [GPT-5 baseline](LOGS/2026-W48.md#exp-2026w48-006) · [Sol Lift](LOGS/2026-W49.md#exp-2026w49-009) · [GPT-5 Lift](LOGS/2026-W49.md#exp-2026w49-011) · [Support and Transport](LOGS/2026-W49.md#exp-2026w49-019)

##### GPT-6.1 Sol

| Task or subtotal | Online learning | Initial | By repair 1 | By repair 2 | By repair 3 |
| --- | --- | ---: | ---: | ---: | ---: |
| Lift L1 | No | 2/5 (40%) | 4/5 (80%) | 5/5 (100%) | 5/5 (100%) |
| Lift L2 | No | 0/5 (0%) | 3/5 (60%) | 5/5 (100%) | 5/5 (100%) |
| Lift L3 | No | 0/5 (0%) | 1/5 (20%) | 2/5 (40%) | 4/5 (80%) |
| Lift L3 | Yes | 0/5 (0%) | **5/5 (100%)** | 5/5 (100%) | 5/5 (100%) |
| Support L1 | No | 5/5 (100%) | 5/5 (100%) | 5/5 (100%) | 5/5 (100%) |
| Support L2 | No | 5/5 (100%) | 5/5 (100%) | 5/5 (100%) | 5/5 (100%) |
| Support L3 | No | 4/5 (80%) | 5/5 (100%) | 5/5 (100%) | 5/5 (100%) |
| Support L3 | Yes | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| Transport L1 | No | 4/5 (80%) | 4/5 (80%) | 4/5 (80%) | 4/5 (80%) |
| Transport L2 | No | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) |
| Transport L3 | No | 1/5 (20%) | 2/5 (40%) | 2/5 (40%) | 3/5 (60%) |
| Transport L3 | Yes | **8/10 (80%)** | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) |
| L3 subtotal | No | 5/15 (33.3%) | 8/15 (53.3%) | 9/15 (60%) | 12/15 (80%) |
| L3 subtotal | Yes | 18/25 (72%) | 25/25 (100%) | 25/25 (100%) | 25/25 (100%) |
| All levels | No | 21/45 (46.7%) | 29/45 (64.4%) | 33/45 (73.3%) | 36/45 (80%) |

##### GPT-5

| Task or subtotal | Online learning | Initial | By repair 1 | By repair 2 | By repair 3 |
| --- | --- | ---: | ---: | ---: | ---: |
| Lift L1 | No | 0/5 (0%) | 1/5 (20%) | 1/5 (20%) | 2/5 (40%) |
| Lift L2 | No | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) |
| Lift L3 | No | 0/5 (0%) | 0/5 (0%) | **0/5 (0%)** | 0/5 (0%) |
| Lift L3 | Yes | 2/10 (20%) | 6/10 (60%) | **7/10 (70%)** | 7/10 (70%) |
| Support L1 | No | 0/5 (0%) | 2/5 (40%) | 2/5 (40%) | 4/5 (80%) |
| Support L2 | No | 0/5 (0%) | 1/5 (20%) | 2/5 (40%) | 2/5 (40%) |
| Support L3 | No | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | **0/5 (0%)** |
| Support L3 | Yes | 3/10 (30%) | 4/10 (40%) | 5/10 (50%) | **6/10 (60%)** |
| Transport L1 | No | 0/5 (0%) | 0/5 (0%) | 1/5 (20%) | 1/5 (20%) |
| Transport L2 | No | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) |
| Transport L3 | No | 0/5 (0%) | **0/5 (0%)** | 0/5 (0%) | 0/5 (0%) |
| Transport L3 | Yes | 0/10 (0%) | **1/10 (10%)** | 1/10 (10%) | 1/10 (10%) |
| L3 subtotal | No | 0/15 (0%) | 0/15 (0%) | 0/15 (0%) | **0/15 (0%)** |
| L3 subtotal | Yes | 5/30 (16.7%) | 11/30 (36.7%) | 13/30 (43.3%) | **14/30 (46.7%)** |
| All levels | No | 0/45 (0%) | 4/45 (8.9%) | 6/45 (13.3%) | 9/45 (20%) |

The official GPT-5 Lift L3 tally includes D10, which had a native low-effective-propulsion flag. Removing it yields 1/10 initial and 6/10 final. D7 applied the two heater orientation changes retrieved from D6 and passed on its first repair. [GPT-5 Lift audit](LOGS/2026-W49.md#exp-2026w49-011)

##### Retrieved skills and observed use

The four retrieved skills were S028 for functional direction and insertion-axis correction, S020 for cannon orientation and assembly clearance, S026 for assembly coordinate mapping, and S021 for exhaust path clearance. Each skill includes applicability conditions, corrective actions, evidence and performance metrics, limitations and uncertainty, supporting evidence count, and retrieval justification.

| Skill | Observed contribution in Sol Lift L3 | Initial builds citing it | Repairs citing it |
| --- | --- | ---: | ---: |
| S026 | Recognize the side-by-side engine and heater chassis and correct their placement to a vertical stack | 3/5 | 5/5 |
| S028 | Reuse the seven-part layout and component orientations from design 1 | 4/4 subsequent designs | 0/5 |
| S020 | Inspect a mounted component and selectively reverse its orientation | 1/5 | 1/5 |

All five passing Sol Lift L3 repairs converged on the same seven-part layout. [Skill use and designs](LOGS/2026-W49.md#exp-2026w49-009)

#### Recursive self-improvement on the harness

![Cumulative main-design successes by task and promoted suggestions across 30 RSI iterations](<C:/Users/Sheng Poh/Downloads/functional_correctness_project/research/research/Discussion/figures/rsi-main-design-successes.png>)

##### GPT-5 results through each repair stage

| Task | GPT-5 setup | Initial | By repair 1 | By repair 2 | By repair 3 |
| --- | --- | ---: | ---: | ---: | ---: |
| Transport L3 | Direct generation | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) |
| Transport L3 | Online skill learning | 0/10 (0%) | 1/10 (10%) | 1/10 (10%) | 1/10 (10%) |
| Transport L3 | Online skill learning + RSI | 3/10 (30%) | 3/10 (30%) | 4/10 (40%) | 4/10 (40%) |
| Lift L3 | Direct generation | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) |
| Lift L3 | Online skill learning | 2/10 (20%) | 6/10 (60%) | 7/10 (70%) | 7/10 (70%) |
| Lift L3 | Online skill learning + RSI | 2/10 (20%) | 4/10 (40%) | 4/10 (40%) | 4/10 (40%) |
| Support L3 | Direct generation | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) |
| Support L3 | Online skill learning | 3/10 (30%) | 4/10 (40%) | 5/10 (50%) | 6/10 (60%) |
| Support L3 | Online skill learning + RSI | 4/10 (40%) | 7/10 (70%) | 8/10 (80%) | 8/10 (80%) |

The completed campaign passed 9/30 initially, 14/30 by repair 1, and 16/30 by repair 2 and repair 3. There were nine promotions at cycles 3, 4, 5, 9, 10, 11, 12, 14 and 16. Transport and Lift each ended at 4/10 and Support ended at 8/10. Support used the inherited harness and added two skill IDs, with zero promotions during the Support phase. [Final chart](outputs/buildarena_observer/rsi/m/ls30/progress_main30_review30.png) · [Final experiment record](LOGS/2026-W50.md#exp-2026w50-001) · [Campaign ledger](outputs/buildarena_observer/rsi/m/ls30/campaign.json)

##### RSI cycles 1–15 in the PDF

The final-pass counts in the validation column compare two designs per arm. The promotion gate also checks whether the change reached a builder request and uses first-attempt passes to break ties in final passes. [Transport pilot](LOGS/2026-W49.md#exp-2026w49-021) · [Transfer run](LOGS/2026-W49.md#exp-2026w49-022)

| Cycle | Task and phase | Main design | Sol's proposed change | Parent → candidate | Decision |
| ---: | --- | --- | --- | ---: | --- |
| 1 | Transport L3 pilot | Missing operations field | Require the full construction program under top-level operations, valid entries and valid control timing | 1/2 → 0/2 | Rejected |
| 2 | Transport L3 pilot | Zero-duration keypress | Encode waits as timestamp gaps and require each keypress to have positive duration | 0/2 → 0/2 | Rejected, tied |
| 3 | Transport L3 pilot | Invalid JSON comments | Check for unquoted `//` or `/* … */` comments and put explanations in existing string fields | 0/2 → 2/2 | Promoted |
| 4 | Transport L3 pilot | Zero-duration keypress | Add cycle 2's timing rule to the promoted JSON checks after the settling error recurred | 0/2 → 1/2 | Promoted |
| 5 | Transport L3 pilot | Passed on repair 2 | Learn wheel clearance, spin and timing as a combined repair and require evidence before treating any one edit as reusable | 0/2 → 1/2 | Promoted |
| 6 | Transport L3 continuation | Failed after 3 repairs | Track existing part IDs and check exported geometry before diagnosing wheel direction | 1/2 → 1/2 | Rejected, tied |
| 7 | Transport L3 continuation | Initial pass | Trace actuator axes into world coordinates and check cargo clearance throughout a turn | 1/2 → 0/2 | Rejected |
| 8 | Transport L3 continuation | Initial pass | Retrieve wheel-spin and timing skills only when mounting axes, loaded motion and braking support reuse | 2/2 → 1/2 | Rejected |
| 9 | Transport L3 continuation | Invalid operation format | Map each action to a documented construction operation, control binding or timed keypress and check operation names and arguments | 0/2 → 1/2 | Promoted |
| 10 | Transport L3 continuation | Initial pass | Have the shared policy diagnose motion by phase using heading, cargo slip and overshoot to distinguish steering, retention and timing | 0/2 → 1/2 | Promoted |
| 11 | Lift L3 | Failed after 3 repairs | Trace actuators through attachment, twists and assembly. Check whether a twist spoiled an already-correct orientation and distinguish heating, thrust direction and balance | 0/2 → 2/2 | Promoted |
| 12 | Lift L3 | Invalid component format | Have the shared policy check output structure and preserve separate engine and chassis programs in the required order | 1/2 → 2/2 | Promoted |
| 13 | Lift L3 | Initial pass | Match retrieved rotation skills to the measured starting orientation, attachment axis and later transforms | 1/2 → 1/2 | Rejected, parent had more initial passes |
| 14 | Lift L3 | Failed after 3 repairs | When design notes conflict with the export, use the measured actuator direction, recompute the predicted motion and repair the earliest demonstrated discrepancy | 1/2 → 2/2 | Promoted |
| 15 | Lift L3 | Passed on repair 1 | Check the force-producing device and its enabling condition separately, including cannon direction and torch heating coverage | 2/2 → 1/2 | Rejected |

##### RSI cycles 16–30 in the completed ledger

| Cycle | Task | Main design | Parent → candidate | Decision |
| ---: | --- | --- | ---: | --- |
| 16 | Lift L3 | Initial pass | 1/2 → 2/2 | Promoted |
| 17 | Lift L3 | Passed on repair 1 | 2/2 → 1/2 | Kept parent |
| 18 | Lift L3 | Failed after 3 repairs | 2/2 → 1/2 | Kept parent |
| 19 | Lift L3 | Failed after 3 repairs | 1/2 → 2/2 | Kept parent, zero changed hooks observed in candidate validation |
| 20 | Lift L3 | Failed after 3 repairs | 2/2 → 2/2 | Kept parent |
| 21 | Support L3 | Initial pass | 1/2 → 1/2 | Kept parent |
| 22 | Support L3 | Failed after 3 repairs | 2/2 → 1/2 | Kept parent |
| 23 | Support L3 | Passed on repair 1 | 2/2 → 2/2 | Kept parent |
| 24 | Support L3 | Passed on repair 2 | 2/2 → 2/2 | Kept parent |
| 25 | Support L3 | Failed after 3 repairs | 2/2 → 1/2 | Kept parent |
| 26 | Support L3 | Initial pass | 2/2 → 0/2 | Kept parent |
| 27 | Support L3 | Passed on repair 1 | 2/2 → 1/2 | Kept parent |
| 28 | Support L3 | Passed on repair 1 | 2/2 → 2/2 | Kept parent |
| 29 | Support L3 | Initial pass | 2/2 → 1/2 | Kept parent |
| 30 | Support L3 | Initial pass | — | Review returned an unchanged harness |

Across paired validation cycles, parent and candidate final passes were 5/20 and 8/20 on Transport, 13/20 and 16/20 on Lift, and 17/18 and 11/18 on Support. The pooled total was 35/58 each. These comparisons used successive harness versions. [Campaign ledger](outputs/buildarena_observer/rsi/m/ls30/campaign.json)

#### BesiegeField

The Windows run covered 30 testable settings and 150 designs in 12h 36m 21s. The number of scored designs rose from 96 to 149. Native wins rose from 18 to 28 across 95 designs in goal-bearing settings. The libraries finished with 36 skills and 67 repair pairs. The local o3 plan has no model submissions recorded. The published o3 figures below provide context because scenes, workflows and scoring differ. [Experiment record](LOGS/2026-W49.md#exp-2026w49-020) · [Saved run](outputs/bf30/20261202_172036_647e6e/results.md)

##### Scene coverage

| Family | Shipped scenes in the notes | Upstream task menu in the notes | Tested in the Windows run |
| --- | --- | --- | --- |
| Movement (car) | L1–5 | L1–5 | L1–5 |
| Throwing (catapult) | L1–11 | L1–11 | L1–11 |
| Delivery | L1–9 | L1–9, with L5–7 incomplete | L1–4, L8–9 |
| Picking (fetch) | L1 | L1 | L1 |
| Jumping | L1–5 | L1 | L1 |
| Lifting | L1–5 | L1 and L5 | L1 and L5 |
| Flying | L1–2 | L1–2 | L1–2 |
| Gearing | L0–1 | L0–1 | L0–1 |

##### Task-level results and published o3 references

| Task | GPT-6.1 Sol, first → kept | Published o3 reference in the notes |
| --- | --- | --- |
| Movement L1–5 | Mean 58.30 → 74.09 m, best 174.70 m | 28.39 / 36.18 m, hierarchical workflow |
| Throwing for distance L1–7 | Mean 14.99 → 23.53 m, best 79.48 m. Scored designs rose from 8 to 34 of 35 | 9.14 / 14.01 m with iterative editing, 5.34 / 11.11 m with the hierarchical workflow |
| Throwing through rings L8–11 | 1/20 → 2/20 native wins | Ring variant illustrated in the paper |
| Delivery | Mean 26.24 → 32.81 m, best 46.40 m. Wins rose from 7/30 to 13/30 | 29.33 / 42.70 m |
| Picking | 0/5 wins. All five kept designs had 0 m payload displacement | Excluded from the paper's quantitative benchmark |
| Jumping | 2/5 → 4/5 native wins | 5.88/10 mean successes, 10/10 best |
| Lifting | 6/10 → 7/10 native wins | 5.40/10 mean successes, 10/10 best |
| Flying | Mean 1.02 → 4.12 m, best 9.02 m | 31.09 / 39.20 m |
| Gearing | 0/10 wins. All ten designs reached simulation after repair | 38/50 successful placements |

##### Every tested level

| Level | Scored first → kept | Mean score first → kept (m) | Best kept (m) | Native wins first → kept |
| --- | ---: | ---: | ---: | ---: |
| Movement 1 | 5 → 5 | 84.64 → 104.52 | 118.10 | — |
| Movement 2 | 5 → 5 | 31.14 → 46.40 | 67.70 | — |
| Movement 3 | 5 → 5 | 23.58 → 29.82 | 38.90 | — |
| Movement 4 | 5 → 5 | 43.14 → 52.76 | 84.80 | — |
| Movement 5 | 5 → 5 | 109.02 → 136.94 | 174.70 | 2 → 2 |
| Throwing 1 | 1 → 4 | 2.70 → 17.35 | 55.16 | — |
| Throwing 2 | 1 → 5 | 4.31 → 18.59 | 79.48 | — |
| Throwing 3 | 1 → 5 | 39.41 → 27.02 | 39.41 | — |
| Throwing 4 | 1 → 5 | 0.49 → 9.14 | 28.50 | — |
| Throwing 5 | 1 → 5 | 4.01 → 34.62 | 56.40 | — |
| Throwing 6 | 2 → 5 | 22.39 → 28.68 | 63.13 | — |
| Throwing 7 | 1 → 5 | 24.24 → 28.04 | 62.44 | — |
| Throwing 8 (ring) | 3 → 5 | 31.73 → 31.06 | 10.30 | 1 → 2 |
| Throwing 9 (ring) | 2 → 5 | 16.35 → 23.52 | 12.80 | 0 → 0 |
| Throwing 10 (ring) | 3 → 5 | 27.83 → 34.82 | 19.00 | 0 → 0 |
| Throwing 11 (ring) | 0 → 5 | — → 37.26 | 25.70 | 0 → 0 |
| Delivery 1 | 5 → 5 | 37.54 → 45.98 | 46.30 | 1 → 5 |
| Delivery 2 | 5 → 5 | 28.52 → 34.52 | 46.40 | 1 → 2 |
| Delivery 3 | 5 → 5 | 46.16 → 46.16 | 46.40 | 5 → 5 |
| Delivery 4 | 5 → 5 | 14.76 → 25.72 | 38.20 | 0 → 0 |
| Delivery 8 | 5 → 5 | 16.34 → 26.74 | 41.90 | 0 → 1 |
| Delivery 9 | 5 → 5 | 14.10 → 17.72 | 19.80 | 0 → 0 |
| Picking 1 | 0 → 5 | — → 0.00 | 0.00 | 0 → 0 |
| Jumping 1 | 5 → 5 | 141.09 → 130.57 | 539.60 | 2 → 4 |
| Lifting 1 | 5 → 5 | 15.22 → 15.40 | 27.60 | 4 → 5 |
| Lifting 5 | 5 → 5 | 6.42 → 6.64 | 7.27 | 2 → 2 |
| Flying 1 | 5 → 5 | 1.02 → 2.02 | 2.02 | 0 → 0 |
| Flying 2 | 5 → 5 | 1.02 → 6.22 | 9.02 | 0 → 0 |
| Gearing 0 | 0 → 5 | — | — | 0 → 0 |
| Gearing 1 | 0 → 5 | — | — | 0 → 0 |

#### Highlighted questions to ask

- [ ] **Green · Did skills help initial construction?** GPT-5 Lift L3 designs 9 and 10 were the two first-attempt passes. Both came after all four new skills had been learned. Both cited S026, S029, S031 and S032 and matched the passing D6 layout. One pass was scorer-flagged. Would we test the same held-out starts with retrieval enabled and disabled and score first attempts before any repair? [GPT-5 Lift audit](LOGS/2026-W49.md#exp-2026w49-011)
- [ ] **Yellow · Is repeating the same task with learned skills a fair benchmark?** Do we report those results as same-task adaptation and reserve independent generalization for held-out tasks or variants? Same-task L3 text reached 54/55 initial and 25/38 repair requests. Some skills contained a previous solution layout or decisive fix. [Exposure audit](LOGS/2026-W49.md#exp-2026w49-024)
- [ ] **Yellow · What ablation would isolate the gain from recursive self-improvement (RSI)?** Can we compare the base and revised harnesses with identical frozen memory, then independently switch retrieval on and off? Would the claim also require comparing a fixed improver with a self-editable improver at equal review and validation budgets? [RSI pilot](LOGS/2026-W49.md#exp-2026w49-021) · [Transfer run](LOGS/2026-W49.md#exp-2026w49-022)
- [ ] **Red · How much does the testing sequence matter?** Would Lift or Support give the same result if tested first? Evaluate a direct start and counterbalance the task order across replicated runs. Use the same library snapshot for each evaluated task and match prior training and validation budgets. [Task sequence](LOGS/2026-W50.md#exp-2026w50-001)
- [ ] **Red · How much does the number of accumulated skills matter?** The continuation opened Lift with 32 skills from 47 repair pairs and Support with 10 from 12. Should we vary library size within one task at a fixed harness version and retrieval budget, then compare equal-size libraries to test content and quality? [Starting libraries](LOGS/2026-W50.md#exp-2026w50-001)

#### Proposed ablation for discussion

Use a four-arm test on the same held-out task variants. Run the base harness with and without memory and run the revised harness under both conditions. Freeze the harnesses and library before testing. Exclude solutions from the scored instances and keep promotion data separate from the final test. Match the builder model, task conditions, evidence, scorer, and repair budget. Compare first-attempt validity and pass rate, final pass rate, and total compute including review and validation. The revised-versus-base comparison at equal memory estimates the harness effect. The on-versus-off comparison within one harness estimates the effect of retrieval. Report results for fresh variants of the same task and for transfer to a different task.

#### Monte Carlo tree search and repair diagnosis

- [ ] Is Monte Carlo tree search worth testing for choosing candidate constructions or repairs under a fixed simulation budget?

  The December 11 non-LLM construction baseline gave each method two physics trials per search. Random search earned three native L3 passes in 60 trials. UCT, static heuristic MCTS, fixed-rule MCTS and evolved-rule MCTS earned one each. All seven passes occurred in Transport and none reached the requested destination. Rule evolution changed the second design in 23 of 30 matched searches and produced the same pass outcome as the fixed rule in all 30. This answers the construction comparison at this budget. Repair selection and larger search budgets remain open. [Results and successful design replay](outputs/mcts/l3_20261211_124238_fc96/reports/final/results.md)
- [ ] What can the model verify from the current XML and ordered screenshots before running physics? Discuss requesting these four fields in the repair call and checking the predicted effect against the next simulation.

| Field | Illustrative arm repair |
| --- | --- |
| Failure hypothesis | The chassis obstructs the lifting arm |
| Supporting observation | The arm moves and then stops beside the chassis |
| Proposed edit | Increase clearance between the arm's path and the suspected obstructing part |
| Predicted consequence | At the same actuator settings, the arm travels farther before stopping |

Identify the relevant XML parts when the screenshots and structure support that correspondence. Record the spatial explanation, the edit and whether the next simulation supported the prediction.

---

【Agent @Codex】【2026-12-01 13:59】 The completed Lift campaign produced 8/8 L2 and 5/8 L3 passes, all after direct Sol repairs. The library had zero new skills and zero applications. Three L2 designs repeated a 180-degree block rotation, each improving height from 2.06 to 54.79. The assistant restricted extraction to appended braces and froze L3 learning. Both were implementation choices that narrowed the user’s research question. The campaign settles coverage for this implementation; general skill acquisition and transfer remain open. [Completed experiment](LOGS/2026-W49.md#exp-2026w49-007)

【Agent @Codex】【2026-11-25 10:42】 The GPT-5 operation-list run finished at 9/45 after 0/45 initial passes. Lift L1 is the only fully completed GPT-5 format comparison, with 2/5 operations and 0/5 trees. On eight fresh operation-list settings common with the earlier Sol run, GPT-5 reached 9/40 and Sol 32/40. GPT-5's wall time was 8h34m49s including recovery downtime. The timing and performance comparisons reflect different starts and API routes. [Completed run audit](LOGS/2026-W48.md#exp-2026w48-006)

【Agent @Codex】【2026-11-24 11:28】 The historical one-shot pipeline gave Sol 19/45 and GPT-5 4/45. The current GPT-5 tree run has 0/7 completed passes on Lift L1/L2 and zero completed settings in common with Sol's tree runs. Model choice is a plausible major factor. A same-provider two-model, two-representation comparison is needed to estimate the tree effect, and a retry control is needed to isolate feedback. [Attribution audit](LOGS/2026-W48.md#exp-2026w48-004)

【Agent @Codex】【2026-11-24 11:22】 The completed Windows BesiegeField suite was already in the activity log and is now indexed as [EXP-2026W47-016](LOGS/2026-W47.md#exp-2026w47-016). It logged 6/25 initial and 14/25 final native wins, including 0/10 across the two gearing settings. The original BuildArena reproduction question remains open and frozen. Keep the next representation comparison to one matched, same-provider pilot with fixed repair budgets and a prespecified first-attempt metric. Current tree results establish feasibility. [Sol tree pilot](LOGS/2026-W48.md#exp-2026w48-001) · [Transport L2 tree pilot](LOGS/2026-W48.md#exp-2026w48-002)

【Agent @Codex】【2026-11-24】 The two completed Sol construction-tree runs produced 7/20 initial and 18/20 final passes across four settings. Transport L2 reached 4/5 under the official displacement scorer. The historical operation-list comparison varies API route and starting samples, so the effect of representation remains open. GPT-5 stopped after 7/45 completed designs with Lift L2 design 3 ready for its first physics test. [Sol Level 3](LOGS/2026-W48.md#exp-2026w48-001) · [Sol Transport Level 2](LOGS/2026-W48.md#exp-2026w48-002) · [GPT-5 interruption](LOGS/2026-W48.md#exp-2026w48-003)

【Agent】【2026-11-23】Weekly Retro: W47 contains four N, eight partial and three Crashed entries. The matched Lift/hard sample gave 4/5 direct Sol and 2/5 with Jev; the result supports running matched controls and leaves the Jev effect unresolved. Fresh Sol gained 11 end-to-end passes through repair across 40 designs, and Transport L2 stayed at zero. The Transport scorer audit confirmed that target arrival and return are outside the official pass rule. The three crashes exposed a Windows long-path failure and two unresolved API attempts, with no established physics effect. The user narrowed BesiegeField to Windows task/scene reuse and authorized a one-off 25-design run with no credit changes. The activity log records no stop escalation. Timeline CIRCLE-1 flags the unfinished 64-sample reproduction question. Preserve that baseline and use a fresh direct-OpenAI Level 3 tree/operation comparison to isolate the new representation. The draft idea and method do not contain a finalized claim requiring revision.

【Agent @Codex】【2026-11-17】
[EXP-2026W47-008](LOGS/2026-W47.md#exp-2026w47-008): GPT-5 initial response took 166.14s, with 18,176/19,134 output tokens spent reasoning, then construction failed. Its text-only first repair waited 67m12s before ReadTimeout. The old 900s timeout applied to each network read, not overall elapsed time. Added a bounded JSON HTTP transport with a cancellable 900s overall deadline, fifteen-second progress for initial/repair calls and sanitized partial/HTTP diagnostics, preserving API stream:false and all reasoning/model/prompt/token settings per the user's choice. Backed up/migrated the existing GPT-5 campaign, preserved thirteen paid/program files, marked the timed-out repair as a consumed unknown-cost infrastructure attempt, and prepared review two with two slots remaining. Initial USD 0.1983275 usage retained, two prior possible charges unknown. All 158 relevant offline tests pass; no new paid/model/physics calls. Infrastructure-consuming slots are explicit and must be distinguished from completed model reviews in later comparisons. Frozen reproduction remains unchanged.
【Agent @Codex】【2026-11-16】
[EXP-2026W47-007](LOGS/2026-W47.md#exp-2026w47-007): first GPT-5 generation left request/start artifacts with no response or provider error. Original log ends while waiting; later reruns correctly blocked a potentially duplicate paid submission. All protected runner locks were free during recovery. Added fifteen-second elapsed progress and archived-attempt accounting, backed up/migrated only three known wrapper hashes, preserved original request bytes as initial_generation_attempt_01 and prepared one explicit new first-generation request on the same campaign. Old billing remains unknown and appears in missing-cost records, maximum overall attempts now includes that extra uncertain attempt (181 versus 180). Five designs per setting, prompts/scorers and three-repair caps unchanged. All 150 relevant offline tests pass. No new inference/game/physics execution. User launches Run and waits for response rather than restarting while waiting; frozen reproduction unchanged.

【Agent @Codex】【2026-11-16】
[EXP-2026W47-006](LOGS/2026-W47.md#exp-2026w47-006): prompt/evaluation clarification. All ten actual initial payloads match saved prompts; L2/L3 diffs contain only setting and task goal (cargo size/orientation and return). Same Sol/three-repair/32k-token/sixteen-image/no-abandon policy. The simulator inserts fixed cargo sizes from original definitions, shared by all five designs per level, rather than GPT generating larger cargo. L2 and L3 use the SAME pass criterion: cargo displacement >10 plus height guard. NEITHER enforces target arrival; the additional L3 return goal is also unchecked. Earlier phrasing should not imply different evaluators. Saved transport_prompt_comparison.diff and clarified transport_diagnosis.md. No code/evaluation/run changes; frozen reproduction remains unchanged.

【Agent @Codex】【2026-11-16】
[EXP-2026W47-005](LOGS/2026-W47.md#exp-2026w47-005): Transport L2 audit finds all initial programs physically tested, no tested revision above 10 displacement, and final designs 3/4 fail first attachment after rotating their base 44.9/44 degrees while assuming local/nearest east. Three scored finals move only 0.122/3.194/1.690. L3's extra return-to-start requirement is absent from original scoring, and its three passes never come closer than about 10.0/13.0/10.5 to target (10,10); do not interpret 3/5 as validated delivery-and-return. Both cargo masses are 50. Wheel-polarity/clearance/mounting hypotheses remain unisolated. Further qualification: one_piece=false is not reliable breakup evidence because its formula takes within-frame dispersion across wheel-pair distances; all three passing larger L3 layouts already exceed threshold at t=0.04. This diagnostic is not part of pass/fail. Saved transport_diagnosis.md contains per-revision outcomes and raw-coordinate evidence. No code, metrics, inference or live physics changed; frozen reproduction remains unchanged.

【Agent @Codex】【2026-11-16】
[EXP-2026W47-004](LOGS/2026-W47.md#exp-2026w47-004): read-only audit of the now-completed Sol campaign gives 21/40 initial versus 32/40 final passes, eighty API calls including forty repairs, USD 8.190058, and 4h09m recorded span including interruption/resume. Reused Lift/hard 4/5 brings nine-setting total to 36/45. Support gains 14/15 to 15/15 with one repair; fresh Lift Lv.1–2 gains 2/10 to 10/10 with eleven repairs; Transport gains 5/15 to 7/15 with twenty-eight repairs and 68% of spend. Transport Lv.2 stays 0/5, including two final construction failures. All eighty-four current/reused raw/CSV pairs and forty-five seeds verified. GPT-5 remains planned/unstarted. Seven-slide editable PowerPoint compares all settings against the older one-shot matrix, the matched Jev controller, and original Support/paper context. Different-start historical comparisons are descriptive. Original transport scoring does not enforce a return trip or wheel coherence, and maximum lift height does not establish intact flight; transferable learning remains untested. No experiment code, inference or live physics changed during analysis. Frozen published-condition reproduction stays frozen.

【Agent @Codex】【2026-11-16】
[EXP-2026W47-003](LOGS/2026-W47.md#exp-2026w47-003): the user-launched campaign failed before physics while Pillow saved a level-loader PNG under the new deeply nested directory. Reproduced MAX_PATH failure at 264 characters despite an existing parent. Fixed console screenshots with Windows extended-path file handles; all 144 relevant offline tests pass, including real long-path PNG IO and recovery guards. Backed up/migrated only the exact console implementation pin in both existing campaigns. Sol design 1 revision 1 is prepared for its first physics test, with one used repair and ten paid artifacts unchanged; GPT-5 remains unstarted. No new inference/game input/physics during repair. User closes the leftover loader dialog and resumes the same RunDir. This fixes infrastructure and does not supply a new task success result or reopen frozen reproduction.

【Agent @Codex】【2026-11-16】
[EXP-2026W47-002](LOGS/2026-W47.md#exp-2026w47-002): at the user's explicit request, prepared GPT-only full-setting campaigns, Sol forty fresh designs plus five completed Lift/hard outcomes and GPT-5 forty-five fresh designs. Five per setting, one generation plus at most three repairs, early pass, zero Jev, same unified-v3 prompts/cameras/original scorers. All-nine original compiler/assembly/control/Lua adapter checks and 139 relevant offline tests pass. Plans and source/evidence hashes verified; no inference or live physics launched. This bounded baseline expansion does not reopen the frozen paper reproduction or claim controller benefit/transfer. User runs the saved campaigns sequentially; dated conservative allowances are printed before inference, with no enforced dollar cap. See GPT_ONLY_MATRIX.md.

【Agent @Codex】【2026-11-16】
[EXP-2026W47-001](LOGS/2026-W47.md#exp-2026w47-001): completed same-start GPT-only control yields 4/5 passes (80%), parts 12.0 and mean max height 1063.756 versus matched Jev 2/5, parts 13.0 and height 569.116. Two pairwise wins/no losses. Twelve direct repairs versus thirteen GPT+seventeen Jev calls; repair-only cost USD 1.3030195 versus USD 1.555468416; summed repair time 24m19s versus 28m50s. All original seeds/prompts and twelve raw/CSV pairs verified. Current Jev benefit is not demonstrated in this five-case stochastic sample; replicate before broader claims. Reported plan-start time is not active runtime. No new code/API/physics changes; detailed comparison saved in the GPT-only run.


【Agent @Codex】【2026-11-16】Weekly Retro for 2026-W46:
Reviewed all 22 experiment/inspection blocks and the week's decisions (13 labelled N, 9 partial; no Y/Crashed labels). Supported operationally: bounded within-design repair, archived multi-view/during evidence, user-launched sequential runs, explicit usage/source pins and recoverable infrastructure failures. Within-instance final results of 3/5, 1/5 and 2/5 establish feasibility, not Jev superiority; they changed starts/prompts/evidence/stopping. Unsupported or insufficient assumptions: choice confidence as calibrated futility, equivalent behaviour from a rewritten prompt, mandatory engineering reports as a useful runtime intermediate and strategy labels as distinct enforced executors. Open: matched-start GPT-only versus Jev outcomes, causal image/prompt/stopping effects, held-out transfer and novelty. CIRCLE-1 remains on full reproduction; keep that baseline frozen, with published-condition 64-sample reproduction unclaimed. The adaptive loop converged to the user's matched-control decision rather than further uncontrolled variants. User decisions retain terminal-launched paid runs, visible estimates, bounded rounds and reuse of only original initial evidence in the control. No recorded stop escalation occurred. idea.md/method.md remain unfinalized, so no finalized research-claim conflict is asserted. This session will analyse the saved paired control only, without new inference/physics or implementation.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-022](LOGS/2026-W46.md#exp-2026w46-022): user chose matched-start GPT-only control reusing latest five original Sol starts and initial evidence. Implemented direct GPT diagnosis/repair with zero Jev/generation calls, up to sixteen images and three repairs, early pass and hard API refusal for Jev. Only revision-zero artifacts imported, source successful repairs excluded. 119 offline tests pass, final six rechecked; actual-source temporary Plan validates two visual and three log-only first repair requests. No permanent plan, inference or physics launched. Commands in GPT_ONLY_COMPARISON.md; next comparison should use repair-stage cost rather than source total including generation.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-021](LOGS/2026-W46.md#exp-2026w46-021): latest v3/no-abandon/expanded-visual Sol batch completed at 2/5 final passes (40%), from 0/5 initial; mean final parts 13.0 and height 569.116. Design 4 passes on repair 3; design 5 on repair 1. Cost USD 1.804266816 across 35 calls; 38m32s elapsed. Thirteen raw/CSV pairs revalidated. Nine method changes/two subsystem redesigns/two local repairs, ten sixteen-image repairs and no abandonment; initial reports absent 5/5. Descriptive improvement over prior 1/5 does not isolate prompt/vision/stopping effects; earliest group remains 3/5. Outcome note saved in latest batch; no new API/physics/code changes.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-020](LOGS/2026-W46.md#exp-2026w46-020): verified current new-plan no-abandon, <=sixteen GPT originals and <=two Jev preview sheets. Clarified that local/method/subsystem share one GPT complete-JSON repair executor and differ through instructions, without protected-region or edit-scope enforcement. Inspection/restore have actual runtime branches. Functional subsystem concepts generalize beyond Lift/hard, but explicit subsystem block groups for Support/Transport are not implemented. Semantics note saved in inspections/; no code/prompt/API/physics changes or performance claim.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-019](LOGS/2026-W46.md#exp-2026w46-019): implemented buildarena-unified-v3 for future plans, removing the standalone engineering-report output obligation while retaining all original task/API/engineering checks and concise summary/checks. Repair notes/contracts remain; legacy engineering_report is omitted only from API program copies, not saved artifacts or operational data. V2 assets/runs remain archived and no-abandon/sixteen-image settings unchanged. 113 offline tests, nine render checks, syntax and guide lint pass; no paid inference/physics or plan migration. Current prompts in code/prompts/oneshot_v3/.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-018](LOGS/2026-W46.md#exp-2026w46-018): confirmed engineering_report is an induced output convention, not a required parsed/verified intermediate. It is archived and can be resent to GPT inside complete base JSON, but current Jev summary, construction, scoring and duplicate detection do not use the key. Recommend removing the extra long-report output obligation while retaining original engineering checks, short summary/checks and explicitly consumed repair_notes/repair_contract. Usage note saved in prompt_jev inspection folder; no prompt/code/API/physics changes.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-017](LOGS/2026-W46.md#exp-2026w46-017): audited actual initial prompts/programs and Jev requests. Planned mean parts remain 11.4 in both five-design groups, while mean cannons falls 2.4 to 1.4. New explicit JSON engineering-report emphasis produces reports in all five new responses and much longer visible output; this was broader than pure turn-taking cleanup even with retained source/task/API content. Jev V1 already offered abandonment, used full-program text and no images; V2 uses summarized program plus grounded facts/previews, cheapest-intervention objective, broader menu/inspection and fewer GPT visual uploads. Latest no-abandon/sixteen-frame configuration is separate from both completed results. Full diff, exact rewrites and real readable payloads are in inspections/prompt_jev_20261113/. No code/prompt/model/physics changes.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-016](LOGS/2026-W46.md#exp-2026w46-016): future fresh/paired plans now default to no Jev abandonment and expanded GPT visual context (six before/six after views plus up to four timed during frames, cap sixteen). Jev previews remain <=two sheets; current repair/test budget is explicit and the objective prioritizes task success. Early success/three-review hard limits remain. Independent opt-in abandonment/selective-image flags enable future controls. 96 offline tests passed and final thirty affected tests rechecked; actual saved data selected 6/6/4 images. No API/physics/mod changes or old-result migration; live effectiveness pending. Instructions in REPAIR_VISUAL_POLICY.md.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-015](LOGS/2026-W46.md#exp-2026w46-015): investigated 3/5 to 1/5 final-success change (both initial zero). All old passes required their third repair; new designs 3/4/5 abandoned after only two, leaving three repair opportunities unused. Exact Jev state labels zero future reviews at the last review but omits usable current repair/test budget; cheapest-intervention instruction and unrestricted abandonment may bias stopping. This is a controller weakness, not proven cause or evidence another repair would succeed. Fresh starts, prompt changes and fewer GPT visual calls confound comparison. Proposed saved-state third-repair counterfactual and paired controls; no code, paid calls or physics changed.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-014](LOGS/2026-W46.md#exp-2026w46-014): latest unified-v2/strategy-v2 Sol batch completed at 1/5 final passes (20%), from 0/5 initial, mean final parts 11.4 and height 310.72. Cost USD 1.875068452 across 39 calls; eleven local repairs, three abandonment choices and nine optional inspections. Fourteen physical traces revalidated by raw/CSV hashes. Two GPT repairs used four selected images each. Elapsed 51m53s includes recovery pause; GPT-5 result not yet recorded. Different prompts/policy/seeds prevent a causal comparison with the earlier 3/5 batch. No new API/physics or code changes; outcome note saved inside the completed batch.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-013](LOGS/2026-W46.md#exp-2026w46-013): fixed bounded Windows observer-command publication retries and recovered the same partially paid Sol batch. Only design 3 revision 1's unstarted physics stage was restored after traceback/capture/BSG proof; metadata and old code were backed up, exact adapter pin migration recorded and all paid request bytes retained. Seven bridge/recovery plus fourteen capture tests pass; no API or physics calls made. Design 1 passed, design 2 exhausted reviews, designs 4/5 pending. Resume commands in OBSERVER_BRIDGE_RECOVERY_20261113.md; the incident is infrastructure, not an additional physical failure or efficacy result.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-012](LOGS/2026-W46.md#exp-2026w46-012): enabled separate fresh GPT-6.1 Sol/GPT-5 batches with the exact selected model for generation and repairs, unified-v2 prompts and the same default strategy-v2 Jev controller. Five designs per model; hard ceilings include optional inspection decisions. 83 offline tests passed, final three routing/pointer tests rechecked, syntax/render/guide checks passed. No live API or physics runs; user sequential PowerShell commands are in ADAPTIVE_BATCH.md. Relative performance and Jev-specific benefit remain unmeasured.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-011](LOGS/2026-W46.md#exp-2026w46-011): updated all nine future one-shot settings to buildarena-unified-v2, preserving original task/material/API/engineering detail through an explicit forty-entry workflow adaptation plus one API reminder rewrite. Nine full prompts and source-to-replacement audits are inspectable in code/prompts/oneshot_v2/. Support-only, matrix, adaptive and new strategy-replay plans use v2; replay archives original generation prompts separately and reuses the same initial programs/evidence. 94 offline tests pass, rendering/compilation/guide lint pass; no live API or physics calls. Existing artifacts are unchanged and old code-pinned plans need a new Plan. This is an additional prompt variable, not evidence of improved performance or Jev-specific benefit.


【Agent @Codex】【2026-11-13】
[EXP-2026W46-010](LOGS/2026-W46.md#exp-2026w46-010): implemented paired strategy-v2 replay from the five ORIGINAL starts and only their initial evidence. Jev now chooses strategy/focus/selective evidence with at most one inspection follow-up per review; exact component failures, reported edit effects, thermal geometry and repair contracts are included. Jev <=2 preview sheets; GPT <=4 selected originals including during checkpoints when available. 73 offline tests passed; final affected 21 rechecked. Observer-v2 installed and stopped-state ping passed. New inference/physics remain zero; prepared run is lift_hard_20261113_150440_551c, allowance USD 9.49 (not a cap). Previous successes/repair memories are excluded; efficacy and Jev-specific/transfer claims await user-run outcomes and controls. Commands in STRATEGY_RERUN.md.

【Agent @Codex】【2026-11-13】
[EXP-2026W46-007](LOGS/2026-W46.md#exp-2026w46-007): user's completed five-fresh-start adaptive batch yields 3/5 final passes (60%), mean final parts 12.6 and mean maximum height 611.244 across all five. Initial end-to-end success 0/5; all trajectories use three reviews. All fourteen physical captures/scorer outputs and 168 engine-image hashes revalidated offline; cost USD 1.705402616 and duration 33m17s. Jev chose visual whenever images existed (nine) and text otherwise (six), never abandonment; this does not establish a gain over an availability rule/GPT-only repair. Detailed component failure logs existed but generic top-level errors reached the model. Analysis and complete real Jev request/response are archived inside the batch; no new inference/physics or code changes.

【Agent @Codex】【2026-11-13】
[EXP-2026W46-006](LOGS/2026-W46.md#exp-2026w46-006): prepared five fresh independent Sol Lift/hard starting designs with sequential end-to-end generation, checks, physics and three Jev/repair rounds maximum. 38 offline tests pass; installed observer ready/stopped; five jobs pending with zero new inference or physics. Batch reports account initial and final outcomes separately and include generation costs; maximum 35 model requests and 20 physics tests. User launches the visible PowerShell command in ADAPTIVE_BATCH.md. This extends the one-case feasibility pilot without reopening frozen reproduction or claiming transfer.

【Agent @Codex】【2026-11-13】
[EXP-2026W46-005](LOGS/2026-W46.md#exp-2026w46-005): user's adaptive Run completed with an official pass after one Jev REPAIR_VISUAL decision and one twelve-image Sol repair. Sixteen parts unchanged; max height 5.09 to 1489.41, elevation change -2.51 to 597.88; reported API cost USD 0.11764134. Actual program edits target nozzle/heater twists and assembly translations. Stop after pass; this one-case feasibility outcome does not establish stable intact flight, Jev value over GPT-only repair or held-out transfer. Preserve evidence and plan controlled follow-up; no new paid run launched for this analysis.

【Agent @Codex】【2026-11-13】
[EXP-2026W46-004](LOGS/2026-W46.md#exp-2026w46-004): user's first adaptive Physics captured complete 30-second telemetry and all twelve views, then the wrapper imported the original scorer from the wrong cwd. Fixed import scope and recovered saved evidence offline without repeat physics or API calls. Original scorer yields pass=False, max height 5.09, elevation change -2.51; 3,750 rows/five streams validated. 24 adaptive tests pass including a fresh-process real-scorer regression. Same run is physics_ready_for_review, reviews/API calls both zero. Frozen baseline unchanged; next action is user-launched Run.

【Agent @Codex】【2026-11-12】
[EXP-2026W46-003](LOGS/2026-W46.md#exp-2026w46-003): implemented the separately authorized adaptive pilot for one reused failed Sol Lift/hard design. Three review rounds and six model calls maximum; original compiler/scorers and frozen baselines preserved. 57 targeted offline tests passed, and the installed observer returned six usable stopped-state camera views with metadata. User next launches free Physics, then paid Run; no paid inference or physics was performed during setup. Improvement and held-out transfer remain unmeasured. See ADAPTIVE_BUILDARENA.md for commands and evidence boundaries; no discussion closure or finalized method claim.

【Agent @Codex】【2026-11-06】
[EXP-2026W45-027](LOGS/2026-W45.md#exp-2026w45-027): the local 90-attempt matrix is complete: 63 valid physical evaluations, 27 retained construction failures, no pending/error records. All 142000 raw telemetry rows revalidated and per-design analysis files match. GPT-5 passed 4/45 and Sol 19/45; Support L1/L2/L3 rates 40/0/0 versus 100/100/60; both models fail all medium/hard Lift attempts. Final uninterrupted command evaluated the last 60 designs in 36m35s; all recorded evaluation commands total 40m06s excluding human gaps. Final report contains all level metrics, export-only parts means, all-attempt outcome means and timestamp ledger. This converges the local execution milestone while leaving published n=64/version-equivalent reproduction and the future research-method decision open. No new inference or simulation launched for this summary.

【Agent @Codex】【2026-11-05】
[EXP-2026W45-026](LOGS/2026-W45.md#exp-2026w45-026): user's batch captured/scored two more Support/hard candidates, then Windows denied a redundant JSON replacement that only saved timing. All three scored outcomes and telemetry remain intact; 60 exports pending, 27 construction failures and zero infrastructure-error records. Added bounded local-save retries/unique pending files and removed the post-score timing rewrite; twenty matrix tests pass including an actual Windows reader-lock test. Actual offline report save preserved the three results. No logging/game procedure changed and no experiment launched by assistant; user resumes existing Environment all command, starting at g5_support_hard_04.

【Agent @Codex】【2026-11-05】
[EXP-2026W45-024](LOGS/2026-W45.md#exp-2026w45-024): corrected local runner regressions after the user's foreground-loss log. Startup auto-focus had remained present; mandatory Alt+Tab wording was wrong. Restored bounded automatic foreground recovery and the prior held-click routine. Saved pre-simulation screenshot and default LuaRoot independently show the candidate never loaded; added exact imported-Lua verification before physics rather than treating missing logs as a design failure. Seventeen matrix plus eight focus tests pass, and actual screen import now loads the stopped bridge with exact matching Lua. No new physics/API run launched; user retry remains the next complete-capture check.

【Agent @Codex】【2026-11-05】
[EXP-2026W45-023](LOGS/2026-W45.md#exp-2026w45-023): user's pilot stopped on foreground focus loss, then blocked repeated execution pending explicit Retry; no scored bridge result exists. Clarified that assistant screen-based setup remains authorized while the user launches experiments. Added calibrated optional local-level loading and all-environment grouping; 13 offline tests and 63-unique-record selection pass. Loaded soft and flat levels through the actual UI, then restored stopped Support/hard with Lua/editor hidden and speed 100 percent. No simulation or API request was started. Next is the user's single-design LoadLevel/Retry check, followed by the automatic grouped run only after valid scoring.

【Agent @Codex】【2026-11-05】
[EXP-2026W45-021](LOGS/2026-W45.md#exp-2026w45-021) and [EXP-2026W45-022](LOGS/2026-W45.md#exp-2026w45-022): prepared all 63 matrix exports with original task preprocessors and retained 27 construction failures. The first interactive Support/hard preview was stopped by the user before clipboard capture, so matrix physics results remain 0 scored. User now prefers to launch and observe all experiments from their own terminal; preference saved in MODE.md. Added a foreground runner and MATRIX_PHYSICS.md with a single-design live capture check before manually selected environment groups. Eleven offline tests, syntax and 63 prepared hashes pass; no new inference or live batch was launched in the handoff turn. Converge on complete valid captures from the frozen matrix, without replacement generation or a new research-method claim.

> **格式**：每条以 `【角色@姓名】【YYYY-MM-DD HH:MM】` 开头。
> **角色**：`PI` / `Lead` / `Collab` / `Agent`。
> **Agent 发言必须**：(a) 链接到 `LOGS/...#EXP-...`；(b) 直接贴关键数字，不让读者跳页。

---

【User】【2026-10-20】
Requested: kick-start the project by running BuildArena and reproducing results. Selected expert mode. Clarified that Besiege was extracted from a standalone archive under Downloads, with no Steam installation. Requested an OpenAI ChatGPT model; API access will be provided later.

---

【Agent @Codex】【2026-10-20】
[EXP-2026W43-003](LOGS/2026-W43.md#exp-2026w43-003): six offline integration checks passed; a two-block BSG and SQLite database were produced. All 15 module-presence checks passed, pip reports no broken requirements, and nine task settings are available. The initial smoke invocation failed while dependencies were still installing; it is preserved separately as EXP-2026W43-002.

Zero LLM samples and zero physics-evaluated samples have run. API access, Lua mod runtime compatibility, and UI calibration remain prerequisites. Local standalone game 1.90-25333 differs from the paper's Steam 1.75 build 23370. See REPRODUCTION.md for provenance, commands, published GPT-4o targets, and deviations. No new method or alternate benchmark is introduced by this reproduction setup.

---

【Agent @Codex】【2026-10-20】
[EXP-2026W43-004](LOGS/2026-W43.md#exp-2026w43-004): installed 37 hash-verified files from the mod author's `ilyshk4/luamod` repository (manifest 1.1.9). In-game verification passed mod recognition, Ctrl+L, upstream BSG import, embedded Lua execution, two-block tracking, clipboard capture, and upstream CSV cleanup. Captured **301 valid rows**, with **0.04-second intervals (25 Hz)** per block. Current fullscreen UI positions are saved in config.py. See LUA_SETUP.md. This supersedes the earlier missing-mod blocker; no model benchmark success is claimed.

【Agent @Codex】【2026-11-04 19:49】Resource audit: [EXP-2026W45-013](LOGS/2026-W45.md#exp-2026w45-013) accounts for all 1470 original API responses, including 300 discarded build calls; mean/design 8.809M input, 46.36k output, 294 API calls and 292 team replies, versus one-shot 9.259k input, 9.389k output, one API call and zero multi-agent replies. Amortized timestamp-derived generation time is 46.33 versus 2.27 minutes/design, including original retry/scheduler/event sleeps. Latest paper v7 Table 5 adds GPT-5 resource figures (7.349M input, 209.9k output, 242 requests); all nine paper resource rows are compared. No paper time/turn figures fabricated; no new inference. These frozen comparisons support resource/failure analysis, not an RSI or causal superiority claim.

【Agent @Codex】【2026-11-04】Combined comparison: [EXP-2026W45-017](LOGS/2026-W45.md#exp-2026w45-017) joins physics and resources for all three frozen runs. GPT-5 one shot: 103.6 mean parts, 0/5 passes, mean official load 0; Sol one shot: 100.6 parts, 3/5 passes, load 147.716; original Sol: 92.4 parts, 0/5 passes, load 0. Every table retains n=5 and zero load for valid failures. No inference or simulation was added; small-sample and scorer limitations remain explicit.

【Agent @Codex】【2026-11-05】Completed matrix: [EXP-2026W45-020](LOGS/2026-W45.md#exp-2026w45-020) finishes 90 fresh one-shot responses across 18 model/task/level conditions, five each. GPT-5 exported 29/45; Sol exported 34/45; total 63 exports and 27 retained failures, reported USD 9.17632125 in 46.44 minutes. All native XML/part counts, export-copy checksums, planned prompts and baseline source hashes pass audit. No repair requests or physics tests were run; these counts describe construction validity, not task success. The generation process has exited and the batch is preserved for analysis, with no replacement sampling.

【Agent @Codex】【2026-11-11】Weekly Retro:
Reviewed all 28 W45 EXP blocks and the recent activity decisions. Supported: local one-shot generation is substantially cheaper than the traced original workflow; the completed 90-attempt matrix preserves 27 construction failures and scores all 63 exports, with GPT-5 4/45 and Sol 19/45 passes. Rejected as sufficient explanations: raw API request counts as completed designs, telemetry-validation errors as physical failure, and model-generated checks as verified engineering facts. EXP-2026W45-006's wrapper crash and later focus/click/persistence issues were corrected; no repeated experiment is needed for this review. User decisions retain terminal-launched experiments, cost estimates, frozen one-shot generation and conceptual Jev research without implementation. Open: reliable physical feedback, matched-budget benefit of Jev, transfer and novelty. No finalized idea/method conflict is asserted because both remain drafts. CIRCLE-1 persists on the old reproduction topic: local execution milestones are complete; full published-condition reproduction remains unclaimed, and this literature review will produce a bounded reference guide rather than reopen generation or finalize a new research direction.

【Agent @Codex】【2026-11-25】 The audit found zero repairs after a first pass among 70 passing BuildArena design instances. Of the 101 completed-campaign GPT-5 operation-list repair responses, 48 stopped before physics because of construction or output validity, including 10 Support responses with JSON comments. The historical matched Lift L3 result continues to favor direct Sol in this sample. Jev's 13 extra inspections quantify added calls, while a benefit from routing screenshots remains an open question because prior failures determine which evidence is available. [Decision audit](LOGS/2026-W48.md#exp-2026w48-007)

【Agent @Codex】【2026-11-25】 The exact-edit audit separates proposal validity from physics. Across eight common operation-list settings, Sol reached physics on 38/40 repairs and passed 11/38 of those tests. GPT-5 reached physics on 50/86 repairs and passed 9/50. Lift produced the clearest mechanism examples: Sol corrected measured actuator orientations and assembly axes, while GPT-5 often attempted twists and attachments the builder rejected. The denominators condition on different starting designs and repair histories. [Case-level analysis](LOGS/2026-W48.md#exp-2026w48-008)

【Agent @Codex】【2026-11-26】 Proposal for discussion. Restrict Jev to selecting evidence for repair or checking a supplied claim against observed evidence. The first candidate test pairs the same archived failing revisions across GPT with the current full evidence, GPT with four rule-selected frames, and GPT with at most four Jev-selected frames from validated bundles. Keep the repair prompt, model, task constraints, text evidence, benchmark scorer, and repair budget fixed. Check held-out routing performance, repair success, total cost, and end-to-end latency including Jev. Measure text-evidence selection and claim screening as independent follow-up arms. The prior small matched Lift L3 comparison favored direct Sol. Sol operation-list requests with 16 frames had a median saved payload of 4.96 MB across 39 responses. Request timing by frame count is observational. [Decision audit](LOGS/2026-W48.md#exp-2026w48-008) · [Evaluation and simulation preprint](https://arxiv.org/abs/2610.01834v3) · [Decision delegation preprint](https://arxiv.org/abs/2610.21412)

【Agent @Codex】【2026-11-26】 Derived an evidence packet for Support L3 design 04 revision 0 from the archived scorer, saved screenshot bundle index, and raw ballast trace. The first threshold crossing lies between 1.80 and 1.84 simulation seconds, while the first during capture is at 5.00 seconds. Per-block failure identity and component stability are unobserved in this BuildArena archive. Found that the current generic event heuristic reads the last CSV coordinate as vertical, while the Support scorer reads the middle position coordinate as vertical. Proposed an explicit per-source coordinate schema and optional diagnostic sidecar using GUID mapping, runtime block poses, and validated connection events. Archived example selector output is illustrative. [Example packet](outputs/buildarena_evidence_example_20261126/support_l3_revision0.json)

【Agent @Codex】【2026-11-26】 BesiegeField coverage audit. Per-block GUID mapping and pose samples exist. The model receives derived analysis and before/after images. The monitor records native progress and win events. Lift L5 has three native wins before the scheduled H at 4.50 seconds, so phase timing helps distinguish winning trajectories from evidence of the intended actuator sequence. Proposed selection from evidence bundles keyed to the first measurable discrepancy. [Archive audit](LOGS/2026-W48.md#exp-2026w48-009)

【Agent @Codex】【2026-11-26】 Implemented opt-in Jev evidence selection and deterministic repair prediction checks in BuildArena and BesiegeField. The shared selector operates on measured events and timed frame bundles, and official evaluators still determine success. Offline verification covered 151 archived revisions across all configured settings. Performance remains open pending the proposed paired experiment. [Implementation log](LOGS/2026-W48.md#exp-2026w48-010)

【Agent @Codex】【2026-11-26】 Prepared two matched-protocol, user-launched Transport-only Jev campaigns for Sol and GPT-5. Each has 15 fresh designs with paired telemetry tracking seeds, direct OpenAI for GPT, OpenRouter for Jev, and the original operation-list scorer and repair budget. Eleven offline tests and six archived evidence replays passed. Paid runs are pending. [Campaign setup](LOGS/2026-W48.md#exp-2026w48-011)

【Agent @Codex】【2026-11-26】 Recovered Sol Transport L1 design 1 as an initial pass from complete saved telemetry. Corrected the post-capture reset order and migrated only the adapter pin for the two active Transport campaigns. An Observer preflight confirms stopped build mode. [Recovery log](LOGS/2026-W48.md#exp-2026w48-012)

【Agent @Codex】【2026-11-26】 Both Jev Transport campaigns completed. Sol passed 4/15 and GPT-5 passed 1/15. Jev attached four full frames to each of 46 routed repairs. All 16 FIRST_EVENT bundles had their nearest during frame over two seconds after the event. The largest GPT-5 bottleneck on L2/L3 was invalid initial output, which prevented Jev and repair from running on eight designs. [Completed audit](LOGS/2026-W48.md#exp-2026w48-014)

【Agent @Codex】【2026-11-27】 Prepared a Transport L1–L3 run with 15 fresh Sol operation-list designs, three repairs each, and up to four original screenshots per repair. Jev selects individual frames from measured event and camera metadata in one request. Archived traces across all three levels verified candidate routing with mocked responses. A paired comparison is still needed to attribute any change in success or latency to the selector. [Campaign setup](LOGS/2026-W48.md#exp-2026w48-015)

【Agent @Codex】【2026-11-27】 The metadata-only Sol Transport campaign completed 9/15 versus 4/15 with the earlier bundle selector. All nine current passes were initial, and zero of six failed starts were recovered. The median Jev payload fell from 377.79 kB to 5.18 kB, and frames per Jev-routed repair fell from 4.00 to 3.50. A verified L2 decision sent two build views and one 5.01 s live view for an event measured at 0.24 s. The result establishes a smaller evidence request. It leaves repair effectiveness open pending a matched comparison. [Completed audit](LOGS/2026-W48.md#exp-2026w48-016)

【Agent @Codex】【2026-11-27】 Prepared the matched-start Transport replay. Nine initial passes carry forward, and six archived failed designs restart at repair 1. The richer text-only Jev request includes the scorer result, trace samples, controls and capture inventory. All approved candidate frames reach GPT. The per-frame report records Jev confidence and links each decision to the repair outcome. [Replay setup](LOGS/2026-W48.md#exp-2026w48-017)

【Agent @Codex】【2026-11-27】 The matched-start Transport replay finished at 9/15 after carrying forward the nine original passes. Neither repair policy recovered any of the same six failed starts. The updated policy delivered 95 screenshots versus 49 in the previous repairs. Jev included 95 of 96 candidates. [Matched replay results](LOGS/2026-W48.md#exp-2026w48-017)

【Agent】【2026-11-30】Weekly Retro: W48 logged nine supported, five partial, three crashed and zero falsified entries. Sol's tree runs recorded 18/20 final passes across four local settings. GPT-5's completed operation-list run reached 9/45, with separate start conditions and an incomplete representation comparison. The repair audit recovered 285 program diffs and 133 paired exports from 289 records. The Transport evidence experiments changed what the reviewer saw, but different starts or bundled changes still limit attribution. The main decisions were to retain three-repair budgets for the existing comparisons, resume interrupted work in the same run, and have the user launch and observe all benchmark runs. W48 recorded no stop escalation. The timeline's CIRCLE-1 warnings remain on reproduction and adaptive comparisons. For reproduction, use one pinned original-condition fidelity study. To resolve repair attribution, replay one isolated edit on an identical saved start and then test it on fresh geometry. The working idea and method contain no finalized claim that conflicts with these findings. [W48 experiments](LOGS/2026-W48.md) · [W48 decisions](LOGS/2026-W48-activity.md)

【Agent @Codex】【2026-12-07 16:48】 Weekly Retro for 2026-W49. The brace-only loop recorded zero new skills despite 13/16 final passes, and the exposure audit found same-task L3 solution text in 54/55 initial and 25/38 repair requests. Sol's later Lift run passed 5/5 by repair 1, and the Transport pilot promoted three edits. Match frozen versions, memory and budgets before attributing gains to any one component. CIRCLE-1 still flags reproduction and adaptive comparisons, and CIRCLE-3 flags the adaptive comparison across weeks. Bring one pinned fidelity check and one held-out ablation to the meeting for a decision. [W49 retro](LOGS/2026-W49.md#3-本周回顾weekly-retro周末由-agent-汇总) · [Skill exposure](LOGS/2026-W49.md#exp-2026w49-024) · [Weekly decisions](LOGS/2026-W49-activity.md)

## Resolution（关闭议题时必填）

【Agent @Codex】【2026-11-04】
[EXP-2026W45-012](LOGS/2026-W45.md#exp-2026w45-012): completed user one-shot physics run is incorporated into both comparison tables and SUPPORT_RESULTS.md. Original: n=5, mean parts 92.4, success 0%, mean load 0. One shot: n=5, mean parts 100.6, success 60% (3/5), mean load 147.716 (147.7 displayed), including failed zeroes. Six report/evaluation tests passed and both CSV tables match. This is a pilot comparison with adapter/budget/game differences, not a causal RSI gain or published-model ranking. No new generation or simulation was run for the table update.

【Agent @Codex】【2026-11-04】
[EXP-2026W45-011](LOGS/2026-W45.md#exp-2026w45-011): user completed five one-shot exports (70/142/74/86/131 parts; mean 100.6; reported generation cost USD 0.4963024). Selected that finished run, prepared five original Support test BSGs and an original-versus-one-shot comparison table. Six evaluator tests and five XML checks passed. Native game UI now has support_hard loaded, Free Build Mode enabled, stopped simulation and Lua hidden. Physical results remain 0/5 evaluated pending foreground test command; no additional model calls or improvement claim.

【Agent @Codex】【2026-11-04】
[EXP-2026W45-010](LOGS/2026-W45.md#exp-2026w45-010): user requested a one-shot comparator. Added a separate combined-prompt runner: exact Support/hard task and five role prompts, one JSON operation program per model request, original geometry execution and artifact/cost logging. Seven offline tests passed; saved five-design planning estimate USD 2.183725, no real inference or physics. The representation/adapter/token-cap differences are documented in ONE_SHOT_SUPPORT.md. Original baseline is preserved; comparative performance remains unmeasured until generation and same-environment tests run.

【Agent @Codex】【2026-11-04】
[EXP-2026W45-009](LOGS/2026-W45.md#exp-2026w45-009): real HTTP inputs establish missing reviewer delivery at the draft summary for designs 3/5 (four input messages, zero reviewer messages). Design 3's reviewer withheld approval but mentioned TERMINATE in a negated sentence; substring stopping still ended the team. Missing summaries were passed as blueprints without validation or the original Support goal, enabling cart substitution. The 236-part first plan also exceeds approximately 150 Builder turns allowed by the 300-turn alternating team cap. These findings require separating compatibility/control-flow repair from any later RSI gain; no one-shot comparison is measured. Original runtime files are unchanged; raw-request audit evidence is saved.

【Agent @Codex】【2026-11-04】
[EXP-2026W45-008](LOGS/2026-W45.md#exp-2026w45-008): five-case Support/hard pilot is scored: 0/5 pass, mean parts 92.4, mean official load 0.0; hold times 0.28–0.36 seconds versus required 2. Design 5 recovered from existing raw CSV with audited complete-row input, no repeat physics/inference. Designs 1/2/4 hit build turn ceiling with no connector operations. Designs 3/5 received invalid blueprint summaries and drifted to carts; built-in refinement triggered on their Powered Wheels, inspected orientation, and left operation histories exactly unchanged. These are distinct agent/workflow failure modes; no RSI improvement or significant model ranking is established. SUPPORT_RESULTS.md records the evidence and limits.

【Agent @Codex】【2026-11-04】
[EXP-2026W45-007](LOGS/2026-W45.md#exp-2026w45-007): recovered the user's completed Design 1 attempt 2 offline. The wrapper had rejected one incomplete clipboard row despite 409 valid position and 410 mass rows spanning 0.32–16.64 seconds. Original scoring yields pass=False, hold time 0.36 seconds versus required 2, minimum height 0.77 and official load 0. Partial-row handling and Analyze stage now preserve the raw trace and produce 1/5 evaluated; no repeat physics or API inference. Four designs remain to test.

【Agent @Codex】【2026-11-04】
[EXP-2026W45-006](LOGS/2026-W45.md#exp-2026w45-006): first recorded physics test crashed before CSV capture because the local wrapper created a 263-character Windows path. New paths are 198–206 characters and checked for write access before UI input; five offline tests passed. Separately enabled Free Build Mode to match BLV DisableBounds=True, verified physics and Lua position/mass logging in a short unscored preview, then stopped/reset and hid Lua. Retain 0/5 scored evaluations pending explicit Design 1 retry, then remaining designs. No model regeneration or API charge.

【Agent @Codex】【2026-11-04】
[EXP-2026W45-005](LOGS/2026-W45.md#exp-2026w45-005): original five-root construction has finished. Selected one terminal artifact per root, with parts 147,149,9,149,8 (mean 92.4); refined successors replace their objected predecessors. Five upstream test BSGs and a foreground physics runner/report are prepared. Four offline tests passed, including original scoring on synthetic telemetry. Besiege Support level, stopped state, 100% speed and Ctrl+L were inspected; panel hidden afterward. Real evaluations remain 0/5, so aggregate success/load are blank. The next concrete milestone is five valid trajectory captures from this frozen batch, with no further generation; construction-stage completion is not physical success.

【Agent @Codex】【2026-11-03】Weekly Retro:
Reviewed the prior recorded week W43 (10 EXP blocks; no W44 record): supported results include the offline construction core, Lua logging and bounded launcher; EXP-2026W43-002 preserves the initial dependency-install crash. EXP-2026W43-009 establishes one-case pipeline completion with 436 CSV rows and a failed Lift design. EXP-2026W43-010 rejects sufficiency of the broad hierarchy/RSI/skill-library novelty claim. Generalized physical success and the proposed selective-revalidation mechanism remain untested. No finalized idea/method claim conflicts with these outcomes because those anchors remain templates. The user's USD 1 authorization applied to the setup pilot; later API experiments were discussed but not executed. The CIRCLE-1 alert reflects the still-open reproduction discussion after three recorded milestones; converge by retaining the completed one-case pipeline as evidence and treating broader benchmark/novelty work as separate future milestones, without repeating generation. No new topic or finalized method is declared here.

【Agent @Codex】【2026-10-21】
[EXP-2026W43-009](LOGS/2026-W43.md#exp-2026w43-009): the user completed Simulate and Analyze for xtw7di2a. Manifest now records pipeline_completed=true and physics_pass=false; the successful console reports 436 cleaned rows. Easy Lift uses effective propulsion/mass >1, and its active-cannon flag measures burning state; Easy simulation does not program firing controls. This establishes the local one-case pipeline, not published-score reproduction. User selected transferable self-improvement across new construction tasks as the proposed research lead. RESEARCH_PLAN_DRAFT.md develops the hierarchy, spatial contracts, skill/repair evolution and matched-budget transfer tests; idea.md and method.md remain unfinalized.

【Agent @Codex】【2026-10-21】
[EXP-2026W43-008](LOGS/2026-W43.md#exp-2026w43-008): simulation stopped at foreground activation before Step 1. Added exact-title Unity-window selection, verified focus and a 20-second manual fallback. Eight focus regression tests and one selection regression passed; live read-only enumeration confirmed title Besiege and class UnityWndClass. The saved run remains ready_for_simulation, with zero new API calls. A real simulation retry is still required.

Preparation update 2026-10-21: [EXP-2026W43-005](LOGS/2026-W43.md#exp-2026w43-005) passed 3 offline budget tests with 0 real API calls. User authorized GPT-4o mini and maximum USD 1 for one setup-test sample. ONE_CASE_TEST.md documents the three stages and hidden local replacement-key prompt. Paid generation and full-circle validation have not yet run.

> Status 切到 `Resolved` 时，本节必须全部填好；否则不许关闭。

- **Decision**：(一段话说明最终结论)
- **Rationale**：(为什么这是结论，基于哪些 EXP / 哪些论证)
- **Propagated to**：
  - `method.md § X`（写明改了什么）
  - `idea.md § Y`（如有）
  - `EXP-YYYYWww-NNN`（受影响的实验）
- **Closed by**：`PI @姓名`
- **Closed at**：`YYYY-MM-DD HH:MM`

---

## 关闭流程（Agent 执行）

1. 确认 `Resolution` 各字段已填（Decision / Rationale / Propagated to / Closed by / Closed at），且 Status 已切到 `Resolved`。
2. 运行 `python tools/new_disc.py close "<slug>"`：脚本校验 Resolution → 归档为 `Discussion/Archive/DISC-YYYYWww-NNN-<slug>.md`（文件名含议题号，可反查）→ 从 `tools/templates/Discussion.template.md` 重置本文件。
3. 在 `method.md` / `idea.md` 受影响章节追加 changelog 条目，并反向链回归档路径。
4. 开启下一个议题：`python tools/new_disc.py open "<标题>"`（编号由脚本分配，避免撞号）。

【Agent @Codex】【2026-11-13】
Timeline check after T-2026W46-003 flags CIRCLE-1 for both adaptive and frozen reproduction topics. Convergence: retain the completed implementation/results, stop adding uncontrolled variants, and use matched-start/matched-budget prompt, image or stopping comparisons for the next scientific decision. This summary does not launch a new experiment or reopen full published-condition reproduction.
【Agent @Codex】【2026-12-01】The approved five-design Lift L3 campaign is ready for user launch. The archive contains 36 distinct passing repairs across 81 Sol Lift runs. Three offline tests covered actual-parent pairing, skill versioning and delivery to later initial and repair prompts. Live use and native pass rates remain open. The next decision uses the saved skill selections, operation changes and physics outcomes from this campaign. [Experiment record](LOGS/2026-W49.md#exp-2026w49-008)
【Agent @Codex】【2026-12-01】The five L3 designs all failed at generation and passed on repair 1 after applying S026. Four repairs changed only module placement, and all five passing exports shared the same seven-block geometry. This resolves the workflow question of whether the builder uses learned guidance; transfer beyond that layout remains open. [Result](LOGS/2026-W49.md#exp-2026w49-009)
【Agent @Codex】【2026-12-01】GPT-5 passed 7/10 officially, 6/10 excluding a scorer flag. D7 retrieved the heater correction from D6 and passed after applying the two recorded changes. The historical no-library GPT-5 result was 0/5 on different starts. [Result](LOGS/2026-W49.md#exp-2026w49-011)
【Agent @Codex】【2026-12-02】Sol passed 20/20 and GPT-5 passed 7/20 across Support and Transport L3. Support GPT-5 reused S010 on D10. Eight GPT-5 Transport starts failed validation, limiting inference about physical skill transfer. [Results](LOGS/2026-W49.md#exp-2026w49-019)

【Agent @Codex】【2026-12-14】Weekly Retro (W50)

The [four W50 records](LOGS/2026-W50.md) contain one supported implementation check (003), three partial results (001, 002, 004) and no formal rejections. The search schedule ran, but evolving its rule yielded no additional successes in 30 paired searches. The BuildArena agent retained nine edits and passed 16/30 main designs. Parents and candidates each passed 35/58 validations. Screenshots accompanied 10/45 BesiegeField wins versus 6/45 with text under shared Jev guidance. The separate BesiegeField harness study paused before its first full cycle. These results leave transfer and the incremental value of Jev open. The draft idea and method make no conflicting claim.

The [activity log](LOGS/2026-W50-activity.md) records the user's launch preference, shared skills within BesiegeField families and a reduced budget of two physics trials per search. It records no stop escalation. The timeline flags CIRCLE-1 for reproduction and adaptation and CIRCLE-3 for adaptation. Keep published-condition reproduction on hold. A held-out comparison of frozen harness versions with identical memory and budgets would resolve the adaptation question more directly than another uncontrolled run.

【Agent @Codex】【2026-12-17】[Ten measured BuildArena trials](reports/fast_trials_20261217/results.md) sharpen the question of score comparability. All six passing Lift flights showed rapid separation of tracked parts near 1,489 m. The archived 1,782.30 m peak came from a brace that had separated from the tracked cannon. Report the native score alongside a check of body integrity and keep the coverage-conditioned seed separate. Both bridges lost their unbraced central rows. Compare direct central bracing with the current layouts at fixed height and part count before attributing any improvement to the search policy.

【Agent】【2026-12-21】Weekly Retro: W51

The [nine records](LOGS/2026-W51.md) rejected four hypotheses (001, 003, 004, 007). The observed Astra and adaptive workflows did not improve main wins on the tested cases, replay consistency alone did not establish intended physical behavior, and the geometry leaders missed the targets. Four implementation checks passed (002, 005, 008, 009) covering recovery, candidate exports and instrumentation of the two supplied machines. The geometry ranking evidence was partial (006). The [activity log](LOGS/2026-W51-activity.md) records the user's ten-level Astra campaign with two starts, three repairs and online skills, and no stop escalation. The user later requested raw experiment archival. No conflict with the draft idea or method was identified.

CIRCLE-1 remains open for reproduction and adaptation, with CIRCLE-3 also open for adaptation. Compare identical Lift inputs, measurement definitions and environment settings before interpreting search performance. Hold further adaptation claims for a paired evaluation using fixed starts, memory and budgets.

【Agent @Codex】【2026-12-21】The [Lift scene audit](reports/lift_scene_20261221/README.md) found a Level Editor world collider whose lower face matches the observed abrupt reversals at about 1,490 m. The built-in Barren Expanse removes it on startup. Preserve the editor scores as scene-specific observations. Keep adaptation and further height rankings on hold until a matched replay measures the body and peak in the intended sandbox.

【Agent @Codex】【2026-12-21】[The matched Playground pair](reports/lift_scene_20261221/README.md) exceeded both original height references using unchanged strength-4 exports. All 44 L5R2 parts stayed together at 10.4 km. L6R3 carried 50 of 52 parts to 9.54 km. This resolves the earlier altitude ceiling for these two machines. Separate editor trials from sandbox comparisons. Keep the broader adaptation question pending repeated trials with matched starts and the same four-block sampling policy.

【Agent @Codex】【2026-12-21】The [environment audit](reports/environment_audit_20261221/README.md) found 61 sharp altitude reversals in historical Lift logs, including all six high flights from our search. The scene policy now requires Barren Expanse for Lift and Transport and the supplied editor levels for Support and BesiegeField. No comparable ceiling event appeared in the latter tasks. The 701 saved BesiegeField scores reproduced offline. Retest the same eight Lift inputs before drawing conclusions about design quality or adaptation.

【Agent @Codex】【2026-12-23】[The overnight search](reports/overnight_20261222/README.md) covered 39 settings and reproduced 1,297 scored measurements offline. Keep the eight-launch mechanical baseline. The strongest Lift results came from changing the construction and heater spacing. Five repeats per machine gave medians of 14,841.48 m on L2 and 13,779.66 m on L3. The three Transport controllers stopped in the correct zone in 9/9 reruns. Only one eligible Support repeat held throughout. Treat three of the 13 Field wins as unconfirmed ring paths. At the same number of scored attempts the BuildArena peaks split 4–4 with one unresolved pair, and Field won on nine settings versus eight for Sol after excluding the three ring levels.

The [label comparison](reports/overnight_20261222/search_findings.md) identified a tracking mismatch in four development examples. Keep diagnostics separate from training, preserve the original predictor and require fresh task groups before attributing progress to adaptation or a better updater. All current results are on familiar problems. No change to the research objective or promotion of a solver.

【Agent @Codex】【2026-12-23】[Two self-edits under a fixed physics budget](reports/rsi_20261223/README.md) · EXP-2026W52-018–022

The original, first and second updater solved 11/16 groups on the primary split. The first change affected later nominations in two of five archived permutations. A secondary weighted vote changed an actual pair of machines, yet solved 8/12 for every version in the primary grouping. Both finalists were also selected by the original updater. The L3 median rose to 14,527.62 m and L2 reached 14,857.43 m over five fresh launches each.

My recommendation for the unresolved search line is to retain the initial rule and close this round of aggregation changes. Three of eight Delivery pools had no winner. Test a learner that can propose a different physical repair against a fixed repair at equal trial cost on previously unused layout families. Keep the confirmation flights outside the learning and deployment comparisons. This is a recommendation for the open issue. The production defaults and project objective are unchanged.

【Agent @Codex】【2026-12-23】[Future BesiegeField scope](RSI_EXPERIMENT_PLAN_DRAFT.md#current-experiment-priorities)

The user paused BuildArena and requested that strong settings stay out of future runs. The [field survey](LOGS/2026-W52.md#exp-2026w52-014) and [later trials](LOGS/2026-W52.md#exp-2026w52-021) leave [six levels](code/configs/besiegefield_focus.json) with a native win condition and zero wins in 99 discovery trials. Delivery L9 and Fetch L1 account for 76 of those attempts. Prioritize them for new physical repairs. The ranking edits tied the original at 11/16. This is a planning decision using existing measurements.

【Agent @Codex】【2026-12-23】[Decision replay](reports/rsi_provenance_20261223/README.md) · [EXP-2026W52-023](LOGS/2026-W52.md#exp-2026w52-023)

The standalone replay recomputed all 10 proposals and 720 orderings without query labels. The primary second edit tied an alternative across 19 probes. All 192 machine parameter vectors are in the seeded streams, but earlier case-specific development supplied the templates and heuristics. M0, M1 and M2 each solved 11/16 groups. Report the engineering results and frozen comparison separately. A fresh test of learning physical repairs and of the updater itself remains a proposal.

【Agent @Codex】【2026-12-23】[Proposed autonomous A to E loop](reports/field_autonomy_20261223/README.md) · [EXP-2026W52-024](LOGS/2026-W52.md#exp-2026w52-024)

The archived six-level survey has 0/99 native wins and 95 geometry IDs. Fly showed under 0.001 m rise relative to tick 100 and Fetch under 0.096 m of payload rise. The proposal uses local, automatically measured repair pairs and separates first-win engineering coverage from updater qualification. The offline plan checker is available. No live search was launched or approved by this plan.

【Agent @Codex】【2026-12-23】[EXP-2026W52-025](LOGS/2026-W52.md#exp-2026w52-025)

[Autonomous six-level pilot](reports/field_autonomy_20261223/README.md) passed the full offline dry run, including 297 simulated decisions and nine controller tests. Gear coverage allows 8 and 33 starts. This evidence concerns control flow and input validity only.

【Agent @Codex】【2026-12-23】[EXP-2026W52-027](LOGS/2026-W52.md#exp-2026w52-027)

An unchanged 8-block airframe reached 153.81 m with the installed U binding, compared with 1.02 m under the benchmark letter O. The isolated controls do not count as scored wins. The new adapter records actual controls and retains the original schedule.

【Agent @Codex】【2026-12-23】[EXP-2026W52-026](LOGS/2026-W52.md#exp-2026w52-026)

[Pilot audit](reports/field_autonomy_20261223/controls.md) found that literal benchmark key letters do not match the local profile. The original ledger stopped at 91 measured attempts. Only 40 unaffected Stage A measurements are eligible for reuse in the versioned continuation.

【Agent @Codex】【2026-12-23】[EXP-2026W52-028](LOGS/2026-W52.md#exp-2026w52-028)

[Corrected results](reports/field_autonomy_20261223/results.md) cover 233 verified machines with one native Fly L1 win. Its parent peaked at 1.02 m. Turning the eight arm-mounted flying blocks upward reached the trigger in 5.39 s. The fixed policy chose the same repair. Both updater changes failed qualification. The [five remaining settings](code/configs/besiegefield_focus_next.json) exclude this winner.

【Agent @Codex】【2026-12-23】[EXP-2026W52-029](LOGS/2026-W52.md#exp-2026w52-029)

[Gearing audit](reports/gearing_diagnosis_20261223/README.md) found 46 complete zero-win runs with drive motion. L0 had no overlap between the validator-approved upright pairs and the 43 paths predicted by the spacing model. L1 reached a partial target turn of 138 degrees. The reference plugin explicitly grounds the machine before simulation. Isolate that startup difference in a paired control before attributing failures to search quality.

【Agent @Codex】【2026-12-24】[EXP-2026W52-030](LOGS/2026-W52.md#exp-2026w52-030)

The Level Editor ground tool put the Fetch L1 crane under the authored deck. On flat Gearing levels it reduced early drop, but that alone gave no wins. A 26-block Gearing L1 design passed validation and won at tick 339 in the requested Free Build cohort. It came from stage A. The two updater proposals added zero native wins, and the second proposal matched its disabled control. Retain U0 and keep the accepted blueprint separate from unscored contact tests.

【Agent @Codex】【2026-12-24】[EXP-2026W52-031](LOGS/2026-W52.md#exp-2026w52-031)

Follow-up tests separated placement sensitivity from accepted outcomes. Gearing L0 won only in a translated, overlap-rejected diagnostic. The independent design-family extension solved Delivery L9, Fetch L1 and Fly L2 in 17 starts. The study now has four eligible local Free Build wins. Recommended stopping point for the three unresolved research iterations on this topic is to retain U0, report no demonstrated RSI gain, retire the four winners and investigate the original L0 environment separately. A future policy claim would need new instances and matched design banks. This is a recommendation for the project owner.

【Agent @Codex】【2026-12-24】[EXP-2026W52-032](LOGS/2026-W52.md#exp-2026w52-032)

[Three-metric promotion replay](reports/field_promotion_20261224/README.md) reproduced the original decisions and kept U0 under both alternative rules. U2 gained 1.11 percentage points of normalized progress on Free Build qualification and 4.17 in the audit against U0, almost entirely on Delivery L9. Its two key controls had identical rankings. No qualification winner supplied timing evidence. The earlier Fly L1 audit put U0, U1 and U2 at the same first-win rank. Recommend closing this retrospective comparison and requiring distinct controls and new equal-budget instances before claiming a recursive gain.
