# Routing model surgery: a field guide

*Updated December 17, 2026. Written with AI help, in my voice, from my newsletters and the result files in this repo. Every experiment here is synthetic, and every number below is quoted from a result file linked at the bottom.*

## The short version

Small AI models can run on a laptop. Big ones live in the cloud. Something has to decide, for each request, whether the little one can handle it or it needs to go out to the big one.

I wanted to know if that decision lives in one spot inside the small model. If it does, maybe you could edit that one spot instead of retraining the whole thing. Brain surgery, basically.

It didn't work. I trained the model until it routed 512 of 512 test cases right, then swapped the one internal vector the rules picked ahead of time. It flipped 0 of 512 decisions. The decision is real. It just isn't stored in one swappable spot.

## Rules first

Before every scored run, I wrote the pass and fail rules down and froze them. That's called preregistering. It keeps me from shopping for a flattering result after I've seen the numbers.

The setup is made up on purpose. A small public model, invented capability flags, and template families I never touched until scoring. The real patch had to beat a do-nothing patch, a random one the same size, and a matched patch that shouldn't change anything. Beat all three, you found something. Don't, and you didn't.

## What happened, version by version

- **V1.** 0 of 128 decisions flipped. 0 of 16 families beat the controls. Then I noticed the bigger problem: the starting model only got the routing right 42% of the time when something it needed was missing. You can't operate on a decision the model isn't really making.
- **V2.** So I taught it the task first. The first training run quietly did nothing. Every gradient came back broken, and the optimizer skipped every single step. I fixed the precision, checked the weights actually moved, and the trained model then scored 64 of 64 in every test cell and 128 of 128 complete pairs. Then the surgery: 0 of 512 flipped.
- **V3.** Swapping the state at the final token flipped 96 of 96 and met its gate. But the crossed check leaned toward the answer letter, so it may be moving the label more than the decision.
- **V4.** On Kaggle, changing one vector before the answer step flipped 0 of 128 at every block I tested. The answer-letter control flipped 125 of 128.
- **V5.** An aligned intent change moved over without dragging the original appointment along in 347 of 360 synthetic scheduling tests. The main post-fact test missed its gate.
- **V6.** Translating a decision between two different sentence encoders didn't beat just editing the receiving model's own intent.
- **V7.** Two small local models on my N100 machine tried to read caller intent for scheduling. Reusing the intent cut repeat model work when only the calendar changed. Neither model cleared the quality gate, so I wouldn't let either one book appointments on its own.
- **V8.** Checking that the calendar and conversation hadn't changed before playing a pre-recorded answer got 72 of 72 right in a synthetic replay. Playing the old clip no matter what got 16 of 72.

## What the math proves, and what it doesn't

There are small Lean proof files in here. That's checked math, not model results.

They prove things like: in the routing rules I wrote, a model's preference can never override the scope, provider or budget gates. And the edit I proposed removes exactly one direction and leaves everything at right angles to it alone.

They don't prove the real model has that direction, or that editing it helps. The model and the test have to answer that. So far the answer has mostly been no.

## Why publish a bunch of zeros

Because that's the honest result, and because the zeros taught me more than a lucky win would have. Find out where a decision lives before you try to edit it. Test the starting model before you test the surgery. Write the pass line before you run. Publish the zero.

None of this has touched a real router with real requests. It'd take paired local and cloud results on real traffic to say anything about that.

## Receipts

- [README](README.md): claims, run commands and limits.
- [V1 result](results/v1/README.md) and its [receipt checker](verify_receipt.py)
- [V2 qualification and causal result](results/v2/README.md)
- [V3](results/v3/README.md), [V4](results/v4/README.md), [V5](results/v5/README.md), [V6](results/v6/README.md), [V7](results/v7/README.md), [V8](results/v8/README.md), [V9](results/v9/README.md)
- Proofs: [RoutePolicy](formal/RoutePolicy.lean), [Projection](formal/Projection.lean), [VectorProjection](formal/VectorProjection.lean), [CapabilityCounts](formal/CapabilityCounts.lean)
