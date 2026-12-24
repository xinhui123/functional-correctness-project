# Research Mode State

- `mode`: `expert`
- `updated_at`: `2026-10-20 18:19`
- `set_by`: `bootstrap.md`
- `last_retro`: `2026-W52`

## Current experiment scope

- On 2026-12-23 the user prioritized weak BesiegeField tasks. Keep BuildArena and previously successful settings out of new runs, including routine retests and control batches.
- For future experiments begin with the [remaining levels](reports/field_free_20261224/remaining.json). Recheck native events before scheduling. Fly L1, Gearing L1, Delivery L9, Fetch L1 and Fly L2 are retired. The only remaining level is Gearing L0. The shifted diagnostic does not count. All 11 accepted tabletop pairs were measured with and without grounding, so avoid repeating the same proposals without a new hypothesis. See the [eligible Free Build winners](reports/field_free_20261224/verified/index.json). Preserve the frozen six-level and five-level configurations for replay.

## Experiment execution preference

- User decision, 2026-12-24. Enable Free Build (bounding box disabled) for every Level Editor experiment. Recheck after loading levels and machines, and label results separately from the supplied BesiegeField defaults. Leave Barren Expanse and the supplied level files unchanged.
- For the five unsolved BesiegeField settings in EXP-2026W52-030, the user explicitly authorized the assistant to launch, monitor, repair and resume local physics trials and RSI. This supersedes the manual launch preference for this campaign.
- User preference, 2026-12-23. Leave the existing Besiege window in the foreground after diagnostics and experiments. Use `code/scripts/leave_besiege_foreground.ps1 -KeepAwake` for a temporary display and system power request while the game is open. Verify focus on handoff, preserve Windows security settings and report if the session is locked.
- User decision, reaffirmed 2026-11-27. The user personally launches and observes all benchmark experiments. “Run,” “rerun,” and “resume” mean prepare the code or saved run, validate it offline, and provide the PowerShell command and estimated API cost. Stop before launching the command. The assistant may configure Besiege, switch levels, reset stopped-state prerequisites, calibrate the UI, and check readiness. Paid inference, new physics tests, and detached experiment jobs are started by the user.

---

## 状态判定（与 AGENTS.md § 2.2 一致）

| `bootstrap.md` | `MODE.md::mode` | 行为 |
|---|---|---|
| 存在 | 任意 | **未初始化**，必须走 bootstrap 向导 |
| 不存在 | `newbie` / `expert` | 按该模式正常工作 |
| 不存在 | `unset` 或文件缺失 | 协议异常，提示用户从模板重建 `bootstrap.md` |

---

## 模式说明

### newbie
- 一步一引导，默认给最小下一步。
- 每步同步更新文档，帮助建立流程感。

### expert
- 结论先行，减少教学式解释。
- 支持批量推进，优先效率与实验吞吐。

---

## 切换规则

- 首次由 `bootstrap.md` 写入。
- 后续若用户明确说"切换为新手/老手模式"，立即更新本文件三字段（`mode / updated_at / set_by=user`）并生效。
- Agent **不得**自行切换模式，必须由用户发起。
- `last_retro`：周回顾的唯一触发依据（`tools/session_check.py` 据此判定是否欠账）。每次完成 Weekly Retro（AGENTS.md § 6）后，由 Agent 更新为当周 ISO 周（如 `2026-W24`）；初始化时由 bootstrap 写为当周。

