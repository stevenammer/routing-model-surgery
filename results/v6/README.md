# V6. Sentence encoders on held-out appointment wording

The translation didn't beat the recipient's own intent edit. MiniLM-L3 and DistilRoBERTa each embedded 800 invented dialogue-and-record texts. The decisive comparison used 960 held-out cases in each transfer direction. In both directions just 117/960 had a correct initial recipient and donor and qualified for the transfer comparison.

| On initially correct donor and recipient pairs | MiniLM → DistilRoBERTa | DistilRoBERTa → MiniLM |
| --- | ---: | ---: |
| Translated difference, correct intent and slot | 35/117 | 12/117 |
| Translation projected to preserve the slot | 64/117 | 17/117 |
| Recipient-only intent difference | 117/117 | 117/117 |
| Full translated state, donor slot leaked | 53/117 | 69/117 |

The projected translation retained all 117 recipient slots in each direction and leaked zero donor slots among them. Its observed slot logit differences changed by at most 1.6 × 10⁻¹⁵. The mathematical guarantee applies to the fitted linear slot head: when the edit is orthogonal to that head's pairwise logit contrast vectors, the predicted slot ordering cannot change. It preserves the initial decision, including an initial mistake. On all 960 cases in each direction, the projected translation achieved 217 and 282 correct joint outcomes. The practical gate failed in both directions.

The next local test separates what the caller wants from current calendar facts. It keeps the choice of day out of the model's output rather than trying to preserve an already unreliable slot prediction.

[Protocol](../../v6/PROTOCOL.md) · [Runner](../../v6/sentence.py) · [Raw paired receipt](sentence-receipt.json) · [Slot ordering proof](../../v6/SlotInvariant.lean)

[Pinned MiniLM model](https://huggingface.co/sentence-transformers/paraphrase-MiniLM-L3-v2/tree/4ca70771034acceecb2e72475f72050fcdde4ddc) · [Pinned DistilRoBERTa model](https://huggingface.co/sentence-transformers/all-distilroberta-v1/tree/842eaed40bee4d61673a81c92d5689a8fed7a09f)
