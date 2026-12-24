# 🧭 TIMELINE · 研发主线

> 本文件回答三个问题：**主线现在走到哪、怎么走到这里的、有没有在绕圈子。**
> 唯一写入口是 `python3 tools/timeline.py add`（AGENTS.md § 12），图由脚本生成，节点表只增不改。

- **当前主线一句话** — Focus new experiments on the six BesiegeField settings with no recorded win, starting with Delivery L9 and Fetch L1. Keep BuildArena and successful settings paused. The two ranking edits tied the original, so the next proposed comparison is learned versus fixed physical repairs.

---

## 1. 主线图（自动生成 · 勿手改）

<!-- TIMELINE:GRAPH:BEGIN -->
```mermaid
graph LR
  classDef question fill:#fff3bf,stroke:#b08900,color:#212529
  classDef hypothesis fill:#e7f5ff,stroke:#1971c2,color:#212529
  classDef experiment fill:#ebfbee,stroke:#2f9e44,color:#212529
  classDef decision fill:#d3f9d8,stroke:#0b7285,color:#212529
  classDef pivot fill:#ffe8cc,stroke:#e8590c,color:#212529
  classDef blocker fill:#ffe3e3,stroke:#c92a2a,color:#212529
  classDef note fill:#f1f3f5,stroke:#868e96,color:#212529
  classDef empty fill:#f8f9fa,stroke:#adb5bd,color:#868e96
  subgraph wk_2026_W43["2026-W43"]
    direction TB
    T_2026W43_001["❓ buildarena-reproduction<br/>Reproduce original Bu…"]:::question
    T_2026W43_002["📊 buildarena-reproduction<br/>Offline core passed 6…"]:::experiment
    T_2026W43_003["📊 buildarena-reproduction<br/>Standalone Lua mod ve…"]:::experiment
    T_2026W43_004["📊 buildarena-reproduction<br/>One-case generation, …"]:::experiment
  end
  subgraph wk_2026_W45["2026-W45"]
    direction TB
    T_2026W45_001["📊 buildarena-reproduction<br/>Completed local 90-at…"]:::experiment
  end
  subgraph wk_2026_W46["2026-W46"]
    direction TB
    T_2026W46_001["📊 buildarena-adaptive<br/>User-launched single …"]:::experiment
    T_2026W46_002["📊 buildarena-adaptive<br/>Five fresh Lift/hard …"]:::experiment
    T_2026W46_003["📊 buildarena-adaptive<br/>User-run unified-v3 n…"]:::experiment
    T_2026W46_004["✅ buildarena-adaptive<br/>User chooses matched-…"]:::decision
  end
  subgraph wk_2026_W47["2026-W47"]
    direction TB
    T_2026W47_001["📊 buildarena-adaptive<br/>Matched five-start GP…"]:::experiment
    T_2026W47_002["✅ buildarena-adaptive<br/>User authorizes GPT-o…"]:::decision
    T_2026W47_003["📊 buildarena-adaptive<br/>Sol GPT-only full-set…"]:::experiment
    T_2026W47_004["📊 besiegefield-windows<br/>Windows adaptation co…"]:::experiment
  end
  subgraph wk_2026_W48["2026-W48"]
    direction TB
    T_2026W48_001["📊 buildarena-adaptive<br/>Sol construction tree…"]:::experiment
    T_2026W48_002["📊 buildarena-adaptive<br/>GPT-5 operation lists…"]:::experiment
  end
  subgraph wk_2026_W49["2026-W49"]
    direction TB
    T_2026W49_001["📊 buildarena-adaptive<br/>Lift L2 and L3 passed…"]:::experiment
    T_2026W49_002["📊 buildarena-adaptive<br/>Five Lift L3 designs …"]:::experiment
    T_2026W49_003["📊 buildarena-adaptive<br/>GPT-5 passed 7/10 on …"]:::experiment
    T_2026W49_004["📊 buildarena-adaptive<br/>Support/Transport L3 …"]:::experiment
    T_2026W49_005["📊 buildarena-adaptive<br/>Same-task L3 skill te…"]:::experiment
  end
  subgraph wk_2026_W50["2026-W50"]
    direction TB
    T_2026W50_001["📊 buildarena-mcts<br/>Two-trial non-LLM sea…"]:::experiment
  end
  subgraph wk_2026_W51["2026-W51"]
    direction TB
    T_2026W51_001["📊 buildarena-machine-search<br/>Grid picks passed 1 o…"]:::experiment
  end
  subgraph wk_2026_W52["2026-W52"]
    direction TB
    T_2026W52_001["📊 buildarena-reproduction<br/>The 1490 m Lift rever…"]:::experiment
    T_2026W52_002["📊 buildarena-reproduction<br/>Holding both Lift exp…"]:::experiment
    T_2026W52_003["📊 buildarena-reproduction<br/>In 1242 non-blueprint…"]:::experiment
    T_2026W52_004["✅ buildarena-reproduction<br/>Use Barren Expanse fo…"]:::decision
    T_2026W52_005["📊 buildarena-machine-search<br/>New compact rockets r…"]:::experiment
    T_2026W52_006["📊 buildarena-adaptive<br/>递归选择器在 2/5 次消融中改变了下一提…"]:::experiment
    T_2026W52_007["📊 buildarena-adaptive<br/>202 次实测。原版和两次自修改均为 11…"]:::experiment
    T_2026W52_008["✅ buildarena-adaptive<br/>Pause BuildArena and …"]:::decision
    T_2026W52_009["📊 besiegefield-autonomy<br/>Corrected local actio…"]:::experiment
    T_2026W52_010["📊 besiegefield-autonomy<br/>Gearing diagnosis fou…"]:::experiment
    T_2026W52_011["📊 besiegefield-autonomy<br/>The 202-start Free Bu…"]:::experiment
    T_2026W52_012["📊 besiegefield-autonomy<br/>Three more wins came …"]:::experiment
    T_2026W52_013["📊 besiegefield-autonomy<br/>The three-metric and …"]:::experiment
  end
  T_2026W43_001 --> T_2026W43_002
  T_2026W43_002 --> T_2026W43_003
  T_2026W43_003 --> T_2026W43_004
  T_2026W43_004 --> T_2026W45_001
  T_2026W46_001 --> T_2026W46_002
  T_2026W46_002 --> T_2026W46_003
  T_2026W46_003 --> T_2026W46_004
  T_2026W46_004 --> T_2026W47_001
  T_2026W47_001 --> T_2026W47_002
  T_2026W47_002 --> T_2026W47_003
  T_2026W47_003 --> T_2026W48_001
  T_2026W48_001 --> T_2026W48_002
  T_2026W48_002 --> T_2026W49_001
  T_2026W49_001 --> T_2026W49_002
  T_2026W49_002 --> T_2026W49_003
  T_2026W49_003 --> T_2026W49_004
  T_2026W49_004 --> T_2026W49_005
  T_2026W45_001 --> T_2026W52_001
  T_2026W52_001 --> T_2026W52_002
  T_2026W52_002 --> T_2026W52_003
  T_2026W52_003 --> T_2026W52_004
  T_2026W51_001 --> T_2026W52_005
  T_2026W49_005 --> T_2026W52_006
  T_2026W52_006 --> T_2026W52_007
  T_2026W52_007 --> T_2026W52_008
  T_2026W52_009 --> T_2026W52_010
  T_2026W52_010 --> T_2026W52_011
  T_2026W52_011 --> T_2026W52_012
  T_2026W52_012 --> T_2026W52_013
  T_2026W46_004 ==> T_2026W47_002
  T_2026W47_002 ==> T_2026W52_004
  T_2026W52_004 ==> T_2026W52_008
```
<!-- TIMELINE:GRAPH:END -->

