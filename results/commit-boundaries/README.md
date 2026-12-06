# Where checked model choices can be reused

The [checked-action pilot](../eligible-actions/README.md) improved from 4/8 to 8/8 by limiting the choices before decoding. That result assumes authoritative inputs. The same inputs can change while a reply, clip, or patch is being prepared. Bind the result to what it saw, then recheck which actions are still allowed when applying it.

| Workflow | What determines eligibility | What must still match at release | Evidence |
| --- | --- | --- | --- |
| Call-center voice | Current customer request, authorized offer or record, required disclosure, and permission to speak | Call, latest turn, authoritative record or offer revision, and playback permission | 43 focused tests passed across local runtime, interruption and playback recovery. A live caller and the proposed paired timing study remain separate. |
| EFFORT NOW | A proposal the owner can review on a saved source | Thread, latest owner reply, assistant author, displayed text, and explicit owner action | 12 focused proposal tests passed on the native candidate, including late nested corrections and Deep Review. Device acceptance remains pending. |
| See / Spec / Send | The approved spec and its authorized spending and delivery scope | Current approval packet, item, actor, and remaining allowance | 26 focused tests passed across stage transitions and persistence, including a superseded builder's inability to spend or deliver. |
| Local coding assistant | The explicitly allowed project and operation, with drafts as the default | Current base commit, patch, approval, and target workspace | Use the [local coder results](../local-coder-feedback/README.md) to select checks. The release contract is proposed here. |
| Coaching products | Relevant source evidence and the current learner or operator workflow | Current answer or call and the facts behind each displayed recommendation | Backport candidate once the voice flow has an accepted end-to-end result. |

For voice, the important measure is time to a correct substantive answer. A prepared answer that fits the current turn can reduce that wait. An acknowledgment mainly fills a short pause. For EFFORT, the corresponding distinction is time to a useful, grounded suggestion versus time to any visible text.

The Lean prototype checks four properties. It rejects a stale snapshot, a changed actor, a choice absent from the current allowed set, and reuse of a one-shot permit. Eight concrete examples passed. Four mutations each failed verification after one check was dropped. The proof models an atomic transition, with a trusted snapshot, a caller-supplied current allowed set, and a unique permit nonce. It does not verify an application's persistence, audio delivery, or extraction of facts from raw text.

[Lean model](CommitBoundary.lean) · [Decision eligibility experiment](../eligible-actions/README.md) · [Voice timing and demo](https://github.com/stevenammer/voice-agent-reserve-study/blob/30ad6f7cb0863a954b2f18a15f06883ae51503af/study9/voice_demo/README.md)
