# Can we move the route before a letter is assigned?

[V4 protocol](PROTOCOL.md) · [Run on Colab](https://colab.research.google.com/github/stevenammer/routing-model-surgery/blob/main/v4/route_before_letter.ipynb)

This experiment takes one activation from just before the first A/B mapping token. The model will have read the capability flags by then. It has yet to read which answer letter corresponds to each route. A donor from another request pair is the primary test. Controls include a same-route donor, a matched-norm random perturbation, a no-op, and V3's final-token letter transfer. The equal-count panel tests whether a result holds when both routes have the same number of available flags.

[Kaggle results and Lean certificate](../results/v4/README.md). All three tested blocks recorded zero pre-mapping route flips. The final-token letter control flipped 125 of 128.
