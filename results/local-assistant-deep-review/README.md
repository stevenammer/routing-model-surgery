# An opt-in deep review for a local assistant

**Qwen3.5-9B gave the most useful replies in this small test. It took roughly a minute on the laptop, which makes it a better fit for a review you request than for an everyday quick reply.**

| 4-bit model on two Intel N100 CPU threads | Replies that met the rubric | Complete scenario pairs | Median full reply |
| --- | ---: | ---: | ---: |
| LFM2.5-8B-A1B | 4/6 | 1/3 | 14.7 s |
| MiniCPM5-15B-A2.5B | 4/6 | 2/3 | 28.7 s |
| Qwen3.5-9B | 6/6 | 3/3 | 63.8 s |

The same six fictional notes were run through the app's existing move prompts and reply cleanup. Each pair changed one fact to check that the advice changed with it. The tasks were to summarize a next step, propose a small test, or leave an idea parked. One reviewer applied a fixed rubric.

## What changed after integration

The first end-to-end run exposed a miss. Qwen repeated a rule about waiting for approval even after the note said that approval had happened. A follow-up prompt explicitly asks whether a stated condition is still pending or already satisfied.

The revised prompt distinguished waiting from proceeding in all four staged checks, including two fresh cases on a different topic. All four saved a reply and left the original text intact with zero automatic commitments. The full round trips took 61–73 seconds. The original pair helped shape the change, so only the two fresh cases count as a holdout.

Deep Review is an explicit, optional move. The reply is saved in the thread for the person to use. The staged check verified that the original notes remained intact and no item was promoted automatically. The app suite passed 505 tests and the related backend suites passed 38. These are staged laptop results. An installed phone and live deployment were outside the test.
