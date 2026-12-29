# V9. Where does the routing decision move?

December 29, 2026: [V11](../v11/README.md) has now tested the one-token reading on fresh families.

In this model, the map suggests the routing decision moves from the flag words to the final token before it becomes an answer letter. This doesn't establish that the decision lives in a single token across new prompts.

The question: after the model reads the facts, where is the decision to do the work here or send it up, before it becomes A or B? Editing the flag words flips the decision through block 8, partly at block 11, and not at block 12. At blocks 13 and 14, an edit at the final token mostly flips the route even when the donor uses the opposite letter rule. From block 15, that same token behaves like the answer letter: the same-rule edit flips 64 of 64, while the route edit flips none. Block 15 is a full-attention block. Blocks 3, 7, 11, 15, 19 and 23 use full attention; the others use linear attention.

On 8 new families, the picked spot was everything after the flags at block 14. The route edit flipped 64 of 64; random and same-decision controls flipped 0 and 0. The gate passed. One stored vector from the map families flipped 64 of 64 the right way and 0 the wrong way.

The confirmed spot is wide. The map looked at 144 spots. The final-token reading comes from the map only. It's a lead until V11 reports: that follow-up uses fresh families and the final token alone, with its [rules already locked](../../v11/PROTOCOL.md). My guess beforehand was the final token around blocks 11 to 14; the written picker chose the wider span.

Each cell is flips out of 64 map cases. A route edit uses a donor with the opposite answer rule to distinguish a route from a letter. A same-rule edit can flip either one.

| Block | Flag words, route | Final token, route | Everything after flags, route | Final token, same rule |
| --- | ---: | ---: | ---: | ---: |
| 5 | 64 | 0 | 0 | 0 |
| 8 | 64 | 0 | 0 | 0 |
| 11 | 23 | 0 | 14 | 0 |
| 12 | 0 | 32 | 55 | 32 |
| 13 | 0 | 60 | 64 | 60 |
| 14 | 0 | 59 | 64 | 62 |
| 15 | 0 | 0 | 0 | 64 |
| 17 | 0 | 0 | 0 | 64 |
| 23 | 0 | 0 | 0 | 64 |

This idea isn't new in general. Earlier work found decisions before their expression as letters in ordinary transformers: [2407.15018](https://arxiv.org/abs/2407.15018), [2504.13151](https://arxiv.org/abs/2504.13151), and [2601.03914](https://arxiv.org/abs/2601.03914). A choice that forms at one place and turns into a letter at a later one is their finding, not mine. A literature search by another AI agent found no paper doing this in a mixed-attention model like Qwen3.5. That isn't proof none exists. The closest it found is a [preprint](https://www.researchsquare.com/article/rs-11201314/latest.pdf) that patched a compressed Qwen3.5-0.8B on ten questions and found a late switch at layer 22. It didn't separate the choice from the letter.

The limits are substantial: one small model, one trained adapter, invented prompts and two choices. The edits touch the residual stream, not the attention cache or recurrent state. Donors come from the same family except for the stored vector. In these prompts, the needed flag and an irrelevant flag change together, so a shortcut remains possible. These results don't establish performance on real routing tasks.

[Written protocol](../../v9/PROTOCOL.md) · [Receipt](receipt.json) · [Receipt checker](map.py)
