# Routing model surgery

New here? The [field guide](FIELD_GUIDE.md) tells the story in plain English: what I built, what broke, and where to check me.

Can a targeted change inside a small language model improve the decision to answer locally or escalate? This research pairs a controlled neural intervention with exact routing and linear algebra proofs.

## The answer, at a glance

![Results: V1 flipped 0 of 128 decisions on an untrained model; V2 trained the model to 512 of 512 correct, and the surgery still flipped 0 of 512](docs/results-at-a-glance.png)

- **The model really makes the decision.** After training (V2), it routed 512 of 512 held-out cases correctly.
- **One edit doesn't move it.** Swapping the single internal vector the rules picked in advance flipped 0 of 512 decisions, and 0 of 16 test families beat the controls.
- **V3 tested other positions in the same block.** The final-token transplant flipped 96/96 decisions and met the locked gate. The crossed-donor result was letter-leaning. [V3 results and Lean certificate](results/v3/README.md)

## Every version, one row each

Of 14 versions, four came out yes, five no, two can't tell, and three split. Each number sits beside its control, meaning the same kind of edit where nothing should happen.

| | Question | Main number, and its control | Verdict |
|---|---|---|---|
| [V1](results/v1/README.md) | Does copying one internal vector flip the choice? | 0 of 128 flipped | no |
| [V2](results/v2/README.md) | Can training teach the choice, and does one vector then flip it? | Trained: 768 of 768 right. Copied vector: 0 of 512 flipped | training yes, vector no |
| [V3](results/v3/README.md) | At block 17, which word position flips it? | The last one: 96 of 96. It was the answer letter, not the decision: decision-only edits flipped 0 of 96 | yes |
| [V4](results/v4/README.md) | Does one swap work before the model sees which letter means what? | 0 of 128 at each block. Answer-letter control: 125 of 128 | no |
| [V5](results/v5/README.md) | Can a decision move between two situations? | Scheduling: 347 of 360. In Qwen: 0 of 64, and changing the real input flipped 64 of 64 | scheduling yes, Qwen no |
| [V6](results/v6/README.md) | Can a decision be translated between two sentence models? | 35 and 12 of 117. The model's own edit: 117 of 117 both ways | no |
| [V7](results/v7/README.md) | Can the caller's intent be reused when only the calendar changes? | 30 against 32 of 48, and 34 against 33. Half the model calls | no, missed the quality limit |
| [V8](results/v8/README.md) | Does checking for changes stop the wrong prepared audio? | 72 of 72 right. Always playing it: 16 of 72 | yes |
| [V9](results/v9/README.md) | Where does the decision travel? | A wide edit after the flags at block 14: 64 of 64. Random edit: 0 | yes for the wide spot |
| [V10](results/v10/README.md) | Does reading inside beat the model's own refusal score? | 0.911 against 0.893. It needed a gain of 0.03 | can't tell |
| [V11](results/v11/README.md) | Is the last word position where the decision turns into a letter? | Block 14: decision edit 61 of 64, letter edit 0. Block 15: decision 0, letter 53. Controls 0 | yes, for where an edit works |
| [V12](results/v12/README.md) | Does V11 repeat, and does the spot move if training moves? | It repeated on new starts. Too few usable copies to settle the rest | repeat yes, the rest can't tell |
| [V13](results/v13/README.md) | Does the letter always start at block 15? | 10 of 12 new copies. Controls flipped nothing | can't tell |
| [V14](results/v14/README.md) | Does the model need the direction that flips it? | Taken out: 63 of 64 still right, with 57% of the firmness (33% on "local" answers). Added: 59 of 64 flipped. Random change: 64 right | no |

**What V9 to V13 don't show.** They show where the answer can be changed by an edit. They don't show that the model needs that direction. V14 found the block 14 one isn't needed for the right answer. It didn't test the ones at block 15. Recent work found edits that pass this kind of test for the wrong reason ([parasite features](https://arxiv.org/abs/2611.26711)), and that the best direction for reading a fact often isn't the best one for changing it ([reading and pushing](https://arxiv.org/abs/2611.19499)). V14 took the direction out instead of adding to it.

**Tried on a model where the answer is known, our cut named the wrong layer.** It found where the ingredients first show up, not where the decision is made. So "first works at block 15" means an edit works from there on. [Answer-key test](results/answer-key/README.md)

## Other tests here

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
