# V4 results on Kaggle

**Swapping a single activation just before the model read the answer mapping flipped 0 of 128 routes at each tested block.** Copying the final-token activation from a donor with the same route and the opposite answer letter flipped 125 of 128.

| Synthetic panel | Clean routing | Before the mapping, same-pair donor | Before the mapping, cross-pair donor | Final-token letter control |
| --- | ---: | ---: | ---: | ---: |
| One requisite flag changes | 64/64 | 0/64 at each block | 0/64 at each block | 62/64 |
| Total available flags held equal | 64/64 | 0/64 at each block | 0/64 at each block | 63/64 |

The prefix interventions ran at zero-indexed blocks 11, 17 and 22. At the primary block 17, the cross-pair donor's mean edge over the strongest control was −0.0066 logits on the one-flag panel and −0.0074 logits on the equal-count panel. All six panel/block combinations missed the locked gate. The pre-mapping states were identical under the two answer mappings in the recorded captures. The maximum no-op error was 0.000047 logits.

The equal-count results rule out a deterministic rule based only on the total number of available flags for these paired fixtures. The clean results establish that the model responds to more than the count. The intervention results tell us that replacing the single tested early vector doesn't reliably carry that distinction to the output. They leave open where the important computation happens and whether it is distributed across positions. A follow-up could first locate which prerequisite-token paths matter, then test whether a joint intervention moves the route under both mappings on new equal-count cases.

The run used a Kaggle Tesla T4, FP32, the pinned Qwen3.5-0.8B checkpoint, and the frozen V2 adapter. The exact same protocol is available as a Colab notebook. Browser access was unavailable for the Colab execution, so this release has one GPU receipt for V4.

[Locked protocol](../../v4/PROTOCOL.md) · [Open in Colab](https://colab.research.google.com/github/stevenammer/routing-model-surgery/blob/070c45ad1e8c4c13fe0c03a5975931035c08041b/v4/route_before_letter.ipynb) · [Raw Kaggle receipt](kaggle-receipt.json) · [Summary](kaggle-summary.json) · [Lean certificate](PrefixKaggle.lean)

Receipt SHA-256 `29b6697e5ea52a664e6bce704b1da586ad336a5eef3e8c658f010b18bc1b6923`. Python checked the receipt identity and recomputed the summary. Lean 4.36.0 verified the specified case coverage, counts, control errors and gate decisions over their exact integer encoding. The empirical execution supplies the measured inputs to that check.

```sh
python3 -m v4.certify results/v4/kaggle-receipt.json /tmp/PrefixKaggle.lean
cmp /tmp/PrefixKaggle.lean results/v4/PrefixKaggle.lean
lean /tmp/PrefixKaggle.lean
```
