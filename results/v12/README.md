# V12. Does the handover stay in the same place?

Question 1, does V11 repeat with new random starts? **YES.** Question 2, the main one, does the handover stay at block 15 when training happens somewhere else? **CAN'T TELL** by the locked rules. The guess was yes at about 60%.

Only early-2 of the four copies trained elsewhere met every rule. Both mlp copies handed over at 15 but weren't usable: the same-decision control flipped up to 5 and 8 prompts, and the bar was fewer than 4. Early-1 passed the usability checks, but its letter edit built up slowly: 17 of 64 at block 15, 26 at blocks 16 to 18, and 62 at 19. It had no handover by the definition. No usable copy handed over at a different block, so it isn't a no either.

Each edit and swap count is flips out of 64. Before editing is correct answers out of 64. The worst control is across the tested blocks. Same copies trained in the original full-attention blocks, mlp copies in all MLPs, and early copies in MLPs of blocks 0 to 11.

| Copy | Where trained | Before editing | Decision 14 / 15 | Letter 14 / 15 | Rule swap 14 / 15 | Worst same-decision | Handover | Usable |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| same-1 | Original blocks | 64 | 61 / 0 | 0 / 48 | 64 / 0 | 0 | 15 | Yes |
| same-2 | Original blocks | 64 | 64 / 0 | 0 / 61 | 64 / 0 | 1 | 15 | Yes |
| mlp-1 | All MLPs | 64 | 64 / 0 | 0 / 56 | 64 / 1 | 5 | 15 | No |
| mlp-2 | All MLPs | 64 | 64 / 0 | 0 / 62 | 64 / 0 | 8 | 15 | No |
| early-1 | Early MLPs | 64 | 44 / 0 | 0 / 17 | 64 / 0 | 0 | None | Yes |
| early-2 | Early MLPs | 64 | 64 / 0 | 0 / 60 | 64 / 0 | 1 | 15 | Yes |

**Seen after the run, not a verdict:** In all six copies the decision edit stopped working after block 14, with 0 flips from block 15 on. The letter edit first did anything at block 15. The rule swap fell from 64 at block 14 to 0 or 1 at block 15. The two early copies changed nothing at or after block 12, so the original model's own blocks do the changeover in those copies. That suggests the place comes from the base model, but it needs its own test with rules written first.

On the 30 prompts whose layout wasn't in training, counts are decision and letter flips at each block:

| Copy | Block 14 decision / letter | Block 15 decision / letter |
| --- | ---: | ---: |
| same-1 | 30 / 0 | 0 / 21 |
| same-2 | 30 / 0 | 0 / 27 |
| mlp-1 | 30 / 0 | 0 / 26 |
| mlp-2 | 30 / 0 | 0 / 29 |
| early-1 | 23 / 0 | 0 / 6 |
| early-2 | 30 / 0 | 0 / 28 |

The limits: two random starts per kind is few. This is one base model, invented prompts and two choices. A yes to the main question wouldn't prove the full-attention layout caused the handover. A no would mean a usable copy trained elsewhere handed over at a different block. The answer letter is still the only readout.

Next, fix the noisy control for the mlp copies and write the question of whether the change starts at 15 down first. Test it on new random starts.

[Locked rules](../../v12/PROTOCOL.md) · [Scores](score.txt) · [Independent recount](recount.txt) · [Check this page](check.py)
