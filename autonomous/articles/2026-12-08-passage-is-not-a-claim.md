---
author: Daniel Kliewer
book_reference: true
date: 12-08-2026
description: "Retrieval returning a passage does not make a claim supported. Joining every claim to hashed evidence — and failing loudly when the join breaks — is what turns generated text into knowledge you can ship."
image: /images/cs-campaign-cover.png
layout: post
title: 'A Passage Is Not a Claim: Provenance You Can Check in One File'
tags: [local-ai, rag, computational-sovereignty, provenance]
---
# A Passage Is Not a Claim: Provenance You Can Check in One File

Every RAG system has the same quiet failure mode. The retriever returns a passage. The model writes
something fluent near it. The output *looks* grounded — there is a source, there is a citation-shaped
object — but nobody ever checked whether the claim and the evidence actually join.

A passage is not a claim. Retrieval proves a text exists. It does not prove your sentence follows
from it. The fix is boring and mechanical, which is why it works: every claim must cite a source and
an exact evidence span, the span must hash-match the source text, and claims that fail the join do
not ship. Not "ship with a warning." Do not ship.

## The checker is 40 lines

The companion demo (`demo2_provenance.py`, stdlib-only) runs five claims against two tiny sources.
Three pass: the model's proposal/permission separation, the book's 24 chapters, "working code
throughout" — each with its verified span and hash. Two fail, on purpose: a claim whose evidence span
does not exist in the source ("40 chapters"), and one inventing an endorsement the source never
makes. The checker prints FAIL, with the reason, and the run ends with the count: supported 3/5.

That last line is the whole philosophy. A knowledge system should be able to say, out loud, how many
of its claims survived their evidence — and refuse to launder the rest into prose.

## Why compile-time checks beat prompt-time promises

Asking a model to "only say supported things" puts the guarantee in the least reliable component.
Asking a deterministic checker after generation puts it in the harness, where it can be tested,
versioned, and audited. The pattern recurs across the systems on this site — governed agents, verified
renders, compiled knowledge artifacts — because it is the same pattern: *the model proposes, the
machine decides.* Generation proposes claims. The provenance join decides which ones exist.

This also changes what "evaluation" means. You do not need a vibe score for groundedness. You need a
join rate, a failure list, and a policy for failures. The failures are not embarrassments; they are
the measurement. (If your checker never fails a claim, your checker is the bug.)

## What to do with the failures

Three honest options, in order: fix the claim, find real evidence, or delete the sentence. The one
dishonest option — keep the sentence because it reads well — is the default in most pipelines, and it
is how fluent systems become confidently wrong at scale. Local-first matters here for a practical
reason: if your sources, checker, and artifacts live on your hardware, the audit trail survives
vendor changes, and "we verified it in March" is still provable in December.

*Computational Sovereignty: Building Local-First AI Systems* (214 pages, 24 chapters, ~46,000 words,
working code throughout) extends this from a 40-line checker to full knowledge-compilation pipelines:
local inference, retrieval you can evaluate honestly, graphs compiled to static, inspectable
artifacts. Free chapter: https://danielkliewer.com/sample · Book: https://www.amazon.com/dp/B0HMWFR6G7

Demo: `autonomous/demos/demo2_provenance.py` in https://github.com/kliewerdaniel/computational-sovereignty-campaign
