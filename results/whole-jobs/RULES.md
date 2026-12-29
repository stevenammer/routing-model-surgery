# Whole overnight jobs: should code open the file, and should the first model think?
Written December 29, 2026, before the run. Two of the 30 jobs (file-short-price, write-pick) were used to try the script first.

**Why.** On Kaggle the small model asked for the right file on 79 of 300 first steps. Now code opens the file. Thinking lifted answers there but broke that first step, which this removes.

**Setup.** 30 invented jobs: 18 about a file (9 short, the same 9 long with the answer in the middle) and 12 plain writing. Each runs through the overnight worker's real loop, on the server it really uses, three times with different seeds. Temperature 0.2, 900 tokens, like the live worker. Three ways, order rotated:
- **today:** the model has to ask for the file.
- **opens:** code opens the file first.
- **opens, thinks:** the same, and the model may think first.
All three have the long-file fix. Only the first model is tested: when the loop moves a job to a stronger model, it counts as handed up, not right. The second model's check is switched off, so wrong answers show up as wrong. Code marks every answer, and each checker was tried on a good and a bad answer first.

**Question 1.** Does opening the file help? Yes if right answers on the 18 file jobs rise by at least 20 points over today and the 95% range, resampling jobs, is above 0.
**Question 2.** Does thinking help on top? Yes if right answers over all 30 jobs rise by at least 10 points over "opens", the range is above 0, and the 12 writing jobs don't drop by more than 8 points.
**Also reported:** wrong answers, jobs handed up, seconds per job, answers cut off.
**Stop rules.** One run. It pauses while someone uses the server and carries on after. A crashed run continues where it stopped, without redoing finished jobs.
**Limits.** The jobs are invented and short. The same model and server throughout.
**Guess.** Question 1 yes, by 50 points or more. Question 2 yes, by about 15.
