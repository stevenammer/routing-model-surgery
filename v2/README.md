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
