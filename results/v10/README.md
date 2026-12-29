# V10. Can the model tell when the paper doesn't have the answer?

When a paper doesn't contain the answer, can you tell from inside Qwen3.5 4B better than from the model's own word? Own word means the model's probability of starting its reply with NOT, a number it already gives us.

**Can't tell, and it's not worth building on this evidence.** AUROC, a measure of how well a score ranks missing answers above answerable ones, was 0.893 for own word and 0.911 for inside. The gain was 0.018, with a locked range of 0.002 to 0.036. The rule written first asked for at least 0.03. Most of the range is under that, and a little is over it. That's can't tell, not no. My guess was a win of 0.03 to 0.08, and that didn't happen.

With no cutoff, the model refused 77.1% of questions the paper doesn't answer and 12.8% of those it does. The table below was made after seeing the result. It compares the shares of missing answers caught at equal shares of good questions refused. Ranges are for the difference in percentage points, using resampled papers. Every range includes zero.

| Good questions refused | Own word caught | Inside caught | Difference, range |
| ---: | ---: | ---: | ---: |
| 5.0% | 58.8% | 58.2% | -0.7 (-9.6 to +9.7) |
| 10.0% | 73.2% | 73.2% | +0.0 (-7.1 to +10.7) |
| 12.8% | 76.5% | 82.4% | +5.9 (-3.8 to +12.3) |
| 15.0% | 81.7% | 84.3% | +2.6 (-3.4 to +11.1) |
| 20.0% | 84.3% | 88.9% | +4.6 (-2.0 to +9.1) |

The locked version's cutoffs drifted. Aimed at 10% good questions refused, own word gave 10.2% and inside gave 14.2%. Their 73.2% and 85.0% caught aren't a fair comparison.

I also pushed the model's state toward “missing” at block 17, last token, on 120 test questions. Before any push, it refused 83.3% of missing and 15.0% of good questions. The hand-raised comparison simply raises the NOT score to the same share of good questions refused. The push never caught more than the hand-raised score.

| Push strength | Good refused | Missing caught, push | Missing caught, hand-raised |
| ---: | ---: | ---: | ---: |
| 1x | 23.3% | 83.3% | 90.0% |
| 2x | 36.7% | 91.7% | 93.3% |
| 4x | 90.0% | 100.0% | 100.0% |

Word match alone scored 0.665 AUROC, lengths alone 0.520, and shuffled labels 0.417. That was one shuffle, and it isn't exactly 0.5.

The limits: one model, one question set, QASPER research papers, and 153 missing and 716 answerable test questions. Answerable questions were included only when all their marked evidence was in the text shown. The reader looked only at the last token, and was linear. AI agents ran the test. The saved inner states, about 230 MB, aren't in the repo, so recheck2.py can't run from the repo alone. recheck.py and check.py can.

Reading “can't answer” from inside a model isn't new. See [Slobodkin et al. 2023](https://arxiv.org/abs/2310.11877) and [Lavi, Milo and Geva](https://arxiv.org/abs/2509.22449). An AI literature search didn't find anyone comparing it with the model's own-word cutoff on documents. That isn't proof nobody has. The question set is [QASPER, Dasigi et al. 2021](https://aclanthology.org/2021.naacl-main.365).

[Written rules and guess](../../v10/PROTOCOL.md) · [Code that ran](../../v10/kaggle_run.py) · [Results](v10.json) · [Independent recheck](recheck.py) · [After-the-fact recheck](recheck2.txt) · [Check this page](check.py)
