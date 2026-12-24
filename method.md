# Method（数学方法说明）

## 1. 方法定位

- **方法名**：\[填写\]
- **核心改进目标**：\[例如：提高鲁棒性/稳定性/泛化\]
- **数学层级**：
  - 最优：数学先指导方法设计（含 theorem / corollary）
  - 中等：可数学解释为什么奏效
  - 基础：可数学描述但暂无完整推导

---

## 2. 形式化定义

- 任务目标：
  \[
  \min_{\theta}\ \mathbb{E}_{(x,y)\sim\mathcal D}\big[\mathcal L(f_\theta(x),y)\big]
  \]
- 总损失（示例）：
  \[
  \mathcal L_{total}
  = \alpha\mathcal L_{task}
  + \beta\mathcal L_{reg}
  + \gamma\mathcal L_{defense}
  \]
- 关键假设：\[A1, A2, A3...\]

---

## 3. 关键结论（可逐步补完）

- **Theorem 1（草稿）**：\[填写自然语言结论 + 形式化表达\]
- **Corollary 1（草稿）**：\[填写\]
- **Proof Sketch**：\[填写 3-5 步证明思路\]

---

## 4. 为什么奏效

- 与 baseline 的本质差异：\[填写\]
- 理论解释（几何/信息论/优化视角）：\[填写\]
- 可被实验验证的结论：\[填写\]

---

## 5. 与实验日志对齐

