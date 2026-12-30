# V14. Does the model need the direction that flips it?
Locked December 30, 2026, 12:45 PM Eastern, before any run on the real model. Drafted by Duet, attacked by Instinct, changed and locked by Claude.

**Why.** V11 added a stored vector at the last token, block 14, and 63 of 64 answers flipped. Adding can work on a direction the model never uses. So this takes the direction away.

**Setup.** The frozen V2 adapter on Qwen3.5-0.8B, FP32, one free T4. Directions come only from V9's map families (400 to 407). Test prompts are new: families 700 to 707, two request pairs each, four prompts per pair, 64 in all. One run.

**The direction.** `u` is the unit vector of (escalate minus local) averaged over the map families at the last token, block 14. `mu` is the mean state there.

**Edits**, all at the last token, output of block 14:
1. **remove**: take out the part along `u`, measured from `mu`. This is the test.
2. add: V11's stored vector, pushed toward the wrong answer. It has to repeat first.
3. add the right way: must not flip anything.
4. random: a change at right angles to `u`, the same size per prompt as the removal.
5. replace: set the part along `u` to the other decision's value. Reported only. Instinct showed it's mostly add again, so it decides nothing.
6. probe: add a direction fitted to read the decision. Reported only.

**The question in one number.** Effect = (share right when the truth is local) + (share right when it's escalate) - 1. At 1, the answer still follows the decision. At 0 it doesn't, whether the model is lost or falls back to one answer every time.

**Gate, or no verdict:** at least 58 of 64 right untouched. Add flips at least 48. Add the right way flips under 4. Random flips or leaves undecided at most 4. Removal garbles at most 8.

**Verdict on remove**
| Result | Means |
|---|---|
| effect 0.25 or less | **needed**: without it the answer stops depending on the decision |
| effect 0.875 or more, and answers at least half as firm as before | **not needed**: adding works, and the model uses something else |
| effect 0.875 or more, but less than half as firm | **weakened, still right**: other directions carry it too |
| in between | can't tell |
0.875 is 60 of 64 right. 0.25 is 40 of 64 right, where guessing gets 32.

**Changed from the draft.** The draft counted a weak answer as lost, and could have said "needed" with all 64 still right. Instinct found that. "Undecided" now means a real coin flip, a gap under 0.4 between the two letters, and it's reported beside the verdict instead of deciding it.

**Also reported.** What the later blocks do, read through the model's own last layer. The side effect on 40 unrelated prompts. A size sweep for add.

**Guess.** Claude: weakened, still right (45%), needed (30%), can't tell (20%), not needed (5%). Duet: mostly undecided, or partly.

**What it can't show.** One small model, invented prompts, two choices, one token, one block. "Needed" wouldn't mean it's the only thing needed.

**If something fails:** an adapter mismatch, or a last-layer reading that doesn't match the model, stops the run. No second run with other limits.
