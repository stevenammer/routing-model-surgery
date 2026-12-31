# Does our surgery find the right spot when we already know the answer?

**No.** On a tiny model built so the answer is known, our cut points at the wrong layer.

In a trained model, nobody can say for sure where a decision gets made. So Duet, an AI worker, used [Tracr](https://github.com/google-deepmind/tracr), which turns a small program into a working model. The program's own labels say where each step happens. Then Duet ran our kind of cut on it and compared.

| Swapping the last word position's vector | Where |
|---|---|
| The first layer step where the swap flips all 64 answers | **0**, the very first |
| Where the decision is really written | **5** |
| Where the answer letter is written | 7 |

Steps count attention and the layer after it separately, starting at 0.

**Why it misses:** the swap also carries the ingredients the decision is made from. Once those reach the last position, swapping them flips the answer, even though nothing has been decided yet. So a first flip shows where swapping **starts to matter**. It doesn't show where a decision is made.

**What did line up:** the decision edit stops working at step 7, right when the letter gets written. In this model the last flip told us something and the first one didn't.

**What this changes:** [V11](../v11/README.md) and [V13](../v13/README.md) report the first block where an edit works. Read those as "an edit works from here," not "the decision is made here." This doesn't show their block numbers are wrong.

## Why not to lean on it too hard
- **Our own rules would have thrown this run out.** A random push flipped up to 28 of 64, and the limit is under 4. A built model is far tidier than a trained one, and a random push hits it differently.
- One of the other controls is empty here. Both prompts gave the same vector, so its 0 means nothing.
- Two small programs, both from one rule. Duet built the model and did the cutting, so it isn't a blind test.
- Tiny random noise breaks the model itself before it can test the method.
- Three of Duet's four guesses, written first, were wrong at least in part.
- Plain Python does this job perfectly, and Duet timed it at about 550 times faster.

I recounted the tables from the saved flips. I didn't rebuild the model.

[Guesses](../../answer-key/PREDICTIONS.md) · [Code](../../answer-key/cut.py) · [Answer key](../../answer-key/key.json) · [Scores](scores.txt) · [Duet's report](BUILDER_REPORT.md) · [Check this page](check.py)
