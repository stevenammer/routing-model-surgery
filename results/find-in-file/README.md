# Find the part of a file that answers the question

When a file is too long, my overnight worker sees the first 6,000 and last 1,500 characters. The answer is often in the middle. Find uses plain word matching to pick parts that fit the question, in no more space and without a model.

On 820 questions about 270 research papers, all the marked evidence was in view 29.4% of the time with today's cut and 61.0% with find. That's a gain of 31.6 points (range 27.2 to 35.9). Find lost evidence the old cut showed on 57 questions and gained it on 316. The ranges resample whole papers.

## Part 4: thinking with the worker's prompt

**Question 1: YES.** Letting LFM2.5 think first helped the answer step with the worker's own prompt. The score rose from 13.4 to 25.1, up 11.7 points (9.7 to 13.8). The guess was about 10 points.

**Question 2: NO.** The first step wasn't safe. With thinking, it asked for the right file 16 times of 300, against 79 with thinking blocked. By the locked rule, thinking doesn't go forward as it is.

The bigger surprise is that today's way got the first step right only 79 of 300 times (26%). It answered without opening the file 165 times and copied the example path "/full/path" word for word 56 times. With thinking, 140 gave nothing usable, 104 answered without the file, 29 copied the example, and 11 asked for something else.

Plain code now opens the files a task names before any model is asked. It's on a branch with tests, not live. In the live worker a wrong path is refused and a second model checks answers, so a miss cost a stronger model's time and wasn't simply accepted.

Thinking wrote 667 tokens on average against 179, and 152 of 820 answers hit the 900-token limit against 39.

The limits: one model, short questions about research papers, and one prompt wording. This part didn't test whether thinking is worth it once the file is already open. [A later test on whole jobs](../whole-jobs/README.md) did. [rows/part4.jsonl](rows/part4.jsonl) records what each reply amounted to, read with the worker's own private reader. [recount4.py](recount4.py) counts it again without that reader. [Rules](PART4.md) · [Results](part4.txt) · [Recount](recount4.txt)

Did more of the right text mean better answers? Scores are word overlap with the paper's reference answers, out of 100. The table compares find with today's cut. Gains were worked out before rounding.

| Model and test | Today | Find | Gain and range |
| --- | ---: | ---: | ---: |
| Qwen3.5 4B, part 2 | 26.1 | 41.2 | +15.1 (12.5 to 17.8) |
| Qwen3.5 4B, part 3 worker prompt | 28.9 | 39.6 | +10.6 (8.3 to 13.0) |
| LFM2.5 8B, part 2 | 8.3 | 9.6 | +1.3 (-0.0 to 2.5) |
| LFM2.5 8B, part 3 worker prompt | 8.7 | 14.6 | +5.9 (4.5 to 7.4) |
| LFM2.5 8B, part 3 thinking | 19.3 | 27.1 | +7.8 (5.5 to 10.1) |

By the rule written first, part 2 was MIXED: Qwen passed and LFM failed. Part 3 question 1, whether find helped LFM with thinking, was yes.

How you ask matters. Letting LFM think first beat the worker prompt by 12.4 points (10.3 to 14.6) with find text. The same setting ruined Qwen: 39.6 fell to 2.8. It was still thinking when it hit the 900-token limit on 96% of find answers, counting those that wrote 899 or more tokens. Part 3 question 2 failed its own rule: Qwen couldn't lose more than 2 points. The setting has to be picked per model.

On practice questions, the five prompt scores were worker 11.1, noact 10.9, last 19.4, bare 15.8 and think 23.4. My written guess that last or bare would win was wrong. My guess that thinking would score highest was right.

Thinking wrote more: LFM averaged 180 tokens with the worker prompt and 525 with thinking on find text, so it's slower. A 12-question check on the small server found thinking took about 20 to 35 percent longer.

The scores are still low: in part 3, Qwen scored 39.6 with find and 52.0 when handed the exact paragraphs. On 58 questions where the paper had no answer, find didn't clearly change how often Qwen made something up in part 2: +3.4 points (range -5.5 to +13.3). Part 3 didn't measure that. These were two models and one question set. The part 3 test papers had been seen in part 2. AI agents ran the test. The change isn't live in the worker.

The idea came from [OpenResearcher's find tool](https://arxiv.org/abs/2603.20278). Questions came from [QASPER](https://aclanthology.org/2021.naacl-main.365).

[Rules](RULES.md) · [Part 2 rules](PART2.md) · [Part 3 rules](PART3.md) · [Part 1 results](part1.txt) · [Part 2 results](part2.txt) · [Part 3 results](part3.txt) · [Practice scores](rows/picked.json) · [Check this page](check.py)

To run [score.py](score.py) and [score3.py](score3.py) again, put the QASPER files in `data/x/`.
