# Whole overnight jobs

**Yes to both, by the rules we wrote first.** When LFM2.5 8B does an overnight job that names a file, plain code should open it, and the model should think first.

We ran 30 invented jobs, 3 tries each, in 3 ways: today's way asks the model to request the file; opens has code open it first; opens, thinks adds thinking. That's 270 runs through the real worker loop on the small server it really uses.

Opening the file improved file jobs by 55.6 points (35.2 to 74.1). Thinking on top improved all jobs by 31.1 points (16.7 to 46.7), and writing jobs by 36.1 points (11.1 to 61.1). Our guesses were 50 points or more and about 15 points, respectively. The ranges resample jobs.

| Way | File jobs right | Writing jobs right | Everything right | Middle job seconds, everything |
| --- | ---: | ---: | ---: | ---: |
| Today | 0 of 54 | 22 of 36 | 22 of 90 | 3 |
| Opens | 30 of 54 | 22 of 36 | 52 of 90 | 4 |
| Opens, thinks | 45 of 54 | 35 of 36 | 80 of 90 | 28 |

Today's way got 0 of 54 file jobs right. It wasn't a broken test: the model never sent a usable request for the file. In 43 of 54 first replies it copied the example path "/full/path" from the prompt.

With thinking on, 8 of 90 were wrong and 2 were handed up. The wrong answers included messages that left out Wren's name, the wrong roof company and one shelf sum. One of the 8 was marked wrong by our checker because of a special space character (\u202f) in "March 3". The score stays as locked.

These were invented short jobs, one model and one server. The second model that normally checks answers was switched off. In real use, many wrong answers would've been caught and passed up at a cost. Nine file jobs appear in a short and a long version, so they aren't 18 unrelated jobs. Two jobs were used to try the script first. I didn't test whether simply fixing the example path in the prompt would have given much of the same gain. A test with fresh jobs is being set up. The change isn't live.

## After the locked test

These checks came later and weren't part of the rules.

- **The finished version got 29 of 30 jobs right**, then 27 of 30 after a small fix to how the job hangs up. Each run tried the same 30 jobs once. In the first run, the wrong short draft left out Wren's name. In the second, both the short and long drafts left out Wren's name, and the long list job was handed up after running out of room. These aren't fresh jobs. [First run](confirm.txt) · [Second run](confirm_final.txt)
- **Longer writing needed more room.** With the test's 900-token limit, 8 of 10 longer writing tries ran out while thinking. With 2,400, 4 of 10 did: both tries at a 300-word article and both at a 500-word story. A cut-off answer is thrown away and the job goes to a stronger model. [At 900](longer_900.txt) · [At 2,400](longer.txt)
- **A person shouldn't have to wait for a thinking model.** The job now hangs up when someone needs the server. In three tries, they got an answer in 1.5 and 1.0 seconds while the model was writing, but in 54.5 seconds while it was silently reading a very long prompt. Hanging up doesn't stop the reading. [Results](person.txt)

In rows.jsonl and the two longer-writing files, the start of our home folder path was replaced with "~". Nothing else changed.

AI agents ran the test. [Rules](RULES.md) · [Jobs](jobs.py) · [Run](run.py) · [Score](score.py) · [Results](result.txt) · [Recount](recount.py) · [Recount results](recount.txt) · [Rows](rows.jsonl) · [Locked hashes](LOCKED.sha256) · [Check this page](check.py)
