# V11. One token holds the decision, then the letter

**Added after a later test:** read "holds" as "is where an edit can change it." [The next test but two](../v14/README.md) took that direction out, and the model still got nearly every answer right. So the edit works there, but the model doesn't need that direction to answer correctly.

In this small trained model, the last token of the prompt holds the decision to do it here or send it up at block 14. One block later, the same token holds the answer letter instead. All three questions written first came out yes, as guessed.

Each cell is flips out of 64 prompts. The decision edit uses a difference between prompts with opposite decisions and pushes the letter the wrong way, so it can only flip the answer where the token holds the decision. The letter edit uses the same decision with the other answer rule. The controls use a same-decision difference, a random direction, and no change. The rule swap replaces the running states at the answer-rule tokens with those from the other rule for the same decision.

| Block | Decision edit | Letter edit | Same decision | Random | No-op | Rule swap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 25 | 0 | 0 | 0 | 0 | 64 |
| 13 | 63 | 0 | 0 | 0 | 0 | 64 |
| 14 | 61 | 0 | 0 | 0 | 0 | 64 |
| 15 | 0 | 53 | 0 | 0 | 0 | 0 |
| 16 | 0 | 64 | 0 | 0 | 0 | 0 |
| 17 | 0 | 64 | 0 | 0 | 0 | 0 |

- Q1, block 14: yes. The decision edit flipped 61, above the bar of 16, and the letter edit flipped 0, below the bar of 4. The other parts of the written gate passed too.
- Q2, block 15: yes. The letter edit flipped 53, above the bar of 48, and the decision edit flipped 0, below the bar of 4.
- Q3: yes. One stored vector, the average local-to-escalate difference from V9's map families, was added to fresh prompts. It flipped 63 the right way, above the bar of 48, and 0 the wrong way, below the bar of 4.

The rule swap flipped 64 of 64 through block 14 and 0 from block 15 on. At each tested block, it replaced the running states at the answer-rule token positions with those from the same prompt pair and decision under the other rule. That fits the letter being fixed at block 15, a full-attention block.

A reviewer asked whether the model leans on an irrelevant flag. On 64 prompts where only the needed flag differs and 64 where only an irrelevant one differs, the model was right on all. The stored vector flipped 63 of 64 on each.

“Fresh” means new names and new wording, not always a new puzzle. A later review found that, with names and wording removed, 34 of the 64 prompts share a layout with a training prompt. On the other 30, the decision edit still flipped 29 at block 14 and the letter edit flipped 23 at block 15. [Overlap count](overlap.txt)

The limits: one 0.8B model with one trained adapter, invented prompts, 8 families, two choices, and one run on one graphics chip. Apart from the rule swap, the edits touch one token's running state. None of them touch the attention cache or recurrent state. The answer letter is the only readout, so there's no second, independent way to read the decision. Donors come from the same family as the recipient, except the stored vector. This says nothing about real routing being better. AI agents ran it and reviewed it.

“Choose first, bind to a letter later” was already shown in ordinary transformers: [2407.15018](https://arxiv.org/abs/2407.15018), [2504.13151](https://arxiv.org/abs/2504.13151), and [2601.03914](https://arxiv.org/abs/2601.03914). What's added here is where it happens in one small model with mixed attention.

[Written rules and guess](../../v11/PROTOCOL.md) · [Code that ran](../../v11/single.py) · [Results](v11.json) · [Recount](recount.txt) · [Check this page](check.py)
