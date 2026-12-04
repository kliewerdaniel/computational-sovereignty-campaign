# Why mixture-of-experts is the reason local AI finally works

*Long-form · educational · evergreen*

For years, "run it locally" meant "run it worse." A 70B-class model on a laptop was a demo, not a tool. The reason that changed is mixture-of-experts.

## Dense vs expert

A dense model activates every one of its parameters for every token. That is why dense 70B is slow and expensive: the compute per token scales with the whole model.

A mixture-of-experts model splits the network into many "experts" and activates only a small subset per token. A 35B-total model with 3B active parameters pays the memory cost of 35B but the compute cost of 3B. That is the trick: you get capacity without paying full capacity per token.

## Why that matters on consumer hardware

Consumer hardware is memory-bound and compute-bound at the same time. MoE lets you hold a large model in unified memory while running a small active compute per token — which is exactly the regime an M4 Pro or a single GPU lives in. It is why a laptop can now produce frontier-adjacent quality at usable speed, and why independent benchmarks put local inference at roughly 70–85% of frontier quality on common tasks.

## The consequence

The "local = worse" heuristic is obsolete for a growing class of workloads. Once local quality is good enough, the other arguments take over: cost-at-volume, privacy, control, offline. MoE is not the whole story, but it is the reason the story is worth telling.

When a model you downloaded runs well on a machine you own, that is not luck. That is architecture.

*See the stack in Computational Sovereignty: Building Local-First AI Systems. Free chapter: danielkliewer.com/sample · Book: amazon.com/dp/B0HMWFR6G7*