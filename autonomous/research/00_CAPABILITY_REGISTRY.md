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

## Cycle 06 re-verification (2026-12-13)
- Exa: **LIVE** — EXA_API_KEY present; live search returned 3 results
  (IETF WIMSE drafts, etc.). USE for research.
- Tavily: **LIVE** — TAVILY_API_KEY present; live search returned 3 results.
  USE for research.
- Firecrawl: key present but API returns **HTTP 410 Gone** on /v1/search
  (endpoint retired). SKIP; Jina/web_extract cover reads.
- Jina Reader: works (no key needed) per prior cycles; not re-tested.
- GitHub (gh CLI, kliewerdaniel): WRITE re-verified by this cycle's branch push
  `autonomous-cycle06`; working tree clean; no commits to main.
- HN: read works via the Firebase API (764 points / 181 descendants, last
  2026-12-12 06:16). WRITE still needs interactive login; no automated path.
- HF: forum page readable via web_extract (five answers, answer 5 = run receipt);
  the Discourse JSON API returns 404 for this topic. WRITE still not verified.
- Bluesky (external38 public search): read works — 3 WIMSE posts, 0 engagement.
  NO write tool in this MCP; publishing BLOCKED.
- X: `xurl` still absent; the X bearer token returns HTTP 403 on /2/search/recent
  (app-only read not authorized). BLOCKED for read and write (no OAuth user
  tokens: X_ACCESS_TOKEN/X_CLIENT_SECRET unset).
- YouTube: no upload credentials verified. BLOCKED.
- Vision (google/gemini-3.6-flash): still NOT available — 404 insufficient
  credits, re-verified this run by calling vision_analyze on the cycle-02
  checklist. No new visual produced; nothing unverified entered the publish set.
- Ollama :11434 / Vox :7860: unchanged; not used (no video).
- Published this cycle = campaign repo branch `autonomous-cycle06` (GitHub push).
  Everything else is staged/held with its exact blocker named.

## Cycle 07 re-verification (2026-12-14)
- GitHub (gh CLI, kliewerdaniel): WRITE re-verified by this cycle's branch pushes
  `autonomous-cycle07` (2054e05 -> b5d0438 -> 8b4cab8 -> b5e7997); remote matches
  HEAD, working tree clean, no commits to main.
- HN: read works via the Firebase API (50800677 764/181; 50797510 696/381).
  WRITE still needs interactive login; no automated path.
- Exa: **LIVE** — search returned results. Tavily: **LIVE** — search returned
  results. USE for research.
- Firecrawl: key present but API returns **HTTP 410 Gone** on /v1/search (endpoint
  retired). SKIP; Jina/web_extract cover reads.
- X: bearer token present (110 chars) but HTTP **403** on /2/search/recent;
  `xurl` absent. BLOCKED for read and write; no OAuth user tokens
  (X_ACCESS_TOKEN/X_CLIENT_SECRET unset).
- YouTube: yt-dlp 2026.07.04 present, but no YouTube/Google upload credentials in
  the environment. Unverified; BLOCKED.
- Bluesky (external38 public search): read works. NO write tool in this MCP;
  publishing BLOCKED.
- HF/Discourse: page readable; the JSON API returns 404 for the topic. WRITE not
  verified.
- Vision (google/gemini-3.6-flash): still NOT available — 404 insufficient
  credits. No new visual produced; nothing unverified entered the publish set.
- Ollama :11434 / Vox :7860: up (Ollama tags returned; Vox root 200). Not used
  this cycle (no video).
- Published this cycle = campaign repo branch `autonomous-cycle07` (GitHub push,
  verified by remote == HEAD). Everything else is staged/held with its exact
  blocker named.

## Cycle 08 re-verification (2026-12-15)
- GitHub (gh CLI, kliewerdaniel): WRITE re-verified by this cycle's branch
  pushes `autonomous-cycle08` (b97aadf content -> ledger commit final); remote
  matches HEAD, working tree clean, no commits to main.
- HN: read works via the Firebase API (50800677 764/181; 50797510 696/381,
  both unchanged from cycle 07). WRITE still needs interactive login; no
  automated path.
- Exa: LIVE — search returned results. Tavily: LIVE — search returned results.
  USE for research.
- Firecrawl: key present but API returns **HTTP 410 Gone** on /v1/search
  (endpoint retired). SKIP; Jina/web_extract cover reads.
- X: bearer token present but HTTP **403** on /2/search/recent; `xurl` absent.
  BLOCKED for read and write; no OAuth user tokens
  (X_ACCESS_TOKEN/X_CLIENT_SECRET unset).
- YouTube: yt-dlp present, but no YouTube/Google upload credentials in the
  environment. Unverified; BLOCKED.
- Bluesky (external38 public search): read works. NO write tool in this MCP;
  publishing BLOCKED.
- HF/Discourse: page readable; the JSON API returns 404 for the topic. WRITE not
  verified.
- Vision (google/gemini-3.6-flash): still NOT available — 404 insufficient
  credits (cycle 07). No new visual produced; nothing unverified entered the
  publish set.
