# Does "find" beat "first 6,000 and last 1,500 characters"?
Written December 28, 2026, before the 281 unseen papers were scored. Only practice papers had been looked at.

**Why.** OpenResearcher (arXiv 2603.20278) gave a research agent three tools. Search and open got 56.4% right. Adding find got 62.2%, with less reading. EFFORT's overnight worker can open a file but can't find: past 7,500 characters it sees the start and the end, and it isn't allowed to look again.

**What's tested.** `find.py`: same space (7,500 characters), but it keeps the start and end short and spends the rest on the passages that share words with the task. No model involved. Settings were chosen on 700 practice questions: passages of 900 characters, neighbor weight 0.3.

**Questions.** QASPER, public. People wrote them after seeing only a paper's title and summary, so they didn't copy the paper's words. Other people marked the paragraphs that hold the answer. Used: dev papers over 7,500 characters, questions whose marked evidence is text (not a table or picture).

**Part 1, no model.** How often is ALL the evidence of at least one marker in what gets shown (80% of each paragraph's sentences)?
Find wins if it's at least 15 points better than today's cut and the 95% range, resampling whole papers, stays above 10. "Even spread" is a control for luck.

**Part 2, a small model answers.** Only if part 1 wins. The same small model gets the same prompt with today's cut or with find, plus a third run with no paper at all to see what it already knows. Rules for that go in PART2.md before it runs.

**Part 3, does it hurt anything?** Files that fit must come through untouched. Tasks with nothing to look for ("summarize this") must get today's cut.

**What this can't show.** These are fact questions about research papers. His real jobs may be different, and this only matters for files over 7,500 characters. Since December 20 the only long file a job named was a test file.
