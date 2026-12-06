# Can a prompt cache preserve the latest correction?

Qwen3.5-4B on an Oracle CPU gave the same correct answer on all four invented conversations with a warmed prompt cache and a fresh one. Three corrections called for HOLD. The fourth reinstated an action with a time qualifier, and the response kept that qualifier. All eight responses cited the latest line.

| Same final wording | Fresh cache | Warm cache |
| --- | ---: | ---: |
| Correct intent and source line | 4/4 | 4/4 |
| Cached tokens per request | 0 | 72 |
| Median request duration | 15.85 s | 10.30 s |

The warm request followed a primer containing the earlier note. We counterbalanced fresh and warm order and held the final wording and decoding settings fixed. This is ordinary prompt-prefix reuse. The four pairs are a pilot and do not establish a general model accuracy or latency claim.

## The rule that keeps an old suggestion out of NOW

The prototype takes a proposal with an exact quote, a thread ID, a revision, and a proposed action. It accepts promotion only through the owner event and only when all source fields still match an attested commitment. It keeps earlier notes and their corrections readable. Lean 4.36.0 checked eight general properties and seven concrete examples, including a post-reversal promotion attempt, a cross-thread suggestion, an invented action, and a valid owner choice.

The model can still misread text. The proof assumes trusted owner identity and independently attested commitments. It concerns the prototype's pure transitions; it does not certify an installed app or real authentication.

[Observed synthetic cases and raw responses](cache-receipt.json) · [Lean source](VerifiedNow.lean) · [Lynn Cole's control design](https://github.com/LynnColeArt/perturbation-recall) · [DeepMind's distinction between the proof and the specified claim](https://github.com/google-deepmind/formal-papers#expect-mistakes)
