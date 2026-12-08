# Candidate Jev roles around one-shot BuildArena generation

12 November 2026. Brainstorm only; no implementation, paid inference or physics run.

Keep GPT-6.1 Sol's initial full-design generation. Add bounded decisions at meaningful checkpoints, rather than introducing a conversation for every block. The six mechanisms below are alternatives that can be combined selectively. They are proposed adaptations of the cited papers, not methods already validated on BuildArena.

All example observations, design IDs, candidate edits and memory records are hypothetical. Some fields require future instrumentation or grouping of construction operations and are not present in current logs. JSON is an illustrative request body for `POST https://openrouter.ai/api/alpha/decisions`, with model `typesafe/jev-1.14`. No request was sent. Choice criteria map IDs to descriptions; Noul asks a yes/no condition and returns a probability. [API schema](https://openrouter.ai/docs/api/api-reference/alphadecisions/submit-a-decisions-request), [tutorial](https://openrouter.ai/docs/guides/community/jev-tutorial).

## 1. Route to a specialist only when needed

After the initial design, export, or simulation, Jev chooses the next specialist. Specialists can be different prompts using the same GPT model, sharing the current task contract and versioned design rather than reading an unbounded inter-agent transcript. A clean candidate can proceed without another expert.

**Question:** Which expert can resolve the current obstacle? **GPT work:** Generate a structural revision, fix a construction operation, or investigate controls. **Jev work:** Select a role or ask for missing evidence. [Jev-LiteMAS](https://arxiv.org/html/2610.21411v2) motivates bounded routing with substantive handoff context.

```json
{
  "model": "typesafe/jev-1.14",
  "state": {
    "task": "Support Lv.3: bridge a 20-unit gap and pass the official load test.",
    "design_version": "bridge_A:v1",
    "stage": "after_physics",
    "verified": {
      "export_ok": true,
      "telemetry_valid": true,
      "official_pass": false
    },
    "observations": ["Deck twists laterally before the ballast falls."],
    "unknowns": ["No joint-break events were recorded."]
  },
  "questions": {
    "next_expert": {
      "type": "choice",
      "instructions": "Which specialist is best supported by the evidence? Select NEED_EVIDENCE when the cause cannot yet be distinguished.",
      "criteria": {
        "STRUCTURE": "GPT examines geometry and load paths.",
        "CONSTRUCTION": "GPT examines invalid operations or assembly/export defects.",
        "CONTROLS": "GPT examines actuation keys and control configuration.",
        "NO_EXPERT": "Proceed without a generative review.",
        "NEED_EVIDENCE": "Collect a discriminating observation first."
      }
    }
  }
}
```

The invoked expert must receive the relevant construction program, task constraints and evidence, not just Jev's role ID. The compact example is sufficient to illustrate routing, not to repair geometry. This solution can add unnecessary calls if applied at every stage; use exceptions rather than mandatory round-robin agents.

## 2. Choose repair, redesign, further diagnosis or abandonment

After a valid, failed physics test, Jev chooses a next action from the options still permitted by the runtime. Official scorer results determine success; invalid telemetry routes to infrastructure recovery before this decision. Hard request/repair/spend limits are enforced in code, not negotiated by Jev.

**Question:** What is the best justified use of remaining resources? **GPT work:** Repair or generate a replacement if selected. **Jev work:** Triage evidence, repair history and remaining feasible actions. [JevCoder](https://arxiv.org/html/2610.19596) motivates observed progress checks; [Good Judgment, Bad Advice](https://arxiv.org/html/2610.24649) cautions against unproductive intervention.

```json
{
  "model": "typesafe/jev-1.14",
  "state": {
    "task": "Support Lv.3",
    "design_version": "bridge_A:v2",
    "telemetry_valid": true,
    "official_pass": false,
    "history": [
      "v1: lateral twisting and failure.",
      "v2: wider bearings reduced twisting, but the centre deck still falls."
    ],
    "available_resources": {"repairs_left": 1, "physics_tests_left": 2},
    "open_hypotheses": ["Centre-deck load path remains inadequate."],
    "unknowns": ["Joint failure versus excessive flexure is unresolved."]
  },
  "questions": {
    "next_action": {
      "type": "choice",
      "instructions": "Choose a justified next action. Failure alone does not prove irreparability; do not infer unobserved physics.",
      "criteria": {
        "REPAIR": "A bounded, evidence-grounded correction is worth attempting.",
        "REDESIGN": "The observed failure suggests changing the global concept.",
        "DIAGNOSE": "A missing observation could change the intervention.",
        "ABANDON_DESIGN": "Available interventions lack sufficient justification."
      }
    }
  }
}
```

Abandon means record this attempt as failed. It must not remove the design from the benchmark denominator. A redesign is another paid proposal and must be counted. Improvements and plateaus in this example are observations, not calibrated probabilities that a future repair succeeds.

## 3. Select a concrete component-and-edit candidate

GPT proposes two or three bounded repair candidates in one response, or code instantiates validated repair templates. Each candidate names a component/group, a change and constraints. Jev selects the next candidate to try. If none is supported, it can request a new proposal or more evidence.

**Question:** Which concrete repair should be attempted? **GPT work:** Create new alternatives and, when necessary, turn the selected specification into an executable patch. **Jev work:** Select an ID; it does not write arbitrary coordinates or JSON programs. [Learning to Formalize](https://arxiv.org/html/2610.36595) motivates candidate quality; [Code Owns the Simulation](https://arxiv.org/html/2610.01834v3) motivates explicit consequences.

```json
{
  "model": "typesafe/jev-1.14",
  "state": {
    "task": "Transport Lv.3: move cargo and return; no rigid cargo attachment.",
    "design_version": "carrier_B:v1",
    "observed": "Cargo moves off the rear edge during reversal; the vehicle remains upright.",
    "candidates": {
      "P1": {
        "target": "cargo_bay",
        "edit": "Add front and rear passive end-stops; keep cargo unattached.",
        "validation": "Geometry/export checks passed; physics untested."
      },
      "P2": {
        "target": "wheel_drives",
        "edit": "Increase drive power without changing cargo containment.",
        "validation": "Geometry/export checks passed; physics untested."
      }
    }
  },
  "questions": {
    "repair_candidate": {
      "type": "choice",
      "instructions": "Choose the candidate most directly addressing the observed failure while respecting the task. Do not treat static validation as physics success.",
      "criteria": {
        "P1": "Test the cargo-bay containment modification.",
        "P2": "Test the drive-power modification.",
        "NEW_PROPOSAL": "Neither candidate addresses the failure adequately.",
        "MORE_EVIDENCE": "The observed failure is insufficient to select a repair."
      }
    }
  }
}
```

The candidate schema is an intermediate proposal, not BuildArena's native operation format. A future executor must map group IDs to actual parts, generate the patch, reject overlaps/invalid joins, and test physics. Extra proposal generation is not free; only use multiple candidates when selection could save more expensive attempts. A deterministic, obvious repair can bypass Jev.

## 4. Choose the next diagnostic observation

Instead of guessing how to repair a failure, Jev selects the available observation most likely to distinguish the competing explanations. This might be an orthogonal render, a few trajectory frames, or relevant existing control/heating logs. The tools must genuinely exist before their IDs are offered.

**Question:** What should we inspect next? **GPT work:** Interpret the collected evidence and produce a global diagnosis if needed. **Jev work:** Select an evidence-gathering action. This adapts [JevGPT](https://arxiv.org/html/2610.18272v2)'s objective-directed evidence inspection to physical diagnosis.

```json
{
  "model": "typesafe/jev-1.14",
  "state": [
    "Task: Lift Lv.2. Rocket pitches sideways soon after launch. Telemetry is valid, but the cause is unknown.",
    "Competing hypotheses: hidden left/right geometry asymmetry; incorrect propulsion actuation. The current view is a pre-launch side view of rocket_C:v1.",
    {"type": "image_url", "image_url": {"url": "data:image/png;base64,<SIDE_VIEW_PNG_BASE64>"}},
    "Available tools: render a front view; inspect saved heating/control records; retrieve a side-view flight frame sequence. These tools are proposed capabilities."
  ],
  "questions": {
    "next_observation": {
      "type": "choice",
      "instructions": "Choose the observation most likely to distinguish the stated hypotheses. Do not diagnose mass, thrust or broken joints from appearance alone.",
      "criteria": {
        "FRONT_RENDER": "Inspect left/right layout hidden in the side view.",
        "ACTUATION_RECORDS": "Inspect recorded heating state and mapped controls.",
        "FLIGHT_FRAMES": "Inspect the order of visible motion or separation.",
        "GPT_REVIEW": "The listed observations are inadequate; request broader reasoning."
      }
    }
  }
}
```

Replace the image placeholder with actual PNG bytes encoded as base64; the shown body is not runnable unchanged. Image parts and string context follow [OpenRouter's documented format](https://openrouter.ai/docs/guides/community/multimodal-decisions). The same approach works without images using text summaries. Extra observations have time/cost, and may still fail to resolve a cause.

## 5. Screen task-specific semantic adequacy before physics

After deterministic checks, Jev screens whether the overall artifact visibly addresses a semantic requirement. For uncertain cases, GPT reviews it; ordinary cases proceed to physics. Code should handle exact dimensions, valid keys, part counts and known constraint violations directly.

**Question:** Does this artifact need a focused review before simulation? **GPT work:** Review and repair only flagged or ambiguous cases. **Jev work:** Screen a grounded requirement against design evidence. This adapts [Jev-LiteMAS](https://arxiv.org/html/2610.21411v2)'s review gate and [CADCodeVerify](https://arxiv.org/html/2410.05340)'s requirement-driven visual verification.

```json
{
  "model": "typesafe/jev-1.14",
  "state": {
    "task": "Transport Lv.2: carry cargo without rigid attachment.",
    "design_version": "carrier_D:v1",
    "static_checks": "Export valid; specified cargo fits the deck bounding box; no explicit cargo attachment operation.",
    "artifact_description": "An open rear deck has small side rails. No end-stop or other longitudinal containment is described.",
    "design_rationale": "The rails prevent the cargo leaving the deck during acceleration and braking.",
    "unknowns": "Cargo retention has not been physically tested."
  },
  "questions": {
    "needs_review": {
      "type": "noul",
      "instructions": "Is there a material mismatch between the claimed cargo-retention mechanism and the described artifact that warrants focused review before physics?",
      "criteria": {
        "true": "A stated mechanism omits a relevant direction or contradicts the artifact.",
        "false": "No such mismatch is evident; physical performance remains unverified."
      }
    }
  }
}
```

This returns a screening probability, not a physics verdict. The example is deliberately a possible concern, not proof that open-ended containment fails; friction and controls may matter. Initially log the screen while still testing every candidate to measure false positives. If evaluation later allows compute allocation, report filtered attempts explicitly; do not silently exclude them or change frozen baseline scores.

## 6. Select applicable validated experience for the next design

Retrieve a small set of past cases with cheap filters, then let Jev select the most relevant case or NONE. Feed the chosen compact record into GPT's next complete-design prompt. Each record should retain task conditions, a concrete edit, before/after outcomes and limitations rather than an unsupported universal rule.

**Question:** Which validated experience applies here? **GPT work:** Generate a new complete design conditioned on selected knowledge. **Jev work:** Check relevance and scope. [Jev-Mem](https://arxiv.org/html/2609.23986) motivates memory selection; [Voyager](https://voyager.minedojo.org/) and [ACE](https://ace-agent.github.io/) motivate reusable experience. No hosted model weights change.

```json
{
  "model": "typesafe/jev-1.14",
  "state": {
    "new_task": "Transport Lv.3, including reversal with unattached cargo.",
    "retrieved_cases": {
      "M1": "Side rails reduced lateral cargo loss. Tested during forward turning only; reversal not evaluated.",
      "M2": "Front and rear passive end-stops retained cargo during reversal in two tested Transport Lv.3 variants. Different dimensions still require verification.",
      "M3": "A wider wheelbase reduced vehicle roll; no cargo-sliding intervention was tested."
    },
    "retrieval_note": "All records refer to valid before/after tests, but their scope differs."
  },
  "questions": {
    "memory_to_apply": {
      "type": "choice",
      "instructions": "Select the case most relevant to the new task, respecting its tested scope. It is guidance, not a guarantee of success.",
      "criteria": {
        "M1": "Use the lateral containment case.",
        "M2": "Use the reversal/end-stop case.",
        "M3": "Use the rollover case.",
        "NONE": "No retrieved case is sufficiently applicable."
      }
    }
  }
}
```

The records above are hypothetical examples, not claims about the existing runs. Selection does not validate a new lesson: an independent validation/promotion policy must retain failed trials and counterexamples. Repeatedly using a successful case is memory-based adaptation; demonstrating recursive self-improvement additionally requires showing that the improvement mechanism itself gets better on held-out tasks.

## Recommended combinations and evaluation

| Candidate combination | Benefit to investigate | Main risk |
|---|---|---|
| **2 + 3: post-test triage and bounded repair selection** | Most direct starting point: turn a failed one-shot candidate into a targeted repair, without rebuilding the original fine-grained conversation. | Poor candidates or unreliable diagnoses cause wasted tests. |
| **4 + 2 + 3: evidence-driven repair** | Spend observation effort only when it could change the repair decision. | Extra tooling/observations can cost more than they save. |
| **6 + 2 + 3: transfer from validated cases** | Improve new task attempts using previous results. | Memorization, invalid transfer and leakage into held-out evaluation. |
| **1: specialist routing** | Invoke different GPT roles for qualitatively different problems. | Added agents recreate the overhead the one-shot baseline avoided. |
| **5: pre-test screening** | Avoid expensive obvious semantic failures after calibration. | False rejections hide viable designs and bias benchmark reporting. |

Suggested future loop: **GPT one-shot design → deterministic validation → physics → Jev next-action choice → bounded GPT/template repair → physics → validated experience for later tasks**. Add diagnostic observations or specialists only when needed. Jev never overrides the official scorer. Hard caps and available actions are runtime responsibilities; low-confidence/ambiguous choices fall back to diagnosis or GPT, with thresholds calibrated on separate development cases. Questions sharing state can be grouped only if independent; a selected expert cannot generate an answer that another question in the same request then consumes.

Compare unchanged one-shot, GPT-only repair, rule-based selection over the same candidates, and Jev selection over those candidates. Match proposal/physics budgets and count generation, decisions, observations, failed exports, retries, memory work and total wall time. If multiple GPT repair candidates are generated, include that cost in every relevant comparator. Within-task repaired success and held-out transfer must be reported separately. No benefit is claimed before these comparisons.
