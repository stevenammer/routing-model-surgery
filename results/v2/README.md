# V2 qualification results

## Attempt 1: invalid training run

The completed run saved an adapter with twelve all-zero B matrices. All 221,184 saved B coefficients were zero. Every targeted matrix was in a language-model attention layer. Since the LoRA update is proportional to `BA`, the effective update was zero. All reported adapted and base counts matched, including 10/128 fully correct pairs. This attempt establishes no trained-router competence result. The causal split was absent from the run.

| Artifact check | Finding |
| --- | ---: |
| Language-model B matrices saved | 12 |
| B matrices with any nonzero entry | 0 |
| Fully correct competence pairs, both reported arms | 10/128 |
| Irrelevant-bit flips, both reported arms | 15/256 |

The [dated protocol amendment](../../v2/README.md#december-2-amendment-verify-the-optimizer-engaged) changes training precision and adds checks for nonzero gradients, a real weight update, and a measurable logit change before competence scoring. The sealed causal experiment remains gated.
