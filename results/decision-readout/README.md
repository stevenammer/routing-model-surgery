# Faster local decisions still need better evidence

Qwen3.5-4B returned short decision codes about 19% faster than JSON. Both formats made the same mistake. The model read “Don't reserve the library shelf” as a decision to reserve it.

| One call per format and case | Exact status and source line | Holds or questions labeled DO | Median |
| --- | ---: | ---: | ---: |
| JSON | 11/12 | 1 | 14.98 s |
| Two-character code | 11/12 | 1 | 12.17 s |

Each method read the same two-line invented note and selected DO, HOLD or QUESTION and the source line. Both used temperature zero, schema-constrained decoding for the requested format, and zero cached tokens. The short format failed the preset bar of zero false DO and at least 25% lower median latency.

## A second run with different notes

I tested a rule that can withhold a model's DO when its cited line begins a constraint with “don't,” “do not,” or “never,” and the same line lacks a separately recognized commitment. This was applied to the same 12 fresh model outputs, offline.

| 12 fresh notes | Exact status and source line | Holds or questions labeled DO | Correct DO | Abstentions |
| --- | ---: | ---: | ---: | ---: |
| Model alone | 8/12 | 2 | 6/6 | 0 |
| With the evidence veto | 7/12 | 0 | 5/6 | 3 |

The rule caught both false DOs and withheld a valid decision. “Don't pick up the red parcel; I'll pick up the blue one instead” is the revealing case. The rule looked at the whole line and failed to recognize the second clause as an independent decision. The veto therefore failed the preset no-loss criterion. The experiment supports asking for the action and its supporting clause, then testing their agreement on a new holdout.

The Lean proof checks a narrower property. A veto can preserve the original answer or abstain. It cannot invent a new prediction or increase the count of DOs in any fixed subset. That property covers false and correct DOs equally. Lean 4.36.0 checked four general theorems, three concrete examples, and rejected four deliberately changed versions of the rule. The proof takes the rule's boolean decision as input. It does not establish that the text rule reads a sentence correctly.

[Invented notes and per-call results](receipt.json) · [Lean source](ReadoutVeto.lean) · [The earlier cache and stale-revision experiment](../verified-now/README.md)
