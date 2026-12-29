# V10. Can we tell from inside a small model that the answer isn't in the text?
Written December 28, 2026, before any V10 run.

**Why it matters.** In the find-in-file test, Qwen3.5 4B made something up on 29% of questions the paper doesn't answer. Overnight jobs read files the same way.

**The honest rival.** The model already gives its own probability of starting its reply with NOT. A cutoff on that number costs one line of code. Looking inside has to beat it, or it isn't worth having.

**Data.** QASPER, public. Only papers over 7,500 characters, shown with "find" text exactly as in the find test, same instructions. Two kinds of question: every marker said the paper doesn't answer it ("missing"), or it has marked evidence and all of it is in the text shown ("there"). Questions whose evidence got cut out are left out, because then the right answer is unclear.
- Learning papers: from the training file. All missing questions and up to three times as many "there" questions, split by paper: 65% to learn, 35% held back for the test.
- Test: the held-back papers plus the whole dev file. No paper is in both.

**Three scores for "missing":**
1. own word: the model's log probability of the first token of NOT SAID.
2. word match: how weakly the question's words match the best passage (plain code, no model).
3. inside: a logistic probe on the last token's hidden state. The block and the strength of the penalty are chosen by 5-fold cross-validation inside the learning papers only, grouped by paper.

**Main question.** AUROC on the test, probe minus own word. Whole papers are resampled 2,000 times.
**Yes** if the gain is at least 0.03 and the 95% range is above 0. **No** if the range tops out below 0.03. Otherwise **can't tell**.

**What it means in practice.** For each score, set the cutoff on the learning papers so that 10% of "there" questions are refused. Report on the test: missing questions caught, and good questions refused.

**Controls.** The same probe with shuffled labels (should be about 0.5). The probe with only the question's length and the text's length. The probe against own word plus word match together.

**Surgery, reported but not pass or fail.** On 120 test questions, half missing: add the probe-free direction (average "missing" state minus average "there" state from the learning papers) at the chosen block, to the last token only, at 1, 2 and 4 times the gap between the averages. Compare with raising the NOT token's score by hand until the same share of good questions is refused. If the hand-raised score catches as many, surgery added nothing.

**Precision.** Half precision (FP16). Any non-finite number stops the run.
**Guess:** the probe wins by 0.03 to 0.08. Steering ties the hand-raised score.

**Fixed December 28, 11 PM, before the run:** the 10% cutoffs are now set on 30% of the learning papers that the scored probe wasn't trained on (a second model spotted that the first version mixed two score scales). The main question is unchanged.
