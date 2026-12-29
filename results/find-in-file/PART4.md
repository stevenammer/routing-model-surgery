# Part 4. Should the overnight worker's model think first, with the worker's own prompt?
Written December 29, 2026, before the run.

**Why.** Part 3 found that LFM2.5 scores 12.4 points higher when it thinks first, but with a bare prompt. The live worker uses its own prompt, and its first step is asking for a file in an exact format. Neither has been tested with thinking.

**Setup.** LFM2.5 8B only, same model file, 820 test questions as part 3. The find text comes from the version on the branch that would go live, which differs slightly from the one part 3 tested, up to 900 tokens, temperature 0. Everything is run fresh, side by side.
- **Answer step:** the worker's prompt with the find text, thinking blocked (live today) or allowed. 820 questions each.
- **First step:** the worker's prompt with no file yet. The right reply is one ACT line that asks to read the file the task names. The first 300 questions in a fixed shuffle (seed 4), both ways.

**Question 1 (main). Does thinking help the answer step?** Yes if the F1 score rises by at least 5 points and the 95% range, resampling whole papers, stays above 0.
**Question 2. Is the first step safe?** Yes if the worker's own reader finds the right request at least 95% as often as with thinking blocked (allowed count divided by blocked count).
**Both have to be yes** before thinking goes on the list to ask Steven about. Real overnight jobs still have to be replayed after that.

**Also reported:** answers cut off at 900 tokens, empty answers, and tokens written.
**Stop rules.** One run. A call gets three tries if the connection breaks, tries are recorded, and one that fails all three scores zero. If more than 2% of calls fail, it's can't tell.
**Limits.** Short answers about research papers aren't his real jobs. One model.
**Guess.** Question 1 yes, by about 10 points. Question 2 yes.