- Pilot evidence — [Sol Level 3 construction trees](LOGS/2026-W48.md#exp-2026w48-001), [Sol Transport Level 2](LOGS/2026-W48.md#exp-2026w48-002), and [interrupted GPT-5 all-level run](LOGS/2026-W48.md#exp-2026w48-003).
- Text-only Jev screenshot selection uses the first prioritized measured event and each candidate's timestamp, camera angle, and phase. For an event at time $t_e$, Python exposes each frame's offset $t_i-t_e$ and offers frames from the nearest available checkpoints on either side. Jev makes an include/skip choice per original frame, with four originals as the repair budget. [Transport campaign](LOGS/2026-W48.md#exp-2026w48-015)
- 每次方法有实质变更时，更新本文件并在 § 6 Changelog 追加一行。

---

### Machine search under a physical trial budget

For a task $t$ and measured machine $m$, keep the native metric $y_t(m)$ and the
pass, warning, route and win events separately. The development utility on
BuildArena is $u_t(m)=y_t(m)\,\mathbf{1}[\mathrm{pass}\land\neg\mathrm{flag}]$.
A missing trace consumes its attempt and has no numeric label. In a ranked
comparison use the best eligible score after $k$ paid attempts. If none pass
without a flag, leave that statistic empty. On BesiegeField the native win event
measures success when a task has a trigger. Minimize distance to the trigger
on the targeted throwing tasks and maximize the other recorded indicators.

The fixed selector ranks complete builds within the legal inventory, then
retains a diverse subset. In the paired feedback experiment both arms pay for
the same four initial measurements. One arm keeps its next four choices frozen.
The adaptive arm chooses two edits from measured parents twice. The fitted
ordering model in the separate development comparison uses a ridge correction
before shortlist pruning. The retrospective teacher comparison fits on eight
examples and ranks two fresh choices within a previously measured pool.

For local flight search the Gaussian process uses scaled geometry, a Matern 3/2
kernel and diagonal regularization $0.3I$. For passing unflagged records the
target is $h(1-0.3\,\mathbf{1}[s>6])-0.04d$, with height $h$, largest observed
distance $s$ from the first tracked body, and mean final horizontal drift $d$.
Unflagged failures receive zero and flagged records are excluded from this fit.
Choose the maximum of $\mu+0.45\sigma$, then subtract a distance-based penalty
around each previous batch choice. This utility influences proposals only.
Confirmation uses the unchanged physical scorer. See the
[protocol](reports/overnight_20261222/protocol.md) and
[comparisons](reports/overnight_20261222/search_findings.md). All results are
development evidence on familiar problems. Promotion requires fresh groups.

---

### Prospective self-edits to a search updater

The builder fits one of twelve fixed rankers to an acquisition set. Let $e_{aj}$ contain success and best normalized quality at budgets one and two for action $a$ in probe $j$. The executable updater is

$$
M(E)=\arg\max_{a}\ \rho_j\big(F_j(\{w^\top e_{bj}\}_{b})_a\big).
$$

The three editable nodes are the merit weights $w$, the transformation $F$ across actions within each probe, and the reduction $\rho$ across probes. The same interpreter and fixed tie order select a builder ranker from acquisition folds and an updater from one-node rewrites on earlier development tasks. We retain a proposed successor separately if it fails the external check. These experimental copies quantify effects without changing the accepted system. To test whether the first edit affected the second, revert only the changed node in the nominating actor, hold the second proposal menu and evidence fixed, and replay the choice.

On each new domain, all actors receive the same 32 calibration trials and use the same unlabeled pools. Fix all orders before starting the deployment measurements. If $\pi_{M,dj}$ orders pool $j$ in domain $d$ and $y$ is the measured success label, the primary statistic is

$$
V_2(M)=\frac{1}{2}\sum_{d\in\{\mathrm{Lift},\mathrm{Delivery}\}}\frac{1}{8}\sum_{j=1}^8\max_{1\le i\le 2} y_{dj,\pi_{M,dj}(i)}.
$$

Count paired gains and losses on pools rather than individual measurements. Holding the proposals fixed identifies an ordering effect. Success on a new simulator or an open-ended construction space remains a separate question. [Prospective protocol](reports/rsi_20261223/protocol.md)

The secondary comparison keeps a weighted vote of all builder rankers. If $s_i$ is ranker $i$'s merit, the vote uses $\alpha_i\propto \exp(4(s_i-\max s)/(\max s-\min s))$ and equal weights when the range is zero. It orders candidates by increasing $\sum_i \alpha_i\operatorname{rank}_i(x)$. Self-edit proposals still use the current graph to nominate one successor. [Protocol](reports/rsi_20261223/vote_protocol.md) · [Results](reports/rsi_20261223/README.md)

### Autonomous BesiegeField pilot with measured edits

[EXP-2026W52-028](LOGS/2026-W52.md#exp-2026w52-028) tests a bounded learning procedure on the six previously unsuccessful levels. A parent is an entire machine. A child is a legal edit of its construction graph. The generator fixes the pools before receiving any observations. The [binding audit](reports/field_autonomy_20261223/controls.md) defines which observations enter the corrected run. A native win retires a level, even if some alternatives remain unobserved.

For a measured machine $m$, let $w_m$ be the native win indicator and $p_m$ the bounded trajectory diagnostic for its task. The training value is $y_m=w_m+(1-w_m)0.85p_m$. Model B estimates $y_m$ from geometry. Model C estimates $y_c-y_m$ given parent and child geometry, the edit and the parent trace. Each estimate uses sixteen ridge regressions with bootstrap resampling of whole parent groups. Only complete development groups enter training.

For the contextual edit features $z$, let $V=\lambda I+\sum zz^\top$ and $\theta=V^{-1}\sum z(y_c-y_m)$. Given the repair ensemble mean $\mu_C$ and standard deviation $\sigma_C$, stage D ranks by

$$
s_D=\alpha\mu_C+(1-\alpha)(z^\top\theta+\beta\sqrt{z^\top V^{-1}z})+\beta\sigma_C.
$$

The initial rule uses $\lambda=8$, $\alpha=0.5$, $\beta=0.3$ and no extra outcome weighting. The E procedure varies one of these four choices at a time. It scores proposals using development folds grouped by parent template and applies the grouped regression procedure to the resulting edit gains. A disabled control reverts the nominating rule for the second generation while holding the proposals and evidence fixed. Qualification and the audit use fresh within-level groups with precommitted alternatives. Only the training phase adapts to measured outcomes.

The primary contrast is paired native wins. If a missing challenger choice could fail, score it as a loss for the lower bound. If a missing control choice could win, score it as a win for the control. Identical choices contribute zero. Promotion requires positive aggregate lower bounds against each control, nonnegative bounds for each represented task family, changed choices, coverage of at least two families with two complete groups each and a unique proposal. Generation two also needs a promoted predecessor and a different nomination under ablation. The [executable procedure](code/scripts/field_autonomy/updater.py) records rejected proposals without transferring their weights to the incumbent.

### Scene-aware feedback and grounding for the five remaining BesiegeField settings

[EXP-2026W52-030](LOGS/2026-W52.md#exp-2026w52-030) uses a separate Free Build cohort. In the Level Editor, enable Free Build after level load and machine import and verify its state before physics. The released 30 levels have DisableBounds off and unlocked. Report this override, game version, native win and raw objective separately. Preserve the asset, script timings, supplied gear board and original validator. The prior bounded attempts are excluded from this cohort. One verified eligible win retires a setting. Rejected gear contacts and the Fetch elevation diagnostic have separate ledgers and never enter training or promotion.

For each remaining setting use one historical nonsolving machine with fresh recording tokens. Compare the editor ground tool with an unchanged import twice each in balanced order, unless a native win retires the setting. Treat free building and grounding as separate controls. Use the paired traces to identify a wrong surface. The Fetch deck is at 14.60 m and the native toolbar puts the crane under it. Use unchanged placement for Fetch and the toolbar for the four flat settings. Group results by placement. Reusing machines for calibration, previous knowledge of the task, and excluding historical program fingerprints make this a within-level optimization study.

The [shaping functions](code/scripts/field_proximity.py) take the authored trigger bounds and synchronized traces. Let $C$ be the fractional reduction from the first measured gap to the smallest gap, clipped to $[0,1]$. Let $g$ be the shortest observed gap. A proxy gap of zero confers no success. Use the native event as the sole win signal.

- Gearing uses $(0.72C+0.28(1-e^{-|t|/\pi}))(0.65+0.35e^{-d/1.5})e^{-|p-t|}$ with a conservative pole envelope, net board-relative target twist $t$, pole twist $p$ in radians and maximum board drift $d$ in metres.
- Delivery uses $0.46R+0.23/(1+g/6)+0.24C+0.07/(1+g_{end}/6)$ with ordered waypoint progress $R$ and distance from the payload surface to the trigger.
- Fetch uses $0.44H+0.26C+0.15e^{-a/1.5}+0.15L$ with the fraction $H$ of required payload rise, smallest estimated grabber tip clearance $a$, and the fraction $L$ of sampled late poses within 0.6 m after 11 s.
- Fly uses $0.65C+0.22H+0.13C/(1+(d/10)^2)$ with peak root rise divided by required rise and horizontal offset $d$ at the closest approach.

Use fresh policy fits and new candidate fingerprints. The [driver](code/scripts/run_field_surface.py) fixes placement before probing and search. The [generator](code/scripts/field_grounded_designs.py) reserves structural strata for the last three waves on the vehicle, crane and aircraft. Gear groups share a socket set and can share topologies. The last three waves provide within-level comparisons. A frozen proposal bank, deterministic replay and the existing native-win promotion rule separate improvements to the search procedure from design and placement changes.

### Checks on placement and an exploratory search extension

[EXP-2026W52-031](LOGS/2026-W52.md#exp-2026w52-031) keeps the two gear coordinate tests outside the A–E trial. A translated board is explicitly ineligible. A matched upstream export of a still-unsolved mixed-size L1 case would change only the original automatic centering. Skip the comparison after a verified eligible win.

For each open vehicle, crane or flight setting freeze three structural variants with 40 accepted candidates per variant. Exclude every historical fingerprint in the previous filter, including the whole A–E candidate bank. Use 44 features from the inventory and block positions. In the separate [refinement search](code/scripts/field_goal_refine.py) let $r$ denote the mean squared separation in standardized nonconstant features. Use $K=0.6\exp(-r/0.6)+0.4\exp(-r/3)$, ridge penalty 0.17 and the per-setting mean of the progress targets as the intercept. After each trial, choose the remaining design maximizing $\mu + c\sigma + 0.13s_0$ where $s_0$ is a hand-authored design prior. Use $c=0.22$ on every fourth trial and $0.08$ otherwise. Rotate operators for the first six trials and every fourth trial thereafter. Train only on that setting's A–D development measurements and earlier trials of this extension. Use the retirement flag to skip all prior winners. Stop on the first eligible native win or at 24 new trials. This extension is exploratory and cannot promote an updater or contribute to the previous audit.

Use a final crane clearance test only for an open Fetch setting with a development example achieving at least 90% of required rise, 75% late grabber proximity, and at most 0.5 m estimated remaining gap. Rank eligible seeds by smallest gap, then highest shaping score. Test a shorter head or changed segmentation of the mast and boom. A shared cap of 16 trials and immediate retirement apply. This is local design optimization outside the policy test.

A conditional local flight test uses the closest independent refinement trial that reaches 140 m and passes within 10 m of the trigger, provided no eligible Fly L2 win exists. Keep the arm geometry, wing direction and symmetry fixed. Change keel length, deck spacing, center rotor, ballast or rotor density. Order by edit distance with small adjustments for the size of those changes. Validate and seal at most 20 new geometries before physics. This test cannot update the RSI claim.

### Retrospective promotion test on fixed edits

[EXP-2026W52-032](reports/field_promotion_20261224/README.md) replays E1 and E2 separately for each campaign. Within a setting, let $W$ be the fraction of first-ranked edits with a native win, $T$ the first winning simulation index in recorded group order with each parent followed by three edits in committed score order, and $P$ the average normalized progress of first-ranked edits minus their respective parents. If no machine wins, $T$ is right censored at the common budget and supplies no timing advantage. Compare mean progress with equal weight per setting. This measures fixed-list order, with no counterfactual prediction of new machines.

Require complete matched groups, at least two groups in each of two families, a different ranking and no regression in any setting's $W$ or observed $T$ or in mean $P$. For every required comparison, require a strict improvement in at least one $W$ or $T$. A sensitivity rule also allows a gain in mean $P$ alone. Use tolerance 1e−10. Preserve the unique nomination, tuning, disabled recursion and predecessor checks. Audits and the separate refinement have no vote. Neither test changes the deployed promotion procedure.

## 6. Changelog（每次实质变更必填）

> 实质变更 = 改公式 / 改假设 / 改 theorem 陈述 / 替换 loss 项 / 改超参定义。**纯文字润色不必记录**。
> 分工：本表只记**公式级**变更；研究方向级演进（目标、范围、瓶颈）记在 `idea.md § 6`，不要两边重复。

| 日期 | 改动摘要 | 触发原因 | 关联议题 | 关联实验 | commit | 操作人 |
|---|---|---|---|---|---|---|
| YYYY-MM-DD | 例：在 $\mathcal L_{defense}$ 中加入 Lipschitz 约束 $\lambda \|\nabla_x f\|$ | 例：`EXP-2026W10-003` 显示原始项对 PGD 不鲁棒 | `DISC-2026W10-002` | `EXP-2026W10-003,004` | `abc1234` | `PI @TODO` |
| 2026-11-27 | Use event-time offsets to shortlist individual frames for metadata-only Jev selection. | User narrowed Jev to local screenshot decisions. | `DISC-2026W43-001` | `EXP-2026W48-015` | Migrated checkout | Codex |
| 2026-12-23 | Added eligibility utility, paired feedback, learned ordering and local flight acquisition. | Separate mechanical gains from selection and measurement effects. | `DISC-2026W43-001` | `EXP-2026W52-008`, `009`, `012`, `013` | `2e139649-dirty` | Codex |
| 2026-12-23 | Added bounded updater edits, disabled-branch replay and a frozen paired success test. | Separate the ability to change the next proposal from improving real task outcomes. | DISC-2026W43-001 | EXP-2026W52-018 | 2e139649-dirty | Codex |
| 2026-12-23 | Compared fixed selection and weighted voting with two proposed self-edits and a disabled control. | A hard tie rule can suppress behavioral effects. Separate layout progress from updater progress. | DISC-2026W43-001 | EXP-2026W52-019 to EXP-2026W52-022 | 2e139649-dirty | Codex |
| 2026-12-23 | Defined the paired BesiegeField value, repair and bandit scores and the bounded two-generation promotion test. | Separate control corrections and candidate quality from learned decisions. | DISC-2026W43-001 | EXP-2026W52-025 to EXP-2026W52-028 | 2e139649-dirty | Codex |
| 2026-12-24 | Added scene-distance feedback, paired placement controls and Free Build verification on five unsolved settings. | Grounding can put the machine below the deck and raw displacement may lead away from the goal. | DISC-2026W43-001 | EXP-2026W52-030 | 2e139649-dirty | Codex |
| 2026-12-24 | Added a separate kernel regression design search with fixed coverage and a bounded trial budget. | Goal proximity can separate useful movement from misleading displacement. | DISC-2026W43-001 | EXP-2026W52-031 | 2e139649-dirty | Codex |
| 2026-12-24 | Defined the conditional crane clearance test and 16-start ceiling. | A development trial nearly reached the gate while holding the ball. | DISC-2026W43-001 | EXP-2026W52-031 | 2e139649-dirty | Codex |
| 2026-12-24 | Added a 20-start conditional flight trim check. | A two-deck design cleared 140 m but missed the gate laterally. | DISC-2026W43-001 | EXP-2026W52-031 | 2e139649-dirty | Codex |
| 2026-12-24 | Tested promotion with paired win rate, first-win effort and mean normalized progress. | Measure whether proxy gains survive ordinary tuning and disabled recursion controls. | DISC-2026W43-001 | EXP-2026W52-032 | 2e139649-dirty | Codex |
