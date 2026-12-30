# V14. Pushing on it flips the answer. Taking it away rarely changes the answer.

**We found a direction inside a small model that flips its decision when you add to it. The model doesn't need it to get the answer right, at that one spot.** With the direction taken out, it still got 63 of 64. It was a lot less sure: about 57% of its usual firmness was left overall, **33% when the answer was "local" and 72% when it was "escalate."**

So V11 showed where you can *change* the decision. It didn't find the one place the model keeps it.

**The setup, in plain words.** The model reads a short list of tools with a 1 or a 0 beside each. If everything the job needs is there, it should do the job here ("local"). If not, it should pass it up ("escalate"). It answers with a letter, A or B, and the prompt says which letter means which. Partway through, at block 14 of 24, the last word position carries the decision. The direction is the average difference there between "escalate" and "local" prompts.

| What was done to that one spot | Still right, of 64 | Firmness left |
|---|---:|---:|
| Nothing | 64 | 100% |
| **Direction taken out** | **63** | **57%** |
| Random change, same size | 64 | 100% |
| Direction added, toward the wrong answer | 3 | flipped |
| Direction added, toward the right answer | 64 | 98% |
| Set to the opposite decision's value | 5 | flipped |
| A fitted direction added, toward the wrong answer | 3 | flipped |

"Firmness" is the gap between the two letters' scores, compared with untouched. The one that wasn't right was a coin flip.

**The verdict, by the rule locked before the run: not needed.** That label needed at least 60 of 64 right and half the firmness. It got 57%, so it's close to the other label, "weakened, still right." For "local" prompts alone it would have been under half. I'd read it as both: the model leans on this direction, and has something else to stand on.

**My guess was wrong.** I gave "not needed" 5%. I'd put 45% on "weakened," which was nearer in spirit.

## The model seems to recover

One block after the cut, the gap between the letters is 1.8 instead of 9.8. By the last block it's 8.1 instead of 14.2. That fits later blocks getting the decision from somewhere else, but this run doesn't show where. The readings before the last block use the model's final layer early, so treat them as a rough gauge.

## Why this matters for the earlier versions

"I pushed here and the answer changed" is the usual proof that you've found where a model keeps something. Here the push worked 59 times in 64, and the thing pushed on still wasn't needed. Other people have reported the same trap this year: [parasite features](https://arxiv.org/abs/2611.26711), and [reading and pushing](https://arxiv.org/abs/2611.19499). V9 to V13 should be read with that in mind.

## Two things the plan promised that I'd left off

- **Side effects on 40 unrelated prompts.** Adding the direction disturbs them far more than taking it out: 0.48 against 0.018, and 0.002 for a random change. (That's KL divergence, how far the model's next-word odds move. Zero is no change.)
- **How hard you push.** Adding flips 0 of 64 at half size, 44 at three quarters, 59 at full size, 62 at one and a quarter, and 47 at triple. Too hard a push breaks more than it flips.

**Corrected December 30:** the headline said taking it away "hardly matters." Instinct, an AI worker who checked the rows, found the firmness split and the two missing results. The verdict didn't change.

## Limits

- One small model, one training run, made-up prompts, two choices. One direction, one word position, one block. Taking it out in more places at once could give a different answer.
- "New" prompts means new names and wording. Some share a layout with earlier ones, as V11 found.
- Setting the spot to the opposite value is mostly the same as adding, so it isn't separate evidence.
- An AI drafted the test, another found a hole in the rule before it was locked, and a third ran it. No person has checked it.

[Rules, locked first](../../v14/PROTOCOL.md) · [Code that ran](../../v14/v14.py) · [Every row](v14.json) · [Recount](recount.txt) · [Check it](check.py)
