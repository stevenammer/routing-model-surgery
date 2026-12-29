# Whole jobs 2: does it survive fresh jobs and a fair baseline?
Written December 29, 2026, 10:20 AM ET, after a 10-job pilot and before the main run.

**Why.** Whole jobs 1 beat a prompt that showed the model a fake example path. Practice on the old jobs suggested that fixing the example may be enough.
**Jobs.** 112 new ones by two other AIs: Instinct wrote 72 and Codex 40, in 12 families. Muse was asked for 48 and its safety check declined. Codex was asked for 48 and couldn't write the 8 in two families. I read them all and dropped none. 10 went to the pilot, 102 are the test. No model answer to those 102 has been seen.
**Setup.** The overnight worker's real loop, branch 91d1b333, on the server it really uses. LFM2.5 8B, temperature 0.2, one try per job per way, order rotated. The usual reviewer and all stronger models are stubs, so a job that moves up counts as not right.
- **A today:** the prompt's example shows "/full/path". The model has to ask for the file. No thinking, 900 tokens.
- **B real path:** the prompt shows the next unread file's real path, and drops the line when all are read.
- **C opens:** code opens the files first. No line about asking.
- **D opens, thinks:** C with thinking, 2,400 tokens. A cut-off answer moves up.
- **E real path, thinks:** B with thinking.
All five have the long-file fix. Jobs with no file send the same prompt in A, B and C, and in D and E, so each is run once and counted for all.
**Marking.** Another model (Codex, gpt-6.1-terra) marks each different answer blind: it isn't told which way or that there are ways. Known right and wrong answers are mixed in. If it marks fewer than 97% of those correctly, the result is void. Code answers are run in a sealed box instead. The authors' own marking code gives a second score. **If the two scores give different verdicts on a question, the answer is "can't tell".** The pilot showed the authors' code refusing right answers in full sentences.
**Ranges.** Resample families, then jobs inside them, 10,000 times, 95%.
**Questions.** 1: B over A. 2: C over B. 3: D over C. 4: E over B. Yes needs 10 points or more and a range above 0. No means the range rules out 10 points. Anything else is "can't tell". 5: with thinking on, keep code opening if D beats E by 5 points or more with the range above 0; drop it if the range rules out 10 points; else "can't tell".
**What I'd propose to Steven.** The simplest way that isn't clearly beaten. Between D and E, if it can't tell, pick by time, since they take similar code.
**Also reported.** Wrong answers handed in, jobs handed up, middle and slowest seconds, tokens, each family. A timeout is a failure.
**Stop rules.** One run. It waits while a person uses the server and carries on after a crash without redoing jobs.
**Limits.** Invented jobs, one model, one server, one try. The reviewer is off. Mostly short files.
**Guesses.** 1: yes, about 35. 2: no real difference. 3: yes, about 15. 4: about 10, can't tell. 5: D ahead by about 5, can't tell.
