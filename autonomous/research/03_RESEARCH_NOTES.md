# Research notes — Cycle 01 (live, cited)

## Verified book/site facts (do not paraphrase into stronger claims)
- danielkliewer.com (fetched this cycle): "Computational Sovereignty: Building Local-First AI Systems …
  214 pages, 24 chapters, $88." Site thesis: systems "separate what a model proposes from what the machine
  is permitted to do"; "owning your execution environment is a precondition for trusting what it produces."
- Amazon listing (via web_search result snippet): "24 chapters, ~46,000 words, working code throughout …
  local inference, retrieval pipelines you can evaluate honestly, knowledge graphs compiled to static
  artifacts, agents governed by explicit state machines and independent auditors." ASIN B0HMWFR6G7.
- Prior campaign (repo reports/blog 2026-12-04): 22 memes, 16 ads, 5 narrated videos already exist;
  free-chapter CTA at /sample; /go/amazon redirect production-verified (sales-audit/STATE.md).
  Cycle 01 therefore adds NEW angles/assets, it does not re-ship the old library.

## Live conversation signals (this cycle)
1. Bluesky/HF governance thread (2026-10-26 post, found via Bluesky search): for open-model agents,
   "model and version" must mean more than a tag like llama3:8b — record weights repo+revision+sha256 of
   the file actually loaded (incl. quantization), runtime+version, sampling params, hash of system
   prompt/tool definitions, one log entry per tool call joinable by request ID, human approvals, token
   counts; write logs to append-only storage the agent's own credentials cannot modify.
   → This is Demo 1 + Article 1. It is also a genuine unanswered-ish question we can contribute to.
2. HN front page 2026-12-07: "They are vibecoding in the field" (491), "Ask HN: Is AI Skill Irrelevant?"
   (243), Cohere open-weight speech release (300) — builders shipping locally is the live topic; the
   book's audience is demonstrably awake and arguing about exactly this.
3. Site research log (Dec 2026): "The Model Proposes, the Machine Decides" governed-agent demo and the
   campaign-recipe post are already published — Cycle 01 extends them with runtime-identity/provenance,
   it does not repeat them.

## Misconceptions the book addresses (used in scripts, each tied to a demo/article)
- "An API key + a loop = an autonomous system." (No: proposal ≠ permission; no audit, no boundary.)
- "A model tag (llama3:8b) identifies what ran." (No: tags repoint; hashes identify.)
- "Retrieval returned it, so the claim is supported." (No: passage ≠ claim; provenance must join them.)
- "Local-first is only about privacy." (Also economics/continuity: fixed hardware vs per-token rent,
  and systems that keep running when a service/terms change.)

## Local infrastructure verified this cycle
- Ollama :11434 up (qwen4:35b-a3b-nvfp4, llama3.2:3b, lfm3-omni, nomic-embed-text).
- Vox Qwen3-TTS :7860 up (voice Me.wav used by existing pipeline). Qwen Image :8787 DOWN.
- ffmpeg 9.0.2 + Pillow 10.4 present. gh logged in as kliewerdaniel (repo, workflow).
- Exa/Tavily: MISSING_CREDENTIAL. Bluesky MCP: read-only. Telegram MCP: read-only by design.
