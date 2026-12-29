# V9. Where does the decision live after the model reads the facts?
Written December 28, 2026, before any V9 run.

**What's open.** V5: changing the flag tokens moves the route at blocks 0 and 5, partly at 11, and not at 17. V4 and V5: the text between the flags and the answer rule never carries it. V3: at block 17 the last token carries the answer letter. So somewhere between, the route leaves the flags and turns into a letter. V9 looks for the place where it's a route and not yet a letter.

**Model.** The frozen V2 adapter on Qwen3.5-0.8B, FP32, one T4. Nothing is trained.

**Telling a route from a letter.** Each edit adds a difference between two other prompts, taken from a different request pair.
- route edit: both source prompts use the opposite answer rule. If the spot holds the route, the recipient flips. If it holds the letter, the recipient is pushed further into its own answer.
- same-rule edit: both source prompts use the recipient's rule. Route and letter both flip it.
- controls: a random direction and a same-route difference, both scaled to the route edit's size, and a no-op.

**Spots.** All 24 blocks, and six spans: the four flag values, the text after them, the answer rule (first through last mapping token), the tail after the rule, the final token, and everything after the flags together.

**Step 1, map.** 8 new invented families (400 to 407), 2 pairs each, same total number of flags on. The program picks one spot from the five spans after the flags: highest average route edge (route edit minus the largest of no edit, random and same-route). Flag values can't be picked, because they are the evidence.

**Step 2, confirm.** 8 more families (500 to 507), that one spot. It passes if at least 29 of 32 are right before editing in each direction, no-op error is at most 0.0002, the route edit flips at least 16 of 64, the average edge is at least 0.5 logits, the edge is positive under both answer rules and in at least 6 of 8 families. This is V5's gate, unchanged.

**Step 3, only if step 2 passes.** One fixed vector: the average local-to-escalate route edit from the map families at that spot, added the right way and, as a control, the wrong way. At least 16 of 64 right-way flips and fewer than 4 wrong-way flips would mean one stored edit can turn a decision without a donor.

**If step 2 fails:** the route isn't portable from any one span after the facts in this model. The map is still published, with the number of spots looked at.
**Guess:** the final token around blocks 11 to 14 passes. The rule span doesn't.

**Wording fixed December 28, 11 PM, before any result was seen.** A failed step 2 means the picked spot didn't hold up on new families. It doesn't rule out the other spots. The code is unchanged.
