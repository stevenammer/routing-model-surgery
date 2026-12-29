# V5. Can a decision move between models?

In small learned schedulers, translating only the change in intent transferred the correct plan and retained the recipient's appointment in **347/360** replication cases. Translating the whole state copied the donor's appointment in **360/360**. [Scheduling experiment with controls, data and Lean checks](STITCH.md).

On Qwen3.5-0.8B, the joint experiment showed a usable path through the evidence tokens. The preregistered test after the model read the facts did not meet its gate.

| Block | Patch the flag-value tokens | Patch after the flags | Patch both regions |
| --- | ---: | ---: | ---: |
| 0 | 64/64 | 0/64 | 64/64 |
| 5 | 64/64 | 0/64 | 64/64 |
| 11 | 27/64 | **0/64 (primary)** | 32/64 |
| 17 | 0/64 | 0/64 | 0/64 |

Every count is a flip toward an opposite-route donor from a different request pair under the recipient's answer mapping. The 64 tests balance both route directions and both letter mappings. The available-flag count is fixed. In all 64 clean cases, the right letter scored higher than the other letter. A real input change and the final-token letter control each caused 64/64 flips. All sham and random counts were zero.

Block 11's post-fact primary effect averaged +0.216 logits over the strongest control, with a positive mean in all eight families. Same-pair post-fact patches flipped 2/64, one example under both letter rules, and cross-pair patches flipped 0/64. That falls short of the registered +0.5-logit and 16-flip requirements. The needed flag and an irrelevant flag change together, so the result doesn’t rule out a shortcut. The successful early arms include the facts that determine the correct route. They establish where we can change the evidence the model acts on. The tested post-fact positions did not establish an independently portable route state, so the protocol's cross-adapter Qwen stage did not run. Late edits at the flag words failing don’t show the decision is gone: later tokens may already have copied it. [V9](../v9/README.md) supports that reading.

The learned scheduling result illustrates the product behavior to aim for. Borrow the action *reschedule* while reading the available time from this conversation. Verify the time from the current system before speaking any saved or generated reply.

[Locked V5 protocol](../../v5/PROTOCOL.md) · [Colab notebook](https://colab.research.google.com/github/stevenammer/routing-model-surgery/blob/dff42cf5040f1bc05a35379b7b8b5b9775bb4a2f/v5/joint_route.ipynb) · [Raw Kaggle receipt](kaggle-receipt.json) · [Summary](kaggle-summary.json) · [Lean certificate](JointKaggle.lean)

Run provenance: Tesla T4, FP32, frozen V2 adapter and pinned checkpoint. The Kaggle receipt SHA-256 is `12a099e30827434d11cafe0cc85968ef7f6c4d9436053428cdf08711a7018cb8`. Python verified provenance and recomputed the summary. Lean 4.36.0 checked the exact encoded margins, control counts and gate calculations. The published notebook remains available for another GPU replication.
