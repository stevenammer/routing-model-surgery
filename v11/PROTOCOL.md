# V11. One token holds the decision, then the letter
Written December 28, 2026, after V9 and before any V11 run.

**Why.** V9's confirmed spot was everything after the flags at block 14. Its map (families 400 to 407, exploratory) suggested the final token alone does it at blocks 13 and 14, and that by block 15 the same token holds the letter instead. That was seen after looking at 144 spots, so it needs fresh families and a test that could fail.

**Known already.** Others have shown "choose first, bind to a letter later" in ordinary transformers (arXiv 2407.15018, 2504.13151, 2601.03914). This isn't a new idea. What's being tested is where it happens in one small trained model with mixed attention (full attention at blocks 3, 7, 11, 15, 19, 23).

**Setup.** Same frozen V2 adapter on Qwen3.5-0.8B, FP32, one T4. Families 600 to 607, new names, new wording around the request and the table. 2 pairs each, 64 recipients. Final token only, at the output of blocks 12 to 17. Every edit is a difference between two other prompts, from the other request pair in the same family.

**Edits.**
- route: opposite decision, letter pushed the wrong way. Flips the answer only where the token holds the decision.
- letter: same decision, other answer rule, so the other letter. Flips the answer only where the token holds the letter.
- controls: same-decision difference and a random direction, both the size of the route edit, and a no-op.

**Question 1 (main). Does the final token at block 14 hold a decision that isn't a letter yet?** Yes if V5's gate passes for the route edit (at least 29 of 32 right each way before editing, no-op error at most 0.0002, at least 16 of 64 flips, average edge at least 0.5, positive under both rules and in 6 of 8 families) and the letter edit flips fewer than 4 of 64.
**Question 2. Is it a letter right after the full-attention block?** Yes if at block 15 the letter edit flips at least 48 of 64 and the route edit flips fewer than 4.
**Question 3. One stored vector.** The average local-to-escalate difference at that token and block from V9's map families, added to the fresh prompts. Yes if the right way flips at least 48 of 64 and the wrong way fewer than 4.

**Also reported, no bar:** blocks 12, 13, 16 and 17; swapping the answer-rule tokens for the other rule's at each block (guess: matters up to block 14, not after); whether the model is right when only the needed flag changes and when only an irrelevant flag changes (a reviewer asked whether it leans on the irrelevant one); and the stored vector on those prompts.

**From two reviews done by other AI agents, read before locking.** (Note, December 28, before the run started. Commits 3d14cc8, fb00e75, fc55b38 and abd5bd2 changed this line to say the reviews had not been read when the rules were locked. Those changes were wrong. A proxy on the laptop was delivering the text without showing the call in the working record, so the AI agent writing this wrongly concluded it had never opened them. The proxy's log shows both were delivered at 11:21:29 PM, before these rules were drafted. The test code never changed.) One recounted V5 from raw data and noted that in same-count pairs an irrelevant flag changes along with the needed one; the single-flag prompts above are there for that. The other said the convincing result is two places: one where an edit moves the decision under both answer rules, and a later one where an edit moves only the letter. Questions 1 and 2 are that test, with one piece missing: the reviewer also wanted a second, independent way to read the decision, and here the only readout is the answer letter.

**Limits written down now.** Edits touch one token's running state, not the attention cache or recurrent state. One model, one trained adapter, invented prompts, two choices. Donors come from the same family as the recipient, except the stored vector.
**Guess:** yes to all three.

**Before the real run** the same script does a short practice run on family 400, which V9 already used. It prints counts only and gives no verdict. If it crashes, the real run doesn't start.
**Related, found by one of those reviews:** a preprint (Li, Research Square rs-11201314, ten questions, a compressed build of the same 0.8B model without this adapter) found one late switch at layer 22. This test is on a trained adapter and a different task, so the layers don't have to match.
