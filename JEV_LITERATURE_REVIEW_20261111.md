# Strong generative models + Jev: a reading guide for BuildArena

Reviewed 11 November 2026. Research notes only; no experiment code, model calls, or frozen results were changed.

## What the literature already establishes

There are direct precedents for this pairing, including **GPT-6.1 Sol + Jev in JevGPT**, a multi-agent coordinator in **Jev-LiteMAS**, and persistent GPT planning with fast Jev actions in **JEV-Star**. Consequently, “a strong planner plus a fast decision model” is already an established architecture. A stronger BuildArena contribution would concern **which physical decisions can be delegated, how useful alternatives and trustworthy evidence are produced, and whether validated experience improves held-out tasks at lower total cost**.

This guide covers 59 papers plus two engineering examples. It prioritizes actual hosted-Jev collaborations, then related decision models, 3D/physical agents, and efficient/self-improving orchestration. It is a broad, targeted review, not a claim to list every paper mentioning Jev. Search and verification used author papers, appendices, author-linked code, official proceedings, and provider documentation. Repository availability does not establish that its current main branch reproduces the paper.

**Reading conventions.** “Preprint” means no accepted conference/journal venue was verified. Institutions are author affiliations, not an institutional endorsement. “No verified repository” means none could be authenticated from the paper/project and searches; it does not mean none exists. Question descriptions are **paraphrases unless marked as code identifiers or a short quotation**. Unpublished request details are left unknown. A Choice returns an option distribution/selection, Noul a yes probability, and Score an ordinal assessment. These are not free-text explanations.

## A. Direct collaborations with hosted Jev

All 16 entries in this section are **2026 arXiv preprints** as of the review date; no accepted conference venue was verified. This matters particularly for Jev-LiteMAS: its HTML contains unfilled ACM conference/DOI template fields, which are not publication metadata.

### A1. JevGPT: Thinking Fast and Slow in Autonomous Research

