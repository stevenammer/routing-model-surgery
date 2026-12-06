# V7. Local intent and calendar binding

Neither model cleared the preregistered quality gate. On the N100, intent reuse reduced repeated model work when only availability changed, but the two small models still misread enough caller intentions to make autonomous scheduling a poor fit.

| Local model | Full model plan | Intent plus binding | Invalid day, full → bound | Model calls, full → bound | Model time, full → bound |
| --- | ---: | ---: | ---: | ---: | ---: |
| LFM3 1.7B Q4_K_M | 32/48 | 30/48 | 12 → 5 | 48 → 24 | 517 s → 154 s |
| Qwen3.5 2B Q4_K_M | 33/48 | 34/48 | 0 → 0 | 48 → 24 | 599 s → 170 s |

The binder cannot choose a day absent from the authoritative record for the predicted action. A mistaken predicted action can still produce a day inconsistent with the caller's true request, as seen with LFM3. The two record variants reuse only the same model intent while calendar availability changes. The times are summed measured request durations from a warm isolated runtime.

[Protocol](../../v7/PROTOCOL.md) · [Lean binding and revision proofs](../../v7/PlanInvariant.lean) · [LFM3 receipt](lfm3.json) · [Qwen receipt](qwen2b.json)
