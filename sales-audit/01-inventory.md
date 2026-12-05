# Phase 1 — Inventory

## Counts (actual vs claimed)
- **Posts:** 206 local md in `content/research/` [V: build_corpus.py]. Site claims ~204 [V: task brief]. Close; +2.
- **Campaign assets:** 43 (22 memes + 16 images + 5 videos) [V: assets.csv]. Matches claimed 43 [V: task brief].

## Internal linking to the money pages (local corpus)
- posts linking `/sample`: **8** of 206 [V: posts.csv]
- posts linking `/book`: **5** of 206
- posts linking `amazon.com`: **10** of 206
- posts carrying a book banner: **0** [V: build_corpus.py]

→ Most posts do **not** link to any purchase surface. That is the dominant internal-funnel gap.

## The flagged "banner leak" — checked
- No per-post banner component exists in the current source [V: grep src "Get the Book"/"From the Book" → none].
- The only OLD_BOOK (paperback B0H6RB7D9J) links are in `SiteFooter.tsx` and `about/page.tsx`, both labeled "(paperback)" [V: grep OLD_BOOK].
- Homepage references both ASINs (2× each) [V: cache/home.html].
→ The snippet banners ("From the Book: Sovereign AI … $88") are **not present in the current build**; they likely predate it. Not a live leak, but the author should confirm the deployed older pages. [U: deployed older pages]

## assets.csv
One row per campaign asset (file, type, topic, destination=hardcover ASIN). 43 rows.