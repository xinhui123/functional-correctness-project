# 💡 Research Idea: [项目简称/名称]

> **Agent Instruction:** 这是项目的核心灵魂。在执行任何代码修改或实验分析前，请务必完整阅读此文件，确保所有动作符合本研究的逻辑框架。
>
> **Ideation 闸门（强制）:** 任何**立项级写入**本文件（§ 1–§ 5 的实质填写/改写）之前，必须先按 `AGENTS.md § 4.3` 自动运行一次 **grill-me** 质询（`/grill-me`），逐条逼问、收敛后才定稿写入；过闸后在 § 6 留痕。§ 6 的例行演进记录不触发闸门。
>
> **人话闸门（强制）:** 立项级写入落盘后，同一次会话内必须用 **eli5** 技能（仓库内为 `/eli5-idea`）重写 § 7「人话版」，并跑 `python3 tools/eli5_sync.py --stamp` 盖同步戳。§ 1–5 改了而 § 7 没跟上，会话自检与 lint 会报「人话版过期」。

---

## 1. 核心概述 (The Essence)

- **一句话总结 (One-Sentence Summary):**
  > [例如：通过 [方法名] 解决 [具体问题]，在 [具体场景] 下提升 [核心指标] 性能。]

- **一段话摘要 (One-Paragraph Abstract):**
  [在这里简述研究的背景、核心瓶颈、你的创新点以及最终预期的科学贡献。确保 Agent 能理解研究的“Vibe”和核心逻辑。]

---

## 2. 深度阐述 (Deep Dive)

### 2.1 背景与动机 (Background & Motivation)
- **大背景:** [如：AIGC 时代下的内容安全或智能体防御现状。]
- **核心痛点:** [目前的技术（如 NCFM）在什么情况下会失效？为什么现有的防御手段不够？]
- **动力来源:** [为什么现在解决这个问题至关重要？]

### 2.2 相关工作现状 (State of the Art - SOTA)
- **主流方法 A:** [简介及其局限性]
- **主流方法 B:** [简介及其局限性]
- **Gap:** [目前的文献中还缺少什么？]

### 2.3 研究目标 (Research Objectives)
1. [目标 1: 理论证明...]
2. [目标 2: 开发一个鲁棒的 Agent 框架...]
3. [目标 3: 在标准数据集上超越 Baseline %...]

---

## 3. 技术实现 (Methodology)

### 3.1 理论基础 (Theoretical Foundation)
[使用 LaTeX 描述核心公式]
$$\mathcal{L}_{total} = \alpha \mathcal{L}_{task} + \beta \mathcal{L}_{defense}$$
- **关键假设:** [如：假设对抗噪声是有限边界的。]

### 3.2 核心方法 (Proposed Method: [名称])
- **架构设计:** [Agent 应该关注的核心模块，如 Encoder-Decoder 或 RL Policy。]
- **创新算法步骤:** 1. ...
  2. ...

### 3.3 基准对比 (Baselines)
- **Baseline 1:** [名称] (来源: [论文/链接])
- **Baseline 2:** [名称] (如：Vanilla NCFM)
- **比较维度:** [准确率, 推理延迟, 鲁棒性得分等]

---

## 4. 实验设计 (Experimental Design)

### 4.1 数据集 (Datasets)
- [ ] [数据集 A] (用途: 训练/验证)
- [ ] [数据集 B] (用途: 跨域测试)

### 4.2 实验流程 (Execution Pipeline)
1. **Pilot Study:** [初步验证核心假设的小规模实验。]
2. **Main Experiment:** [全量数据训练与对比。]
3. **Ablation Study:** [消融实验设计，验证每个组件的有效性。]

### 4.3 评价指标 (Metrics)
- **Primary:** [主要指标]
- **Secondary:** [次要指标]

---

## 5. 预期效果与影响 (Expected Outcomes)
- **预期结果:** [例如：在对抗攻击下保持 80% 以上的成功率。]
- **潜在贡献:** [对社区或后续研究的影响。]

---

## 6. Agent 追踪专区 (Agent Traceability)
> **注意:** 本节由 Agent 实时更新，记录 Idea 的演进。
> 分工：本节只记**研究方向级**演进（目标、范围、瓶颈的变化）；**公式级**变更记在 `method.md § 6 Changelog`，不要两边重复。

- **2026-11-24 进展记录** — The user raised the distinction between generating JSON and demonstrating 3D reasoning. The completed tree pilots establish that executable construction plans can produce functioning machines in BuildArena. The proposal to measure intended versus realized spatial relations remains under discussion. [Sol Level 3 pilot](LOGS/2026-W48.md#exp-2026w48-001) · [Transport Level 2 pilot](LOGS/2026-W48.md#exp-2026w48-002)
- **当前瓶颈** — The primary metric and paper contribution are still draft decisions. The current pilot scores combine construction validity and simulator performance, so they leave the causes of success open.

---

## 7. 人话版 (ELI5)

> **谁看**：不做这个方向的同学、隔壁组、答辩现场第一次听说这题的老师、三个月后的你自己。
> **谁写**：Agent 在每次立项级写入后用 **eli5** 技能重写本节（`AGENTS.md § 4.3`），然后 `python3 tools/eli5_sync.py --stamp`。
> **红线**：不许用术语解释术语；不许"简单来说""其实很简单""你只需要"；不许写"详见 § 3"——本节要能**脱离上文单独读懂**。必须出现的术语，就地给一句大白话。

- **同步戳 (Sync stamp):** `source-hash: 未同步` · 更新于 `未同步`

### 7.1 承重的那一句
> 如果对方只能记住一句话，是哪句。不铺垫、不"首先我们需要了解"。

\[填写：一句话，零术语\]

### 7.2 这个麻烦在现实里长什么样
> 谁会因为它难受？什么场景下会翻车？给一个具体的、能想象出画面的例子。

\[填写\]

### 7.3 现在大家怎么办、为什么不够
> 别人的办法一句话说清，然后说清它**在什么时候失灵**——失灵的那一下就是我们的入口。

\[填写\]

### 7.4 我们的招（一个具体类比）
> 锚在对方已经有的东西上：排队、快递、钥匙和锁、把书按颜色排架。抽象类比（"就像一个抽象层"）等于没说。

\[填写\]

### 7.5 这个类比在哪断
> **最容易被省掉、也最致命的一步**。省掉了，对方带走的是一个将来会坑他的错模型。

\[填写：这个比喻在 ___ 上不成立，因为 ___\]

### 7.6 真名对照（把正式叫法交回去）
> 讲完人话要把术语还给对方，否则他没法自己去搜、没法跟别人讨论，只能一直回来问你。

| 人话 | 正式叫法 | 出现在 |
|---|---|---|
| \[填写\] | \[填写\] | § 3.1 |

### 7.7 怎么算赢 & 现在卡在哪
> 把 § 4.3 的主指标翻译成人话（"数字从 X 到 Y，意味着现实里……"），再一句话说清当前最大障碍（与 § 6「当前瓶颈」保持一致）。

- **算赢**：\[填写\]
- **卡在**：\[填写\]
