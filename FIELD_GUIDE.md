# Routing Model Surgery

## A field guide to a brain operation that changed nothing, and why that's the useful part

*AI-assisted editorial draft. Reporting cutoff is December 2, 2026, through the verified V2 causal experiment. The pinned historical sources below cover V1 and the original V2 protocol. The V2 results page carries the later receipts. Everything in the experiment is synthetic. [Current V2 status](results/v2/README.md).*

## 1. The question behind the knife

Small AI models can run on a laptop. Big ones live in the cloud. Somewhere in between sits a router that has to decide, for each request, whether the local model can handle it or whether it needs to go out to a bigger one.

Most people fix a bad router the usual way. They retrain it, or they write more rules. This project asks a stranger question. When a small model makes that local-or-cloud call, is there a particular place inside it where the decision lives? And if there is, could you edit that one place instead of retraining the whole thing?

That's the "brain surgery" in the title. It's a fair name and a slightly dramatic one. The actual first operation is much less cinematic: swap one internal number-list in the middle of a run and see whether the answer changes.

## 2. What was promised before anyone looked

The experiment was preregistered. That means the rules for success were written down and frozen before the scored run, so nobody could shop for a flattering result afterward.

The setup is small and invented. A pinned public model, Qwen3.5-0.8B, sees 96 made-up capability pairs across 24 template families. In each pair, one capability flips whether the right answer is local or cloud. Eight families fit a probe and pick a layer. Sixteen are held out and never touched until scoring. The [README](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/README.md) describes the design.

The intervention is an activation patch. During a run, you take the internal state from a matched example where the decision went the other way and drop it into the example you're testing. The base weights stay intact. The real patch is compared against a do-nothing patch, a random direction of the same size, and a matched donor with the same decision. If the real patch beats the strongest of those, you've found something. If it doesn't, you haven't.

## 3. What V1 found

Nothing moved.

The run happened on December 1, 2026, on a single Tesla T4 in a time-capped Kaggle session, using the frozen model and fixture hashes. The development probe read the task at 75.0%, 75.0% and 68.75% accuracy at the three candidate sites. A fixed tie-break picked block 5 before any held-out scoring.

On the 128 held-out comparisons across 16 families:

- Decisions flipped toward the donor: **0 of 128**.
- Decisions flipped away from it: 0 of 128.
- Families where the patch beat the strongest control: **0 of 16**. The mean advantage was −0.00328 logits, which is a rounding error with a minus sign on it.
- The do-nothing patch had a maximum margin error of 0, so the plumbing worked as a no-op should.

The gate was missed. The [V1 write-up](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/results/v1/README.md) says so in its first paragraph and doesn't hedge it. You can check the numbers yourself: `python3 verify_receipt.py results/v1/receipt.json` recomputes the score from the synthetic measurements in the [receipt](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/results/v1/receipt.json). I didn't run it for this guide.

## 4. The null result is the story

Here's why this isn't a failed project. The experiment was built to be able to fail, and it did, cleanly.

Two other numbers explain why. Without any patch, the model picked the right route 42.2% of the time (27 of 64) when a needed capability was missing, and 76.6% (49 of 64) when everything was available. Changing a harmless, irrelevant bit flipped 8 of 128 decisions. So the starting model wasn't really making the decision reliably. Operating on a decision that isn't there doesn't do much.

The write-up draws a narrow conclusion. This was one checkpoint, one task, one token position and one chosen layer. The probe could read some task information at its site, but the transplant gave no evidence that the site controlled the routing choice. The configuration stops there under the frozen rules. A persistent weight edit was never tried, because the first test didn't earn it.

The V2 write-up adds an honest note of its own. In V1 the pivotal flag always appeared first in the display, and the main distractors were inactive. Those leave shortcut explanations open. That's a flaw in the test design, named by the project itself.

## 5. What the Lean proofs prove, and what they don't

The repository carries four small Lean files. They're checked mathematics, not model results. [Here's the plain version](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/README.md).

**They prove:**

- In an abstract routing policy, a learned preference can't override scope, provider eligibility or reserved budget. Whatever the model prefers, a cloud route requires every gate to be open. A counterexample shows what goes wrong if you remove the scope gate. ([RoutePolicy.lean](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/formal/RoutePolicy.lean))
- In a two-tier cascade, each accepted error is counted once, at the first tier that accepted it. On a complete paired trace, a local-first policy's success change against always-cloud equals local-only wins minus local-only losses among requests kept local. (Same file.)
- A rank-one projection removes a unit direction in exact arithmetic, leaves orthogonal readouts alone, and is idempotent. Every column of the resulting weight change is a multiple of the same direction, so its rank is at most one. This holds for rational vectors in any finite dimension. ([Projection.lean](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/formal/Projection.lean), [VectorProjection.lean](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/formal/VectorProjection.lean))
- For the V2 panels, flipping one required flag changes the active-flag count by exactly one, and counting active flags alone can't classify a pair of count-matched cases. ([CapabilityCounts.lean](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/formal/CapabilityCounts.lean))

