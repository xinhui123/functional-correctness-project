# BesiegeField Windows jumping, lifting and gearing suite

User-authorized scope: GPT-6.1 Sol only; five independent starting designs for
each of Jump L1, Lift L1, Lift L5, Gearing L0 and Gearing L1. One generation and
at most three repair calls per design. Stop immediately after verified success.
No Jev, SFT, RL or cross-design memory is used. Original source commit:
`08af6eb2b3d6dc843e8589046c0052291c13d268`.

This is an independent task adaptation to standalone Windows Besiege 1.90,
not an execution of the authors' Linux inference framework or paper reproduction.
The existing car pilot, BuildArena code and observer remain unchanged.

| Setting | Physics horizon | Timed controls | Recorded success |
|---|---:|---|---|
| Jump L1 | 8.5 s | H down at 6, up at 6.5 s | Original moving scene goal triggers native level win |
| Lift L1 | 8 s | H down at 1, up at 5 s | Original cube goal triggers native level win |
| Lift L5 | 8.5 s | Up down at 1, up at 3.5; H down at 4.5, up at 5.5 s | Both original target-end goals complete native progress/win |
| Gearing L0 | 4 s | Original automatic cog settings | Original pointer trigger wins; fixed board plus exactly two type-38 cogs |
| Gearing L1 | 4 s | Original automatic cog settings | Original scene trigger wins; fixed board plus only type-38/51 cogs |

Native scene events can be weaker than natural-language specifications. Gearing
L1 uses an Anything trigger, so target-cog rotation is reported separately.
Inspect evidence before interpreting wins as complete engineering performance.
The monitor never declares success solely from a height or velocity threshold.

The original complete-construction `single/short` prompt is retained with a
small output contract. All task descriptions and part-library details remain.
Each run freezes rendered prompts, source hashes and original scene hashes.
Gearing boards must be exact immutable prefixes; their original compiler global
placement is preserved when adding cogs. Jump candidates are fitted to the
measured platform surface; this world-height adjustment is logged.

Install the separate monitor using `code/scripts/install_besiegefield_monitor.ps1`,
then restart Besiege and enable BesiegeField Monitor. Lua Scripting remains enabled.
Use an unlocked laptop, LAN Level Editor, stopped physics, Lua hidden, editor
side panel closed, calibrated fullscreen and speed 100%. Do not interact during
physics. The runner restores game focus automatically and reloads the exact
original level before every candidate, resetting goal progress.

```powershell
Set-Location 'C:\Users\dujw\Desktop\functional_correctness_project\research\research'
.\code\scripts\run_besiegefield_suite.ps1 -Stage Plan
$runDir = (Get-Content '.\outputs\besiegefield_suite\latest.json' -Raw | ConvertFrom-Json).run
.\code\scripts\run_besiegefield_suite.ps1 -Stage Check -RunDir $runDir
.\code\scripts\run_besiegefield_suite.ps1 -Stage Smoke -RunDir $runDir
.\code\scripts\run_besiegefield_suite.ps1 -Stage Api-Check -RunDir $runDir
.\code\scripts\run_besiegefield_suite.ps1 -Stage Run -RunDir $runDir
.\code\scripts\run_besiegefield_suite.ps1 -Stage Status -RunDir $runDir
```

Smoke makes no inference requests: five negative fixtures validate scene imports,
control timelines, trajectories and camera outputs, followed by a separate
synthetic positive scene to verify native win detection. Synthetic probe data
never enters the 25-design result table. Run is gated on all these checks.

Every physics run saves part/target positions, rotations, velocities, native goal
events, control logs, six machine views plus one wider task view before and after,
and two during views every two seconds. Repairs receive eight selected views:
front/top/isometric/task overview before and after. Construction-only failures
receive validator errors and previous programs; no fabricated physics evidence.

Full requests, sanitized responses, provider usage, estimates, timing and selected
image hashes are saved per design/revision. New plans use the official OpenAI API
with `gpt-6.1-sol` by default. Store the key under `[openai]` in
`openai.local.config`, or set `OPENAI_API_KEY`. Explicit OpenRouter plans use
`[openrouter]` or `OPENROUTER_API_KEY`.
`Api-Check` uses the plan's provider and makes no inference request.
No automatic HTTP retries. A durable started marker blocks duplicate submission
after an unresolved call. A confirmed OpenAI quota rejection stays in the run
history. After API billing is restored, a new launch records a separate attempt
for the same revision. The runner prints an allowance before each call and
checks the OpenRouter key limit when one is configured. The report uses
OpenRouter's returned cost, or estimates direct OpenAI token cost from usage at
Standard rates excluding cache writes.

Results: `results.md`, `results.json`, `results.csv`, `per_design.csv`, plus the
authoritative `manifest.json`. Success denominators are five per setting and 25
overall; construction failures count as failures, infrastructure interruptions
remain pending. Mean parts uses only compiled final revisions and records its
denominator. Resume the same run after inspecting any interruption; never create
a new paid batch just to recover an existing request.

## Completed run and paper comparison

The [completed run](outputs/besiegefield_suite/sol25_20261119_180638_da3e6/results.md)
used GPT-6.1 Sol via OpenRouter on five starting designs per setting. Repairs
raised the native-win rate from 6/25 (24%) to 14/25 (56%). OpenRouter reported
US$2.17 in API costs.

| Run and model | Jumping | Lifting | Gearing | Overall |
|---|---:|---|---|---:|
| Windows run, GPT-6.1 Sol, initial | L1 0/5 | L1 5/5, L5 1/5 | L0 0/5, L1 0/5 | 6/25 (24%) |
| Windows run, GPT-6.1 Sol, after up to three repairs | L1 4/5 | L1 5/5, L5 5/5 | L0 0/5, L1 0/5 | 14/25 (56%) |
| BesiegeField paper, OpenAI o3 (`o3-2025-04-16`) | Mean 5.88/10, best 10/10 | Mean 5.40/10, best 10/10 | 38/50 placement attempts (76%) | — |

The paper row uses the authors' task-family results and trial budgets. Our
denominators count independent starting designs under the Windows native-win
criterion. The authors report Jumping and Lifting as success counts out of ten
trials. For Gearing they use 50 repeated placements. The paper also evaluated
GPT-5 (`gpt-5-2025-08-07`) on Movement and Throwing. [Zhang et al., arXiv v3,
Tables 4, 8 and 9](https://arxiv.org/html/2510.14980v3)

Gearing accounted for all 27 construction failures across 40 gearing revisions.
Every rejection reported overlapping blocks. The 13 revisions that reached
physics finished without a native win.

The [earlier GPT-only BuildArena campaign](GPT_ONLY_MATRIX.md) and this suite
share a repair budget of one initial generation plus up to three repairs, with
early stopping on success. A design can therefore receive up to four physics
runs if every revision passes construction validation. This suite attaches eight
before-and-after screenshots to repairs after physics. BuildArena attached up to
16, including four selected during-run frames. A construction failure in this
suite consumes a revision and sends validator errors and design history to the
next repair. BesiegeField uses the game's native win event. BuildArena uses
its task-specific scorers.
