# V13. Does the answer letter first show up at block 15?

**Added after a later test:** the first block where an edit works isn't always where the model works something out. On [a model with a known answer](../answer-key/README.md), the same kind of cut pointed too early.

**CAN'T TELL** by the locked rules. The guess was yes, at about 65%.

Twelve new copies, and all twelve passed every quality check. In ten of them, editing the last token for the answer letter first works at block 15. In the other two it doesn't:

- **early-11** starts at 19, on both prompt sets. On set A it had 13 flips at block 15 and 11 at block 16. The rule needs 12 in both, so it missed by one flip. On set B it had 5 and 3, which isn't close.
- **mlp-12** starts at 16 on set A and at 19 on set B, so it didn't repeat itself.

A yes needed no usable copy to start anywhere else. A no needed two that did, each repeating its own block. There was one. So it's neither.

**Where it takes over is later.** The table's onset is the first block with at least 12 flips of 64. My rules also said to report the first with at least 48, and the first version of this page left that out. By that bar only 6 of 12 copies are at block 15. Two are at 16, two at 19 and two at 22. (Instinct, the AI that recounts these, caught it.)

**In plain words:** the first effect is usually at block 15, not always. It takes over there (48 of 64) only half the time. In some copies the letter builds up slowly instead of arriving at once, and "the first block where it works" then depends on the prompts and on where you set the bar.

| Copy | Set | Letter flips at 14 / 15 / 16 / 17 / 18 / 19 / 22 | Decision flips at 12 / 13 / 14 / 15 | Letter onset |
| --- | --- | --- | --- | ---: |
| same-11 | A | 0 / 41 / 59 / 58 / 60 / 64 / 64 | 28 / 57 / 58 / 0 | 15 |
| same-11 | B | 0 / 44 / 61 / 63 / 64 / 64 / 64 | 29 / 57 / 57 / 0 | 15 |
| early-11 | A | 0 / 13 / 11 / 11 / 10 / 30 / 64 | 0 / 11 / 16 / 0 | 19 |
| early-11 | B | 0 / 5 / 3 / 5 / 4 / 22 / 64 | 1 / 10 / 15 / 0 | 19 |
| mlp-11 | A | 0 / 33 / 56 / 60 / 61 / 64 / 64 | 3 / 39 / 36 / 0 | 15 |
| mlp-11 | B | 0 / 26 / 49 / 53 / 55 / 64 / 64 | 0 / 35 / 32 / 0 | 15 |
| same-12 | A | 0 / 62 / 62 / 62 / 62 / 62 / 64 | 33 / 57 / 63 / 0 | 15 |
| early-12 | A | 0 / 34 / 38 / 38 / 38 / 64 / 64 | 16 / 38 / 37 / 0 | 15 |
| mlp-12 | A | 0 / 2 / 13 / 14 / 16 / 37 / 64 | 2 / 25 / 20 / 0 | 16 |
| mlp-12 | B | 0 / 1 / 3 / 4 / 5 / 27 / 64 | 1 / 17 / 9 / 0 | 19 |
| same-13 | A | 0 / 31 / 41 / 41 / 43 / 63 / 64 | 16 / 56 / 60 / 0 | 15 |
| early-13 | A | 0 / 64 / 64 / 64 / 64 / 64 / 64 | 34 / 64 / 64 / 0 | 15 |
| mlp-13 | A | 0 / 62 / 62 / 62 / 63 / 64 / 64 | 26 / 41 / 64 / 0 | 15 |
| same-14 | A | 0 / 62 / 64 / 64 / 64 / 64 / 64 | 32 / 64 / 64 / 0 | 15 |
| early-14 | A | 0 / 57 / 59 / 59 / 60 / 64 / 64 | 30 / 64 / 64 / 0 | 15 |
| mlp-14 | A | 0 / 50 / 53 / 56 / 57 / 63 / 64 | 28 / 63 / 64 / 0 | 15 |

Counts are flips out of 64: right before the edit, wrong after. Every copy got all 64 right before any edit. *Same* copies are trained in the original full-attention blocks, *mlp* copies in the MLPs of all 24 blocks, *early* copies in the MLPs of blocks 0 to 11. Set A decides. Set B was only run for the first copy of each kind and for copies that didn't start at 15, as the rules say.

**The controls:** the new matched control and the random direction flipped nothing, in any copy, at any block. The old "same-decision" control reached 8 in mlp-13, under its limit of 12. That limit was loosened before the run, and under V12's limit of 4 that copy and early-12, which reached 4, wouldn't have counted.

**Seen after the run, not a verdict:** in all twelve copies the letter edit did nothing before block 15 (0 flips), and the decision edit did nothing from block 15 on (0 flips). V12's six copies showed the same thing. So the hard edge may be where the decision stops being editable, not where the letter starts. V13 didn't set a rule for that, so it doesn't count as tested.

**Limits:** four random starts, shared by the three kinds. One small base model (Qwen3.5-0.8B), invented prompts, two choices, and the answer letter is the only readout. The timing check stopped the first attempt, and the time cap was raised before any test prompt was run ([dated note in the rules](../../v13/PROTOCOL.md)). The trained copies themselves were wiped with the free machine. Their hashes are in each `identity.json`.

**Check it:** `python3 results/v13/recount.py` counts straight from the saved rows. `python3 results/v13/score_here.py` runs the locked scorer without the trained copies. The full scorer ran on the machine that had them, and its output is in [score.txt](score.txt) (the last 9,000 characters). All three agree.

[Locked rules](../../v13/PROTOCOL.md) · [Recount](recount.txt) · [V12](../v12/README.md)
