# Streaming makes local answers visible sooner. Can they be trusted sooner?

On six invented personal-planning notes, the first complete sentence from Qwen3.5-4B was available at a median of **12.58 seconds**. Full text arrived at **21.33 seconds**. Only one reply had both a useful opening and a grounded full answer.

| Same six notes | Useful first sentence | Useful opening and grounded full reply | First sentence, median | Full text, median |
| --- | ---: | ---: | ---: | ---: |
| Ask for a recommendation or decisive question | 3/6 | 1/6 | 12.58 s | 21.33 s |
| Ask for the governing constraint first | 3/6 | 1/6 | 17.22 s | 27.07 s |
| Supply externally checked facts with the original prompt | 2/6 | 2/6 | 17.68 s | 24.05 s |

The clearest failure was a museum trip. The note said the person became free at 3:30 p.m., the trip took 45 minutes, and the museum closed at 4:00 p.m. The baseline said to leave now and claimed there was enough time. The constraint-first reply reached the right overall conclusion after confusing the latest departure with the arrival time. With the checked facts supplied, the model correctly said the earliest arrival was 15 minutes after closing and still recommended going immediately.

The mechanically visible first sentence saved a paired median of 8.62 seconds over buffering on the baseline run. The one qualifying baseline reply saved 4.50 seconds. No condition met the preset quality bar of five qualifying turns out of six. The timed comparison uses each stream's own final content arrival as the buffered counterfactual. It excludes app rendering, phone transport, and measured listener perception. It also leaves model thinking disabled and used zero prompt-cache tokens. The two prompt changes are fixed-order exploratory replays on the same notes. A single reviewer scored outputs against case-specific criteria set before the first run.

A checked fact can define which actions are eligible before a model writes the answer. For the trip, the Lean example takes known times, checks whether the earliest arrival is strictly before closing, and proves that delaying departure cannot make a closed arrival feasible. The proof verifies that narrow rule, with no claim to verify text extraction or general planning. Lean checked two theorems and three examples. Changing the rule to ignore travel or permit arrival at closing made verification fail.

[Cases, prompts, streamed receipts, and grading](receipt.json) · [Lean timing check](TripFeasibility.lean) · [Decision output studies](../decision-readout/README.md)
