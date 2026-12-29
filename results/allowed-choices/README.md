# Tell the model which choices pass

When plain code already knows which choices can't be done, should you tell a small model, or stop it from picking them? For Qwen3.5 4B in this test, tell it. Told got 326 of 400, blocked got 291, open got 191, and both got 327. Told beat blocked by 8.8 points (range 4.8 to 12.8). My written guess was that blocking would win, and I was wrong.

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

LFM2.5 8B chose ask nearly every time, however it was asked: 399 to 400 of 400 responses. Its result is unusable for comparing these ideas. I don't know why yet. The run forced a one-letter answer.

These were 400 invented cases with 8 note wordings, one run, one usable model, and one-letter answers. AI agents ran the test. The results don't establish how these approaches would perform in a live system.

[Written rules and guess](RULES.md) · [Cases](cases.py) · [Scoring](score.py) · [Run](kaggle_run.py) · [Results](result.txt) · [Check this page](check.py)