**读法**：每个方框是一个 ISO 周，从左到右就是研发进度；粗箭头 `==>` 只连
`decision` / `pivot`——**它就是主线**，长时间不长一节 = 没有推进出结论；
细箭头是同一主题内的推进；虚线「重开」是已拍板的问题又被打开（绕圈的典型信号）。

---

## 2. 节点表（append-only）

<!-- TIMELINE:TABLE:BEGIN -->
| 节点 | 日期 | 类型 | 主题键 | 一句话 | 关联 | 上游 |
|---|---|---|---|---|---|---|
| `T-2026W43-001` | 2026-10-20 | question | buildarena-reproduction | Reproduce original BuildArena baseline on Windows | `DISC-2026W43-001` | - |
| `T-2026W43-002` | 2026-10-20 | experiment | buildarena-reproduction | Offline core passed 6 checks; model and physics reproduction pending API and Lua mod | `EXP-2026W43-003` | - |
| `T-2026W43-003` | 2026-10-20 | experiment | buildarena-reproduction | Standalone Lua mod verified with upstream BSG and 301 rows at 25 Hz; fullscreen UI targets saved | `EXP-2026W43-004` | - |
| `T-2026W43-004` | 2026-10-21 | experiment | buildarena-reproduction | One-case generation, simulation and scoring complete; generated Lift design fails physics criterion | `EXP-2026W43-009` | - |
| `T-2026W45-001` | 2026-11-06 | experiment | buildarena-reproduction | Completed local 90-attempt one-shot matrix: 63 physical evaluations; GPT-5 4/45 passes, Sol 19/45; published conditions differ | `EXP-2026W45-027` | - |
| `T-2026W46-001` | 2026-11-13 | experiment | buildarena-adaptive | User-launched single failed Lift/hard seed passes after one Jev visual route and Sol repair; USD 0.11764; GPT-only benefit and transfer untested | - | - |
| `T-2026W46-002` | 2026-11-13 | experiment | buildarena-adaptive | Five fresh Lift/hard starts improve from 0/5 to 3/5 after three reviews each; Jev choices match image-availability rule; USD 1.7054; transfer untested | - | - |
| `T-2026W46-003` | 2026-11-13 | experiment | buildarena-adaptive | User-run unified-v3 no-abandon expanded-image Sol batch completes 2/5 passes, mean final height 569.116; USD 1.8043 in 38m32s; fresh starts and combined changes prevent causal attribution | `EXP-2026W46-021` | - |
| `T-2026W46-004` | 2026-11-13 | decision | buildarena-adaptive | User chooses matched-start GPT-only control from the latest five original seeds and initial evidence; same model/images/three-repair cap, no Jev or source repair leakage; user launches Run | `EXP-2026W46-022` | - |
| `T-2026W47-001` | 2026-11-16 | experiment | buildarena-adaptive | Matched five-start GPT-only control completes 4/5 vs Jev 2/5; repair-only USD 1.3030 vs 1.5555, twelve vs thirty repair-stage API calls; replicate before generalising | `EXP-2026W47-001` | - |
| `T-2026W47-002` | 2026-11-16 | decision | buildarena-adaptive | User authorizes GPT-only nine-setting evaluation: Sol 40 fresh plus five completed Lift/hard, GPT-5 45 fresh, at most three repairs and early pass; user launches both campaigns sequentially. No new controller or published-condition reproduction. | `EXP-2026W47-002` | - |
| `T-2026W47-003` | 2026-11-16 | experiment | buildarena-adaptive | Sol GPT-only full-setting run: 32/40 fresh passes versus 21/40 initial, USD 8.19; Transport L2 stays 0/5 after 15 repairs. Reused Lift L3 gives 36/45 total; GPT-5 pending. Transfer and complete engineering success remain unproved. | `EXP-2026W47-004` | - |
| `T-2026W47-004` | 2026-11-20 | experiment | besiegefield-windows | Windows adaptation completed 25 BesiegeField designs. Native wins rose from 6/25 to 14/25, with zero wins in both gearing settings. Published conditions differ. | `EXP-2026W47-016` | - |
| `T-2026W48-001` | 2026-11-24 | experiment | buildarena-adaptive | Sol construction trees showed feasibility across four settings, with 7/20 initial and 18/20 final official passes. The effect of representation remains open. | `EXP-2026W48-001`, `EXP-2026W48-002` | `T-2026W47-003` |
| `T-2026W48-002` | 2026-11-25 | experiment | buildarena-adaptive | GPT-5 operation lists finished 9/45 after 0/45 initial passes. Lift L1 was 2/5 with operations and 0/5 with trees. Historical Sol operations passed 32/40 versus GPT-5 9/40 across eight shared fresh settings. | `EXP-2026W48-006` | `T-2026W48-001` |
| `T-2026W49-001` | 2026-12-01 | experiment | buildarena-adaptive | Lift L2 and L3 passed 8/8 and 5/8 after Sol repairs; the library learned and applied zero skills. Repeated rotations were rejected before qualification. | `EXP-2026W49-007` | - |
| `T-2026W49-002` | 2026-12-01 | experiment | buildarena-adaptive | Five Lift L3 designs passed on repair 1 using S026 and shared the same seven-part final geometry. | `EXP-2026W49-009` | - |
| `T-2026W49-003` | 2026-12-01 | experiment | buildarena-adaptive | GPT-5 passed 7/10 on Lift L3 and applied its own D6 heater correction on D7. | `EXP-2026W49-011` | - |
| `T-2026W49-004` | 2026-12-02 | experiment | buildarena-adaptive | Support/Transport L3 completed in 3h55m44s: Sol 20/20, GPT-5 7/20; verified Support online skill reuse. | `EXP-2026W49-019` | - |
| `T-2026W49-005` | 2026-12-04 | experiment | buildarena-adaptive | Same-task L3 skill text reached 54/55 initial and 25/38 repair requests. This measures exposure during same-task adaptation. A held-out control can test independent generalization. | `EXP-2026W49-024` | - |
| `T-2026W50-001` | 2026-12-11 | experiment | buildarena-mcts | Two-trial non-LLM searches produced 7/300 native L3 passes and 0/100 Transport round trips. Fixed and evolved rules passed on the same first design and tied on success in all 30 matched searches. | `EXP-2026W50-003` | - |
| `T-2026W51-001` | 2026-12-17 | experiment | buildarena-machine-search | Grid picks passed 1 of 3 settings. Both tilted L3 flights passed. The six passing flights separated near 1489 m, and both L3 bridge centers failed without direct braces. | `EXP-2026W51-007` | - |
| `T-2026W52-001` | 2026-12-21 | experiment | buildarena-reproduction | The 1490 m Lift reversals match the editor ceiling. Compare the same machines in Barren Expanse before interpreting search quality. | `EXP-2026W52-001` | - |
| `T-2026W52-002` | 2026-12-21 | experiment | buildarena-reproduction | Holding both Lift exports fixed, the Playground pair cleared 1500 m and reached 10416.15 and 9543.14 m. Evaluate height and retained parts separately. | `EXP-2026W52-004` | - |
| `T-2026W52-003` | 2026-12-21 | experiment | buildarena-reproduction | In 1242 non-blueprint logs, 61 Lift traces reverse sharply near 1490 m. Use Barren Expanse for Lift and Transport. Keep Support and BesiegeField on their supplied levels. | `EXP-2026W52-005` | - |
| `T-2026W52-004` | 2026-12-21 | decision | buildarena-reproduction | Use Barren Expanse for Lift and Transport. Use the supplied Level Editor tasks for Support and BesiegeField. Keep legacy editor Lift scores separate. | `EXP-2026W52-005` | - |
| `T-2026W52-005` | 2026-12-23 | experiment | buildarena-machine-search | New compact rockets repeated above 13.7 km. Ranking beat uniform in the original eight-trial pools. Learned gains varied with tracking labels and did not establish transfer. | `EXP-2026W52-015`, `EXP-2026W52-016` | - |
| `T-2026W52-006` | 2026-12-23 | experiment | buildarena-adaptive | 递归选择器在 2/5 次消融中改变了下一提案，资格增益为零。保留原始版本。 | `EXP-2026W52-018` | - |
| `T-2026W52-007` | 2026-12-23 | experiment | buildarena-adaptive | 202 次实测。原版和两次自修改均为 11/16，独立复核 L3 中位 14527.62 m。 | `EXP-2026W52-021` | - |
| `T-2026W52-008` | 2026-12-23 | decision | buildarena-adaptive | Pause BuildArena and successful setting repeats. Prioritize weak BesiegeField levels for future experiments. | `DISC-2026W43-001` | - |
| `T-2026W52-009` | 2026-12-23 | experiment | besiegefield-autonomy | Corrected local action bindings, verified 233 trials and one Fly L1 win. Both updater proposals failed promotion. The baseline also chose the winning repair. | `EXP-2026W52-028` | - |
| `T-2026W52-010` | 2026-12-23 | experiment | besiegefield-autonomy | Gearing diagnosis found restricted L0 placements, L1 trigger misses and a pre-grounding difference across runners. | `EXP-2026W52-029` | - |
| `T-2026W52-011` | 2026-12-24 | experiment | besiegefield-autonomy | The 202-start Free Build search solved Gearing L1 during stage A. Neither updater proposal passed the native gain test. | `EXP-2026W52-030` | - |
| `T-2026W52-012` | 2026-12-24 | experiment | besiegefield-autonomy | Three more wins came from a separate 17-start refinement. Keep U0 as the recommended stopping point. L0 won only under an excluded coordinate and contact change. | `EXP-2026W52-031` | - |
| `T-2026W52-013` | 2026-12-24 | experiment | besiegefield-autonomy | The three-metric and progress-only sensitivity rules both retained U0. Delivery gained progress under U2, ordinary tuning and disabled recursion equally. | `EXP-2026W52-032` | - |
<!-- TIMELINE:TABLE:END -->

---

## 3. 怎么写

```bash
python3 tools/timeline.py add --kind question --topic lr-schedule "学习率是不是瓶颈"
python3 tools/timeline.py check      # 绕圈检测
```

- **节点 ID**：`T-<年><周>-<序号>`（例：`T-2026W10-001`），由脚本按周分配。
- **类型**：`question` 提问 / `hypothesis` 假设 / `experiment` 改变判断的实验 /
  `decision` 拍板 / `pivot` 方向转弯 / `blocker` 卡住升级 / `note` 事后补充。
- **主题键 (topic)**：绕圈检测的钥匙——**同一件事必须共用同一个 topic**
  （例：`lr-schedule`、`pgd-robustness`）。短、稳定、可复用。
- **关联**：`EXP-...` / `DISC-...`（例：`DISC-2026W10-001`），逗号分隔；没有写 `-`。
- **上游**：父节点 ID（例：`T-2026W10-001`）；留 `-` 时自动接到同 topic 的上一个节点。
