# Routing model surgery

New here? The [field guide](FIELD_GUIDE.md) tells the story in plain English: what I built, what broke, and where to check me.

Can a targeted change inside a small language model improve the decision to answer locally or escalate? This research pairs a controlled neural intervention with exact routing and linear algebra proofs.

## The answer, at a glance

![Results: V1 flipped 0 of 128 decisions on an untrained model; V2 trained the model to 512 of 512 correct, and the surgery still flipped 0 of 512](docs/results-at-a-glance.png)

- **The model really makes the decision.** After training (V2), it routed 512 of 512 held-out cases correctly.
- **One edit doesn't move it.** Swapping the single internal vector the rules picked in advance flipped 0 of 512 decisions, and 0 of 16 test families beat the controls.
- **V3 tested other positions in the same block.** The final-token transplant flipped 96/96 decisions and met the locked gate. The crossed-donor result was letter-leaning. [V3 results and Lean certificate](results/v3/README.md)

**V4 on Kaggle:** changing one vector before the answer mapping flipped 0/128 routes at each tested block. The final-token letter control flipped 125/128. [V4 results, Lean certificate and Colab notebook](results/v4/README.md)

**V5:** an aligned intent change transferred without the donor’s appointment in 347/360 synthetic scheduling tests. Qwen's early fact edits moved the route, and the primary post-fact test missed its gate. [V5 results and Lean checks](results/v5/README.md)

**V6:** translating a decision between two different sentence encoders didn't beat the recipient's own intent edit. [V6 results](results/v6/README.md)

**V7:** on the N100, reusing the caller's intent cut repeat model work when only the calendar changed, but neither small local model cleared the quality gate. [V7 results](results/v7/README.md)

**V8:** checking for calendar and conversation changes before playing prepared audio got 72/72 expected publications or suppressions in a synthetic replay. Playing the old clip unconditionally got 16/72. [V8 results](results/v8/README.md)

**V9:** the map suggests the route moves from flag words to the final token before becoming an answer letter. A wider span passed the confirmation gate on new families. [V9 results](results/v9/README.md)

**V11:** the final token held the decision at block 14 and the answer letter at block 15 on fresh families. [V11 results](results/v11/README.md)

**V12:** V11 repeated on new starts, but the locked rules couldn't settle whether the handover stays at the same block when training moves. [V12 results](results/v12/README.md)

**V13:** in ten of twelve new copies the answer letter first becomes editable at block 15. Two started later, and the locked rules call that can't tell. [V13 results](results/v13/README.md)

**V10:** reading inside Qwen didn't clearly beat its own refusal score against the preset target. [V10 results](results/v10/README.md)

**Allowed choices:** telling Qwen3.5 4B which options passed beat silent blocking, 326/400 to 291/400, mostly on cases where code already knew the answer. [Follow-up results](results/allowed-choices/README.md)

**Find in file:** matching words put more evidence in view, but a first-step test found the worker often didn't request the right file. [Results](results/find-in-file/README.md)

**Whole jobs:** opening the file and letting the model think improved results in an overnight worker test. [Results](results/whole-jobs/README.md)

**Whole jobs, second test:** on 102 new jobs, showing the real file path and letting the model think took it from 21 right to 82. Having code open the file as well got 86, too close to call. [Results](results/whole-jobs-2/README.md)

**Same jobs, two Google models:** with the original instructions, the smaller one got 2 of 66 file jobs right, because it guessed the wrong folder. When code opened the file first, it got all 66. The bigger one went from 63 to 66, too close to call. [Results](results/whole-jobs-google/README.md)

## Results

| Claim | Evidence |
| --- | --- |
| A model preference can't override scope, provider eligibility, or reserved budget | Lean proves this in the abstract routing policy for every learned preference. A counterexample shows what happens when the scope gate is removed. |
| Cascades count each accepted error once | Lean proves that a two-tier cascade counts errors at the first accepting tier. |
| A local-first policy's success change is measurable against always-cloud | On a complete paired trace, Lean proves that the difference equals local-only wins minus local-only losses among requests kept local. |
| A rank-one projection removes a unit direction in exact arithmetic | Lean checks removal, orthogonal readout preservation, and idempotence for rational vectors in every finite dimension. It proves every column of the weight delta is a scalar multiple of the same direction, so its rank is at most one. An independent rational-vector test checks the identities over 324 cases. |
| The checkpoint changes its routing decision under the proposed intervention | V1 failed the preregistered gate. The patch changed 0/128 held-out decisions and beat the strongest controls in 0/16 families. [V1 result and receipt](results/v1/README.md) |
| A task-trained adapter can learn the synthetic decision policy | V2 passed qualification with 768/768 competence cases correct, 128/128 complete pairs, and 0/256 irrelevant-bit flips. [V2 qualification](results/v2/README.md#attempt-2-qualification-passed) |
| The V2 single-vector transplant changes a competent model’s decision | V2 missed the causal gate. The unpatched adapter was correct on 512/512 fresh cases. The patch flipped 0/512 decisions and beat the strongest controls in 0/16 families. [V2 causal result](results/v2/README.md#causal-intervention-gate-missed) |

For a unit column vector `u`, the proposed weight edit is `W′ = W − u(uᵀW)`. With activation `s = uᵀWx`, any linear readout `v` changes by `−s(vᵀu)` at that layer. When `v` is orthogonal to `u`, its exact linear readout is preserved. This doesn't establish behavior in later nonlinear layers or prove that the chosen direction improves routing. The model and the evaluation have to answer that.

## Run the checks

With Python 3.10+ and Lean 4.36.0:

```sh
python3 -m unittest -v
lean formal/RoutePolicy.lean
lean formal/Projection.lean
lean formal/VectorProjection.lean
```

## Run the causal experiment

[Open the experiment in Colab](https://colab.research.google.com/github/stevenammer/routing-model-surgery/blob/main/routing_causal_patch.ipynb)

The notebook uses a pinned public Qwen3.5-0.8B checkpoint and 96 invented capability pairs across 24 template families. Within each pair, one capability bit changes the correct route. The two possible answers trade places across pairs. Eight families are for probe fitting and layer selection. Sixteen are held out. The output identifies the selected layer and reports decision margins, flips, errors, and controls. The pinned tokenizer was checked offline against all 96 pivotal and 192 irrelevant-bit pairs.

The first experiment replaces one intermediate state during inference. The base weights stay intact. It compares the true patch with a no-op, a norm-matched random direction, and a matched same-decision donor. A later experiment can test a persistent weight projection on a copy of the model if the causal result survives. [Activation-patching methodology](https://arxiv.org/abs/2309.16042)

A passing result on these fixtures would be evidence about the stated synthetic policy. Production relevance needs paired local and cloud outcomes judged by the same rule on held-out requests. The package contains generated fixtures, source code, and proofs. The notebook makes no live routing calls and reads no personal data. [Checkpoint and model license](https://huggingface.co/Qwen/Qwen3.5-0.8B)

The [V2 protocol](v2/README.md) first qualifies a task-trained decision model against a fixed competence gate.

The [V2 training audit](results/v2/README.md) found a zero-update adapter in the first attempt. A training-only replay traced it to nonfinite FP16 gradients and 478 skipped AdamW updates. A separate FP32 canary confirmed real updates. Full qualification included optimizer and frozen-readout checks before scoring competence.

## More of my work

This is one of ten public projects. The [field guide to my profile](https://github.com/stevenammer/stevenammer/blob/main/FIELD_GUIDE.md) shows how they fit together.
