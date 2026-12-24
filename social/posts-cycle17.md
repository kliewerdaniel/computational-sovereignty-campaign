# Post drafts — cycle 17 (2026-12-24)

Status: **drafted, not posted.** No channel write path was verified live this run
(HN login interactive; `api.bsky.app/x/app.bsky.feed.search` 404; X 403 / `xurl`
absent; Discourse JSON 404; no YouTube upload creds; Bluesky MCP read-only).
These are reference drafts only. Nothing was sent, and no credentials were used.

---

## Draft A — Hacker News 50951571, reply to the A/B split comment (id 50987445, author deleted)

Thread: "The rise and fall of hallucinated citations" (2026-12-18, 120 points / 37 comments,
15 alive top-level)
https://news.ycombinator.com/item?id=50951571

Parent comment by pratikdeoghare (2026-12-21 08:07 UTC, id 50987445) splits hallucination
into A (the cited paper does not exist) and B (the claim/formula is not from the cited paper)
and asks the rate of B.

> On B specifically: one slice of it is checkable deterministically, and the check is cheap.
> If a claim points at a passage, require that the passage be byte-identical to a span in a
> document whose digest was pinned before retrieval — and that the index entry be recomputed
> from that document rather than trusted. That catches misattributed quotes, rewritten
> documents, and stale indexes, and a mismatch should refuse, not pass. I built a small
> offline toy for exactly that (23 checks, stdlib only, no network): it returns `unverified`
> instead of `supported` whenever any link in that chain breaks.
>
> What it cannot do is the rest of B: whether that span actually says what the claim says is
> entailment, and an LLM judge has the same failure mode it is meant to catch. So I do not
> think the rate of B is something you measure by adding a checker — it needs a labeled
> sample with human adjudication, reported per domain. The cheap, measurable part is A plus
> misattribution, and it is worth keeping those separate.

> For scale on the other half: VerusCite's public catalog lists 252 papers and 1,796
> hallucinated citations, and its definition includes references that mix metadata from
> different real sources — the "points at something real but wrong" half of B. That catalog
> is reference-list level; the toy above checks the passage level.

Notes: no book plug, no link to the campaign, no metrics claim. Grounded in the thread
(pratikdeoghare, id 50987445; apwheele's comment linking VerusCite), in demo16's observed
output (23/23 pass, refusal reasons enumerated) and demo17's (17/17, deterministic, exit 0).
Two defects were found and fixed before shipping in demo17: a claim that substituted inside
its own quote was caught by the wrong gate (quoteNotInClaim instead of the gap check), and
digits inside hyphenated entities (Pythia-7) were counted as numbers. Both cases now test
the intended gate.

---

## Draft B — no submission (deliberately not written)

HN 50947802 ("In an experiment, an AI model produced 52 citations. Only two were real",
2026-12-18, 7 points / 4 comments) is a link to a The Conversation piece; its four comments
dispute the study's framing (which model, which year, outdated benchmarks) and add no open
question that a contribution could answer. Replying would be drive-by. Recorded in
`02_OPPORTUNITIES.csv` as OPP-37 (watching / no contribution).
