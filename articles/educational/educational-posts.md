# Technical educational posts (10)

Genuine value standalone; the book is the next step, never the payload. Written in the author's voice.

## 1. Run a local model with Ollama (the 5-minute on-ramp)
`brew install ollama && ollama pull qwen4:35b && ollama run qwen4`. That's it. You now have a model that never leaves your machine. The interesting part isn't the command — it's what you can build once the inference is yours: no rate limits, no per-token bill, no silent model swaps. Everything else in this series assumes you've done this.

## 2. Why mixture-of-experts matters
A dense 70B model activates every parameter per token. A mixture-of-experts model activates a small subset. That's why MoE makes "local = good" finally true: you get frontier-adjacent quality at a fraction of the active compute, which is exactly the regime consumer hardware lives in. When a 35B-A3B model runs well on a laptop, that's MoE doing the work.

## 3. Build a local AI agent (the smallest useful one)
An agent is a loop: observe → decide → act → remember. Start local: a model (Ollama), a tool surface (a file, a shell, an API), and a state you can inspect. The moment the agent can act, you need governance — see #6.

## 4. How knowledge graphs improve AI systems
A graph of entities and claims gives retrieval a spine: you can traverse it, cite it, and audit it. RAG over raw chunks retrieves text; a graph retrieves *structure*. For an agent that must be accountable, structure beats similarity.

## 5. How to construct a multi-agent architecture
Don't build one omnivorous agent. Build small agents with narrow authority and an explicit coordinator. The failure mode isn't intelligence, it's unbounded scope. Bound the scope and the system becomes tractable.

## 6. Deterministic authorization around autonomous agents
The question isn't "can the agent do it," it's "is the agent *allowed* to do it." Put a deterministic authorization layer in front of every action: a state machine that says yes/no from inspectable state, not from the model's mood. That's the difference between a demo and a system you can trust.

## 7. Why local inference changes the economics
Cloud: every query is a metered cost that compounds. Local: fixed hardware, marginal cost ≈ 0. Once your volume is high enough, the build-vs-rent math flips — and the flip is permanent, because the hardware is already paid for.

## 8. How to build a private AI research environment
Weights you can download, an engine you can run, a store you can inspect, and an authorization layer you can audit. Four layers, all local. You now have a research environment whose answers you can trace to sources you control.

## 9. Local vs cloud: an honest comparison
Cloud wins on raw frontier capability and zero setup. Local wins on cost-at-volume, privacy, control, and offline. The right answer is usually "both, with the sensitive 80% local." Pretending otherwise is marketing, not engineering.

## 10. You already own the hardware
The box on your desk is the missing piece. The weights are free. The engine is open. The only thing you were renting was the idea that intelligence has to come from somewhere else. It doesn't have to.