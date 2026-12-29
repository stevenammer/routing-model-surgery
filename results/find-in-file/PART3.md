# Part 3: was it the model, or how it was asked?
Written December 28, 2026, after part 2 and before any of these answers exist.

**Why.** Part 2 by its own rule is a MIXED result: Qwen3.5 4B +15.1 points (passes), LFM2.5 +1.3 (fails). That stands. But the LFM number can't be trusted either way: it recited the instructions, hit the 120-token limit on about half the questions, and said NOT SAID 88% of the time when handed the exact paragraph. On practice questions it answered once the "reply exactly: NOT SAID" line was gone. In real overnight jobs that named a file, its first answer was turned down 5 times out of 5 (9 jobs without a file: 5 passed).

**Step A, 200 practice questions (training papers), find text, LFM only.** Five ways to ask:
- worker: the overnight worker's prompt today, word for word
- noact: the same without the "if you need the file, reply ACT" line
- last: notes first, then the rules, then the task at the very end, no ACT line
- bare: notes, then the task, nothing else
- think: bare, and the model may think first
The best average score wins and goes to step B. A tie within half a point goes to the earlier one in this list. The program picks, not me.

**Step B, the 820 test questions, both models.** Worker prompt and the winner, each with today's text, find text and the exact paragraphs. (If "worker" wins step A, the runner-up goes along.) 900 tokens at most, like the worker. Temperature 0.
A reply that only asks for the file again counts as no answer (score 0), because the worker refuses a second read.

**Two questions, LFM:**
1. Find helps: with the winning prompt, find at least 5 points over today and the 95% range above 0.
2. The new prompt helps: with find text, at least 5 points over the worker prompt and the range above 0, and Qwen loses no more than 2 points.

**Not covered:** making things up when the paper has no answer. Nothing here asks for NOT SAID, so it can't be scored. The test papers were seen in part 2, but no prompt was chosen on them.
**Guess:** "last" or "bare" wins; both questions come out yes; think scores highest on quality but is slow.