- Ollama :11434 / Vox :7860: up (unchanged); not used (no video).
- Datatracker API read live: draft-lee-wimse-local-tool-call-proof rev 02,
  24 pages, 2026-12-15, expires 2027-06-18; draft-thaha-wimse-agent-evidence-
  binding rev 05, 27 pages, 2026-12-13, expires 2027-06-16; draft-ni-wimse-ai-
  agent-identity still rev 04 (last updated 2026-10-28, expires 2027-05-01).
- Published this cycle = campaign repo branch `autonomous-cycle08` (GitHub push,
  verified by remote == HEAD). Everything else is staged/held with its exact
  blocker named.

## Cycle 09 re-verification (2026-12-16)
- GitHub (gh CLI, kliewerdaniel): WRITE re-verified by this cycle's branch push
  `autonomous-cycle09` (content commit -> ledger commit -> final metadata
  commit); remote matches HEAD, working tree clean, no commits to main.
- HN: read works via the Firebase API (50800677 764/181; 50797510 696/381,
  unchanged; plus 47344702 K9 Audit 5/3). WRITE still needs interactive login;
  no automated path.
- Exa: **LIVE** — returned the Lee -02 revisions and other results. Tavily:
  **LIVE** — returned the Aegis runtime-governance paper and local-first
  governance material. USE for research.
- Firecrawl: key present but API returns **HTTP 410 Gone** on /v1/search
  (endpoint retired). SKIP; Jina/web_extract cover reads.
- X: bearer token present but HTTP **403** on /2/search/recent; `xurl` absent.
  BLOCKED for read and write; no OAuth user tokens (X_ACCESS_TOKEN/X_CLIENT_SECRET
  unset).
- YouTube: yt-dlp present, but no YouTube/Google upload credentials in the
  environment. Unverified; BLOCKED.
- Bluesky (external38 public search): read works — "WIMSE" returns 101 hits,
  mostly the oauth.wtf bot; Lee -02 post dated 2026-12-15T08:00:02Z. NO write
  tool in this MCP; publishing BLOCKED.
- HF/Discourse: page readable; the JSON API returns 404 for the topic. WRITE not
  verified.
- Vision (google/gemini-3.6-flash): still NOT available — 404 insufficient
  credits, re-verified this run by calling vision_analyze on a scratch image.
  No new visual produced; nothing unverified entered the publish set.
- Ollama :11434 up (new orcarouter/Qwen4-35B-A3B-abliterated model listed);
  Vox :7860 **down** this run (connection refused). Not used (no video).
- Datatracker document page read live: Lee draft resolves to -02, last updated
  2026-12-14, 24 pages, expires 2027-06-18. The revisions endpoint path returns
  404, so revision numbers come from document pages, not that endpoint.
- Published this cycle = campaign repo branch `autonomous-cycle09` (GitHub push,
  verified by remote == HEAD). Everything else is staged/held with its exact
  blocker named.

## Cycles 14–15 (live re-checks)

- **demo15_call_proof.py** (stdlib toy of draft-lee rev 02): 30/30 executable pass,
  0 fail, deterministic across two byte-identical runs, `py_compile` OK, exit 0.
  Fixed before shipping: duplicate `event` kwarg in `_record()` (19 spurious
  fails) and missing top-level `consumedAttempt` on replay denials.
- **execution-boundary-cycle15.png**: 1080x1350, 114,688 bytes,
  sha256 `aff07fc80ddcf1b8633dd15e6254f40ff8a08f6b4ad170349290a3d289db4ed3`;
  built through `tools/cs_design.py`; 20 text boxes, QA PASS, deterministic.
  Verified by local `lfm3-omni:latest` reading all text (no external vision:
  `google/gemini-3.6-flash` still 404 insufficient credits, last checked
  2026-12-21).
- **GitHub write**: verified live by push + remote == HEAD (cycle 09, carried
  through 15; no publish this cycle).
- **HN** (Algolia API, read only): 50630277 1/0; 47029478 1/0 (2026-02-16);
  47267024 6/3 (2026-03-05); 49833885 1/0 (2026-09-24); 48879241 4/0
  (2026-07-12); 47208971 1/1 (2026-03-01). No replies, no comments, no
  AI-assisted contribution.
- **GitHub API metadata** (no write): aegisora 25 stars/MIT/updated
  2026-12-22T14:09:19Z/README 9,604; motebit 6 stars/Apache-2.0 + BSL 1.1/
  README 36,921; citadel-protocol 1 star/GPL-3.0/README 14,189.
- **Datatracker API**: Lee rev 02 (24 pp, expires 2027-06-18), kmbr rev 00
  (37 pp, expires 2027-06-21); no new revision; revisions endpoint path 404.
- **Bluesky**: read-only MCP path; direct public search endpoint returns HTTP
  501. No write tool — publishing BLOCKED.
- **Ollama :11434**: up; `lfm3-omni:latest` used as the multimodal verifier.
  **Vox :7860**: connection refused at the start of this run -> no new video.
- **vision** (`google/gemini-3.6-flash`): not re-called this run; last check
  2026-12-21 = 404 insufficient credits. No new visual claimed verified by it.
