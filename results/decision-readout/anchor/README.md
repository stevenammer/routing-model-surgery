# A formatting example shifted local Qwen's decisions

Removing one example, “such as H2,” recovered some decisions that Qwen3.5-4B had labeled HOLD. The improvement carried over to fresh cases, but the example-free prompt still missed half of the explicit decisions and failed the preset acceptance criterion.

| Synthetic workload | With “such as H2” | Without an example | Explicit decisions correct, with → without |
| --- | ---: | ---: | ---: |
| Diagnostic replay of the same notes | 5/12 exact | 9/12 exact | 0/6 → 5/6 |
| Fresh matched cases | 4/8 exact | 6/8 exact | 0/4 → 2/4 |

Exact means the correct status and supporting clause. On the diagnostic notes, five decision cases improved and one HOLD citation got worse. On the fresh notes, two decision cases improved, both formats kept all four HOLD or QUESTION answers correct, and neither produced a false DO. The fresh gate required at least 7/8 exact, at least two more exact answers than the version with the example, and no false DO. It missed the first requirement.

The diagnostic replay ran both prompts in fixed order on the same notes. The fresh run alternated which prompt came first by case. All calls used the same Qwen3.5-4B Q4 model, fixed seed, temperature zero, a grammar of nine allowed codes, and zero cached tokens. A resource check paused the fresh run after five calls. It resumed with the original settings and retained all five measurements. Each input had three hand-separated clauses. Nothing was executed from a model answer.

The example supplied a particular answer class and citation in a prompt intended to illustrate formatting. Removing it improved recognition on this model and these notes, with two of four fresh commitments still missed. A model evaluation should vary examples separately from the requested schema and count missed decisions alongside false commitments.

[Invented cases, exact prompt and per-call results](receipt.json) · [Recompute the counts](verify.py) · [Earlier output-format and evidence-veto tests](../README.md)
