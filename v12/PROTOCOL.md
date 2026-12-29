# V12. Is block 15 the model's choice, or ours?
Written December 29, 2026, after V11 and before any V12 run.

**Why.** V11 found that the last token holds the decision at block 14 and the answer letter at block 15. But the one adapter tested was trained only inside the six full-attention blocks (3, 7, 11, 15, 19, 23), and block 15 is one of them. The handover could sit there only because that's where training was allowed to write. It's also one adapter from one random start.

**Six new copies.** Same base model, training cases, steps and settings as V2. Only these change:
- **same** (starts 1 and 2): trained in the same places as V2, with a new random start and case order.
- **mlp** (starts 1 and 2): trained only in the MLPs (up and down projections) of all 24 blocks. No attention weights change.
- **early** (starts 1 and 2): trained only in the MLPs of blocks 0 to 11. Nothing at or after block 12 changes.

**Test.** V11's test code and prompts, unchanged, on each copy: families 600 to 607, 64 recipients, last token only. The only difference is that it looks at blocks 6 to 23 instead of 12 to 17. None of the copies trained on these families.

**Words used below, for each copy.**
- Usable: right on at least 29 of 32 prompts each way before any edit, a no-op error of at most 0.0002, and quiet controls: the same-decision difference and the random direction each flip fewer than 4 at every decision or letter block.
- A decision block: the decision edit flips at least 16 of 64 and the letter edit fewer than 4.
- A letter block: the letter edit flips at least 48 of 64 and the decision edit fewer than 4.
- Handover at block b: b is the first letter block, block b-1 is a decision block, and no decision block comes after b.

**Question 1. Does V11 repeat with new random starts?** Yes if both "same" copies are usable, hand over at block 15 and pass V11's full gate at block 14. No if a usable one doesn't. Otherwise can't tell.
**Question 2 (main). Does the handover stay at block 15 when training happens somewhere else?** Yes if question 1 is yes and all four "mlp" and "early" copies are usable and hand over at block 15. No if any usable one hands over at a different block. Otherwise can't tell, and each copy is reported.

**Also reported, no bar:** the same counts on the 30 prompts whose layout never appears in training (the other 34 do, once names and wording are removed), the rule swap by block, the stored vector made fresh for each copy, and each copy's scores on V2's competence cases.

**Limits written down now.** Two random starts per kind is few. One base model, invented prompts, two choices. The answer letter is still the only readout. "Yes" to question 2 would mean that training at block 15 wasn't needed to put the handover there. It wouldn't prove that the full-attention layout is the cause. "No" would mean at least one copy trained elsewhere put it somewhere else.
**Reviewed before locking** by another AI agent (Codex), which found that the first draft could accept one copy's result as another's, hide a noisy control, and say yes to question 2 without question 1. All three were fixed before this was locked.
**Guess:** yes to question 1. Yes to question 2, but only about 60% sure.

**Before the real run** each kind does the 12-step training check already in V2's code. If a check fails, nothing else runs. A copy that trains but isn't usable is still reported, and isn't retrained with other settings.
