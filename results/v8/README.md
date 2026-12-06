# V8. Rebind before playing prepared audio

With a trusted intent and authoritative calendar record, checking revisions before publishing audio gave **72/72** expected publications or suppressions in a synthetic Kaggle CPU replay. All **24/24** required suppressions worked, including last-window turn and calendar changes. Playing the old clip unconditionally got **16/72** right.

| Paired published cases | Validated prerender p95 WAV ready | Validated reactive p95 WAV ready |
| --- | ---: | ---: |
| 40 hits | 0.0075 ms | 73.24 ms |
| 8 forced misses | 43.72 ms | 41.97 ms |

The timings use memory-resident WAV bytes and warmed stock Flite speech. They measure software asset readiness. They exclude endpointing, playback startup, transport and acoustic output. Each of nine scripts ran eight times.

Version 1 returned no complete receipt because it required separate synthesis passes to reproduce identical WAV bytes and then failed on an empty timing group. Version 2 checked cached clips against their exact registered bytes and fresh renders for expected requested text and valid nonempty WAV. All four registered clips had different bytes when rendered twice during startup. The retry retained the same policy logic and fixtures.

[Replay protocol](../../v8/PROTOCOL.md) · [Raw Kaggle CPU receipt](kaggle-receipt.json) · [V7 intent quality](../v7/README.md)
