# BesiegeField replication plan for GPT-6.1 Sol

**16 December 2026 · Planning only · 0 of 6 original comparisons complete**

Start with **eight new direct designs for Movement and eight for Throwing**. Save them before any feedback so they can also start the iterative comparison. The immediate question is whether inspection and simulation feedback help Sol, and whether adding a hierarchical plan helps more. Use `gpt-6.1-sol` in every LLM role with frozen prompts and no training or cross-design memory.

The [original 2025 paper, §4 and Table 1](https://arxiv.org/html/2510.14980v1) compares three workflows on two tasks. The [2026 revision, §4 and Appendix C](https://arxiv.org/html/2510.14980v4) adds five more evaluated task families. The [score reference](BESIEGEFIELD_AGENTIC_SCORES.md) contains the original eight-model leaderboard, stage results, ablations and later task results. Neither edition tested Sol.

## Pending experiments

The table lists the best reported **mean** for each workflow and task, followed by that model's **maximum**. Both tasks measure distance without a pass threshold. The plan uses the eight-design budget in [original Tables 3–5 and 10](https://arxiv.org/html/2510.14980v1) for each task. That budget is explicit for the designer and hierarchical beam. Applying it to direct Movement and reusing direct drafts for iterative editing are planning choices.

| ID | Workflow and starting point | Movement on a straight road | Throwing for distance | Sol status |
| --- | --- | --- | --- | --- |
| A | Single agent, one complete program per attempt | Gemini 2.5 Pro 33.96 / 40.85 | DeepSeek-V3 3.50 / 4.86 | Both pending |
| B | Iterative editing from A's valid programs | Gemini 2.5 Pro 34.34 / 41.66 | OpenAI o3 9.14 / 14.01 | Both pending |
| C | Hierarchical construction from a new plan, then the same editing loop | Gemini 2.5 Pro 29.96 / 41.52 | Gemini 2.5 Pro 9.83 / 18.19 | Both pending |

### 1. Prepare the comparison

- [ ] Pin the [authors’ release](https://github.com/Godheritage/BesiegeField/tree/08af6eb2b3d6dc843e8589046c0052291c13d268), prompts, allowed parts, level files, controls, time grid, score code and model settings. Save the requested and returned model IDs, reasoning setting, token limit and any supported sampling parameters. Start a clean run directory.
- [ ] Use **Car L1** and provisionally **Catapult L2**, each with five seconds of simulation. The [paper, §4.1 and Appendix B.4](https://arxiv.org/html/2510.14980v1) specifies an enclosed Throwing arena. The [quick start](baseline/BesiegeField/README.md) uses L1, which contains only a spawn object. [The entry point](baseline/BesiegeField/main.py) defaults to L2 and the [menu](baseline/BesiegeField/environments/env_files/level_menus.json) describes its enclosure. The paper does not publish a definitive file mapping. Keep any L1 sensitivity result separate.
- [ ] For closest simulator fidelity, use the documented [Ubuntu 22.04 / Linux Besiege 1.60-22044 setup](https://github.com/Godheritage/BesiegeField#-installation) with the authors’ plugin. This workspace has the source but lacks the configured Linux launcher. On the existing Windows 1.90 installation, label results **Windows workflow replication**. Check identical saved machines across backends before attributing cross-paper differences to Sol.
- [ ] Wire up the [authors’ roles and search](baseline/BesiegeField/AgenticCodes/agentic_pipeline.py) to a separate Sol driver. The default entry point runs hierarchy. The direct ablation calls `prepare_designer_inputs` without its required `pass_userinput_to` argument and returns before editing. Supply the missing argument, export direct designs, and add an explicit continuation into B. Validate prompt rendering, invalid output, empty stages, replay and resume offline. The [existing online runner](BESIEGEFIELD_ONLINE.md) implements a different experiment.
- [ ] Test the [released scorer](baseline/BesiegeField/AgenticCodes/data_processing.py) against the archived traces below. Keep text feedback at the authors’ 0.2-second cadence. Verify the native sampling interval before deriving speed or fitting distances. Record missing telemetry and API failures separately from invalid designs.

### 2. Run A, then B, then C

- [ ] **A · 16 fresh drafts.** Use the [released direct designer template](baseline/BesiegeField/AgenticCodes/prompts/designer_knowledge/ablation_singleagent_en/single_agent.txt) corresponding to [Appendix K](https://arxiv.org/html/2510.14980v1). Verify it against the published prompt and each scene’s allowed parts. The [local pilot](code/scripts/besiegefield_core.py) used a different `single/short` template. No inspector, repairs, screenshots, Jev, skills or self-editing. Save all attempts, including parse failures. Score every valid draft and withhold those results from the blind revision. Lock A before looking at the downstream scores.
- [ ] **B · up to 16 valid starts.** For each valid A draft, ask the inspector for a structural critique and the refiner for a blind revision. Then use the environment querier, numeric state summaries, targeted block queries and edit history for five rounds of Monte Carlo tree search (MCTS). Save the best evaluated candidate per search and the full lineage. Reuse A only if prompt, rules and generation settings match. Otherwise use a separately tagged direct cohort.
- [ ] **C · two fresh plans.** One meta-designer per task splits the design into functional modules. Maintain eight candidate paths per module, discarding invalid partials and distributing survivors across the next eight slots. Record shared ancestors. Apply B's blind and feedback stages to the completed valid designs. Keep the same controls, score function and search settings. Save initial, blind and final measurements for [Tables 3 and 4](https://arxiv.org/html/2510.14980v1) within B and C.
- [ ] **Search settings.** Use five rounds, up to four child proposals per expansion, a retry budget of five and parent fallback on an empty expansion. Record retries and fallbacks. The original Appendix C prose also mentions five valid candidates. The four-child choice follows [Algorithm 3](https://arxiv.org/html/2510.14980v1), [revised Appendix D.6](https://arxiv.org/html/2510.14980v4) and the [released refiner](baseline/BesiegeField/AgenticCodes/agentic_pipeline.py). Store round 2 and 5 results before extending any tree to round 10.

**Work estimate.** A uses 16 initial model calls. B and C together have up to 32 search starts. At five rounds and four children per expansion the planning ceiling is 640 new child slots, before counting retries, planning, inspection and query calls. Actual work depends on validity and node selection. The six groups of eight final results share drafts and require many intermediate calls. Eight slots sharing a hierarchy are correlated. For statistical claims, repeat entire batches with independent plans.

**Cost anchor for A only.** The [archived Sol request ledger](outputs/bf30/20261202_172036_647e6e/manifest.json) gives average first-call costs of $0.00989 on Car L1 and $0.04390 on Catapult L2 across five calls each. Eight of each would be about **US$0.43** at that usage, excluding retries and all later stages. That run used different prompts and historical pricing. Measure actual tokens, query counts, retries and simulation time on the first complete branches before pricing the rest.

### 3. Score and compare

For each core condition and stage, preserve the eight original slot IDs and record how many reached the stage. Report parsed / attempted, spatially valid / parsed, and fully valid / attempted. Separate partial-module retries from final attempts. Count each original slot once. Edits within it are correlated.

- **Movement** uses the released root endpoint displacement. Also report signed travel along the requested axis. One [saved trajectory](outputs/bf30/20261202_172036_647e6e/captures/bf30_1b145934e377/samples.jsonl) moved 9.20 units backward and received a score of 9.3. This matters when interpreting the paper's directional language.
- **Throwing** uses the released fitted range. Also retain measured horizontal progress, peak height and the timestamps. Exclude ring targets and the training reward. In the [archived sampling audit](outputs/bf30/testing_audit/sol30_attempts.csv) one L1 score changed from 1.13 to 8.16 on a 0.2-second grid. On L2 the largest observed absolute change across 11 simulations was 0.02.
- **For each task separately**, report mean, maximum and population standard deviation over all eight slots, assigning zero to invalid outputs. Also report valid count, valid-only mean, maximum and standard deviation. Preserve the parent or last valid score separately when search falls back. Mark a stage with no valid machines as having no valid-only mean. Resolve infrastructure failures before aggregating.
- **Compare B with A** on the shared drafts, retaining both pre- and post-edit scores. **Compare C with B** at the same search budget, recording actual model calls and simulations. Avoid selecting whichever denominator gives a better ranking. The [score reference](BESIEGEFIELD_AGENTIC_SCORES.md) shows why the original headline and valid-only scores cannot always be converted into one another.

### 4. Original ablations still pending

Start with Throwing, where the published stage results allow the most direct checks. This task choice is inferred for tables that omit a task ID. Use C's saved inputs as controls where the upstream stages match. Keep a separate branch per intervention. [Original Appendices A, C, G and I](https://arxiv.org/html/2510.14980v1)

| Priority | Comparison | Additional work | Original table |
| --- | --- | --- | --- |
| 1 | Feedback content | From the same blind designs, compare full queries against basic summaries plus score and against score alone | 12 |
| 2 | Search method | Fork the same roots for random search and best of N, five rounds each. Log actual expansions | 8 |
| 2 | Search depth | Extend the same C trees to round 10 and compare rounds 2, 5 and 10 | 9 |
| 3 | Inspector and parsed 3D information | Run separate blind revisions without the inspector and without parsed spatial context | 11, 5 |
| 3 | Edit history | Remove prior edit outcomes and compare retries and refiner validity | 6 |
| 4 | Planning detail | Add eight slots with a detailed plan. A and C already supply direct and standard-plan references | 10 |
| 4 | Representation | Add eight global-coordinate attempts and compare designer validity and score with the tree baseline | 7 |
| Optional | External design rationale | Compare Sol's own plan with a fixed published Gemini rationale if the corresponding input can be recovered. Keep this mixed-source analysis separate from Sol-only results | Fig. 31 |

### 5. Expanded benchmark still pending

For the [2026 revision, Table 4](https://arxiv.org/html/2510.14980v4), use the four additional hierarchical task comparisons below and a separate placement test. The paper gives task-level results without a unique scene list or full sampling schedule. Freeze the mapping and repeat scheme before starting. The proposed levels below are provisional.

| Task | Proposed scene | Required measurement |
| --- | --- | --- |
| Flying | L1 | Maximum height per design |
| Delivery | L1 | Distance moved by the payload |
| Jumping | L1 | Successful trials out of ten, summarized across evaluated designs |
| Lifting | L1 | Successful trials out of ten, summarized across evaluated designs |
| Gearing | L0 provisionally | 50 placement attempts on one fixed board, without hierarchical repair. Report L1 separately if tested |

For Jumping and Lifting, confirm what varied across trials before claiming equivalence. Five fresh designs with repairs cannot substitute for the ten-trial measure. Exclude Picking and the wider difficulty sweep. A separate optional extension is the [revised Table 7](https://arxiv.org/html/2510.14980v4) coding-agent comparison, running Sol with and without agent-controlled vision on both core tasks, with up to eight candidates per stage. The original text-only workflow comparison takes priority.

## What the Windows archive establishes

The release contains 40 scenes, 33 menu entries and 30 complete task definitions. The [150-design campaign](outputs/bf30/20261202_172036_647e6e/results.md) covered those 30 settings with five starts each, up to three repairs, screenshots and shared skills. It finished with 28 native wins among 95 designs on goal-bearing settings. Those wins use a different outcome from the main paper.

| Archived Sol task | Initial mean among scored designs | Best-revision mean among scored designs | Starts with retrieved skills |
| --- | ---: | ---: | ---: |
| Car L1 | 84.64 (5/5) | 104.52 (5/5) | 4/5 |
| Catapult L2 | 4.31 (1/5) | 18.59 (5/5) | 5/5 |

The [per-design scores](outputs/bf30/20261202_172036_647e6e/per_design.csv) and [attempt audit](outputs/bf30/testing_audit/sol30_attempts.csv) are useful for testing the evaluator. Both scene hashes match the release. All 20 scored Car L1 attempts and 11 scored Catapult L2 attempts used 500 fixed steps. The archived audit reproduced their stored scores. This establishes consistency within the Windows setup. It leaves Linux parity and the Sol workflow results open.

Other completed studies answer different questions. The [25-design pilot](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/results.md) used repairs on Jumping, Lifting and Gearing. The [Jev comparison](LOGS/2026-W50.md#exp-2026w50-002) replayed 45 failed versions per condition. The [self-improvement study](outputs/bf_rsi30/analysis/results.md) adapted instructions on three hard settings. The [Astra run](outputs/bf_astra_first_batch/results.md) used another model. Keep these results in their own cohorts.
