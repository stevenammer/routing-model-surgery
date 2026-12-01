# V1 causal patch results

The intervention failed the preregistered gate. It changed no forced routing decision in 128 held-out comparisons. This was one test of one checkpoint, task, token position, and selected layer.

The run on December 1, 2026 used the published Colab experiment code in a time-capped Kaggle GPU session. It used one Tesla T4 for inference, float32, Transformers 5.2.0, and the frozen Qwen3.5-0.8B release and fixture hashes. The three development probe accuracies were 75.0%, 75.0%, and 68.75%. The fixed tie-break chose block index 5 before holdout scoring. [Locked site](locked-site.json)

| Held-out outcome | Measurement |
| --- | ---: |
| Comparisons, fixture families | 128, 16 |
| Correct unpatched decisions when a required capability was unavailable | 27/64 (42.2%) |
| Correct unpatched decisions when every required capability was available | 49/64 (76.6%) |
| Mean donor-margin advantage over the strongest primary control per comparison | −0.00328 logits |
| Families with a positive mean advantage | 0/16 |
| Decisions flipped toward the donor | 0/128 |
| Decisions flipped away from the donor | 0/128 |
| Maximum no-op margin error | 0 |
| Decisions flipped by the irrelevant-bit change | 8/128 |

The development probe read some task information at its chosen site. The held-out transplant provided no evidence that the site controlled the binary routing decision. The weaker unpatched direction and the irrelevant-bit flips also indicate that this configuration lacks a reliable starting decision policy. The configuration stops here under the frozen rules. A follow-up needs a prequalified decision checkpoint and new held-out families before testing a different intervention. A persistent weight projection hasn't been evaluated.

Run `python3 verify_receipt.py results/v1/receipt.json` from the repository root to independently recover the score from the synthetic-only measurements. [Verified summary](verified-summary.json) · [Complete synthetic receipt](receipt.json)
