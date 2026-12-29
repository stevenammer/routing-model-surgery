# The same 102 jobs on two of Google's models

**The smaller Google model guessed the wrong folder on almost every file job. The bigger one rarely did.** With the original instructions, Gemini 3.5 Flash-Lite got 2 of 66 file jobs right. When ordinary code opened the file first, it got all 66.

| Model | File jobs right, original (of 66) | File jobs right, code opens the file (of 66) | All jobs right, original (of 102) | All jobs right, code opens (of 102) |
|---|---:|---:|---:|---:|
| Gemini 3.5 Flash-Lite | 2 | 66 | 33 | 97 |
| Gemini 3.8 Flash | 63 | 66 | 96 | 100 |

- **Flash-Lite: yes, opening the file helped.** It won 64 of the jobs that name a file and lost none.
- **Flash: can't tell.** It won 3 of those and lost none, which is too few to rule out luck.

**What went wrong:** each job gave its file's location starting with `~`, which is short for the home folder. That form works. But the instructions' example says `/full/path`. On 64 of the 66 file jobs, Flash-Lite swapped the `~` for a home folder it made up, mostly one named `user`. The file wasn't there, so the job was handed up to a reviewer. The reviewer was switched off, so those count as not right. Flash did this 3 times, and those are its 3 misses.

I think the example caused it, but I didn't test the same prompt without the example.

These are the same made-up jobs, setups and marking as the [102-job test](../whole-jobs-2/README.md) on LFM2.5, a small model. That test also found that showing the real path does as well as opening the file. I didn't try that third setup on Google's models.

**My guess was wrong.** I expected both models to fill in the real path and neither question to pass.

## Limits

One try per job, low thinking, one afternoon. A different AI marked the answers blind and got 451 of 453 planted answers right. Jobs with code were run instead of read. These jobs are made up and mostly use short files.

The rules were locked before the main runs. The question for each model was an exact sign test on the 66 file jobs, with 0.025 as the bar.

Run `python3 check.py` to recount the table from [rows.jsonl](rows.jsonl).
