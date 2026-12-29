# Allowed choices: tell the model, or stop it?
Written December 28, 2026, before any model answered anything.

**The lead.** In the public pilot (8 invented cases), Qwen3.5 4B picked right 4 of 8 times when it could pick anything, and 8 of 8 when the decoder only allowed choices that passed a plain-code check.

**What the pilot couldn't show.** (1) Eight cases. (2) The cheaper rival: tell the model what the check found and let it choose. (3) If only one choice is allowed, code already knows the answer and the model adds nothing. (4) What happens when the check is wrong.

**Cases.** 400 invented, made by code with a fixed seed: 3 options in mixed order plus Q ("ask"), a note giving first, second and last preference in one of 8 wordings, and numbers for a time or money limit, some exactly on the limit and some unknown. 80 with nothing allowed, 100 with one, 120 with two, 100 with three. Right answer: the most preferred option that passes, or Q if none does.

**Ways,** same case and numbers each time, one letter, temperature 0:
- open: the numbers, any letter.
- told: the numbers plus what the check found, any letter.
- limited: the numbers, only letters that pass (and Q).
- both: told and limited.
- told-wrong and limited-wrong: the check is wrong about one option in every fifth case. Scored on those 80 cases only.
Also "code only": the first option listed that passes, no model.

**Models.** Qwen3.5 4B and LFM2.5 8B (same files as before, checked by fingerprint).

**Questions, each model by itself, cases resampled 2,000 times:**
1. Does the pilot hold up? limited minus open, at least 10 points and the range above 0.
2. Is stopping better than telling? limited minus told. Yes if at least 3 points with the range above 0. No if the range tops out below 3.
3. Where the model has a real job (two or three pass): the same comparison.
4. When the check is wrong: told-wrong against limited-wrong. No bar, just the counts.
**Guess:** 1 yes. 2 yes but small for Qwen. 3 no difference. 4 telling recovers a few, stopping recovers almost none.
