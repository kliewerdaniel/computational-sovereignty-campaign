# Build a private AI research environment (four layers, all local)

*Long-form · educational · evergreen*

A private AI research environment is not a vibe. It is four layers, each local, each inspectable. Build them in order and you get a research environment whose answers you can trace to sources you control.

## Layer 1 — weights you can download
Open-weight models (Qwen, Llama, DeepSeek) are the substrate. They are free, they are yours, and they do not change without a changelog. This is the layer that removes the landlord.

## Layer 2 — an engine you can run
llama.cpp or MLX turns weights into tokens on your hardware. This is the layer that removes the meter. Once it runs, the marginal cost of a query is approximately zero.

## Layer 3 — a store you can inspect
Retrieval over a graph or a cited corpus, not opaque chunks. This is the layer that removes the un-auditable answer. If a claim cannot be traced to a source you can open, it does not enter the environment.

## Layer 4 — an authorization layer you can audit
A deterministic state machine in front of any agent that acts. This is the layer that removes the unbounded agent. Same state, same decision, every time.

## Why four, and why in this order
Each layer removes a different failure: the landlord (weights), the meter (engine), the un-auditable answer (store), the unbounded agent (authorization). Skip any one and the environment inherits that failure. Build all four and you have a private research environment that is cheap, private, accountable, and yours.

The hardware was never the bottleneck. The architecture was.

*This is the spine of Computational Sovereignty: Building Local-First AI Systems. Free chapter: danielkliewer.com/sample · Book: amazon.com/dp/B0HMWFR6G7*