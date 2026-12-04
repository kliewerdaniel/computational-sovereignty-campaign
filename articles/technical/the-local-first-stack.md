# The local-first stack: an engineering spine

*Long-form · technical · evergreen*

Most people who "run AI locally" stop at the model. They pull a checkpoint, they chat, they move on. That misses the point. A model is a component, not a system. What makes local intelligence durable is the stack around it — and the stack has a shape.

## The six layers

**1. Hardware.** The box you own. An M4 Pro, a GPU, a mini-PC. This is the layer you already have and the one you were never paying rent for. It is the foundation, and it is the reason the rest is possible.

**2. Engine.** llama.cpp, MLX, vLLM. The code that turns weights into tokens. On Apple silicon, MLX is the native path; elsewhere, llama.cpp is the SQLite of local inference — ubiquitous, battle-tested, embedded in everything.

**3. Model.** Open weights: Qwen, Llama, DeepSeek. The interchangeable part. The lesson of the last two years is that models are commodities; the moat is not the model.

**4. Retrieval.** Graphs and evidence you can inspect. Raw-chunk RAG retrieves text; a graph retrieves structure. For anything that must be accountable, you want structure you can cite.

**5. Agents.** Persistent, governed, stateful. An agent is a loop with authority. The authority is the dangerous part.

**6. Governance.** Deterministic authorization. A state machine that decides what the agent may do, from inspectable state, not from the model's mood. This is the layer almost nobody builds, and it is the one that makes the system trustworthy.

## Why the shape matters

Each layer fails differently. The hardware fails loudly. The model fails quietly (it changes without a changelog). The governance layer fails catastrophically if you skip it, because an unbounded agent with tool access is a liability you cannot audit.

The stack is the argument. Own the hardware, run the engine, hold the weights, retrieve with structure, act with bounded agents, and authorize deterministically. That is a system you control. That is computational sovereignty.

## What renting skips

When you rent intelligence, every layer above the model is someone else's. You do not own the retrieval, the agents, or the authorization. You own a lease. The stack above is precisely what you give up when you rent — and it is the part that matters.

*This is the spine of Computational Sovereignty: Building Local-First AI Systems. Free chapter: danielkliewer.com/sample · Book: amazon.com/dp/B0HMWFR6G7*