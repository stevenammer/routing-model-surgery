# Tell the model which choices pass


**Correction, December 29, 2026:** Most of the advantage came from cases where code already knew the answer.

Told beat silent blocking, 326 to 291 of 400, but 30 of the 35 extra right answers came from the 100 cases where only one option passed. Plain code already knows the answer there, so no model is needed. In all 46 of those cases it missed, blocked asked for help. It never picked a wrong option. With two or three passing options, where a model has to choose, told led 162 to 157 of 220, and the range crosses zero. Blocked never told the model which letters were gone. This compares telling with silent blocking, not two ways of giving the same information.

I'd now let code answer when none or one passes, tell the model which options pass when two or more do, and block the rest as a safety net. Applying that rule to the saved answers gives 342 told, 337 blocked and 344 both, of 400. I worked this out afterward from saved answers. It wasn't a new run. My written guess was that blocking would win, and I was wrong.

The earlier [8-case pilot](../eligible-actions/README.md) held up in direction: blocking beat nothing by 25 points in this follow-up. The pilot never tested telling.

Each invented case has three options, a preference, and a check for which options pass. The model can also ask when no option passes. Open means it sees the numbers and can pick any answer. Told adds the check's findings. Blocked restricts its answer to passing options or ask. Both tells it and restricts it. The table shows correct answers for Qwen.

| Options that pass | Open | Told | Blocked | Both |
| --- | ---: | ---: | ---: | ---: |
| 0 | 23/80 | 80/80 | 80/80 | 80/80 |
| 1 | 24/100 | 84/100 | 54/100 | 83/100 |
| 2 | 67/120 | 87/120 | 80/120 | 88/120 |
| 3 | 77/100 | 75/100 | 77/100 | 76/100 |

Where two or three options pass, telling and blocking couldn't be told apart: blocked minus told was -2.3 points (-7.3 to +2.3). The ranges come from resampling paired cases 2,000 times.

Both together adds a guarantee within this test: 0 picks of a failing option, against 5 for telling alone. It didn't add meaningful accuracy over telling alone.

When the check itself was wrong on 80 cases, each way got 40 right, down from 68 told and 63 blocked when the check was right on those same cases. Neither way saves you from a bad check. Plain code that takes the first listed passing option gets 272 of 400, because it can't read the preference.

LFM2.5 8B chose ask nearly every time, however it was asked: 399 to 400 of 400 responses. Its result is unusable for comparing these ideas. The [maker says](https://docs.liquid.ai/lfm/key-concepts/thinking) this model always thinks and has no off switch. My run shut thinking off by hand and forced a one-letter answer. That's the likely cause, not a tested one.

The general idea isn't new: see [this report](https://mer.vin/news/vllm-choice-picks-valid-but-wrong-labels-the-model-never-saw-them/), [this paper](https://arxiv.org/abs/2610.35328), and [this paper](https://arxiv.org/abs/2502.09061).

These were 400 invented cases made from templates, with 8 note wordings, one run, one usable model, and one-letter answers. The ranges are probably a bit narrow. AI agents ran the test. The results don't establish how these approaches would perform in a live system.

[Written rules and guess](RULES.md) · [Cases](cases.py) · [Scoring](score.py) · [Run](kaggle_run.py) · [Results](result.txt) · [Check this page](check.py)
