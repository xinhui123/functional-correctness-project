# BesiegeField agentic results

Use this reference with the [GPT-6.1 Sol experiment plan](BESIEGEFIELD_SOL_AGENTIC_PLAN.md). The original leaderboard includes eight models. GPT-5 appears in the stage tables. Neither paper reports GPT-6.1 Sol results.

## Original leaderboard

Each cell gives **mean / maximum / standard deviation** of the simulation score. Higher scores are better. Bold marks the highest mean in each column. These are distance scores with no binary pass threshold. All 144 numbers agree across [Table 1 of the original paper](https://arxiv.org/html/2510.14980v1), [the second preprint](https://arxiv.org/html/2510.14980v2) and the [authors’ leaderboard](https://github.com/Godheritage/BesiegeField#-performance-leaderboard).

### Movement (Car)

| Model | Single agent | Iterative editing | Hierarchical |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | **33.96** / 40.85 / 6.73 | **34.34** / 41.66 / 13.96 | **29.96** / 41.52 / 7.78 |
| OpenAI o3 | 15.28 / 32.08 / 8.97 | 14.34 / 35.08 / 11.79 | 28.39 / 36.18 / 11.01 |
| Qwen3-Coder-480B-A35B | 8.87 / 11.50 / 4.46 | 15.24 / 28.95 / 13.12 | 12.59 / 34.05 / 10.78 |
| Doubao Seed 1.6 | 3.51 / 9.40 / 4.85 | 8.11 / 10.04 / 3.58 | 18.75 / 26.02 / 4.38 |
| Claude Opus 4 | 9.83 / 12.98 / 1.28 | 8.07 / 28.04 / 12.48 | 14.56 / 38.67 / 20.69 |
| DeepSeek-V3 | 9.06 / 10.53 / 3.68 | 8.23 / 18.84 / 7.12 | 17.92 / 31.94 / 12.85 |
| Kimi K2 | 1.75 / 8.09 / 2.80 | 14.36 / 28.34 / 9.47 | 1.94 / 14.99 / 5.48 |
| Llama 4 Scout 17B 16E | 0.02 / 0.03 / 0.01 | 3.04 / 12.76 / 5.23 | 1.55 / 2.00 / 0.32 |

### Throwing (Catapult)

| Model | Single agent | Iterative editing | Hierarchical |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | 2.30 / 9.00 / 3.86 | 4.67 / 21.95 / 8.68 | **9.83** / 18.19 / 8.35 |
| OpenAI o3 | 2.87 / 5.22 / 1.96 | **9.14** / 14.01 / 3.71 | 2.00 / 11.11 / 3.98 |
| Qwen3-Coder-480B-A35B | 1.75 / 9.24 / 3.17 | 5.10 / 12.02 / 5.54 | 3.90 / 6.52 / 2.54 |
| Doubao Seed 1.6 | 3.18 / 8.20 / 2.99 | 4.82 / 9.10 / 3.41 | 1.73 / 4.76 / 2.39 |
| Claude Opus 4 | 1.19 / 4.82 / 2.21 | 1.18 / 4.91 / 2.18 | 2.27 / 9.32 / 4.22 |
| DeepSeek-V3 | **3.50** / 4.86 / 2.17 | 3.07 / 5.24 / 2.55 | 2.41 / 4.93 / 2.58 |
| Kimi K2 | 2.57 / 9.05 / 3.72 | 2.82 / 11.39 / 5.23 | 5.39 / 12.02 / 5.16 |
| Llama 4 Scout 17B 16E | 3.18 / 5.64 / 1.95 | 1.28 / 5.94 / 2.41 | 3.59 / 11.83 / 4.15 |

On Throwing, Gemini's highest individual score was 21.95 with iterative editing. Its best mean was 9.83 with hierarchical construction. For o3, switching from iterative editing to hierarchy raised the Movement mean by 14.05 and lowered the Throwing mean by 7.14.

## Why the stage means differ

[Original Tables 3 and 4](https://arxiv.org/html/2510.14980v1) average only valid machines at each stage. Each cell below gives **number valid · mean / maximum**. The designer budget starts at eight. A dash means the authors give no score. A numeric zero is an observed score. [Revised Tables 9 and 14](https://arxiv.org/html/2510.14980v4) report the same numbers.

For Gemini's hierarchical Throwing run, five valid outputs averaged 15.73. Counting three invalid outputs as zero gives 5 × 15.73 / 8 ≈ 9.83, consistent with Table 1. That conversion fails for other rows. For instance, the seven final valid Gemini Movement results average 29.96, and Table 1 also reports 29.96. The authors give no universal rule for reconstructing the leaderboard from these summaries. Preserve all-attempt, valid-only and fallback scores independently.

### Hierarchical Movement · Table 3

| Model | Initial design | Blind revision | With feedback |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | 7 · 27.85 / 38.06 | 7 · 17.81 / 39.64 | 7 · 29.96 / 41.52 |
| Claude Opus 4 | 3 · 2.96 / 3.41 | 3 · 36.18 / 37.05 | 3 · 26.59 / 38.67 |
| OpenAI o3 | 8 · 29.27 / 41.43 | 2 · 20.03 / 40.04 | 2 · 28.39 / 36.18 |
| Qwen3-Coder-480B-A35B | 6 · 5.43 / 8.72 | 6 · 3.90 / 11.25 | 6 · 11.75 / 34.05 |
| Doubao Seed 1.6 | 5 · 21.80 / 29.91 | 5 · 13.25 / 26.05 | 5 · 18.75 / 26.02 |
| DeepSeek-V3 | 3 · 0.27 / 0.47 | 3 · 16.94 / 29.87 | 3 · 17.92 / 31.94 |
| Kimi K2 | 1 · 6.74 / 6.74 | 1 · 0.39 / 0.39 | 1 · 14.99 / 14.99 |
| GPT-5 | 8 · 5.67 / 20.32 | 8 · 3.75 / 9.65 | 8 · 8.43 / 13.72 |
| Llama 4 Scout 17B 16E | 4 · 1.55 / 2.00 | 1 · 0.47 / 0.47 | 1 · 0.47 / 0.47 |

### Hierarchical Throwing · Table 3

| Model | Initial design | Blind revision | With feedback |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | 5 · 8.49 / 9.14 | 5 · 8.18 / 11.07 | 5 · 15.73 / 18.19 |
| Claude Opus 4 | 4 · 4.17 / 4.36 | 2 · 5.38 / 5.80 | 2 · 9.10 / 9.32 |
| OpenAI o3 | 3 · 0.00 / 0.00 | 3 · 0.00 / 0.00 | 3 · 5.34 / 11.11 |
| Qwen3-Coder-480B-A35B | 6 · 0.75 / 4.50 | 6 · 1.61 / 5.00 | 6 · 5.21 / 6.52 |
| Doubao Seed 1.6 | 3 · 4.34 / 4.37 | 3 · 0.31 / 0.49 | 3 · 4.62 / 4.76 |
| DeepSeek-V3 | 7 · 0.00 / 0.00 | 7 · 0.98 / 3.18 | 4 · 4.82 / 4.93 |
| Kimi K2 | 6 · 7.18 / 12.02 | 2 · 5.29 / 7.36 | 0 · — / — |
| GPT-5 | 8 · 3.87 / 4.92 | 1 · 5.35 / 5.35 | 0 · — / — |
| Llama 4 Scout 17B 16E | 8 · 3.59 / 11.83 | 0 · — / — | 0 · — / — |

### Iterative Throwing · Table 4

| Model | Initial design | Blind revision | With feedback |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | 3 · 6.13 / 9.00 | 3 · 8.10 / 12.09 | 3 · 11.08 / 21.95 |
| Claude Opus 4 | 2 · 4.76 / 4.91 | 0 · — / — | 0 · — / — |
| OpenAI o3 | 8 · 2.87 / 5.22 | 8 · 2.98 / 9.17 | 8 · 9.14 / 14.01 |
| Qwen3-Coder-480B-A35B | 4 · 3.50 / 9.24 | 4 · 6.39 / 10.78 | 4 · 10.20 / 12.02 |
| Doubao Seed 1.6 | 6 · 4.24 / 8.20 | 6 · 4.61 / 8.75 | 6 · 6.43 / 9.10 |
| DeepSeek-V3 | 6 · 4.67 / 4.86 | 5 · 4.33 / 4.78 | 5 · 4.91 / 5.24 |
| Kimi K2 | 3 · 6.85 / 9.05 | 2 · 8.31 / 8.97 | 2 · 11.28 / 11.39 |
| GPT-5 | 5 · 1.50 / 1.88 | 5 · 5.86 / 12.77 | 5 · 7.53 / 9.48 |
| Llama 4 Scout 17B 16E | 7 · 3.63 / 5.64 | 2 · 5.88 / 6.95 | 2 · 5.12 / 5.94 |

Table 1 includes iterative Movement. Table 4 gives a stage breakdown only for Throwing.

## Original ablations

Match the relevant stage and denominator before comparing scores. References below use the original table numbers. The [2026 revision](https://arxiv.org/html/2510.14980v4) retains these numerical comparisons in Tables 2, 5, 6, 10–13 and 15.

### Simulation feedback · Table 12

Each cell gives **mean / maximum / standard deviation** of refinement scores. Full feedback adds targeted queries to the basic summary and scalar score. The original table puts standard deviation first. [Original Appendix G](https://arxiv.org/html/2510.14980v1)

| Model | Full feedback | Basic summary and score | Score alone |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | 15.73 / 18.19 / 2.47 | 14.89 / 19.77 / 4.18 | 9.68 / 13.18 / 2.05 |
| OpenAI o3 | 5.34 / 11.11 / 5.36 | 4.06 / 8.55 / 4.24 | 7.05 / 10.24 / 2.76 |
| Qwen3-Coder-480B-A35B | 5.21 / 6.52 / 0.95 | 4.05 / 6.89 / 2.32 | 2.81 / 5.56 / 2.53 |
| Claude Opus 4 | 9.10 / 9.32 / 0.31 | 8.50 / 9.08 / 0.82 | 5.75 / 6.05 / 0.42 |
| Doubao Seed 1.6 | 4.62 / 4.76 / 0.23 | 4.89 / 4.94 / 0.08 | 4.79 / 5.05 / 0.29 |
| DeepSeek-V3 | 4.82 / 4.93 / 0.09 | 4.37 / 6.00 / 1.96 | 2.76 / 5.15 / 1.91 |

### Search method and depth · Tables 8 and 9

The method comparison uses five rounds. Each cell gives **reported average expansions · mean / maximum**. Equal rounds consumed different amounts of work. The depth comparison gives **mean / maximum** from checkpoints of one search tree. [Original Appendix C](https://arxiv.org/html/2510.14980v1)

| Model | Random | Best of N | MCTS |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | 5 · 15.02 / 20.50 | 20 · 14.67 / 16.66 | 8 · 15.73 / 18.19 |
| Claude Opus 4 | 5 · 7.67 / 7.88 | 18 · 8.18 / 8.50 | 6 · 9.10 / 9.32 |
| OpenAI o3 | 5 · 7.71 / 11.94 | 8 · 10.60 / 15.07 | 7 · 5.34 / 11.11 |
| Qwen3-Coder-480B-A35B | 5 · 4.50 / 7.64 | 11 · 5.61 / 9.87 | 8.5 · 5.21 / 6.52 |

| Model | Round 2 | Round 5 | Round 10 |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | 15.04 / 17.31 | 15.73 / 18.19 | 16.44 / 18.19 |
| Claude Opus 4 | 8.61 / 9.32 | 9.10 / 9.32 | 9.43 / 9.98 |
| OpenAI o3 | 5.33 / 11.11 | 5.34 / 11.11 | 8.46 / 14.52 |
| Qwen3-Coder-480B-A35B | 5.18 / 6.52 | 5.21 / 6.52 | 5.74 / 6.52 |

### Inspection and spatial information · Tables 11 and 5

Both comparisons measure the blind revision, before feedback from simulation. Each cell gives **number valid · mean / maximum**. [Original Appendices A and G](https://arxiv.org/html/2510.14980v1)

| Model | With inspector | Without inspector |
| --- | ---: | ---: |
| Gemini 2.5 Pro | 5 · 8.18 / 11.07 | 5 · 5.67 / 9.37 |
| OpenAI o3 | 3 · 0.00 / 0.00 | 3 · 3.08 / 9.24 |
| Qwen3-Coder-480B-A35B | 6 · 1.61 / 5.00 | 6 · 0.75 / 4.51 |
| Doubao Seed 1.6 | 3 · 0.31 / 0.49 | 3 · 0.47 / 1.41 |
| Claude Opus 4 | 2 · 5.38 / 5.80 | 4 · 5.20 / 8.25 |
| DeepSeek-V3 | 7 · 0.98 / 3.18 | 7 · 0.38 / 2.16 |
| Kimi K2 | 2 · 5.29 / 7.36 | 6 · 2.31 / 8.91 |
| Llama 4 Scout 17B 16E | 0 · — / — | 0 · — / — |

| Model | With parsed 3D information | Without parsed 3D information |
| --- | ---: | ---: |
| Gemini 2.5 Pro | 5 · 8.18 / 11.07 | 5 · 7.13 / 11.36 |
| OpenAI o3 | 3 · 0.00 / 0.00 | 3 · 0.00 / 0.00 |
| Qwen3-Coder-480B-A35B | 5 · 1.61 / 5.00 | 0 · — / — |
| Claude Opus 4 | 2 · 5.38 / 5.80 | 2 · 0.18 / 0.26 |

### Edit history · Table 6

The two outcomes are average retries and the share of valid refiner outputs. Lower retries and higher validity are preferable. [Original Appendix A](https://arxiv.org/html/2510.14980v1)

| Model | Retries with | Retries without | Validity with | Validity without |
| --- | ---: | ---: | ---: | ---: |
| Gemini 2.5 Pro | 1.42 | 1.33 | 100% | 100% |
| OpenAI o3 | 1.94 | 2.37 | 97.87% | 88.89% |
| Qwen3-Coder-480B-A35B | 2.50 | 2.75 | 82.65% | 91.94% |
| Doubao Seed 1.6 | 2.74 | 2.93 | 85.18% | 85.18% |
| Claude Opus 4 | 3.24 | 3.69 | 94.12% | 53.85% |
| DeepSeek-V3 | 1.54 | 1.68 | 100% | 98.31% |

### Planning and representation · Tables 10 and 7

These are designer-stage measures. Spatial validity normally uses parsed outputs as its denominator. Final validity uses the full design budget. Score summaries use valid designs. The source has some inconsistent fractions, including Claude's 2/6 spatial validity beside 8/8 parsed in the direct setting. Values and missing entries are retained as printed. [Original Appendices A and G](https://arxiv.org/html/2510.14980v1)

**Standard hierarchical plan with a construction tree** is the common reference for both comparisons.

| Model | Parsed | Spatially valid | Valid overall | Mean / max |
| --- | ---: | ---: | ---: | ---: |
| Gemini 2.5 Pro | 8/8 | 5/8 | 5/8 | 8.49 / 9.14 |
| OpenAI o3 | 3/8 | 3/3 | 3/8 | 0.00 / 0.00 |
| Qwen3-Coder-480B-A35B | 8/8 | 6/8 | 6/8 | 0.75 / 4.50 |
| Doubao Seed 1.6 | 7/8 | 3/7 | 3/8 | 4.34 / 4.37 |
| Claude Opus 4 | 8/8 | 4/8 | 4/8 | 4.17 / 4.36 |
| DeepSeek-V3 | 7/8 | 7/7 | 7/8 | 0.00 / 0.00 |
| Kimi K2 | 6/8 | 6/6 | 6/8 | 7.18 / 12.02 |
| Llama 4 Scout 17B 16E | 8/8 | 8/8 | 8/8 | 3.59 / 11.83 |

**Direct design without a meta-designer**

| Model | Parsed | Spatially valid | Valid overall | Mean / max |
| --- | ---: | ---: | ---: | ---: |
| Gemini 2.5 Pro | 6/8 | 3/6 | 3/8 | 6.13 / 9.00 |
| OpenAI o3 | 8/8 | 8/8 | 8/8 | 2.87 / 5.22 |
| Qwen3-Coder-480B-A35B | 8/8 | 4/8 | 4/8 | 3.50 / 9.24 |
| Doubao Seed 1.6 | 7/8 | 6/7 | 6/8 | 4.24 / 8.20 |
| Claude Opus 4 | 8/8 | 2/6 | 2/8 | 4.76 / 4.91 |
| DeepSeek-V3 | 7/8 | 6/7 | 6/8 | 4.67 / 4.86 |
| Kimi K2 | 8/8 | 3/8 | 3/8 | 6.85 / 9.05 |
| Llama 4 Scout 17B 16E | 8/8 | 7/8 | 7/8 | 3.63 / 5.64 |

**More detailed hierarchical plan**

| Model | Parsed | Spatially valid | Valid overall | Mean / max |
| --- | ---: | ---: | ---: | ---: |
| Gemini 2.5 Pro | 8/8 | 7/8 | 7/8 | 9.19 / 11.94 |
| OpenAI o3 | 7/8 | 6/7 | 6/8 | 0.92 / 1.18 |
| Qwen3-Coder-480B-A35B | 8/8 | 2/8 | 2/8 | 4.87 / 4.87 |
| Doubao Seed 1.6 | 0/8 | — | — | — / — |
| Claude Opus 4 | 7/8 | 5/7 | 5/8 | 4.13 / 4.79 |
| DeepSeek-V3 | 8/8 | 8/8 | 8/8 | 6.12 / 9.00 |
| Kimi K2 | 8/8 | 0/8 | — | — / — |
| Llama 4 Scout 17B 16E | 8/8 | 7/8 | 7/8 | 4.01 / 6.93 |

**Global coordinates instead of a construction tree**

| Model | Parsed | Spatially valid | Valid overall | Mean / max |
| --- | ---: | ---: | ---: | ---: |
| Gemini 2.5 Pro | 5/8 | 5/8 | 5/8 | 4.96 / 12.85 |
| OpenAI o3 | 0/8 | — | — | — / — |
| Claude Opus 4 | 0/8 | — | — | — / — |
| Kimi K2 | 5/8 | 4/5 | 4/8 | 0.00 / 0.00 |
| Llama 4 Scout 17B 16E | 0/8 | — | — | — / — |

## Additional experiments in the 2026 revision

### Five more task families

[Revised Table 4 and Appendix C.3](https://arxiv.org/html/2510.14980v4) report **mean / maximum / standard deviation** for the first four tasks. Flying uses peak height and Delivery uses payload displacement. Jumping and Lifting count successful trials out of ten. Gearing counts successful placements out of 50, with 5/50 for random guessing. The human row represents an experienced player. Picking was excluded. The paper gives no separate three-workflow breakdown for these five families.

| Model | Flying | Delivery | Jumping / 10 | Lifting / 10 | Gearing |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gemini 2.5 Pro | 30.51 / 38.50 / 10.68 | 32.57 / 45.80 / 12.07 | 5.50 / 10.00 / 3.54 | 9.80 / 10.00 / 0.40 | 45/50 |
| OpenAI o3 | 31.09 / 39.20 / 8.95 | 29.33 / 42.70 / 14.24 | 5.88 / 10.00 / 4.13 | 5.40 / 10.00 / 4.45 | 38/50 |
| Qwen3-Coder-480B-A35B | 3.73 / 6.96 / 3.22 | 0.00 / 0.00 / 0.00 | 1.50 / 2.00 / 0.50 | 5.50 / 10.00 / 4.50 | 0/50 |
| Doubao Seed 1.6 | 15.61 / 31.19 / 12.56 | 11.42 / 27.30 / 8.83 | 1.50 / 3.00 / 0.76 | 5.67 / 10.00 / 4.35 | 36/50 |
| Claude Opus 4 | 28.76 / 35.74 / 6.98 | 3.28 / 11.80 / 4.62 | 2.86 / 9.00 / 3.91 | 1.50 / 2.00 / 0.50 | 4/50 |
| DeepSeek-V3 | 0.31 / 0.51 / 0.20 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.75 / 1.00 / 0.43 | 17/50 |
| Kimi K2 | 1.02 / 1.52 / 0.51 | 0.00 / 0.00 / 0.00 | 3.00 / 3.00 / 0.00 | 0.33 / 1.00 / 0.47 | 5/50 |
| Llama 4 Scout 17B 16E | 0.26 / 0.51 / 0.25 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 0.00 | 0.00 / 0.00 / 0.00 | 15/50 |
| Human reference | 256.19 / 568.09 / 181.42 | 88.80 / 214.84 / 49.30 | 10.00 / 10.00 / 0.00 | 10.00 / 10.00 / 0.00 | — |

### Coding-agent comparison

[Revised Table 7 and Appendix D.11](https://arxiv.org/html/2510.14980v4) use up to eight candidates per stage. Each cell gives **number valid · mean / maximum**. The vision-enabled agent made no image calls during the first two stages. It made 22 during Movement feedback and 16 during Throwing feedback. Random-DSL is the non-LLM control.

**Movement**

| Model | Initial design | Blind revision | With feedback |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | 7 · 27.85 / 38.06 | 7 · 17.81 / 39.64 | 7 · 29.96 / 41.52 |
| Codex 5.5 (vision) | 7 · 44.21 / 46.60 | 4 · 21.73 / 46.30 | 4 · 47.98 / 48.60 |
| Codex 5.5 (no vision) | 8 · 43.29 / 46.30 | 2 · 46.90 / 47.20 | 2 · 47.10 / 47.30 |
| Random-DSL | 8 · 5.23 / 12.30 | 8 · 4.06 / 11.20 | 8 · 10.40 / 14.80 |

**Throwing**

| Model | Initial design | Blind revision | With feedback |
| --- | ---: | ---: | ---: |
| Gemini 2.5 Pro | 5 · 8.49 / 9.14 | 5 · 8.18 / 11.07 | 5 · 15.73 / 18.19 |
| Codex 5.5 (vision) | 6 · 1.44 / 2.71 | 3 · 0.99 / 1.77 | 3 · 5.92 / 6.56 |
| Codex 5.5 (no vision) | 8 · 0.25 / 0.48 | 6 · 0.24 / 0.74 | 6 · 1.40 / 6.39 |
| Random-DSL | 8 · 0.90 / 5.69 | 8 · 0.00 / 0.00 | 8 · 0.91 / 4.60 |

For the corresponding trial designs and open questions, see the [Sol run plan](BESIEGEFIELD_SOL_AGENTIC_PLAN.md).
