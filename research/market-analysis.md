# Market analysis — Computational Sovereignty

**Book:** Computational Sovereignty: Building Local-First AI Systems — Daniel Kliewer
**ASIN:** B0HMWFR6G7 · https://www.amazon.com/dp/B0HMWFR6G7
**Prepared:** 2026-12-04 · all figures below are from public sources, cited inline.

## The demand signal is real, and it is not enterprise

Local AI stopped being a tinkerer hobby and became a default install between 2024 and 2026.

- **Runtime mindshare.** Ollama ~187.6K GitHub stars, llama.cpp ~135.6K, ComfyUI ~147.5K (aiwiki.ai, Nov 2026). Google searches for "Ollama" are ~3× September 2024 (huggingface.co/blog/exolabs/state-of-local-ai-2026).
- **Model supply.** New MLX (Mac-format) models went from 113/month in Jan 2024 to 2,960/month in Aug 2026; NVFP4 from 46 to 569/month (same source).
- **Hardware adoption.** People listing a home-AI device on their Hugging Face profile grew 2.6×–8.3× May→Sep 2026 (Apple M4 3.1×, DGX Spark 8.3×) (same source).
- **Capability parity.** Independent 2026 benchmarks put local inference on consumer hardware at ~70–85% of frontier quality on common tasks (maketocreate.com).
- **Agents.** The autonomous-agents market was ~$7.9B in 2025 heading to ~$96.8B by 2034 (32.1% CAGR); on-prem deployment grows ~28.6%/yr as regulated buyers keep data and models in-house (dataintelo.com). Open-weight families (Qwen, Llama, DeepSeek) are the route to run agents locally in sovereign settings (same).

## The honest counterpoint (and why it helps)

Inside companies, open models' share *fell* from 19% to 11% during 2025 (Menlo Ventures, via state-of-local-ai-2026 and maketocreate.com). The boom is **developers and enthusiasts, not enterprises**. That is exactly our buyer: an individual who owns hardware, reads the changelog, and does not want a landlord. We should not spend effort chasing enterprise procurement; we should speak to the person who already has an M4 and is curious.

## Why this book, why now

Most local-AI writing is either (a) a tool tutorial ("how to use Ollama") or (b) a model-building treatise (train your own LLM). Neither answers the question the boom raises: **what do you actually own, and what do you rent, when your intelligence runs on a box you control?** That is the sovereignty/architecture/governance gap this book occupies. The market has created the hardware and the weights; the missing layer is the *engineering foundations of owning the stack* — which is precisely the book's thesis.

## Conclusion

Demand is real, growing, and concentrated in an independent, hardware-owning, self-hosting audience. The book's positioning (sovereignty over tooling) is differentiated and timely. Optimize for that audience, not for enterprise.