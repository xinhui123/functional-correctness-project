# Transport Level 2 versus Level 3

Read-only audit of the completed Sol campaign on 16 November 2026. No generation, scoring changes or physical tests.

## Level 2 outcomes

All five initial programs exported and were physically evaluated. Each trajectory consumed three GPT repairs. No evaluated revision exceeded the original displacement threshold of 10.

| Design | Cargo displacement in revisions 0 / 1 / 2 / 3 | Final outcome |
|---|---|---|
| 1 | 0.117 / 0.421 / 0.439 / 0.122 | Physically evaluated, fail |
| 2 | 0.861 / 0.814 / 0.813 / 3.194 | Physically evaluated, fail |
| 3 | 1.759 / 0.463 / 0.462 / not built | Construction fails at first attachment |
| 4 | 0.715 / 1.136 / 0.958 / not built | Construction fails at first attachment |
| 5 | 0.800 / 0.609 / 0.494 / 1.690 | Physically evaluated, fail |

Final construction failures 3 and 4 use start rotations of 44.9 and 44 degrees respectively, then try compass alias east as if it meant a local or nearest face. The current adapter resolves global compass aliases only when the surface normal matches within dot product >0.999999. Neither diagonal base has a globally east-pointing face. Both operations.jsonl files contain only the accepted start, and error.txt reports: Block 1: east does not resolve to exactly one face. This is a generated-program/tool-coordinate mismatch, not a physical failure. Earlier revisions were valid but had never passed, so retaining them would not change the observed zero-pass rate.

The three evaluated final candidates all remain below threshold. Design 1's maximum displacement occurs at t=1.04, before its first command at t=3, so most of its reported motion is settling rather than useful drive. Design 2 reaches 3.194 at t=7.12 and Design 5 reaches 1.690 at t=6.04. These two show some later motion but insufficient delivery.

Model repair notes repeatedly propose wheel-action polarity, front/rear mounting orientation, low ground clearance, wheel shifts weakening mounting, and loaded drive timing. These are hypotheses. Several revisions exchange control signs or raise decks without improving movement. No wheel angular velocity, contact manifold, traction force or isolated forward/reverse calibration was logged, so the existing evidence cannot uniquely identify motor, mounting or grounding causality.

## Why Level 3 can appear better

Prompt fairness audit: all ten actual initial request bodies match their respective saved combined prompts. The Level 2/3 prompts differ only in the setting label and original task goal sentence: cargo dimensions/orientation and the return requirement. Shared engineering/controller/API instructions are otherwise identical. Both use Sol, three repairs, 32,768 completion tokens, up to sixteen repair images, the same image-selection policy and no abandonment. See transport_prompt_comparison.diff. These checks establish identical configured assistance/budgets, not identical generated designs or proof that all wording effects are absent.

Both levels load mass 50. Level 3 changes the cargo footprint from the default 2.5 x 2.5 x 1.5 to 4 x 8 x 1.5. Larger cargo does not mean heavier cargo in this experiment. Its carrier programs also differ, so this is not the same vehicle with one extra constraint. Five independent starts per condition give a noisy comparison; the current loop shares no cross-design repair memory.

All five designs within each level receive the same fixed cargo dimensions. GPT creates the carrier, while the original simulator inserts the cargo and explicitly overrides its scale only for hard. Cargo size is an original benchmark definition, not a choice made by the model or a change introduced for this campaign.

The original transport scorer passes medium/hard if the cargo's maximum horizontal distance from the origin exceeds 10 and its initial-height check passes. It does not enforce target (10,10), successful return to (0,0), cargo retention or the one_piece flag. Thus the extra Level 3 return requirement is absent from its pass test.

Clarification: Level 2 does not enforce target arrival either. The evaluation method is identical for these two levels; the mismatch is between each natural-language task and their shared weak pass criterion. The earlier emphasis on missing Level 3 return verification should not imply Level 2 has a stricter target-arrival test. The code establishes this mismatch but does not explain the authors' rationale for choosing that criterion.

| Passing Level 3 design | Max displacement | Final horizontal position | Closest logged distance to target (10,10) |
|---|---|---|---|
| 1 | 17.720 | (-0.25, 4.05) | 9.961 |
| 3 | 11.076 | (-6.87, 8.67) | 12.984 |
| 5 | 13.280 | (0.01, 6.80) | 10.490 |

These are valid passes under the original implemented metric, not evidence of accurate delivery and return. Raw rows are 25 Hz and rounded by the logger. Distances above use raw horizontal coordinates corresponding to scorer x/y after clean_simulation_data relabels raw columns time,id,x,z,y. No new success tolerance is imposed.

## Qualification of the wheel-consistency flag

All three Level 3 passes have one_piece=false, but this alone cannot show breakup. The original _analyze_wheel_consistency computes standard deviation across different wheel-pair distances within each frame, rather than changes of each pair over time. An intact rectangular wheel layout naturally has different side and diagonal lengths.

At the very first logged frame (t=0.04), before controls start, the pair-distance standard deviations are 1.986, 2.788 and 1.163 for the three passing Level 3 candidates. All already exceed its threshold of 1. For design 1, the six distances are approximately 9, 6, 10.82, 10.82, 6, 9. Their unequal sizes explain the flag without requiring any broken joint. Larger layouts can be penalised by this diagnostic. The flag is not used in the official pass decision, so this diagnostic flaw does not itself change 0/5 versus 3/5.

## Next diagnostic experiment

Use one axis-aligned, valid four-wheel carrier. Verify unloaded straight rolling, then load mass 50. Change one variable at a time: per-wheel action direction, ground clearance, drive duration or mounting geometry. Record wheel angular velocity/heading and cargo-versus-chassis motion where feasible. Compare cargo footprints on the same carrier under the same controls. Keep best valid revisions for inspection and report engineering route completion separately from the unchanged original benchmark score. These are recommendations only.

## Sources

- Current campaign: outputs/buildarena_observer/gpt_matrix/sol_20261116_115402_365d/campaign.json.
- Level 2 children: settings/transport_medium_sol_20261116_115403_ccd4/design_01 through design_05, their manifest.json, revisions/r00 through r03/design.json, operations.jsonl, error.txt and linked simulation CSVs.
- Level 3 children: settings/transport_hard_sol_20261116_115403_ca0c/design_01 through design_05, their final manifest analyses, controls and simulation CSVs.
- Original scorer: baseline/BuildArena/analyze/sim_transport.py, especially _determine_tracking_target, pass decision and _analyze_wheel_consistency.
- Coordinate conversion: baseline/BuildArena/analyze/sim_common.py clean_simulation_data.
- Original cargo injection: baseline/BuildArena/simulation/simulation_transport.py; ballast size/default mass: blocks/configs/ballast_.yaml and spatial/build.py.
- Adapter face contract: code/scripts/buildarena_one_shot.py resolve_face.
