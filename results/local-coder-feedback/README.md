# A local coder that takes test feedback

**A patch can be valid Python, apply cleanly, and still get the behavior wrong.** In a staged EFFORT thread, MiniCPM drafted a function that kept the right spelling but sorted the output, violating the required first-seen order. An independent test caught it. One explicit test-feedback reply in the same thread fixed it.

## The coding screen

Three local models got the same three small Python bug fixes on an Intel N100 using two CPU threads, 4-bit weights, a fixed output budget, and no test answers in the prompt.

| Model | First-pass fixes | Median generation time |
| --- | ---: | ---: |
| MiniCPM5-15B-A2.5B | 2/3 | 20.5 s |
| Qwen3.5-4B | 1/3 | 31.6 s |
| Ornith 1.0 9B | 1/3 | 59.1 s |

MiniCPM fixed its third task after a single sentence of test feedback. The three accepted patches also passed 360 seeded checks. Those checks probe the three selected behaviors. They are not 360 independent coding tasks.

## Through the app

A person can ask for a patch to one Python function from an EFFORT thread. The app saves a text diff, which the person can inspect or revise. The model doesn't execute the function or apply the patch. Independent tests applied the staged output to disposable fixtures.

| Staged request | First attempt | After test feedback |
| --- | ---: | ---: |
| Keep first spelling and first-seen order | 32/96 | 96/96 |
| Keep last spelling and first-seen order | 96/96 | No retry |
| Keep a short final chunk | 96/96 | No retry |

Only one word changed across the first two prompts. Both required first-seen group order. A small counterexample for the first draft is `["zebra", "Apple", "ZEBRA"]`. The expected first-spelling output is `["zebra", "Apple"]`. Sorting silently flips it.

The revision removed sorting while keeping the same grouping logic.

```diff
-    return sorted(seen[key] for key in order)
+    return [seen[key] for key in order]
```

All accepted app replies stayed in their source thread, preserved the original note, and created no tasks. The EFFORT app suite passed 509 tests and the related backend suites passed 44. The first staged drafts took 21–23 seconds. The revision took 24.7 seconds. The test covers single-function Python changes in a staged checkout. A live phone and multi-file coding were outside the test.

[MiniCPM5 model card](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B) · [Ornith model card](https://huggingface.co/ornith-ai/Ornith-1.0-9B)
