# Part 2: do small models answer better with find?
Written December 28, 2026, after part 1 (29.4% to 61.0% with all the evidence in view) and before any model answered anything.

**Models.** Qwen3.5 4B (the same file as the laptop's, checked by fingerprint) and LFM2.5 8B Q4_0 (the kind the Oracle box runs first for overnight jobs). Temperature 0, no thinking. Free Kaggle graphics chips. Public papers only.

**Five ways**, every part 1 question:
- none: no paper. What it already knows or guesses.
- today: first 6,000 and last 1,500 characters.
- find: same space, passages matching the question, picked by plain code.
- asks: starts with today's cut. The model may ask to FIND words, twice, 4,000 characters each. This is OpenResearcher's idea: the model does the looking.
- exact: only the paragraphs a person marked. The best these models can do.

Plus the questions every marker said the paper doesn't answer: today, find, asks. The right reply there is NOT SAID.

**Score.** The question set's own word-overlap score (0 to 100) against the closest human answer. NOT SAID counts as "unanswerable". No model judges anything.

**Find wins if, for both models,**
1. it scores at least 5 points over today, and the 95% range (resampling whole papers) stays above 0, and
2. on questions with no answer in the paper, it makes something up no more than 10 points more often than today.

If it only holds for one model, it's a mixed result and I say so. "Asks" is reported against find the same way, but it isn't needed for the win.
**Guess:** find +10 on both. Asks lands between today and find, because small models are poor at knowing they should look.

**Restart, December 28, 5:20 PM.** The first run stopped before any model loaded: two copies of the graphics driver were mixed. The script now tries one copy at a time. Questions, prompts, models and scoring are unchanged.
