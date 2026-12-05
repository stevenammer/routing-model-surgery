# How fast can a local assistant answer a caller?

**A short pre-rendered line can start the conversation immediately. In this test, the fastest model still needed roughly seven more seconds to deliver a useful spoken reply after that line ended.**

I ran three local models through the same 12 fictional support turns on a two-thread Intel N100. The six scenario pairs covered billing, booking, email preferences, refunds, delivery, and callbacks. Each pair changed one fact. A reply passed when it got the status and next step right without a contradiction, an invented fact, or a cutoff.

| Model | Replies passed | Pairs passed | First useful text | Full reply text | Estimated silence after pre-rendered audio |
| --- | ---: | ---: | ---: | ---: | ---: |
| LFM2.5-8B-A1B | 6/12 | 2/6 | 8.4 s | 9.3 s | 7.9 s |
| LFM3-1.7B | 9/12 | 4/6 | 6.8 s | 8.2 s | 6.8 s |
| MiniCPM5-15B-A2.5B | 10/12 | 4/6 | 12.2 s | 14.1 s | 12.8 s |

Timing columns show medians for passing replies. MiniCPM cleared one more reply than LFM3 and produced more passing one-sentence answers (10 vs. 6). They passed the same four scenario pairs. LFM3 was the faster model.

## What the audio buffer buys

I rendered a 2.14-second acknowledgment and used a warm local Piper renderer to measure synthesis time for each passing reply. The estimated gap is the time until the full reply is rendered, minus the duration of the acknowledgment, with a minimum of zero. The replay starts both paths at text dispatch. It assumes immediate playback of the acknowledgment and synthesizes the fresh reply after its full text is ready. Live microphone, network, and playback latency were outside this experiment.

A pre-rendered line that already answers the caller's question can deliver value immediately. A generic acknowledgment covers only the time it takes to say it.

## Test conditions

All models ran on CPU with 4-bit Q4_K_M weights, llama.cpp b13006, a 2,048-token context, a 56-token generation cap, deterministic decoding, one warmup, and zero cached prompt tokens. I measured one generation per case and scored with a fixed rubric. This small synthetic screen reports behavior on this machine under those conditions.

[llama.cpp build](https://github.com/ggml-org/llama.cpp/releases/tag/b13006) · [LFM2.5](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B) · [LFM3](https://huggingface.co/LiquidAI/LFM3-1.7B) · [MiniCPM5](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF)
