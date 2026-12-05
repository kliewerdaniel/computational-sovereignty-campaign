# Phase 2 — Funnel walk

Fetched once, cached: / (home), /book, /sample, /agents, /paths. Representative posts read from local corpus (no extra fetches).

## What a visitor sees / next click / friction
- **/** : home references both ASINs; next click → /book. Friction: none critical.
- **/book** : "Buy the hardcover" (8×) + amazon hardcover link (6×) + /sample (4×) + "unified memory" hardware note. Price/hardware stated. Friction: TOC access not confirmed above fold [U]; no email capture.
- **/sample** : leads to purchase — $88 (6×), /book (8×), Buy (4×), amazon (2×). **Good:** free chapter has a purchase CTA.
- **/agents** : "For agents" (machine-readable). Not a buyer surface; fine.
- **/paths** : "Learning paths". Educational; could host book links (few do).

## Checks
| Check | Result | Evidence |
|---|---|---|
| Audience clarity above fold | Med | home/book state local-first thesis [V: cached pages] |
| Reader proof of what to build | Low-Med | /paths exists but thin on build proof [U] |
| TOC access | [U] | not confirmed above fold on /book |
| Free-chapter prominence | High | /sample linked from /book + /sample has CTA [V] |
| /sample → purchase | Yes | [V: sample.html Buy+amazon] |
| Price justification | Med | $88 + hardware note present [V] |
| Stale banners | Not in current build | [V: 0 banners in source] |
| Email capture | None | [V: 0 email/newsletter] |
| Click tracking (UTM) | None | [V: 0 utm_ in cached pages] |

## Proposals (rated)
1. **Own-site redirect `/go/amazon?src=`** to count outbound clicks. Impact High · Effort Low-Med · Confidence High · Measurability Med · **needs approval**.
2. **Add book/sample links to the ~200 posts that lack them.** Impact High · Effort Med · Confidence High · Measurability Med.
3. **Add a minimal email capture** (free-chapter gate optional). Impact Med · Effort Med · Confidence Med · Measurability Med · needs approval.
4. **Confirm/verify deployed older pages' banners.** Impact Low-Med · Effort Low · Confidence [U].
5. **Surface TOC above fold on /book.** Impact Med · Effort Low · Confidence Med.