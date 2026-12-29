# Local model and voice research

These experiments publish the evidence and limits of each result. Most use invented cases.

| Question | Result | Evidence |
| --- | --- | --- |
| Can the system keep an older assistant suggestion out of NOW after the owner corrects it? | A revision check gives the stale suggestion no path through the formal promotion rule. A small cache pilot preserved all four corrections in both modes. | [Verified NOW](verified-now/README.md) |
| Will a shorter result format or a text veto make small-model decisions dependable? | A two-character format lowered median latency by 19%, but both formats misread an explicit hold. A veto suppressed two false commitments and one valid commitment. | [Decision readout](decision-readout/README.md) |
| Does an output-format example affect the class the model chooses? | Removing a HOLD example improved the fresh comparison from 4/8 to 6/8 and missed the preset 7/8 target. | [Paired example study](decision-readout/anchor/README.md) |
| Should a small model be told which options pass, or be blocked from picking the rest? | Telling Qwen3.5 4B got 326/400 correct, versus 291/400 when blocked. | [Allowed choices](allowed-choices/README.md) |
| Does finding relevant text help answer questions about real research papers? | All the evidence was in view 61% of the time, up from 29%. Qwen answered better in both tests, LFM2.5 clearly only in the second. | [Find in file](find-in-file/README.md) |
| Can checked facts prevent a small model from choosing an infeasible action? | Restricting the decoder to eligible options improved a fresh paired pilot from 4/8 to 8/8 at essentially the same median latency. | [Eligible actions](eligible-actions/README.md) |
| Does streaming make a useful local answer arrive sooner? | First complete text appeared earlier. Only one of six baseline replies had both a useful opening and a grounded full reply. | [Streaming and checked facts](local-assistant-stream/README.md) |
| Can local inference support longer review and coding? | Separate evaluations exercised a slower deep-review lane and feedback on code drafts. | [Deep review](local-assistant-deep-review/README.md) · [Local coder](local-coder-feedback/README.md) |
| What does prerendering buy in a conversation? | A saved substantive line can play promptly after a current-fact check. A generic acknowledgment covers only its own duration. | [Model timing](local-assistant-voice/README.md) · [35-second voice demo](https://github.com/stevenammer/voice-agent-reserve-study/blob/30ad6f7cb0863a954b2f18a15f06883ae51503af/study9/voice_demo/README.md) |
| What happens when a caller or authoritative fact changes after preparation? | A synthetic run with trusted inputs produced all 72 expected outputs or suppressions, including all 24 cases that had to suppress audio. | [Validated prerender replay](v8/README.md) |
| Where does a routing decision move before it becomes a letter? | A wide span after the flags passed confirmation on new families; the single-token result remains a map finding. | [Routing decision map](v9/README.md) |
| Does one token hold the decision before the answer letter? | On fresh families, the decision edit worked at block 14 and the letter edit at block 15. | [One token](v11/README.md) |
| Can reading inside a model improve detection of answers missing from a paper? | On questions about real research papers, the gain over the model's own refusal score was inconclusive against the preset target. | [Missing answers](v10/README.md) |

[Where these findings transfer across voice, EFFORT, and See / Spec / Send](commit-boundaries/README.md)

The reports distinguish benchmark behavior from formal properties and product acceptance. Open the linked receipts to see the cases that failed.

[Field guides and the December 6 research wrap-up](https://github.com/stevenammer/voice-agent-reserve-study/blob/b14012e0dd5b159056110b7f253b5520f6436a7e/field-guides/README.md)
