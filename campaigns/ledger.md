# Campaign ledger — Computational Sovereignty

Persistent experiment log. One row per experiment. Rules: impressions are not
sales; only KDP units count as purchases; nothing publishes without operator
sign-off; every claim in this ledger must be backed by a real artifact or a
real measurement.

Schema: `id, date, hypothesis, audience, asset, channel, status, published_url,
expected, actual, book_clicks, units, lesson, next`

| id | date | hypothesis | audience | asset | channel | status | published_url | expected | actual | book_clicks | units | lesson | next |
|----|------|-----------|----------|-------|---------|--------|---------------|----------|--------|-------------|-------|--------|------|
| E01 | 2026-12-04 | Most of the 206-post archive has no path to a purchase surface; adding /sample + /book links to the top 20 posts is the cheapest conversion fix | all | internal-link batch (sales-audit 03-articles) | danielkliewer.com | SUPERSEDED by E06 — derived concept CTA covers every concept-member post, not a hand-picked top 20 | — | +qualified traffic to /sample | not measured | — | — | funnel gap confirmed: 8/206 posts link /sample | closed — see E06 |
| E02 | 2026-12-04 | A first-party /go/amazon?src= redirect makes outbound book clicks countable without analytics | all | redirect route + UTM scheme | danielkliewer.com | MERGED to main (413e7af) + PRODUCTION-VERIFIED: /go/amazon?src 302s to the listing, all 5 CTA surfaces render the hop | — | countable outbound clicks | not measured | — | — | counting sink is provisional (Vercel function log) until author wires durable one | watch function logs for click volume |
| E03 | 2026-12-04 | A live, reproducible demonstration of the book's architecture (governed local agent) converts engineers who watch it better than any ad | agent builders, local-LLM devs | sovereign_briefing.py demo + briefing artifact + essay | GitHub / blog / X | PUBLISHED: essay live at /blog/2026-12-04-the-model-proposes-the-machine-decides (2026-12-05, browser-verified: h1, hero loaded, canonical, /sample + /book links; CI all-steps green on ee43ef5); campaign repo pushed (4114158); X thread d6 drafted, NOT posted (no xurl credentials) | — | engineer asks "how was this built" | pending | — | — | refusals logged and kept in the record is the most credible part | post d6 thread once xurl auth exists; context CTA on the essay needs an owner-verified BOOK_LINKS entry (chapter 15 candidate) |
| E04 | 2026-12-04 | Value-first educational posts (dev.to, r/LocalLLaMA) with disclosed book links outperform promotional posts on credibility metrics | RAG/knowledge-graph builders | d2-devto-stack + d3-reddit-stack drafts | dev.to, Reddit | drafted | — | comments/saves, UTM traffic | not measured | — | — | — | publish after author go |
| E05 | 2026-12-04 | Technical vs emotional framing test (experiments.md protocol) | local-LLM devs vs enthusiasts | meme batch vs stack essay | X | queued | — | reach vs credibility split | not measured | — | — | — | run week 2 per publication-calendar |
| E06 | 2026-12-16 | A derived concept CTA (the conceptsForPost join /concepts pages use) covers every archive post with concept membership — cheaper and more consistent than hand-linking a top 20 (supersedes E01) | all | concept-derived BookContextCta third rung (site-code e6fc5ab, branch feat/book-funnel-cta) | danielkliewer.com | MERGED to main (e6fc5ab) + PRODUCTION-VERIFIED: CTA live on 2024-10-04 insight-journal post; CI 49893767334 green, production smoke 49894006379 green; built-HTML coverage 149/214 (51 chapter/project + 98 concept), 65 non-member posts render nothing; new surfaces render /go/amazon?src=context (E02 sink inherited) | https://www.danielkliewer.com/blog/2024-10-04-detailed-description-of-insight-journal | +qualified traffic to /sample, /book, /go/amazon from 98 new CTA surfaces | not measured (no analytics by decision; sink provisional per E02) | — | — | a derived join beat hand-links: 98 posts covered in one patch; /concepts consistency guaranteed by existing taxonomy tests | watch src=context click volume; consider per-rung src= split if rung attribution matters |

## Standing rules
- `units` comes only from the author's KDP report (kdp-entry.md). The agent
  never invents a number.
- `book_clicks` counts only once a counting sink exists (E02 sink decision).
- A row is closed only with a lesson and a next action.