# Deterministic authorization for autonomous agents

*Long-form · technical · evergreen*

The hardest problem in agentic AI is not intelligence. It is permission.

A model that can act is a model that can be wrong at scale. The question "can the agent do this?" is the wrong question. The right question is "is the agent *allowed* to do this?" — and the answer must not come from the model.

## Why the model cannot authorize itself

A language model is a probabilistic predictor. Asking it whether an action is permitted is asking a coin to adjudicate. It will sometimes say yes when it should say no, and it will not be able to explain why. That is not authorization. That is a vibe.

Authorization has to be deterministic: the same state must produce the same decision, every time, and the decision must be traceable to inspectable inputs.

## The shape of a deterministic authorization layer

Put a state machine in front of every action. The machine reads inspectable state — the current task, the declared scope, the resource being touched — and emits yes or no. The model proposes; the state machine disposes.

Three properties make it real:

**Inspectability.** Every decision can be replayed from its inputs. If you cannot show why the agent was allowed to act, you do not have governance.

**Bounded scope.** The agent's authority is declared and narrow. An agent that can do anything can do anything wrong. Bound the scope and the failure surface becomes finite.

**Fail-closed.** When the state is ambiguous, the answer is no. A system that defaults to yes is a system that will eventually do something you cannot explain.

## What this buys you

It is the difference between a demo and a system. A demo is allowed to be surprising. A system is not. Deterministic authorization is what lets you put an agent near real data, real money, or real infrastructure without holding your breath.

It is also, not coincidentally, the part of local-first that is hardest to rent. You cannot outsource authorization to a provider whose model you cannot inspect. If you want governed agents, you have to own the stack — which is the same conclusion the economics and the privacy arguments reach from three directions.

*Governance is a chapter of Computational Sovereignty: Building Local-First AI Systems. Free chapter: danielkliewer.com/sample · Book: amazon.com/dp/B0HMWFR6G7*