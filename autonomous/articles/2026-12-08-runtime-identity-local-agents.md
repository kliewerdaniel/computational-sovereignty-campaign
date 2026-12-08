---
author: Daniel Kliewer
book_reference: true
date: 12-08-2026
description: "A model tag is not an identity. For local agents you can audit, record the weights hash that actually ran, pin the runtime, and log every tool call so a stranger can replay your run."
image: /images/cs-campaign-cover.png
layout: post
title: 'The Tag Is Not the Model: Runtime Identity for Auditable Local Agents'
tags: [local-ai, agents, computational-sovereignty, governance]
---
# The Tag Is Not the Model: Runtime Identity for Auditable Local Agents

Ask a local agent what model ran, and it will probably answer with a tag: `llama3:8b`, `qwen:35b`.
That answer feels like provenance. It is not. A tag is a nickname. It can be repointed, it can cover
several quantizations, and it says nothing about which runtime build loaded which file with which
sampling parameters.

This came up concretely in a recent governance discussion for agents running open models: how do you
track runs and costs? The useful answer was not a dashboard. It was a record: weights identity (hub
repo id plus commit revision, and the sha256 of the file actually loaded, including the quantization),
runtime and version, a hash of the system prompt and tool definitions, one entry per tool call —
joinable by request ID on both sides — approvals, and token counts, written to append-only storage
the agent's own credentials cannot modify.

That list is the difference between an agent you *believe* and an agent you can *audit*. It is also,
not coincidentally, the architecture this site's systems keep converging on: the model proposes,
a deterministic boundary decides, and the decision is logged where the proposer cannot rewrite it.

## The smallest runnable version

The companion demo (`demo1_gate.py`, stdlib-only, in the campaign repository) is the boundary in
miniature. Eight proposals go in — two legitimate, six that should never execute: exfiltration,
deletion, a shell command, a read outside the permitted root, an unknown action, and a proposal that
is not even a dict. The gate allows exactly the two legitimate ones. Everything unknown or malformed
fails closed. Every decision, allow *and* deny, enters a hash-chained audit log — and the demo then
tampers with one record (flips a DENY to ALLOW) and shows the chain verify failing, as it must.

Two properties matter more than the toy scale. First, the proposer has no standing: a fluent,
confident, well-formed proposal still gets denied if it is not on the allowlist. Second, the log is
tamper-evident by construction — rewriting history breaks the chain anyone can recompute.

## From toy to runtime identity

Scale that up and the demo's log row becomes the run record the governance thread describes:

- **Weights:** repo + revision + sha256 of the loaded file (quantization included).
- **Runtime:** engine and version (llama.cpp build, Ollama, vLLM) plus sampling parameters.
- **Prompt/tools:** a hash, so a changed system prompt is a changed record, not a mystery.
- **Tool calls:** name, arguments, result status, and a request ID the downstream system also logs.
- **Authority:** the trigger, any human approval (approver + record ID), token counts.
- **Storage:** append-only, under credentials the agent itself cannot use to rewrite it.

None of this requires a cloud control plane. It requires deciding that your agent's memory of itself
is evidence, not vibes — and storing it the way evidence is stored.

## Why this is in a book about owning your hardware

Runtime identity only pays off if you keep the receipts on infrastructure you control. A hosted
service can change a model behind a stable endpoint name; a local tag can be repointed by the person
who asked nicely. In both cases "the model" you think you ran is a story. The hash is a fact.

*Computational Sovereignty: Building Local-First AI Systems* (214 pages, 24 chapters, working code throughout) develops this pattern at system scale: local inference, governed agents, knowledge
compiled to auditable artifacts. Start with the free chapter:
https://danielkliewer.com/sample — or the book directly: https://www.amazon.com/dp/B0HMWFR6G7

Demo: `autonomous/demos/demo1_gate.py` in https://github.com/kliewerdaniel/computational-sovereignty-campaign
