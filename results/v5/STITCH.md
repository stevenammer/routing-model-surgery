# Can the agent inherit the intent and keep its Tuesday appointment?

Yes in this synthetic control. Two independently trained neural networks represented scheduling intent and appointment slots differently. A fitted translation carried the change from *keep* to *reschedule* (or back) while keeping the recipient's slot. Copying the entire translated activation carried the donor's appointment slot every time.

On the better-qualified replication, both models initially answered correctly on all 360 cases. Each row uses its own answer mapping and a different slot for the donor and recipient.

| Replication intervention | Correct transferred intent and retained recipient slot | Donor slot copied |
| --- | ---: | ---: |
| Translate only the donor's same-slot intent difference | **347/360** | **0/360** |
| Add the raw intent difference without translation | 19/360 | 7/360 |
| Translate with shuffled calibration examples | 0/360 | 0/360 |
| Translate an unrelated same-intent slot difference | 2/360 | 0/360 |
| Translate the donor's whole activation | 0/360 | 360/360 |

In a held-out example, the recipient's slot was Tuesday and the donor's was Friday. The translated difference changed the recipient's plan to *reschedule* and kept Tuesday. The whole activation moved the plan to *reschedule* and also copied Friday. The decoder in this experiment explicitly receives the recipient's answer mapping. Both the encoder and the decoder are learned. These are small models on invented scheduling examples.

The first run yielded 291/360 dual successes overall, including 238/307 on pairs where both models started correct. It preserved the recipient slot in all 360 trials. The replication was specified after that first run and used three new seed pairs and longer training, keeping the fitting procedure and evaluation fixed. Each reported count is over generated cases, with three model pairs per run.

[Protocol and replication changes](../../v5/STITCH_CONTROL.md) · [Training and test code](../../v5/stitch.py) · [Initial raw receipt](synthetic-stitch.json) · [Replication raw receipt](synthetic-stitch-replication.json) · [Initial Lean check](StitchInitial.lean) · [Replication Lean check](StitchReplication.lean).

Lean evaluates the two receipts' coverage and exact success and leakage counts. Its algebraic result says that if a representation is an additive sum of intent and context, subtracting two states with the same context cancels the context term. The learned models' approximate behavior was measured separately.

Run both experiments with the CPU build of PyTorch 2.10. From the repository root:

```sh
python3 -m v5.stitch /tmp/stitch-initial.json
python3 -m v5.stitch /tmp/stitch-replication.json --replication
python3 -m v5.certify_stitch /tmp/stitch-replication.json /tmp/StitchReplication.lean --replication
lean /tmp/StitchReplication.lean
```
