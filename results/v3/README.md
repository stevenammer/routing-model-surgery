# V3 position and answer-mapping results

The final-token transplant flipped **96/96** decisions toward the donor and **met** the locked causal gate. The crossed-donor result was **letter-leaning**. This was an offline FP32 replication on an Intel N100 using the same frozen checkpoint and 12 synthetic families.

| Block 17 position | Matched flips | Route-only flips | Letter-only flips | Edge over controls | Route minus letter | Gate |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Changed flag | 0/96 | 0/96 | 0/96 | -0.0145 logits | -0.0093 logits | Missed |
| Delimiter | 0/96 | 0/96 | 0/96 | -0.0073 logits | -0.0013 logits | Missed |
| Final prompt token | 96/96 | 0/96 | 96/96 | +18.8085 logits | -15.4281 logits | Met |

Clean accuracy was 48/48 for local and 48/48 for escalate. The irrelevant flag flipped 0/96. Maximum no-op error was 0 logits and maximum full-donor error was 0. At the primary position, 12/12 families had a positive mean edge over the strongest control.

These are paired interventions on a synthetic routing task. The crossed arms change the wording that maps routes to letters. The results concern one layer and set of positions in one adapted model. They do not establish a production routing improvement, a permanent weight edit, or a context-independent representation.

The Lean kernel checked the exact encoded case coverage, control thresholds, flip counts, sums and verdicts. The Python verifier also recalculated the summary from all rows. Neither check establishes how a physical run generated those rows.

Raw receipt SHA-256 `af2a7ef529e3c2d2dd075e88739f2ecba9135648b49885e3d5cb3a59008a2c6a`.

[Raw CPU receipt](position-cpu-receipt.json) · [Independent summary](position-cpu-summary.json) · [Lean certificate](PositionCPU.lean) · [Lean output](position-cpu-lean.txt) · [Reproduction](../../v3/REPRODUCE.md)

## Independent Kaggle GPU replication

On a Tesla T4, the same 96 fixtures gave 96 final-token matched flips, 0 route-only flips and 96 letter-only flips. The changed-flag and delimiter sites each gave zero matched flips. Clean accuracy was 96/96, irrelevant flags changed 0 decisions, and both identity checks recorded zero error. The final site cleared the locked gate with a mean edge of 18.64 logits and the crossed contrast favored the answer letter by 15.43 logits. The GPU result agrees on all registered site verdicts with the CPU result.

[Raw Kaggle receipt](position-kaggle-receipt.json) · [Independent summary](position-kaggle-summary.json) · [Lean certificate](PositionKaggle.lean) · [Lean output](position-kaggle-lean.txt)

Receipt SHA-256 `c77bb3b147762730d8eb266ce04972942aff900d161b4cc5cb4ef5e6f337ff50`. [V4 tests an earlier position before the letter assignment](../../v4/README.md).

## Separate CPU canary

The locked experiment tests 96 cases from 12 new synthetic families at block 17. The private free-GPU run was queued at this checkpoint. The CPU canary uses the same model revision, qualified adapter, FP32 and block 17 on one separate synthetic pair, scored under both A/B mappings and both patch directions. Its observations do not enter the locked test.

| Position | Matched donor | Route-only donor | Letter-only donor |
| --- | ---: | ---: | ---: |
| Changed flag | 0/4 | 0/4 | 0/4 |
| Delimiter | 0/4 | 0/4 | 0/4 |
| Final prompt token | 4/4 | 0/4 | 4/4 |

All four clean responses were correct and both forward-pass controls matched exactly. The table counts strict toward-donor flips. The canary has one synthetic pair and lacks the locked experiment's sham and random controls. It establishes that the intervention can flip those responses and gives the larger test an interpretation to check. It does not establish a routing mechanism or a persistent change to model weights.

[CPU canary margins](cpu-canary.json) · [Locked design](../../v3/LOCK.md)
