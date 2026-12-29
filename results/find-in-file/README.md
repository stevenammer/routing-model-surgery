# Find the part of a file that answers the question

When a file is too long, my overnight worker sees the first 6,000 and last 1,500 characters. The answer is often in the middle. Find uses plain word matching to pick parts that fit the question, in no more space and without a model.

On 820 questions about 270 research papers, all the marked evidence was in view 29.4% of the time with today's cut and 61.0% with find. That's a gain of 31.6 points (range 27.2 to 35.9). Find lost evidence the old cut showed on 57 questions and gained it on 316. The ranges resample whole papers.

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

Thinking wrote more: LFM averaged 180 tokens with the worker prompt and 525 with thinking on find text, so it's slower. I haven't measured the time on the small server the worker uses.

The scores are still low: in part 3, Qwen scored 39.6 with find and 52.0 when handed the exact paragraphs. On 58 questions where the paper had no answer, find didn't clearly change how often Qwen made something up in part 2: +3.4 points (range -5.5 to +13.3). Part 3 didn't measure that. These were two models and one question set. The part 3 test papers had been seen in part 2. AI agents ran the test. The change isn't live in the worker.

The idea came from [OpenResearcher's find tool](https://arxiv.org/abs/2603.20278). Questions came from [QASPER](https://aclanthology.org/2021.naacl-main.365).

[Rules](RULES.md) · [Part 2 rules](PART2.md) · [Part 3 rules](PART3.md) · [Part 1 results](part1.txt) · [Part 2 results](part2.txt) · [Part 3 results](part3.txt) · [Practice scores](rows/picked.json) · [Check this page](check.py)

To run [score.py](score.py) and [score3.py](score3.py) again, put the QASPER files in `data/x/`.