**They don't prove anything about neural quality.** They say nothing about whether the real model has such a direction, whether editing it helps routing, how later nonlinear layers behave, floating-point error, or anything in production. The README says it directly: the projection math doesn't establish that the chosen direction improves routing. The model and the evaluation have to answer that, and V1's answer was no. I didn't rebuild the proofs for this guide. The repository gives `lean formal/RoutePolicy.lean` and its siblings (Lean 4.36.0) as the way to check.

## 6. V2: qualify the model before operating on it

V2 is the response to V1's lesson. The first run wrote an adapter, but all twelve of its B matrices were zero. The saved adapter makes zero change to the base weights. That makes the run an invalid test of a trained adapter. The [V2 audit](results/v2/README.md) records the failed training run that held up the causal experiment.

The plan, from the [V2 protocol](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/v2/README.md):

- Train one small adapter (rank-8 LoRA on the attention query and value projections) for exactly two epochs, then freeze it with a hash. No tuning on the competence data.
- Use 56 disjoint synthetic families: 24 training, 8 development, 8 competence-only, 16 causal. Every pair appears with both answer mappings, and the relevant bit sits at all four positions.
- Add a count-matched panel where the active-flag count is the same for both routes, so a counting shortcut can't pass.
- The adapter has to hit at least 90% in each route-by-key cell of the main and same-count panels, at least 85% on complete pairs, and at most 5% changes under irrelevant-bit toggles. Ties count as wrong.
- Only a model that clears that gate may enter a separate, locked intervention run on the 16 causal families. The competence runner never opens the causal split.

The [amended protocol](v2/README.md#december-2-amendment-verify-the-optimizer-engaged) changes precision and checks that the optimizer moves weights on its first step. It also checks the final adapter's effect on training-only logits before opening competence. In the eight-example canary, loss fell from 0.722408 to 0.000686, and all 12 B matrices changed on the first AdamW step. [Canary receipt](results/v2/canary-receipt.json)

A separate replay reproduced the failure on the original batches. All 478 FP16 backward passes produced nonfinite gradients, so GradScaler skipped every AdamW step. The first batch still produced nonfinite gradients when run without loss scaling. [Precision replay](results/v2/README.md#precision-replay)

The repaired run completed 478 optimizer steps. Mean training loss fell from 0.074214 to 0.00000119, and all 12 saved B matrices were nonzero. The adapter got 64 of 64 in every competence cell and 128 of 128 complete pairs. Flipping an irrelevant bit changed zero of 256 decisions. The adapter cleared the preregistered gate for the separate intervention. [Qualification result](results/v2/README.md#attempt-2-qualification-passed)

The development probe picked block 17 before the causal set was opened. On 16 fresh families, the adapter made all 512 clean decisions correctly. Swapping the single vector flipped zero decisions. None of the 16 families had a positive mean edge over the strongest control, and the mean edge was −0.008815 logits. The no-op matched the original exactly, and substituting the full block output matched the donor exactly. One irrelevant-bit toggle changed a decision. The single-vector transplant missed the causal gate with a fully competent starting model on this panel. [Causal result](results/v2/README.md#causal-intervention-gate-missed)

## 7. Everything here is made up on purpose

The fixtures are invented capability flags and templates. The notebook makes no live routing calls and reads no personal data. That's a feature for sharing and a limit on meaning. The README says that even a pass would be evidence about a stated synthetic policy. Calling it useful for a real router would need paired local and cloud outcomes on held-out real requests, judged by one rule. That hasn't been done.

## 8. What to take from it

Find where a decision lives before editing it. Write the pass line before you run. Test the starting model before you test the surgery. Publish the zero.

The repaired adapter learned the synthetic task. Both experiments recorded zero held-out decision flips from the single-vector transplant.

### Receipts

The historical links below pin commit `3ab2bcf`. [V2 result files through the current cutoff](results/v2/README.md)

- [README: claims, run commands, limits](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/README.md)
- [V1 result](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/results/v1/README.md), [locked site](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/results/v1/locked-site.json), [verified summary](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/results/v1/verified-summary.json), [synthetic receipt](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/results/v1/receipt.json), [receipt checker](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/verify_receipt.py)
- [Experiment notebook](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/routing_causal_patch.ipynb), [fixtures](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/fixtures.py), [intervention code](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/intervention.py)
- Proofs: [RoutePolicy](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/formal/RoutePolicy.lean), [Projection](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/formal/Projection.lean), [VectorProjection](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/formal/VectorProjection.lean), [CapabilityCounts](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/formal/CapabilityCounts.lean)
- V2: [protocol](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/v2/README.md), [manifest](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/v2/manifest.json), [competence runner](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/v2/competence.py), [qualification checker](https://github.com/stevenammer/routing-model-surgery/blob/3ab2bcfd88e72393a7de2c21e305401e05927453/v2/verify_qualification.py)
- Not run for this guide: the notebook, the Lean proofs, the unit tests, and the receipt checker. Numbers above are quoted from the files.
