# code/ · 主代码

项目主代码目录。

## 建议结构（按需调整）

```
code/
├── src/         核心模块（库代码、模型、损失、数据加载等）
├── scripts/     可执行入口（train.py / eval.py / sweep.sh ...）
├── configs/     配置文件（yaml / json / hydra）
├── tests/       单元测试（建议 80%+ 覆盖率，见 AGENTS.md § 4.2）
└── README.md    本文件（按你项目需要可重写）
```

## 与协议的对接

- **Execute 阶段** 改动这里的代码（见 `AGENTS.md § 4`）。
- **每条 EXP 的 `command` 字段**应当指向 `code/scripts/*` 下的可执行入口，方便复现。
- **实验产物**（`runs/` `outputs/` `checkpoints/` `wandb/` `lightning_logs/`）已在仓库根 `.gitignore` 中忽略，不会污染 git 历史。

## Jev repair evidence

Add `--jev-evidence` to `plan` in `buildarena_gpt_matrix.py` or `besiegefield_suite.py`. The option is saved in the new run manifest. BuildArena supports the option with operation lists and with `--all-levels-tree`. The OpenRouter credential is used for Jev. GPT uses the campaign's configured provider.

Each tested revision records `phase_diagnostics.json`. A failed revision's repair review also records `repair_evidence.json` and `jev_selection.json`. Jev chooses one bundle with up to four full frames routed to GPT. GPT can include one `REPAIR_PREDICTION:` line in its repair response. The following physics test checks the prediction and the original benchmark score independently.

## Non-LLM BuildArena MCTS

Run `code/scripts/run_buildarena_mcts.ps1 -Stage Plan` to create a campaign. Use the printed directory as `-RunDir` with `-Stage Check`, `-Stage Run`, or `-Stage Status`. Check builds real machines and prepares their simulation scripts offline. Run uses calibrated fullscreen Besiege with physics stopped, Lua hidden, the level editor panel closed, and simulation speed at 100%. Resume with the same Run command. Each candidate has a durable receipt. If an interrupted launch has no recoverable telemetry, `-SkipMissing` counts that slot as unscored. An incomplete development pair retains its parent rule.

Each task has its own ten-generation lineage. In each generation the parent and one mutated numerical update program compete on L1 or L2, alternating by generation. Both start with the same heuristic weights, empty tree, and paired seed. Selection first compares how early a native pass was found, then best and mean rollout reward. The selected rule is frozen before L3 evaluation. Random search, UCT, static heuristic MCTS, MCTS with the original weight update, and MCTS with the selected update each receive a fresh L3 search. Candidate geometry, learned weights, tree statistics, and test outcomes stay local to each search. Repeated L3 measurements are on the same three benchmark settings.

The shared grammar grows primitive blocks and wheels or other functional parts from open grid faces, with task-specific size limits. Lift L3 constructs and braces two components. Transport L3 chooses an open-loop outbound and return schedule. Official scorers supply the pass flag. For Transport the report also checks whether the tracked vehicle or cargo comes within two units of the target and, on L3, subsequently returns within two units of the origin. Each control trial consumes a physics slot.

The default is four launch slots per search, with up to 48 proposals. For three tasks and ten generations this gives **240 development and 600 L3 slots**, totalling 840 and 5 h 46 min of simulated time at full coverage. Budget additional wall time for construction, loading, observation, and scoring. API cost is USD 0. The campaign writes per-generation selections, per-search traces, native telemetry and scores, and an aggregate `results.json` after each cycle.
