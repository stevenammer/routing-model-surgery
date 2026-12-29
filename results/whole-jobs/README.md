# Whole overnight jobs

**Newer:** [a second test on 102 fresh jobs](../whole-jobs-2/README.md) found that showing the real file path does as well as opening the file, unless thinking is on, where I can't tell. This page's files also repeat the same filler sentences, which may make thinking look better than it is.

**December 29, 2026:** Both preset checks passed on 30 invented jobs and one server. But the gain is over a prompt with a bad example path in it.

I ran LFM2.5 8B on each job 3 times in 3 ways: today asks for the file; opens uses code to open it; opens, thinks adds thinking. That's 270 worker runs.

Opening improved file jobs by 55.6 points (35.2 to 74.1). Thinking on top improved all jobs by 31.1 points (16.7 to 46.7), and writing jobs by 36.1 points (11.1 to 61.1). My guesses were 50 or more, and about 15. Ranges resample jobs.

| Way | File jobs right | Writing jobs right | Everything right | Middle job seconds, everything |
| --- | ---: | ---: | ---: | ---: |
| Today | 0 of 54 | 22 of 36 | 22 of 90 | 3 |
| Opens | 30 of 54 | 22 of 36 | 52 of 90 | 4 |
| Opens, thinks | 45 of 54 | 35 of 36 | 80 of 90 | 28 |

Of today's 54 first replies to file jobs, 9 asked for the placeholder path first and were refused, 34 gave a result first and put the request after it, and 11 never asked. None opened a file.

Instinct's outside audit kept each short and long version together when resampling. Its ranges widened to 29.6 to 81.5 points for opening and 15.5 to 48.7 for thinking. Neither verdict changed.

The marker had faults. It could pass a price answer that only listed both quotes: 2 answers in opens got credit that way. It refused one good draft over a special space in "March 3". It also marked drafts wrong for leaving out Wren's name, though the job didn't say to use it. Scores stay as locked. With thinking, 8 of 90 were marked wrong and 2 were handed up.

The usual reviewer was off. I didn't measure how often it'd catch wrong answers. Nine file jobs have short and long versions. Two jobs were used to try the script first. The change isn't live.

## The cheap fix I should've tried first

In [practice](practice.jsonl), the prompt used the real path, dropping that line after reading. The model opened the file itself. Real path got 22 of 36 right; real path with thinking got 32 of 36. Showing a different made-up path as the example got 18 of 36. Answers that named the wrong roof company count as wrong here.

This was practice on old jobs, with two tries each. Picked after seeing results, it isn't a finding. A locked test on fresh jobs is next.

## After the locked test

These checks came later.

- The finished version got 29 of 30 jobs right, then 27 of 30 after a hang-up fix. Each used the old jobs once. The marker rejected nameless drafts; the second run handed up the long list. [First run](confirm.txt) · [Second run](confirm_final.txt)
- With a 900-token limit, 8 of 10 longer writing tries ran out while thinking. With 2,400, 4 of 10 did: both tries at a 300-word article and a 500-word story. Cut-off answers go up. [At 900](longer_900.txt) · [At 2,400](longer.txt)
- The job hangs up when someone needs the server. In three tries, answers arrived in 1.5 and 1.0 seconds while it wrote, but in 54.5 seconds while it read a very long prompt. Hanging up doesn't stop reading. [Results](person.txt)

I replaced my home folder prefix with "~" in rows.jsonl and the longer-writing files. Nothing else changed.

AI agents ran the test. [Rules](RULES.md) · [Jobs](jobs.py) · [Run](run.py) · [Score](score.py) · [Results](result.txt) · [Recount](recount.py) · [Recount results](recount.txt) · [Rows](rows.jsonl) · [Locked hashes](LOCKED.sha256) · [Check this page](check.py)
