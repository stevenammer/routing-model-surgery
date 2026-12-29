# File access and thinking: a test of 102 jobs

**Newer:** [the same jobs on two Google models](../whole-jobs-google/README.md). The smaller one guessed the wrong folder on 64 of 66 file jobs.

Showing the real file path did as well as having code open the file when thinking was off. All 66 answers to jobs that named a file were word for word identical, because the final prompt ends up the same. Opening the file saved time, not answers. With thinking on, I can't tell whether opening the file improves answers.

I asked whether a small AI worker does better when it sees the real file path, when code opens files for it, or when thinking is turned on. I tested LFM2.5 8B, a small language model, once per job per setup. A job handed up to a stronger reviewer counted as not right because the reviewer was switched off.

The test used 102 fictional jobs across 12 types. Two other AIs wrote them: Instinct wrote 72 and Codex wrote 30. Ten more by Codex went into a pilot. The jobs included finding facts in short and long files, combining information, handling corrections or missing information, writing messages, rewriting, and writing Python functions. Sixty-six test jobs named a file; 36 didn't.

The table uses the blind AI marks. Seconds are medians. The original setup showed a placeholder path and required the model to ask for the file. The real-path setup showed the actual path to the next unread file. In the code-opens setup, code opened the files first. The final two setups add thinking to those last two approaches.

| Setup | Right out of 102 | Typical seconds, all | Right out of 66 file jobs | Typical seconds, file jobs |
|---|---:|---:|---:|---:|
| Original placeholder path | 21 | 5 | 1 | 5 |
| Real path | 62 | 12 | 42 | 12 |
| Code opens files | 62 | 2 | 42 | 2 |
| Code opens files, thinking on | 86 | 26 | 58 | 26 |
| Real path, thinking on | 82 | 45 | 54 | 49 |

One worry from the [first test](../whole-jobs/README.md) doesn't apply here. Its files were padded with the same sentences, and quick answers often pasted that padding back, which could flatter thinking. Here only 6 of 82 files repeat a line three times or more, and no answer in any setup pasted one.

## The five questions I locked in advance

Gaps are percentage points across all 102 jobs. The ranges are 95% resampling ranges, calculated by resampling job types and then jobs within each type. Each entry gives the blind AI mark first and the job authors' automatic checks second. Both methods reached the same verdicts. For the first four questions, the rules called it yes if the gain was at least 10 points and the range was above zero; no if the range ruled out 10 points. The fifth used a separate rule for whether to keep code opening files.

1. **Does the real path beat the placeholder?** Yes. Blind: +40.2 points (19.0 to 62.6); authors' checks: +26.5 (10.5 to 44.1).
2. **Does code opening files beat the real path, without thinking?** No. Blind and authors' checks: 0.0 (0.0 to 0.0).
3. **Does thinking help when code opens files?** Yes. Blind: +23.5 (8.1 to 41.0); authors' checks: +29.4 (11.4 to 49.0).
4. **Does thinking help when the model sees the real path?** Yes. Blind: +19.6 (1.9 to 39.0); authors' checks: +25.5 (7.8 to 45.1).
5. **With thinking on, is code opening files worth keeping?** Can't tell. Blind and authors' checks: +3.9 (0.0 to 10.4). The rule required a gain of at least 5 points with a range above zero to keep it, or a range ruling out 10 points to drop it.

Before the test, I guessed the real path would gain about 35 points, opening files would make no real difference, and thinking with code opening files would gain about 15 points. The directions and verdicts held, though the gains differed from those estimates. I guessed thinking with the real path would gain about 10 points and the result would be unclear. That was wrong: both marking methods said yes, with gains of 19.6 and 25.5 points. I guessed opening files with thinking would lead by about 5 points and be unclear; the result was +3.9 and unclear.

## Marking and limits

A different AI marked the answers blind, without being told which setup produced them. It got 452 of 454 planted right and wrong answers right. Code answers were tested separately in an isolated environment. The authors' automatic checks supplied the second set of marks; the pilot showed that those checks sometimes rejected correct full-sentence answers.

These were invented jobs, mostly with short files, on one model, with one try per setup. The reviewer was off, so this doesn't measure a complete reviewed workflow. The time savings and scores may differ on other jobs or systems. For jobs without files, identical prompts were run once and shared across the relevant setups.

The rules file has a typo: it says 10:20 AM, but the files were locked at 9:59 AM.

To check the counts yourself, run `python3 check.py` in this folder.
