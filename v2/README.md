# V2: qualify the decision model before intervening

V1 stopped when the frozen checkpoint failed its clean competency gate and the patch changed zero held-out decisions. V1's pivotal flag was always first in the display, and its principal distractors were inactive. Those features leave shortcut hypotheses open. V2 uses a task-trained adapter and checks decision competence separately from a future causal intervention.

## Frozen synthetic panels

The [manifest](manifest.json) contains hashes for 56 disjoint template and vocabulary families. There are 24 training, eight development, eight competence-only, and 16 causal families, with eight requirement/availability pairs per family. Both A/B mappings are included for every pair. The relevant bit is equally represented at all four positions within each family. Distractors vary. The causal comparison changes one required bit while preserving all other flags and the answer key.

A monotone one-bit change gives the locally eligible member of each causal pair one additional active flag. The separate count-matched panel has exactly two active flags for either route, with the lost required flag replaced by a distractor. It checks that counting active flags cannot pass the qualification gate. The irrelevant-bit panel retains the original correct route while toggling a distractor. [Lean proves both the one-bit count change and the impossibility of classifying both count-matched witnesses from cardinality alone](../formal/CapabilityCounts.lean).

## One training run, one qualification gate

Train one rank-8 LoRA on the pinned Qwen3.5-0.8B checkpoint. Only the adapters on the attention query and value projections are trainable. Before reading competence examples, train for exactly two epochs on unique training prompts, batch 8, AdamW at 0.0003, and freeze the adapter with a hash. Development results are descriptive. There is no checkpoint selection or tuning on competence. Compare the frozen adapter and the disabled-adapter checkpoint using the same forced A/B scores.

To proceed, the adapter must achieve at least 90% correct in each route-by-key cell of both the main and same-count panels, both decisions correct in at least 85% of main pairs, and at most 5% changes under irrelevant-bit toggles. The eight competence families supply 64 cases per route-by-key cell, 128 pairs across mappings, and 256 irrelevant-bit comparisons. Ties count as incorrect. The runner never opens the causal split. Only a qualifying adapter can enter a separately locked intervention run using the 16 fresh causal families, a full-output donor plumbing control, and the original no-op, matched-donor, and random-direction controls.

The protocol qualifies a synthetic policy-routing decision. Any operational claim about Malcolm still needs chronologically held-out, independently judged real routing outcomes.

```sh
python3 v2/fixtures.py /tmp/routing-v2-data
python3 v2/competence.py /tmp/routing-v2-data v2/manifest.json /tmp/routing-v2-output
```

The second command requires one CUDA GPU, PyTorch with CUDA, Transformers 5.2.0, and PEFT 0.18.1. [LoRA reference](https://huggingface.co/docs/peft/main/en/package_reference/lora)

## December 2 amendment: verify the optimizer engaged

The [first execution](../results/v2/README.md) saved twelve all-zero LoRA B matrices. Its base and adapter scores were identical because its weight update was zero. The cause of the missing updates has not been established. The archived attempt used half-precision base weights and dynamic gradient scaling. The retry uses float32 throughout with an unscaled optimizer. It rejects nonfinite gradients, requires the first optimizer step to change at least one B matrix, and checks that the frozen adapter changes forced logits on a training-only batch before it opens competence. It also records the actual step count. The fixed model, seed, fixture hashes, target modules, rank, optimizer settings, schedule and gate remain as preregistered. The retry reuses the competence panel to repair an invalid execution. This panel isn't a fresh replication. The causal holdout is still sealed.

A separate training-only canary comes first. It repeats a fixed balanced eight-row training batch for 12 AdamW steps. It must show a finite nonzero B gradient, one accepted first optimizer step, a changed B matrix, lower batch loss, and an enabled-versus-disabled logit difference. Its package excludes development, competence, and causal rows. The canary checks that learning occurs on this batch. It does not test generalization.

### December 2, 2026 diagnostic addendum

A training-only replay of the archived FP16 path reproduced both original epoch mean losses exactly. With the frozen checkpoint and original batch order, all 478 backward passes produced nonfinite LoRA gradients. GradScaler called AdamW zero times. Its scale fell from 65,536 to zero after attempt 166, and all 12 B matrices stayed zero. A plain FP16 backward pass on the original first batch also gave nonfinite gradients in 10 of 12 B matrices. This locates the failure in FP16 backpropagation and the resulting skipped updates. The runner used a fixed nonzero learning rate and saved the same PEFT object after training. [Replay evidence and reproduction](../results/v2/README.md#precision-replay)

The sole qualification retry uses the FP32 runner already committed in the December 2 amendment (`c0a5467178afd85011662d53073fe6f45d279737`). The diagnostic adds evidence for that repair. The data splits, gates, thresholds, epoch count, and causal holdout stay fixed.

## Causal execution lock

The FP32 adapter cleared qualification. The [execution lock](CAUSAL_LOCK.md) identifies the frozen checkpoint, the V1 site-selection rule, and the control measurements for the separate causal holdout.

The [verified causal run](../results/v2/README.md#causal-intervention-gate-missed) completed on the frozen adapter and missed the original causal gate.