- **Authors/institution:** Yasheng Sun et al.; KAUST. Latest inspected version: v2, 8 November 2026.
- **Task:** BrowseComp-Plus research QA, NeuCLIRBench document ranking, CMASS. Main backbone GPT-5.5; additional experiments explicitly include GPT-6.1 Sol.
- **GPT input → output:** Research question, accumulated evidence, tool results → evidence objectives, searches, further investigation, final answer/ranking.
- **Jev input → output:** Numbered source lines plus the current evidence question → relevant line/range IDs and relevance/existence probabilities. A local gate chooses whether to inspect another source window or return available evidence.
- **Contribution:** Cheap parallel evidence inspection supports deliberative research. Original passages return to GPT rather than Jev-generated summaries. Relevant to selecting failure-log regions and past repair cases. Better evidence coverage does not imply every configuration is cheaper than every baseline.
- **Sources:** [Paper](https://arxiv.org/html/2610.18272v2), [author repository](https://github.com/sunyasheng/JevGPT). Exact interface inspected in [jev_find_v1.ts](https://github.com/sunyasheng/JevGPT/blob/main/runtime/pi-serini/src/extensions/jev_find_v1.ts) and [local gate](https://github.com/sunyasheng/JevGPT/blob/main/runtime/pi-serini/src/extensions/jev_context_selection_gate_v1.ts).

### A2. Jev-LiteMAS: Separating Decisions from Generation in Multi-Agent Workflows

- **Institution:** Shanghai Jiao Tong University.
- **Task:** MATH, MBPP+, API-Bank, IDRBench I3; GPT-5 and DeepSeek-V4-Flash backbones.
- **Strong-model input → output:** Task, current artifact, prior expert work and review feedback → substantive solution/code or repair; a generative reviewer supplies corrective explanations when needed.
- **Jev input → output:** Task, artifact, substantive expert outputs and descriptions of eligible experts → next expert ID, with STOP only when eligible. Artifact plus acceptance criteria → pass/escalate.
- **Contribution:** Saves coordination tokens while retaining generative repair feedback. Grounded handoff context is essential.
- **Source/code:** [Paper §§4.2–4.3 and pseudocode](https://arxiv.org/html/2610.21411v2). No verified author repository or complete literal API payload located. The routing and screening interfaces are paper-level descriptions, not reconstructed exact prompts.

### A3. JevAgentHarness: Benchmarking, Deploying and Training Decision Models That Share Control with LLMs

- **Institutions:** UIUC, Princeton, Google.
- **Task:** DecisionGym; BFCL/When2Call, τ²-bench, ALFWorld and SWE-bench integrations. Includes a GPT-6.1 Sol evaluation row.
- **LLM input → output:** Task, observation, memory and history → reasoning, novel arguments, actions or final answer when delegation is unsuitable.
- **Jev input → output:** Same current state, bounded tools/options, recent actions, optional reflection/memory → tool, argument, routing, reflection, memory or stop decision. Low confidence defers to the LLM.
- **Contribution:** Evaluates isolated questions, recorded agent states, and live tasks separately; fits decision-specific thresholds. Its trained open 4B model is a separate component from hosted Jev. Savings are not universal: the Sol pairing includes an unfavorable cost/latency result.
- **Sources/code:** [Paper, especially Appendix B.4](https://arxiv.org/html/2610.21412), [repository](https://github.com/JevAgentHarness/JevAgentHarness), [verified prompt definitions](https://github.com/JevAgentHarness/JevAgentHarness/blob/main/research/src/jevharness/harness/prompts.py).

### A4. JEV-Star: Fast, Low-Cost StarCraft II Control with Language-Model Planning

- **Listed institutions:** Institute of Automation, Chinese Academy of Sciences; Beijing Zhongguancun Academy. Not all authors have explicit affiliations.
- **Task:** Full StarCraft II games against built-in opponents, plus 35 SMAC-Hard micromanagement maps.
- **GPT-6 input → output:** Structured game state and prior strategy → persistent goals, resource reservations and army posture.
- **Jev input → output:** Current resources, visible units/enemies, cooldowns, recent outcomes, strategic plan and legal candidates → macro-action or per-unit action ID. Candidates include building/training, attack/retreat/wait and legal move/attack/heal targets.
- **Contribution:** Strategic persistence prevents locally plausible actions from undermining long-term goals. Median Jev response 0.422 seconds; four full-game wins are a small demonstration, and concurrent interface changes prevent clean attribution to GPT planning alone. Decisions use structured state, not screenshot perception.
- **Sources/code:** [Paper](https://arxiv.org/html/2609.27331), [repository](https://github.com/sc2musa/Jev_Star), [verified micro policy](https://github.com/sc2musa/Jev_Star/blob/main/micro/jev_micro/policy.py).

### A5. REFLEX with Jev for Efficient Selective Control in LLM Agents

- **Institution:** Nanyang Technological University, Singapore.
- **Task:** REFLEX-Sim, BFCL and τ-style tool-use evaluations.
- **Generative models:** Qwen3.8-Flash/Max, with additional strong-backbone comparisons. They generate novel arguments and handle difficult reasoning/fallback.
- **Jev input → output:** Observable task state and available tools/actions → bounded action choice and confidence; auxiliary decisions concern tool relevance, continuation and escalation.
- **Contribution:** Execute directly only when selection is confident and arguments can be grounded deterministically; otherwise involve generation. A controlled suite reports fewer strong-model calls, but external results also show competitive ordinary LLM cascades.
- **Source/code:** [Paper](https://arxiv.org/html/2609.26532). No authenticated author repository or complete runtime request schema located. Do not confuse similarly named public `reflex` projects with this paper. Useful for deciding when to invoke GPT again rather than treating every construction edit as an LLM conversation.

### A6. Jev-Mem: System-One-Controlled Agentic Memory for Efficient AI Agents

- **Institution:** University of Texas at Dallas.
- **Task:** LoCoMo long-term conversational memory; GPT-4o-mini synthesizes answers.
- **GPT input → output:** User question and selected memories → natural-language answer.
- **Jev input → output:** New memory or query, candidate memories, timestamps/entities, retrieved evidence and search depth → memory typing/linking, relevance, expansion and stopping decisions.
- **Question examples, paraphrased from Appendix B:** Does this event cause or enable the new event? Does this candidate contain a needed fact? Does another retrieval address a remaining gap? Noul probabilities drive memory operations.
- **Contribution:** Cheap decisions manage a memory graph without repeatedly asking a generative model to read everything. LoCoMo results support memory efficiency, not automatic physical causal discovery.
- **Sources/code:** [Paper with question appendix](https://arxiv.org/html/2609.23986), [author repository](https://github.com/libingzheren/Jev-Mem). Repository identified; full runtime transport was not exhaustively audited.

### A7. JevCoder: When Does Decision Delegation Pay Off in Code Repair?

- **Institution:** Vanderbilt University.
- **Task:** 200 SWE-bench Verified and 200 SWE-bench Pro Verified issues per backbone; DeepSeek-V4.1-Flash, Qwen3.8-27B and Gemini3.8-Flash.
- **LLM input → output:** Issue, selected code and command/test results → investigation commands and patches.
- **Jev input → output:** Candidate code snippets or recent command outcomes → snippet relevance, reproduction/progress/check status and bounded repair-control choices.
- **Example question:** “Do the last 6 commands pursue the same goal without new information?” Successful-check categories distinguish passing evidence, new failures, recurring blockers and insufficient evidence.
- **Contribution:** Reading observed verification evidence is easier than predicting unseen test outcomes. Repair-rate gains remain uncertain.
- **Source/code:** [Paper, Table 4 and Appendix B.5](https://arxiv.org/html/2610.19596). Literal questions are available there; no verified author repository. A similarly named unrelated GitHub project should not be attributed to these authors.

### A8. SOMA: Continuous Monitoring and Intervention for System Two Reasoning with System One Models

- **Institution:** University of Central Florida.
- **Task:** GSM8K, MATH500, AIME, AMC, GPQA and unanswerable-question tests; Qwen3-8B and R1-Distill-Llama-8B reasoners.
- **Reasoner input → output:** Problem and interventions → reasoning/final answer or refusal.
- **Jev input → output:** Problem and a recent visible reasoning window → Noul probabilities of redundant reasoning or recognized unanswerability. Sequential statistical monitoring triggers reminders or termination.
- **Contribution:** Up to 36% reasoning-token reduction in studied settings, with explicit intervention rather than blind truncation.
- **Source/code:** [Paper](https://arxiv.org/html/2610.26793); no verified author repository. Crucial portability limit: the method inspects/intervenes in visible reasoning streams. Do not assume an ordinary hosted GPT API exposes its internal reasoning or supports this exact control. Monitoring public plans, actions and artifacts would be a different adaptation.

### A9. Jev-Mobile: Jev as an Executor for Mobile GUI Agents

- **Affiliation:** Not explicitly stated in the paper; author Linghua Zhang uses a Rice University email, which alone is not a verified institutional affiliation.
- **Task:** AndroidWorld, 116 tasks.
- **VLM input → output:** Goal, screenshot, UI tree and grouped history → local execution objective, exact text values, delegation/completion. Backbone identity was not clearly specified in the inspected description.
- **Jev input → output:** Local objective, textual UI tree, current observation ID, executable candidates and local history → action ID, DONE or BLOCKED. Options include tap, scroll, long press and typing supplied text.
- **Contribution:** Executes multiple GUI steps between expensive VLM calls. Each observation refreshes the candidate IDs. Local DONE returns control; it does not certify global success. Default Jev executor is text-based.
- **Source/code:** [Paper](https://arxiv.org/html/2609.30186); no authenticated author repository or full literal payload located. Reported latency/cost savings accompany lower success than the stepwise baseline.

### A10. Jarvis: Coordination Deserves a Brain of Its Own in Agentic Interactive Models

- **Institutions:** CUHK Shenzhen, Tencent Hunyuan, Amphion Technology.
- **Task:** τ-Voice, Full-Duplex-Bench v3, interactive audio/visual assistance.
- **Generative input → output:** Front models process interaction; a DeepSeek-V4-Flash backend receives assigned tasks/tools and produces results.
- **Jev input → output:** Bound transcript, recent turns, live task/version ledger, profile/tools → runtime-generated operations such as ANSWER, MEMORY, CANCEL/REFINE/STATUS/RESUME on an existing task version.
- **Contribution:** Code rejects stale decisions. Audio uses hosted Jev; **Jarvis-Omni substitutes a separate Jev-Omni model**. Whole-harness gains do not isolate Jev's contribution.
- **Sources/code:** [Paper §§3.2–4](https://arxiv.org/html/2610.23804), [author-linked repository](https://github.com/JensenYX/Jarvis). Operation construction is documented; every runtime prompt was not individually audited.

### A11. JEV-as-a-Judge: Accept When Confident, Escalate When Unsure

- **Institution:** Carnegie Mellon University. Inspected v6, 29 October 2026.
- **Task:** RewardBench, JudgeBench, HaluEval, RMBench, RewardBench2 and PPE judgment tasks.
- **Strong-model input → output:** Difficult evaluation cases, including the prompt, answers and available reference/evidence → judgment; GPT-6 Astra is a strong judge.
- **Jev input → output:** Same bounded evaluation evidence/rubric → preference, correctness or hallucination decision distribution. Confident cases are accepted; others escalate.
- **Contribution:** Cost/quality cascades for judging, not a design generator or physical agent. Its confidence gate uses maximum option probability, which should not be silently equated with a provider field also called confidence. Calibration must be checked for each decision distribution.
- **Source/code:** [Paper, request examples in appendices](https://arxiv.org/html/2609.26550v6). Supplementary reproducibility material is described, but a public author code URL was not verified. Case-specific labels vary; no universal literal prompt is claimed here.

### A12. Jev with Foresight: Safe Language-Guided Autonomous Driving via a Language World Model

- **Institution:** Purdue University, Lyles School of Civil and Construction Engineering.
- **Task:** highway-env/KoMA merging and roundabouts; NGSIM replay evaluations.
- **Generative input → output:** Small trained Qwen2.5-0.5B world model receives recent traffic history and candidate actions → future acceleration/steering sequences. Code derives predicted consequences. GPT models are comparators, not the deployed global planner.
- **Jev input → output:** User driving instruction → safety/topic checks, aggression score and maneuver choice. Current state plus predicted candidate consequences → one feasible action among Left, Idle, Right, Faster, Slower.
- **Contribution:** Explicit future consequences improve decisions; same-Jev collision rate drops from 26% to 2.4% in reported simulations. A simple predictor is also competitive, so world-model complexity needs ablation.
- **Sources/code:** [Paper](https://arxiv.org/html/2611.05448), [project](https://ys-qu.github.io/jev-ad-website/). No verified released implementation. Predicted outcomes are estimates, not measured physical facts.

### A13. Learning to Formalize: Bridging Open-Ended Workloads and Fast Decision Models

- **Institutions:** CUHK Shenzhen, University of Tokyo, Kunlunxin.
- **Task:** CALVIN-D robotic manipulation; state-based studies.
- **Generative input → output:** An offline DeepSeek-V4-Flash teacher produces structured candidate poses; learned smaller formalizers imitate that role.
- **Decision-model input → output:** Task, robot state and instantiated candidate poses → candidate ID. Official Jev appears in motivating experiments; the trained main system also uses a local frozen decision model.
- **Contribution:** The candidate-generation interface can determine success more than the chooser. On a 200-episode motivating comparison, richer pose candidates improve hosted-Jev success from 11% to 46.5%.
- **Source/code:** [Paper](https://arxiv.org/html/2610.36595). No verified author repository or literal hosted request located. This is not simply an inference-only GPT+Jev agent: formalizer training is part of the proposed method. Important for deciding which bridge repairs Jev is ever allowed to consider.

### A14. Code Owns the Simulation, Jev Owns the Evaluation

- **Institutions:** CUHK, Tianjin University, Shanxi University, CAIR/HKISI (CAS), Nanjing University; an independent author. Inspected v3, 6 November 2026.
- **Task:** Cognitive reflection, matrix games, ALFWorld and DeepMind Control robotics.
- **Generative-model role:** Strong LLMs are mainly comparators; this is not a demonstrated GPT-6.1 co-planner.
- **Jev input → output:** Current state and candidate actions, optionally accompanied by code-computed lookahead outcomes → bounded choice.
- **Contribution:** Separates assessing explicit consequences from having to mentally simulate transitions. Results improve when code supplies outcomes; robotics evidence includes only 20 episodes. The proposed distinction is an empirical result in these settings, not a proof of universal model limits.
- **Source/code:** [Paper and prompt appendix](https://arxiv.org/html/2610.01834v3). No verified author implementation URL. Especially relevant to combining Besiege telemetry and deterministic geometry checks with a semantic decision layer.

### A15. When Faster Decisions Do Not Make Better Agents

- **Institutions:** Nanjing University, Technical University of Munich.
- **Task:** ReAct/Reflexion on ALFWorld; T3A, AutoDroid and FastAgent on AndroidWorld; 4,500 executions.
- **LLM input → output:** Goal, observation and history → reasoning, reflection, novel arguments and fallback actions; GPT-5.6 Luna is used.
- **Jev input → output:** Grounded current state and bounded action candidates → selected action.
- **Contribution:** Faster individual choices need not yield better completed tasks. Delegation can increase recovery work or premature termination; several mobile systems lose success despite cheaper decisions.
- **Source/code:** [Paper](https://arxiv.org/html/2610.13092), [paper-linked anonymous artifact](https://anonymous.4open.science/r/jev-emp-5BF4/). The artifact URL could not be accessed with the browsing tool, so exact runtime prompts/options were not independently inspected. This paper is an essential counterweight to reporting Jev latency alone.

### A16. Good Judgment, Bad Advice: Decision-Model Controllers Raise Agent Cost Without Improving Success

- **Affiliation:** Naman Vats; no explicit institutional affiliation verified.
- **Task:** Terminal-Bench 2.1; inspected arXiv v1 studies 21 held-out tasks/315 trials with a Claude Sonnet 5.5 agent.
- **Claude input → output:** Task, tools and runtime feedback → shell actions, edits and final result.
- **Jev input → output:** Task, trigger/budget, last five commands/results, failure/repeat counters, verification status and proposed finish summary → progress advice or finish/verify choice.
- **Contribution:** Accurate judgments can cause unnecessary rechecking. **Version caveat:** a later 76-task replication revises the conclusions; do not merge its statistics with v1.
- **Sources/code:** [Paper](https://arxiv.org/html/2610.24649), [author repository](https://github.com/namanvats/decision-model-controllers), [criteria](https://github.com/namanvats/decision-model-controllers/blob/main/config/prompts/jev_criteria.yaml). Exact bounded labels appear in the interface appendix below.

## B. More Jev research: limits, perception, memory and evaluation

These are also **2026 preprints**, not verified conference acceptances. Several use independently trained models rather than TypeSafe's API. For evaluation-only papers, strong LLMs are comparators: there is no cooperative GPT→Jev runtime to report.

| Paper / institutions | Task and actual input → output | Core contribution; relevance; implementation evidence |
|---|---|---|
| **B1. [What Can't Jev Decide?](https://arxiv.org/html/2610.24929)** — Case Western Reserve, NII LLMC, Georgia Tech, Columbia | Controlled record retrieval and state-update problems. Hosted Jev receives context, a question and options → record/current-state selection. Strong models are comparators. | Distinguishes lookup from composing updates. Confidence does not reliably expose stale inherited summaries. BuildArena state should be recomputed/versioned rather than repeatedly paraphrased. No verified author repository. |
| **B2. [System1-Arena](https://arxiv.org/html/2610.21244)** — UT Austin | 92k questions across 105 tasks; 138 closed-loop environments. Same state/question/options → decisions for Jev and other models. | Broad decision evaluation separates static accuracy from trajectory outcomes. Useful framework for benchmarking candidate selection before allowing live control. [Author repository](https://github.com/TianyuCodings/S1-Arena); not a demonstrated strong-model collaboration. |
| **B3. [Visual Jev](https://arxiv.org/html/2609.25845)** — independent research; CMU | GQA, SNLI-VE, TextVQA, TallyQA. Image/shared text plus independent forced-choice questions → candidate probabilities. **Independent model, not hosted Jev.** | Reuses visual prefixes and batches isolated questions. Reported speedup is amortized throughput for 32 co-available questions, not single-request latency. Training gains concentrate on seen task families. [Code/results](https://github.com/guanxuyu-sv/Visual-Jev). |
| **B4. [Seeing the Options: What Should a Visual Candidate See?](https://arxiv.org/html/2610.33702v3)** — Harbin Institute of Technology, Shenzhen | MultimodalMind2Web/AndroidControl. Task, screenshot/candidate crops and options → target distribution/null. Independent visual decision system. | Studies what context candidates need, prefix reuse, option-order behavior and abstention. Relevant to selecting components or repair regions from screenshots. Earlier versions have a different title. [Iris repository](https://github.com/lllfx/Iris). |
| **B5. [RoboJev](https://arxiv.org/html/2610.33718)** — Josef Chen, independent research | SO101 and unseen-robot video evaluation. Task plus sampled primary/auxiliary camera frames → success/failure probabilities. **Adapted open VLM, not TypeSafe.** | Robot success detection illustrates task-conditioned visual judging. Transfer results are mixed, and frontier comparisons use different frame budgets. [Model](https://huggingface.co/josefchen/RoboJev-27B), [evaluation data](https://huggingface.co/datasets/josefchen/RoboJev-evals). Does not establish bridge load capacity from a screenshot. |
| **B6. [Intern-Decision](https://arxiv.org/html/2610.22131)** — Shanghai AI Lab, SJTU, Fudan, NTU Singapore | Multimodal typed decisions over seven suites; agent handoff and browser/game examples. Text/images/options → typed fields and probabilities. **Open 0.8B/2B/4B models, not hosted Jev.** | Potential local alternative; demonstrations include strong-planner subgoals with fast local execution, but demos should not be treated as benchmark-level superiority. [Code/models](https://github.com/InternLM/Intern-Decision). |
| **B7. [Jev-DLC](https://arxiv.org/html/2610.31521)** — HKUST Guangzhou, Sun Yat-sen University | TCPA Bench and chronological preferences derived from LaMP-2. Context/options and previous typed feedback → adjusted choice distribution. | Frozen local scorer plus bounded decision memory learns from feedback. Hosted Jev is an anchor, not a remotely fine-tuned model. Useful for transferring successful decision policies; does not demonstrate general recursive self-improvement. No verified author repository. |
| **B8. [JevVLA](https://arxiv.org/html/2610.35010)** — Zhejiang, Cornell, NUS, DEEP Robotics, Universal Ubiquitous AI | MetaWorld MT50, VIMA, Language Table, LIBERO-Plus, CLIPort. Frozen VLA proposes actions; small learned energy model sees observation/task/candidates → action quality/refinement. | **Jev-inspired, not TypeSafe; requires training.** Useful candidate-scoring precedent, including continuous action refinement. [Author-linked project code](https://github.com/ZJU4EmbodiedAI/JevVLA); full release status not audited. |
| **B9. [SAG2](https://arxiv.org/html/2610.22588)** — Zleap AI | MuSiQue, 2WikiMultiHopQA, HotpotQA, EnterpriseRAG. Query, collected evidence and passage candidates → Jev relevance decisions; selected terms expand BM25 retrieval. | Embedding-free retrieval with cheap evidence selection. Could retrieve prior failure/repair records without an expensive summarizer at every iteration. [SAG Benchmark repository](https://github.com/Zleap-AI/SAG-Benchmark). Not a 3D agent or self-improvement evaluation. |
| **B10. [Jev for Scientific Decisions](https://arxiv.org/html/2609.24965v5)** — Johns Hopkins, Columbia, Hong Kong PolyU, Penn State | Twenty semantic choices from ten published scientific cases; candidate grouping/relations and case evidence → decision. Strong models are comparators. | Evaluate intermediate choices and downstream scientific conclusions separately: a correct headline answer can coexist with wrong intermediate quantities. Transfer this distinction to valid geometry, physics success, and causal diagnosis. API interfaces in paper; code transport not independently inspected. |
| **B11. [Evaluating and Benchmarking the System One Model Jev](https://arxiv.org/html/2609.37647v2)** — Bonn, Lamarr Institute, Fraunhofer IAIS, Accura AI Labs | 37 datasets, 346,009 calls, plus ALFWorld/TextWorld/BabyAI. State/question/options → typed decisions; open LMs provide comparisons. | Classification strength is not a guarantee of sequential task success. Calibration and agent-level outcomes matter. No cooperative GPT execution policy is claimed; full code interface was not audited. |
| **B12. [Typed Decision Models: An Early Evidence Audit and Evaluation Checklist](https://arxiv.org/html/2609.32160)** — Northeastern University | Review of early decision-model evidence, rather than a new task-running agent. No new GPT/Jev I/O contract. | Useful controls: same inputs/options, generative/log-probability baselines, calibrated deferral, total system accounting. Its short early review window makes it a methodological checklist rather than a complete November literature survey. |
| **B13. [Visual Jev Rewards](https://arxiv.org/html/2610.09328)** — Beijing University of Posts and Telecommunications | MICo-150K/MICo-Bench multi-subject image generation. Trained Qwen3.5-4B verifier receives reference identities, generated image and fixed atomic conditions → yes probabilities; aggregate becomes GRPO reward. | **Independent verifier, training-based.** Requires identity and relation to hold jointly. Relevant to checking that the intended component performs a relation, rather than separately detecting both objects. GPT-5.4 is an evaluator, not an online GPT+hosted-Jev planner. One training run per reward limits conclusions. |

## C. 3D modeling and physical-agent references

**None of these papers uses hosted Jev.** For each, Jev input/question/options are therefore **N/A in the published method**. The “lesson” column suggests a possible adaptation, not an existing implementation or claimed new result.

| Paper; year / venue / affiliations | Task or benchmark; generative-model input → output | Core contribution and lesson for this project; code |
|---|---|---|
| **C1. [BuildArena](https://arxiv.org/html/2510.16559v7)**; first preprint 2025, **ICML 2026**; Westlake University, Uniforce AI | Besiege Transport/Support/Lift at three levels. Natural-language task and intermediate artifacts → plans, schematics and construction-tool actions; Python exports machines for physics scoring. | Separate generation, construction export and task success. Current local one-shot pipeline remains the comparison anchor. [Official project](https://build-arena.github.io/), [code](https://github.com/AI4Science-WestlakeU/BuildArena). |
| **C2. [CAD-Assistant](https://arxiv.org/html/2412.13810)**; **ICCV 2025**; SnT/University of Luxembourg, Artec 3D | SGPBench and CAD constraint/sketch tasks. Text/sketch/scan-derived views and tool feedback → FreeCAD Python/tool operations; specialized tools handle geometry. | Tool-assisted 3D reasoning rather than expecting a language model to infer all geometry. Potential bounded decisions: view/tool selection and whether evidence is sufficient. [Code](https://github.com/dimitrismallis/CAD-Assistant). |
| **C3. [BlenderAlchemy](https://arxiv.org/html/2404.17672)**; **ECCV 2024**; Stanford | Material, geometry, lighting edits. User instruction/reference and current render/program → candidate Blender Python edits; a visual evaluator ranks rendered outcomes. | Candidate search, small/large edits and reverting poor changes. A strong precedent for expensive proposal generation followed by bounded evaluation; visual aesthetics are not structural physics. [Project/code links](https://ianhuang0630.github.io/BlenderAlchemyWeb/). |
| **C4. [BlenderGym](https://arxiv.org/html/2504.01786)**; **CVPR 2025**; Stanford | 245 start/goal pairs across placement, material, geometry, lighting and blend shapes. Models generate edit scripts and compare rendered candidates. | Studies generation versus verification compute allocation. Keep an independent ground-truth metric rather than accepting a model's self-evaluation as success. [Open benchmark](https://github.com/richard-guyunqi/BlenderGym-Open). |
| **C5. [Agent-Aided Design for Dynamic CAD Models / AADvark](https://arxiv.org/html/2604.15184)**; **ACM CAIS 2026**; MIT, independent research | Dynamic assemblies such as scissors and linkages. Text/one or more images → parts/joints JSON; solver/render/constraint feedback → corrections. | Structured assembly representation and solver-checked mobility. Feasible degrees of freedom are different from surviving a load test. [Publication DOI](https://doi.org/10.1145/3786335.3813198); no verified author repository. |
| **C6. [Generating CAD Code with Vision-Language Models for 3D Designs / CADCodeVerify](https://proceedings.iclr.cc/paper_files/paper/2025/file/81a934cd364e18ea6fdeaf57a93c17d4-Paper-Conference.pdf)**; **ICLR 2025**; Georgia Tech | CADPrompt, 200 annotated objects. GPT-4V task → CadQuery code and verification questions; rendered design → answers/feedback → revised code. | Task-derived binary visual checks are close to a possible Jev screening role. Questions should cover actual requirements; rendered shape correctness still does not prove physics success. [Code](https://github.com/Kamel773/CAD_Code_Generation). |
| **C7. [CADReview / ReCAD](https://aclanthology.org/2025.acl-long.489/)**; **ACL 2025**; South China University of Technology, Hong Kong PolyU | 20k CAD program/image pairs. Reference, program and render → error type/location and corrected program. | Distinguishes finding a mistake from generating its repair. Relevant to a bounded diagnosis menu plus GPT repair, but specialization requires data/training. [Project](https://cgl-pro.github.io/cadreview). |
| **C8. [CADDesigner](https://arxiv.org/html/2508.01031)**; **Computer-Aided Design, 2026**, vol.198, 104087; Zhejiang University | Conceptual CAD from text/sketch, clarification and case retrieval. Requirements and feedback → ECIP CAD programs; renders/errors inform revisions. | Structured reusable cases and composite operations; claims of evolving design knowledge require held-out validation before calling them transferable RSI. [Journal article](https://www.sciencedirect.com/science/article/abs/pii/S0010448526000576). No verified author code release recorded here. |
| **C9. [AgenticCADedit](https://arxiv.org/html/2609.29621)**; **2026 preprint**; Fraunhofer IGD, TU Darmstadt, TU Delft | Stateful multimodal CAD editing. Speech/sketch/interaction, existing model and tool state → incremental MCP-mediated edits, inspection and undo. | Preserve program state and successful edits; do not regenerate everything after each failure. Tested model families include Qwen, Gemma and GPT. No authenticated author repository recorded. |
| **C10. [ViSculpt](https://arxiv.org/html/2608.24169)**; **2026 preprint**; Peking University | Localized mesh editing through a viewport. Instruction/current mesh views → decomposition, view selection, GUI sculpt actions and reflection. | Camera/region selection is a natural bounded role; geometry changes require more than image classification. Public code/benchmark were promised but not verified as released. |
| **C11. [BlenderFORGE](https://arxiv.org/html/2611.10768)**; **2026 preprint**, 7 November; HKUST, SenseTime Research | Placement, shape keys, lighting, materials; transfer to BlenderGym/camera tasks. Screenshot/instruction/state → executable bpy edits; sandbox state supplies reward. | SFT plus AgentLoopRL trains open models. Useful for verifiable state exports and execution feedback, **not an inference-only hosted-Jev method**. [Project](https://sensetime-fvg.github.io/BlenderFORGE/). |
| **C12. [Physics Context Builders](https://www.openaccess.thecvf.com/content/ICCV2025/papers/Balazadeh_Physics_Context_Builders_A_Modular_Framework_for_Physical_Reasoning_in_ICCV_2025_paper.pdf)**; **ICCV 2025**; University of Toronto, Autodesk Research | CLEVRER, Falling Tower stability and physical QA. Specialized smaller vision model derives physical descriptions; strong VLM, including GPT-4o, reasons over question/context. | Separate visual state extraction from physical reasoning. A compact physical description can be more useful than dumping screenshots and full logs into both models. No Jev or decision-only claim. |
| **C13. [Text2CAD](https://proceedings.neurips.cc/paper_files/paper/2024/hash/0e5b96f97c1813bb75f6c28532c2ecc7-Abstract-Conference.html)**; **NeurIPS 2024**; DFKI, RPTU Kaiserslautern-Landau, MindGarage, BITS Pilani Hyderabad | DeepCAD-derived text/CAD data. Beginner-to-expert descriptions → trained autoregressive sketch/extrude sequences. | Representation and instruction granularity strongly affect solvability. Not a cooperative GPT agent or inference-time improvement method. [Project](https://sadilkhan.github.io/text2cad-project/). |
| **C14. [ToolCAD](https://aclanthology.org/2026.findings-acl.1160/)**; **Findings of ACL 2026**; Shanghai University | Interactive text-to-CAD gym. Modeling instruction plus CAD-engine observations → structured tool operations; hybrid feedback supplies post-training rewards. | Curriculum RL and behavioral cloning for open CAD agents. Good reference for a modeling environment, but training expense and multi-step generation distinguish it from the proposed inference-only pair. [Paper](https://arxiv.org/html/2604.07960), [project](https://gongyifeiisme.github.io/toolcad-project). |

## D. Efficiency, memory and self-improvement foundations

**No hosted Jev in these published systems.** Their strong-model and auxiliary-model roles below are the actual methods; substituting Jev would be a new adaptation. Venue year is given; some first appeared as preprints a year earlier.

| Paper; year / venue / affiliations | Task; actual input → output | Contribution and relevant boundary; code |
|---|---|---|
| **D1. [RouteLLM](https://arxiv.org/html/2406.18665)**; **ICLR 2025**; UC Berkeley, Anyscale, Canva | MMLU, GSM8K, MT-Bench. Prompt → learned strong/weak-model route; selected GPT/Mixtral model → answer. | Preference-trained cost/quality routing. Usually chooses a model for a request, not a repair operation inside a physical task. [Code](https://github.com/lm-sys/RouteLLM). |
| **D2. [FrugalGPT](https://openreview.net/pdf?id=cSimKw5p6R)**; **TMLR 2024**; Stanford | Classification and QA. Prompt and cheap-model response/confidence → accept or escalate through an LLM cascade. | Foundation for total-cost-aware escalation; cheap decisions must preserve final quality. [Code](https://github.com/stanford-futuredata/FrugalGPT). |
| **D3. [AutoMix](https://proceedings.nips.cc/paper_files/paper/2024/hash/ecda225cb187b40ea8edc1f46b03ffda-Abstract-Conference.html)**; **NeurIPS 2024**; IIT Delhi, CMU, xAI, Google/DeepMind, USC | Contextual QA. Small-model answer and noisy self-verification → POMDP-based accept/escalate; larger models answer difficult cases. | Account for imperfect confidence rather than treating it as truth. [Code](https://github.com/automix-llm/automix). |
| **D4. [LLMCompiler](https://arxiv.org/html/2312.04511)**; **ICML 2024**; UC Berkeley, ICSI, Lawrence Berkeley National Laboratory | HotpotQA, ParallelQA, Game of 24, WebShop. Goal/tool descriptions → dependency DAG; tool results → joined answer/replan. | Parallelize genuinely independent work without repeating large contexts. A single Besiege UI cannot safely run dependent physics tests concurrently. [Code](https://github.com/SqueezeAILab/LLMCompiler). |
| **D5. [ReWOO](https://arxiv.org/pdf/2305.18323)**; **2023 preprint**; full affiliations not explicitly verified from paper text, contacts include Microsoft, NCSU, Texas A&M | Six augmented NLP tasks including HotpotQA. Planner emits a plan with evidence-variable placeholders; workers resolve tools; solver consumes plan/evidence → answer. | Decouples planning from repeatedly regenerated observations. Useful for retaining a compact one-shot design plan; fixed plans need failure-triggered revision. [Code](https://github.com/billxbf/ReWOO). |
| **D6. [SayCan](https://proceedings.mlr.press/v205/ichter23a.html)**; **CoRL 2022**, proceedings 2023; Google Robotics | Real mobile manipulation. Instruction/skill descriptions → LLM usefulness scores; robot state → learned skill feasibility; combined scores select skill. | Semantic desirability and physical executability are different signals. Very relevant to filtering Jev options using geometry/simulator facts. [Project](https://say-can.github.io/). |
| **D7. [VoxPoser](https://proceedings.mlr.press/v229/huang23b.html)**; **CoRL 2023**; Stanford, UIUC | Language-guided robot manipulation. Task/RGB-D/object grounding → LLM code for 3D value maps; motion planner → trajectories. | General reasoning specifies goals/constraints; geometric planning handles continuous execution. [Project/code](https://voxposer.github.io/). |
| **D8. [Voyager](https://arxiv.org/abs/2305.16291)**; first 2023, **TMLR 2024**; NVIDIA, Caltech, UT Austin, Arizona State | Minecraft exploration. GPT-4 sees task, state, retrieved skills and execution feedback → executable Mineflayer code; verified skills enter a reusable library. | Executable skill memory and curriculum support transfer. Storing every failed design as a lesson is weaker than storing validated skills with preconditions. [Project](https://voyager.minedojo.org/), [code](https://github.com/MineDojo/Voyager). |
| **D9. [Reflexion](https://arxiv.org/html/2303.11366)**; **NeurIPS 2023**; Northeastern, MIT, Princeton | ALFWorld, HotpotQA, HumanEval. Actor uses task/reflection memory → actions/code; trajectory and feedback → verbal reflection for retry. | Inference-time improvement without weight updates. Better retries on the same case are not evidence of transfer to new tasks. [Code](https://github.com/noahshinn024/reflexion). |
| **D10. [ACE: Agentic Context Engineering](https://arxiv.org/html/2510.04618)**; first 2025, **ICLR 2026**; Stanford, SambaNova, UC Berkeley | Agent/tool and financial reasoning tasks. Generator uses a playbook; reflector reads outcomes → lessons; curator applies structured incremental memory updates. | Avoids replacing rich experience with a repeatedly compressed summary. Useful for scoped construction rules, with physical verification before promotion. [Project](https://ace-agent.github.io/), [code](https://github.com/ace-agent/ace). |
| **D11. [Agentic Plan Caching](https://proceedings.neurips.cc/paper_files/paper/2025/hash/9549f7d06700f0966d5f938f1d11022a-Abstract-Conference.html)**; **NeurIPS 2025**; Stanford | Multiple agent applications. Solved trajectories → reusable plan templates; new task/context → retrieval and lightweight adaptation. | Reduces repeated planning. A possible Jev role is choosing an applicable template; the paper itself does not use Jev. Validate applicability when gap/load/cargo constraints change. |
| **D12. [Automated Design of Agentic Systems / ADAS](https://proceedings.iclr.cc/paper_files/paper/2025/hash/36b7acf6f6010652b3f2a433774a66fe-Abstract-Conference.html)**; **ICLR 2025**; UBC, Vector Institute, Canada CIFAR AI Chair | Math/science/reasoning/coding. Meta-agent reads archive/validation results → new executable agent designs; evaluation determines retention. | Optimizes the agent itself, rather than just repairing its current output. Search and validation cost must be included. [Code](https://github.com/ShengranHu/ADAS). |
| **D13. [AFlow](https://proceedings.iclr.cc/paper_files/paper/2025/hash/5492ecbce4439401798dcd2c90be94cd-Abstract-Conference.html)**; **ICLR 2025**; DeepWisdom, HKUST/GZ, Renmin, Nanjing, Fudan, KAUST, Montréal/Mila | HumanEval, MBPP, MATH, GSM8K, HotpotQA, DROP. LLM and tree search alter executable workflows from execution feedback. | Searches prompts/operators/control flow under evaluation. Strong precedent for workflow improvement; not a cost-free inference trick. [Code in MetaGPT](https://github.com/geekan/MetaGPT). |
| **D14. [Darwin Gödel Machine](https://arxiv.org/html/2505.22954)**; first 2025, **ICLR 2026**; UBC, Vector Institute, Sakana AI, Canada CIFAR AI Chair | SWE-bench and Polyglot coding. Agent reads own code, failure evidence and archive → self-modification; tests select viable descendants. | Open-ended empirical self-improvement. No formal proof of improvement; distinguish validated controller changes from generating better bridges. [Code](https://github.com/jennyzzt/dgm). |
| **D15. [Eureka](https://arxiv.org/abs/2310.12931)**; **ICLR 2024**; NVIDIA, UPenn, Caltech, UT Austin | 29 simulated robot tasks/10 morphologies. GPT-4 reads task/environment and reward-component training statistics → reward code; RL learns policies and returns fitness. | Executable feedback can improve the objective/control system. LLM weights remain frozen, but substantial RL training is required. [Code](https://github.com/eureka-research/Eureka). |
| **D16. [DrEureka](https://arxiv.org/abs/2406.01967)**; **RSS 2024**; UPenn, NVIDIA, UT Austin | Sim-to-real quadruped and manipulation tasks. Task, safety constraints, simulator context and physics priors → reward/domain-randomization programs; RL/robot evaluations supply feedback. | Strong physical feedback and robustness priors matter. Inspiration for robustness tests, not a lightweight hosted GPT/Jev inference method. [Project](https://eureka-research.github.io/dr-eureka/), [code](https://github.com/eureka-research/DrEureka). |

## E. Verified decision interfaces: what an API call actually asks

This table distinguishes **verified code identifiers/options** from semantic descriptions in papers. It is not a drop-in API implementation. Defaults and candidate lists can change with repository revision. Outputs below denote distributions/selected IDs; a Noul produces a probability, not a generated causal explanation.

| System / evidence | Context supplied | Question and available options | Who does the work after the decision? |
|---|---|---|---|
| **JevGPT: inspected source** — [finder](https://github.com/sunyasheng/JevGPT/blob/main/runtime/pi-serini/src/extensions/jev_find_v1.ts) | `docid`, source-line bounds, numbered document lines, current evidence query | `where_i`: Choice over original `L<n>` / `L<n>-<m>` spans; `exists_i`: Noul whether supplied lines address the query | Code returns original passages; GPT integrates them. |
| **JevGPT: inspected source** — [gate](https://github.com/sunyasheng/JevGPT/blob/main/runtime/pi-serini/src/extensions/jev_context_selection_gate_v1.ts) | Current evidence objective, source/window summaries and local inspection progress | `next_action`: `ADVANCE`, dynamic `READ_<window-ID>`, conditionally `YIELD_PARTIAL` after repeated no progress | Code reads a window or ends this local inspection. GPT retains global research completion. |
| **JevAgentHarness: inspected code and Appendix B.4** — [prompts](https://github.com/JevAgentHarness/JevAgentHarness/blob/main/research/src/jevharness/harness/prompts.py) | Task, optional memory/reflection, recent actions/results, current observation | Tool question: “Which tool should the agent call next?” Choice over currently available tool IDs; argument Choice over grounded candidates/enums, with an OTHER fallback when generation is needed. Noul gates for routing, reflection and stopping. | Execute bounded choices above fitted thresholds; otherwise let the LLM reason or supply novel values. |
| **JEV-Star: inspected micro-policy source** — [policy.py](https://github.com/sc2musa/Jev_Star/blob/main/micro/jev_micro/policy.py) | Objective, game loop, allies/enemies, positions, cooldowns, past outcomes and coordinate frame | Per-actor Choice: Stop; moves to legal neighboring positions; attack/heal eligible visible target IDs. Code constructs the legal candidate mask. | Runtime applies selected actions; GPT strategy persists until refreshed. |
| **Jev-LiteMAS: paper/pseudocode only** — [§4](https://arxiv.org/html/2610.21411v2) | Task, artifact, prior substantive expert outputs and eligible expert descriptions | Next expert ID / eligible STOP; artifact screen pass/escalate. Exact request serialization unavailable. | Expert generates work; strong reviewer explains repairs for escalated cases. |
| **Jev-Mem: Appendix B** — [paper](https://arxiv.org/html/2609.23986) | Query/new memory, candidates, entities/times and retrieved evidence as appropriate | Noul checks for causal relation, useful evidence, coverage and value of continued retrieval. Exact wording varies by operation. | Code updates/retrieves memory; GPT synthesizes answers. |
| **JevCoder: Appendix B.5** — [paper](https://arxiv.org/html/2610.19596) | Issue/snippet or recent commands/results | Noul relevance/reproduction/stagnation checks. Successful-check Choice categories: new failure evidence; now passes; same blocker after another approach; repeated operation; other activity; insufficient evidence. | Strong model continues investigation/repair; runtime can submit after observed passing evidence. |
| **Good Judgment, Bad Advice: paper and criteria file** — [criteria](https://github.com/namanvats/decision-model-controllers/blob/main/config/prompts/jev_criteria.yaml) | Current task/budget, last five commands, exit codes/tails, repeat/failure counts, verification and prior decisions | Progress Choice: `continue`, `investigate`, `recover`, `abandon`. Finish Choice: `finish`, `verify`. | Runtime relays advice; Claude acts. Better discrimination need not make advice beneficial. |
| **Jarvis: paper §3.2** — [paper](https://arxiv.org/html/2610.23804) | Transcript/recent turns, profile/tools, versioned live task ledger | Runtime-built `ANSWER`, `MEMORY`, and `CANCEL`, `REFINE`, `STATUS`, `RESUME` bound to existing task/version IDs; further task-creation candidates | Code rejects stale/invalid operations, workers generate results. Not arbitrary Jev-authored task mutations. |
| **Foresight: paper method** — [paper](https://arxiv.org/html/2611.05448) | Driving instruction; then current scene plus explicit predicted action consequences | Command maneuvers: none/stop/change left/change right/let merge; control: feasible subset of Left/Idle/Right/Faster/Slower; unsafe/off-topic Noul and aggression Score | World model predicts motion; deterministic code computes consequences and executes selected control. |
| **Jev-Mobile: paper description** — [paper](https://arxiv.org/html/2609.30186) | Local objective, current UI tree/observation ID, supplied text and recent local actions | Current executable action ID, `DONE`, `BLOCKED`; targets are regenerated after observing the UI | Executor acts or returns to the VLM for replanning. No literal full payload was verified. |

## F. Engineering examples, not research papers

1. **[browser-use/jev-ultrafast](https://github.com/browser-use/jev-ultrafast)** — Browser Use engineering project, 2026; no peer-reviewed venue. A default text-DOM loop supplies goal, element table, field values and history. Jev chooses operation plus compatible target; actions include CLICK, TYPE_TEXT, SELECT, scrolling, WAIT, DONE, BLOCKED. A Mercury-2.5 helper generates exact text when required. This is not screenshot perception by default. Inspect [questions.py](https://github.com/browser-use/jev-ultrafast/blob/main/jev_ultrafast/questions.py), [model.py](https://github.com/browser-use/jev-ultrafast/blob/main/jev_ultrafast/model.py), [agent.py](https://github.com/browser-use/jev-ultrafast/blob/main/jev_ultrafast/agent.py). Useful for multi-question requests and explicit generation handoff.
2. **[TypeSafeAI/jev-harness](https://github.com/TypeSafeAI/jev-harness)** — Community engineering project; its README disclaims affiliation with official TypeSafe. Not the JevAgentHarness paper repository. An LLM proposes a patch; bounded evidence/alignment/change-scope checks produce permission/proposal-only/reject decisions. Synthetic fixture counts are not live task performance. Useful as a contract example only.

## G. Text/images and the current hosted API

Official documentation now lists **Jev 1.14 and 1.13 as accepting text and PNG/JPEG images**; 1.14 additionally supports Box questions. Thus a screenshot-based GPT+Jev experiment is technically possible. This is distinct from whether the cited papers used native images: JevGPT, JEV-Star and the default Jev-Mobile executor largely use textual/structured state. [TypeSafe models](https://docs.typesafe.ai/models).

Image support is marked experimental in the direct provider's image documentation. OpenRouter documents it through its **Decisions API, `/api/alpha/decisions`**, including `typesafe/jev-1.14`, rather than assuming the ordinary chat-completions route. Its image examples use base64 PNG/JPEG data URLs. No native audio/video support is documented for these Jev models. [TypeSafe images](https://docs.typesafe.ai/images), [OpenRouter multimodal decisions](https://openrouter.ai/docs/guides/community/multimodal-decisions).

Multiple screenshots should carry view IDs, camera descriptions and timestamps. They can show visible topology and changes; they do not directly reveal hidden joints, exact mass, stress or causality. Supplied coordinates and authoritative simulation outcomes remain distinct evidence. The API's acceptance of images is not a benchmark of 3D physical reasoning.

## H. What these papers suggest for BuildArena — proposed research, not implemented

### Keep the one-shot global proposal; delegate bounded decisions

GPT produces a complete structured construction program and, when needed, a global diagnosis/repair. Code retains task constraints, geometry, program versions and simulation records. Jev receives a compact current state and selects among explicit alternatives: which evidence to inspect, whether to ask GPT for a repair, which candidate to test, or which validated memory applies. The architecture combines existing ideas; its novelty must come from the physical decision problem and evidence.

### Distinguish three error sources

1. **Missing useful option:** No candidate could fix the actual problem. Inspired by Learning to Formalize; evaluate candidate coverage independently of Jev's selection accuracy.
2. **Wrong selection or stale evidence:** A useful option existed, but the chooser picked poorly or used an old design state. Inspired by JevAgentHarness, Jarvis and What Can't Jev Decide.
3. **Bad intervention policy:** Correct judgments cause unnecessary verification, premature stopping or costly recovery. Inspired by Good Judgment, Bad Advice and When Faster Decisions Do Not Make Better Agents.

### Give Jev consequences when available

Follow Code Owns the Simulation and Foresight: code computes spans, bounding boxes, connectivity and legal edits; physics supplies observed outcomes. Jev evaluates explicit evidence. Avoid asking it to infer unseen load capacity or to choose a reinforcement option with no grounding. A GPT-produced prediction must be labeled as a prediction and tested.

### Make improvement transferable and measurable

Separate **current-design repair**, **memory reuse on a new task**, and **changes to the controller itself**. Reflexion mainly motivates retries, Voyager/ACE motivate validated memory, ADAS/AFlow/DGM motivate system changes. A design passing after five repairs is not evidence of transferable RSI. Freeze held-out task variants; only promote memories/controller changes that improve them under a stated budget. This proposal changes orchestration/memory, not hosted model weights.

### Preserve an honest efficiency comparison

Compare unchanged one-shot GPT, GPT-only adaptive repair, the same candidates with deterministic/rule selection, and GPT+Jev. Count every proposal, decision, failed export, simulator call, retry, memory update and controller-search trial. Report success, parts and task indicator alongside total tokens, money, wall time and simulation count. Cheap Jev calls cannot compensate for extra expensive GPT generations or unnecessary physical tests.

### Use the evidence currently recorded, and admit its gaps

Current Support logs primarily track ballast position/mass; Transport tracks base/wheel/cargo positions; Lift tracks selected blocks and heating state. Together with construction programs, exports, errors and screenshots, these support outcome classification and some diagnoses. They do **not** directly establish every broken joint, collision or causal failure mechanism. A diagnosis can therefore be “insufficient evidence”; a useful decision may be to collect a particular view/check rather than to repair immediately.

## Suggested reading order

1. **Jev-LiteMAS, JevGPT, JevAgentHarness:** closest architectural and API precedents.
2. **JEV-Star, Learning to Formalize, Code Owns the Simulation:** persistent strategy, candidate coverage, explicit consequences.
3. **CADCodeVerify, BlenderGym, CAD-Assistant:** 3D feedback and fair generation/verifier comparisons.
4. **Good Judgment, Bad Advice; When Faster Decisions Do Not Make Better Agents:** failure cases and necessary controls.
5. **Voyager, ACE, Jev-DLC; then ADAS/AFlow/DGM:** progress from validated experience to changes in the agent itself.

No paper in this reviewed set was verified as demonstrating the exact combination of **GPT-6.1 Sol + hosted multimodal Jev + Besiege + held-out transferable self-improvement**. That absence is a search finding, not proof of novelty. The generic pairing, hierarchical control, reflection and memory reuse each have substantial prior art.
