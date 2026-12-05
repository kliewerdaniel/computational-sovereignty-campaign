# Phase 0 — Environment

| Capability | Yes/No | Evidence |
|---|---|---|
| Web fetch to danielkliewer.com | Yes (200) | [V: cache/home.html, curl 200 88696b] |
| Site repo path | Yes | [V: ~/Projects/site-code, remote kliewerdaniel/site-code] |
| Sitemap | Yes, 240 `<loc>` | [V: cache/sitemap.xml, grep -c] |
| Local corpus (posts) | Yes, 206 md | [V: ls content/research/*.md \| wc -l] |
| Campaign assets | Yes | [V: ~/Projects/computational-sovereignty-campaign] |
| Site analytics (GA4/export) | No | [V: find ~ -iname ga4/analytics → only system plists + sas_tie.yaml config] |
| TIE / server logs | No data | [A: sas_tie.yaml is config, not traffic data] |
| Ollama context ≥64K | Yes (1,048,576) | [V: ollama show qwen4:35b-a3b-nvfp4] |

## Consequences
- **No analytics source.** All measurement must be designed around it (UTM + author-entered KDP + optional own-site redirect, all flagged as needing approval). See 06-measurement.md.
- **Corpus is local.** posts.csv/assets.csv are built from the repo + campaign dir, not by crawling (respects bandwidth limit).
- **Ollama context is ample** (1M), so local-model drafting is viable.