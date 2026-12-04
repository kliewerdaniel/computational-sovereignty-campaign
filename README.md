# Computational Sovereignty — a reproducible book-marketing campaign

The complete, agent-built marketing library for the book **Computational Sovereignty: Building Local-First AI Systems** (Daniel Kliewer).

- **Book:** https://www.amazon.com/dp/B0HMWFR6G7
- **Free chapter (no gate):** https://www.danielkliewer.com/sample
- **The recipe (blog post):** https://danielkliewer.com/blog/2026-12-04-computational-sovereignty-campaign

This repo is the *body of work*: the generators, the design system, the finished assets, and the distribution package. The blog post explains how a human or an agent can replicate the whole thing on local hardware.

## What's inside

| Path | What it is |
|---|---|
| `blog/` | The replication-guide post (also live on the blog). |
| `tools/cs_design.py` | The design system: palette + fonts + drawing helpers derived from the real cover. |
| `tools/make_memes.py` | 22 original memes (5 template families). |
| `tools/make_ads.py` | 16 advertising images (ads / infographics / posters / book-promos). |
| `tools/make_videos.py` | 5 narrated videos (local Qwen3-TTS voice clone + ffmpeg). |
| `tools/make_asset_index.py` | Generates `distribution/asset-index.md`. |
| `memes/ images/ video/` | The finished, verified assets. |
| `research/` | Cited market / audience / competitor / distribution analysis. |
| `social/ articles/ campaigns/` | The written body, per platform, in one voice. |
| `distribution/` | Publication calendar, posting instructions, asset index. |
| `reports/` | Campaign summary, experiment method, recommendations. |

## Reproduce it

```bash
python3 tools/make_memes.py        # 22 memes
python3 tools/make_ads.py          # 16 images
python3 tools/make_videos.py       # 5 narrated videos (needs a local TTS server)
python3 tools/make_asset_index.py  # regenerate the index
```

Requirements: Python + Pillow, ffmpeg, and (for video) a local TTS server. See the blog post for the full pipeline and the verification gates.

## Hard rules this campaign observes

No fabricated endorsements, testimonials, or sales figures. No copyrighted artwork — original compositions only, real cover only. Nothing is published or sent without explicit human authorization. Distribution is value-first and disclosed.