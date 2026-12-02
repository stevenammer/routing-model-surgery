# V2 qualification results

## Attempt 1: invalid training run

The completed run saved an adapter with twelve all-zero B matrices. All 221,184 saved B coefficients were zero. Every targeted matrix was in a language-model attention layer. Since the LoRA update is proportional to `BA`, the effective update was zero. All reported adapted and base counts matched, including 10/128 fully correct pairs. This attempt establishes no trained-router competence result. The causal split was absent from the run. [Archived attempt receipt](attempt-1-receipt.json)

| Artifact check | Finding |
| --- | ---: |
| Language-model B matrices saved | 12 |
| B matrices with any nonzero entry | 0 |
| Fully correct competence pairs, both reported arms | 10/128 |
| Irrelevant-bit flips, both reported arms | 15/256 |

The [dated protocol amendment](../../v2/README.md#december-2-amendment-verify-the-optimizer-engaged) changes training precision and adds checks for nonzero gradients, a real weight update, and a measurable logit change before competence scoring. The sealed causal experiment remains gated.

## Training-only canary

The FP32 check passed on a Tesla T4. Over 12 AdamW steps on a fixed batch of eight training examples, loss fell from 0.722408 to 0.000686. The first step had gradient norm 1.406006, and all 12 B matrices received nonzero gradients and changed. The maximum difference between enabled and disabled logits was 7.686164. The package included only the frozen training split. [Canary receipt](canary-receipt.json)

## Precision replay

A training-only replay used the same Tesla T4 GPU model, checkpoint revision, PyTorch, Transformers, PEFT, and batch order as the invalid run. The replay reproduced its mean losses exactly (0.67053386 and 0.67048348). A post-step hook counted **0 actual AdamW updates across 478 attempts**. Every backward pass produced nonfinite LoRA gradients. At the first attempt, 10 of 12 B matrices had nonfinite gradients. The scaler reached zero after attempt 166, and every B matrix remained zero. Without scaling, the first FP16 batch still gave nonfinite gradients in 10 of 12 B matrices. The replay read only training examples and did not produce a candidate for competence scoring. [Per-batch replay receipt](precision-replay.json) · [Replay patch](precision-replay.patch)

To reproduce on a CUDA GPU with the same packages, apply the [replay patch](precision-replay.patch) to the archived runner at `01cf390` in a scratch directory. Run the patched `v2/competence.py` with the frozen training JSONL, the V2 manifest and an output directory. The patched runner opens only `train.jsonl`.

## Attempt 2: qualification passed

The preregistered FP32 repair completed two epochs on 1,912 unique training prompts on a Tesla T4. Mean training loss fell from 0.0742142 to 0.00000118772. The first step changed all 12 B matrices. The verifier checked 478 optimizer steps, all 12 saved B factors with nonzero coefficients, and a maximum enabled-versus-disabled training logit delta of 10.8264.

| Competence measure | FP32 base | Frozen adapter | Required |
| --- | ---: | ---: | ---: |
| Weakest main route-by-key cell | 4/64 | 64/64 | ≥58/64 |
| Weakest count-matched route-by-key cell | 3/64 | 64/64 | ≥58/64 |
| Complete main pairs correct | 13/128 | 128/128 | ≥109/128 |
| Decisions changed under irrelevant-bit toggles | 10/256 | 0/256 | ≤12/256 |

The adapter scored 64/64 in each cell of all three panels (768/768 overall). The FP32 base comparison used the same runner with the adapter disabled. The saved adapter SHA-256 is `74379dd31c9919ec28709000c37d597acf73b15350e95214a96d014a4b26ae96`. The qualification package excluded the causal rows. [Qualification receipt](qualification/competence-receipt.json) · [Verified summary](qualification/verified-summary.json)

From the repository root, run `python3 v2/verify_qualification.py results/v2/qualification v2/manifest.json` to check the score and adapter hash.

## Causal intervention: gate missed

The verified adapter made all 512 clean decisions correctly across 16 fresh causal families. The preregistered single-vector transplant changed **0 of 512** decisions. It cleared the plumbing controls and missed the causal effect gate.

The development probe scored 65.625%, 90.625%, and 92.1875% at blocks 5, 11, and 17. The fixed selection rule locked block 17 before opening the causal panel. The run used one Tesla T4 in FP32. [Execution lock](../../v2/CAUSAL_LOCK.md) · [Selected site](causal/locked-site.json)

| Held-out measurement | Result |
| --- | ---: |
| Correct unpatched decisions, escalate-to-local cases | 256/256 |
| Correct unpatched decisions, local-to-escalate cases | 256/256 |
| Flips toward / away from the donor | 0/512 / 0/512 |
| Families with positive mean edge | 0/16 |
| Mean patch margin edge over the strongest primary control | −0.008815 logits |
| Mean edge, escalate-to-local / local-to-escalate | −0.013468 / −0.004162 logits |
| Maximum no-op margin error | 0 |
| Maximum full-output donor logit error | 0 |
| Decisions changed by an irrelevant-bit toggle | 1/512 |

Replacing the entire selected block output reproduced the paired donor's forced logits in every case. Replacing only the vector at the delimiter yielded no decision flips and no positive families despite the clean model's competence. This bounds the result to one checkpoint, site selection, token position, and intervention on the synthetic task. The run stops at the failed causal gate.

From the repository root, run `python3 -m v2.verify_causal results/v2/causal v2/manifest.json` to recompute the effect and control metrics. [Causal receipt](causal/intervention-receipt.json) · [Verified summary](causal/verified-summary.json)
