# V3 position and answer-mapping experiment

Protocol locked before analysis on December 5, 2026. Use the V2-qualified FP32 adapter, the pinned Qwen3.5-0.8B revision, and zero-indexed block 17. V2 found zero flips from one delimiter vector. The primary V3 question is whether a vector at the final prompt token can instead move the decision. The delimiter replicates the old location on new cases, and the changed flag token is a secondary location. The experiment uses temporary activation replacements and leaves weights intact.

Use 12 fresh synthetic template and domain families, two predetermined pairs per family, both A/B assignments, and both transplant directions. This produces 96 oriented cases. Check token alignment before inference. The script and generated rows are frozen for this run. The fixture SHA-256 is 3aec4a9969fb7ade16be99538081d6c4c3b1a5116d6f794339ec08e6b685e14c.

For every position, define the margin as the recipient's opposite route letter logit minus its original correct letter logit. Test a matched different-route donor with the same mapping. Compare against the strongest of the original margin, a different pair from the same family with the same route and label, and a norm-matched orthogonal perturbation from a fixed seed. Compare the other two donors from the same prompt pair under the reversed mapping.

| Donor | Semantic route | Answer letter |
| --- | --- | --- |
| Matched | Changes | Changes |
| Crossed, route-only | Changes | Stays |
| Crossed, letter-only | Stays | Changes |

The crossed arms are operational contrasts. Changing the mapping also changes prompt wording. A more favorable crossed arm cannot, by itself, prove a context-independent route representation or isolate a computational circuit.

At the primary position, require at least 90% clean accuracy in each direction, no-op and full-block donor errors no greater than 0.0001 logits, at least 0.5 logits mean edge over the strongest control, positive mean edge in at least nine families and in both directions, and at least 24 strict toward-donor flips. The irrelevant-bit switch may flip at most one-quarter as many decisions as the true patch. Apply the same criteria descriptively to the two secondary positions without moving the primary goal. Report each site's paired mean shift, flips and route-only minus letter-only margin. Call the crossed evidence route-leaning or letter-leaning only if the site passes and the contrast reaches 0.5 logits in magnitude in the same direction as at least nine families. Otherwise report it as inconclusive.

Run once on private free CUDA compute with a 20-minute cap and synthetic fixtures only. Reproduce from the repository root with `python3 -m v3.position QUALIFICATION_DIR OUTPUT_DIR`. See [Zhang and Nanda on activation-patching methodology](https://arxiv.org/abs/2309.16042).
