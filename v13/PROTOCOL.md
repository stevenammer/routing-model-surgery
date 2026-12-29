# V13. Does the answer letter first show up at block 15?
Written December 29, 2026, after V12 and before any V13 run.

**Why.** In all six of V12's copies, editing the last token for the letter first did anything at block 15. That was seen after the run, so it isn't a result. V12's own question ended "can't tell", mostly because one control was noisy in the copies trained in every MLP.

**Twelve new copies.** V12's three placements (same, early, mlp), four new random starts each (11 to 14). Same base model, training cases, steps and settings.

**Prompts.** Two sets of 64 with layouts and lead sentences that appear in no training, V9, V11 or V12 prompt: A (families 700 to 707) decides, B (720 to 727) repeats. D (740 to 743) is for timing only. Blocks 0 to 23, last token only.

**Words used below.**
- Flip: right before the edit, wrong after. Counted out of all 64.
- Onset: the first of two blocks in a row with at least 12 letter flips each.
- Usable: right on at least 29 of 32 each way before any edit; no-op error at most 0.0002; the matched control and the random direction under 4 flips at every block; the old control under 12 at every block.

**The control that changed, and why.** V12's "same-decision" control takes the difference between two unlike prompts and blows it up to the size of the decision edit. In V12 it flipped 5 and 8 by itself in the two mlp copies. V13 adds a matched control: the other prompt with the same decision and the same rule, scaled to the letter edit. That one keeps the strict bar. The old one only has to stay under 12, the level that counts as an effect. This is looser than V12 for that one control. It was decided from V12's numbers, before any V13 copy existed, and both controls are reported.

**Verdict.**
- **Yes:** at least 10 usable copies with onset 15 on A, at least 3 of each kind, no usable copy with another onset, and each kind's first usable copy also has onset 15 on B.
- **No:** at least two usable copies with an onset other than 15 on A, each repeating its own block on B.
- **Otherwise can't tell.** Copies that fail are listed and never retrained with other settings.

**Also reported, no bar:** where the letter edit takes over completely (48 flips), V12's older handover, the rule swap by block, edit sizes.

**Limits written down now.** One small base model (Qwen3.5-0.8B), invented prompts, two choices, and the answer letter is still the only readout. A yes says where the letter becomes editable at the last token in this model. It doesn't say why, or that other models do the same.
**Built by** one Codex session, tested by another that never saw the code, reviewed by a third. The review found five problems, the worst being that where the flags sat gave away 48 of 64 decisions on A. A fourth session fixed them and tested its own fixes, and the blind tests were run again and passed.
**Prompts, checked in code:** no layout or wording shared with training, V9, V11, V12 or each other, and flag positions alone predict exactly half the decisions on every set.
**Four starts, not twelve.** The three kinds share starts 11 to 14, so two copies from one start can supply both noes. That's shown in the table.
**What a yes can hide.** Up to two usable copies may show no onset at all and the verdict can still be yes. They get listed beside it.
**Time.** One session, six hours at most. If the timing check projects over five, it stops and this page gets a dated note before anything changes. A comes first for every copy. Extra B scans only run if time is left, and a missing one is listed as missing.
**Guess:** yes, about 65%. The likeliest miss is one early copy that builds up slowly, as early-1 did in V12, and crosses at 16.

**Note, December 29, 5:55 PM, before any A or B prompt was run.** The timing check projected 5.9 hours on a T4 and stopped, as written. Its one copy (same-11) and the D prompts are timing only: 0 of 32 flips from each of the three controls. The caps are now 8 hours projected and 9 for the session. Nothing else changed. The new code changes every file's fingerprint, so same-11 is trained again from the same start.
