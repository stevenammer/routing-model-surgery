# Check candidate eligibility before asking a local model to choose

A [larger follow-up](../allowed-choices/README.md) found telling Qwen which choices passed beat blocking it from the rest.

On eight invented scheduling and budget cases, Qwen3.5-4B picked four infeasible or unverified actions when it could select any option. Restricting it to options that passed a deterministic check eliminated those selections and produced the expected choice on every case.

| Same inputs and model | Correct choice | Ineligible choices | Median |
| --- | ---: | ---: | ---: |
| May choose any listed option | 4/8 | 4/8 | 12.38 s |
| May choose a checked option or ask | 8/8 | 0/8 | 12.25 s |

Both versions saw the same option names and checked facts. The only change was which option IDs the decoder allowed. The added rule preserved an exact-budget purchase, rejected a ferry arriving exactly at gate closing, and allowed a question when travel or shipping was unknown. In the three cases with two feasible actions, both versions chose the stated preference. The advantage here came from excluding four ineligible choices.

The model selected an ID and took no action. This test assumes the supplied facts and rules are authoritative. It does not test extraction from free text, selection quality on broader cases, or safety after the facts change. The small result supports testing constrained decisions as a separate step before drafting a response. Rechecking current facts remains necessary before any action or prepared audio is released.

Lean checked two general properties and five boundary examples. The Python rule passed five independent mutation checks, including ignoring shipping, allowing arrival at closing, and treating an unknown as eligible.

[Protocol](PROTOCOL.md) · [Cases](cases.json) · [Exact prompt](prompt.txt) · [All calls](receipt.jsonl) · [Recompute results](verify.py) · [Lean proof](EligibleActions.lean)
