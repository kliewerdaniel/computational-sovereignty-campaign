# Phase 5 — Demos (reproducible from local repos)

Repos present [V: ls ~/Projects]: k8s-docs-compiler, sovereign-agent-stack, SovereignSpec, ganymede, sovereign-archive, ganymede3. (sovereign-agent-fleet, TIE absent.) Run status not executed here → [U]; commands [A].

1. **Compile docs into a graph** — problem: raw docs → inspectable graph. repo k8s-docs-compiler. cmd: see repo README (compile pipeline) [A]. ch 10,12. effort Med. run [U].
2. **GraphRAG over compiled docs** — problem: retrieval with a spine. repo k8s-docs-compiler. cmd [A]. ch 11. effort Med. [U].
3. **Local-first agent stack** — problem: governed agent on own box. repo sovereign-agent-stack. cmd [A]. ch 13,14. effort Med. [U].
4. **Deterministic authorization demo** — problem: allow/deny from inspectable state. repo sovereign-agent-stack. cmd [A]. ch 14,15. effort Med. [U].
5. **Spec-driven local build** — problem: plans as specs. repo SovereignSpec. cmd [A]. ch 24. effort Low-Med. [U].
6. **Local RAG + embeddings index** — problem: private retrieval. repo ganymede3. cmd [A]. ch 7,8. effort Med. [U].
7. **BM25+cosine query over IR records** — problem: honest retrieval eval. repo ganymede3. cmd [A]. ch 9. effort Med. [U].
8. **Knowledge-compiler explorer** — problem: visualize compiled knowledge. repo ganymede. cmd [A]. ch 12. effort Med. [U].
9. **Historical compiler (archive)** — problem: deterministic idempotent compile. repo sovereign-archive. cmd [A]. ch 12,24. effort Low. [U].
10. **Run a local model, end to end** — problem: the on-ramp. repo (Ollama, not a repo) [A]. cmd: `ollama run qwen4` [V: ollama present]. ch 3,6. effort Low. [V: ollama live].

# 06 — Measurement design
- **UTM on every link** to danielkliewer.com: `?utm_source=<channel>&utm_medium=<type>&utm_campaign=<camp>`.
- **Own-site redirect** `/go/amazon?src=` to count outbound Amazon clicks — **needs approval**.
- **weekly-metrics.csv** schema: `week,channel,asset,published,qualified_traffic,purchase_intent,units,notes`.
- **Weekly manual entry** from author's KDP report (units, date). [U: KDP only author sees]
- **Weekly report template**: published / where / what got attention / qualified traffic / purchase intent / units / what failed / what changes.