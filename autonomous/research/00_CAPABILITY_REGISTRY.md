# API Capability Registry — Cycle 01 (2026-12-08)

Verified by live calls this cycle, not from docs. "Write" = can publish/execute as operator.

| Integration | Ops available | Auth status (verified) | Write? | Marketing application | Verdict |
|---|---|---|---|---|---|
| danielkliewer.com (web_extract/Jina) | Read site/blog/book page | Public, works | No (site publish via site-code repo/CI) | Source of truth for claims: 214pp, 24ch, $88 hardcover | USE — ground truth |
| Amazon (web_search snippet) | Read listing metadata via search | Public snippet; direct fetch blocked | No | Book facts: ~46,000 words, 24 chapters, "working code throughout" | USE — cite snippet, do not invent |
| web_search (built-in) | Search | Works | No | Opportunity/discovery research | USE |
| Exa (external38) | Neural search | MISSING_CREDENTIAL EXA_API_KEY | No | — | SKIP until key added to ~/.hermes/.env |
| Tavily (external38) | RAG search | MISSING_CREDENTIAL TAVILY_API_KEY | No | — | SKIP until key added |
| Firecrawl (external38) | Scrape URL→md | Not tested live this cycle (key-gated like Exa/Tavily family) | No | Deep page extraction | SKIP unless needed; Jina/web_extract cover reads |
| Jina Reader (external38) | URL→clean md | Works (no key needed) | No | Reading long pages cheaply | USE |
| Hacker News (external38) | Top stories | Works, no key | No | Timing/topical hooks; substantive comments only | USE — read/converse, no spam submits |
| Bluesky (external38) | Public post search, profile lookup | Works, read-only | NO write tool in this MCP | Audience listening (governance thread found) | USE for research; publishing BLOCKED — no write path verified |
| GitHub (gh CLI + external38) | Repos, search; gh login kliewerdaniel (repo/workflow scopes) | Works | YES | Publish campaign assets/demos to computational-sovereignty-campaign | USE — primary publish channel this cycle |
| Telegram bot (external38 getMe) | Identity only; sending intentionally not exposed | Bot @hermes11221122_bot verified | No (read-only server) | None this cycle | SKIP |
| Ollama local :11434 | Local inference | Up; models: qwen4:35b-a3b-nvfp4, llama3.2:3b, lfm3-omni, nomic-embed-text, embeddings | Local exec | Demos, draft assistance | USE locally |
| Vox Qwen3-TTS local :7860 | /api/generate, voice Me.wav | HTTP 200 | Local exec | Narration for video | USE |
| Qwen Image local :8787 | Image gen | DOWN this cycle (curl 000) | Local exec | Plates | SKIP this cycle; PIL/cs_design instead |
| ffmpeg/PIL | Render | ffmpeg 9.0.2, PIL 10.4 | Local | Frames, graphics, assembly | USE |
| X (xurl) | Post/thread | Prior audit STATE.md: one-time author auth pending | Yes after auth | Thread d6 already drafted | BLOCKED on author auth — prepared, not posted |
| YouTube | Upload | yt-dlp present, no upload credentials verified | Unverified | Video distribution | BLOCKED — prepared MP4s only |
| Meta/other connectors | Gmail/calendar/etc connected | Irrelevant to book sales | — | No meaningful contribution | SKIP (per brief: do not waste resources) |

## Honesty rules applied
- No sales/conversion numbers exist locally (prior audit: no analytics; KDP counts start now, author-filled). Amazon purchases are never inferred from clicks/views.
- Published this cycle = pushed to GitHub campaign repo branch. Everything else is staged with its exact blocker named.

## Cycle 03 re-verification (2026-12-10)
- GitHub (gh CLI, kliewerdaniel): WRITE re-verified — pushed campaign branch autonomous-cycle03, updated site PR #19 branch, and merged PR #19 to main (squash, 3d95a23) after the gate went green.
- Vision (google/gemini-3.6-flash via the provider): NOT available — 404 insufficient credits for paid models. No new visual produced this cycle; cycle-02 graphic stays OCR + pixel verified, not vision-verified.
- HF/Discourse: read works (thread re-checked 2026-12-10, unchanged 4 answers / 103 views). WRITE still not verified — no session/credential.
- HN: read works (item pages re-checked). WRITE needs interactive login; no automated path verified.
- X (xurl): CLI still not installed/not on PATH; author auth pending. BLOCKED.
- YouTube: no upload credentials verified. BLOCKED.
- Bluesky MCP: read-only (public search/profile). No write tool.
- Ollama :11434 up; ffmpeg/PIL present. Vox :7860 root 200 but /api/generate 405 without POST; not used this cycle (no video produced).
- Exa/Tavily: MISSING_CREDENTIAL. Qwen Image :8787: down.
- Published this cycle = site production (PR #19 merged, both essays 200 + browser-verified) and the campaign branch push. Everything else staged with its exact blocker.

## Cycle 05 re-verification (2026-12-12)
- GitHub (gh CLI, kliewerdaniel): WRITE re-verified — pushed `autonomous-cycle05`
  (f77ce85 content, f2aadbf ledger, 893f99f asset index); working tree clean;
  no commits to main.
- HN: read works via the Firebase API (763 points / 181 descendants / 206
  comments, last 2026-12-11 07:49 UTC). WRITE still needs interactive login; no
  automated path verified.
- Bluesky (external38 public search): read works; returned the WIMSE
  delegation/provenance draft review and mostly unrelated posts. NO write tool
  in this MCP — publishing BLOCKED.
- X (xurl): CLI still absent/not on PATH; X_BEARER_TOKEN set but
  X_CLIENT_SECRET/X_ACCESS_TOKEN unset. BLOCKED on author auth.
- YouTube: no upload credentials verified. BLOCKED.
- Exa/Tavily: MISSING_CREDENTIAL (both unset). SKIP until keys are added.
- Vision (google/gemini-3.6-flash): NOT available — 404 insufficient credits.
  No new visual produced this cycle, so nothing unverified entered the publish set.
- Ollama :11434 / Vox :7860: unchanged from the registry; not used this cycle
  (no video produced).
- Published this cycle = campaign repo branch `autonomous-cycle05` (GitHub push).
  Everything else is staged with its exact blocker named.
