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
