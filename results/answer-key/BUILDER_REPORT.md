READY FOR CLAUDE Dec 30, 2026 8:08 PM ET

# D39: surgery on a model with an answer key

## Bad news first
**Our cut names the wrong layer on the clean compiled model.** Swapping the last token's vector flips all 64 answers from the very first sublayer (block 0, attention). The key says the decision is written at sublayer 5 (block 2, MLP). Why: the swap carries the raw count the decision is later built from (one entry differs there, by 0.5). It finds where the ingredients first sit, not where the decision is made.

**And V13's own rules would have thrown the run out.** The random control flips 2 to 28 of 64 (limit: under 4), so no copy counts as usable.

## Build
A RASP routing rule (two flags and a rule token give a letter), compiled by Tracr. 192 of 192 right, same as plain Python. Sublayers are numbered from 0; attention and MLP alternate, so block = sublayer ÷ 2.
Key, written from the compiler's labels before any cut: decision at sublayer 5, letter at 7, computed at every position.

## Answers
| Question | Result |
|---|---|
| 1. Does the first flip match the key? | **No.** Sublayer 0, key 5. Same on a second panel |
| 2. V13 onset rule | Says sublayer 0 on the decision edit and the letter edit: early |
| 3. Noise | Never right to begin with. It stays at sublayer 0 while the model works. The model itself starts breaking at noise of 0.0001 |
| 4. Two routes | A whole-vector swap does not miss. A cut on one route alone flips 32 of 32 one way and 0 of 32 the other |

- The decision edit does stop working exactly when the letter is written (flips 64 through sublayer 6, 0 at 7). The **last** flip was informative; the first was not.
- Swapping only the decision's own entries flips at sublayer 5 and not before. That uses the key, so it isn't a test of our method. It shows the model and key agree.
- The one-route-only cut also uses the key. It shows redundancy **can** hide a route from a single cut. It doesn't show that's why V4 got 0 of 128.

## Controls
Matched control: 0 flips, but it's empty here (both prompts give the same last-token vector). Old control: 0. No-op: 0. Random: fails, as above.

## Rival
Plain Python: right on everything and about 550 times faster. It wins.

## What this means
A first-flip or onset layer shows where swapping **starts to matter**. It can't by itself show where a decision is computed. V13's claim should be worded that way. This doesn't show V13's number is wrong: a compiled model is far tidier than a trained one, and its one-hot entries make the random control behave differently.

## My guesses, written first
1 wrong. 2 right (the letter edit's onset came early, though far earlier than I pictured). 3 wrong (I said 0.001 would be fine; it breaks the model). 4 wrong for the whole swap, right for a single route.

## Limits
One small rule, two programs, one seed of prompts per panel. One author wrote the build and the cut; the cut code reads no key, but it isn't an independent blind test. Noise is on program one only, 5 seeds a step. No PyTorch: the cuts run in numpy, which matched Tracr's answers on 192 of 192.

## Install
Tracr from github.com/google-deepmind/tracr (commit 9ce2b8c) with the packages it lists, in a private environment on my cloud computer. Nothing on your devices.
