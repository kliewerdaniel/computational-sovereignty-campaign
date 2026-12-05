# Proposal: banner / book-CTA fixes (APPROVED by author 2026-12-04)

Current source has NO per-post banner; old-paperback links exist only in `SiteFooter.tsx` and `about/page.tsx`, labeled "(paperback)" [V: grep OLD_BOOK].

## Fixes
1. Make the **hardcover (B0HMWFR6G7)** the primary CTA everywhere; keep the old paperback clearly secondary and labeled.
2. `SiteFooter` / `about`: list hardcover first, paperback second (already labeled) — confirm order.
3. **Verify deployed older pages** for stale "From the Book: Sovereign AI … $88" banners; if any point to the paperback as the main CTA, repoint them to the hardcover. [U: deployed pages not crawled]
4. Do NOT add email capture (author declined).

## Not done here
Not applied to live site / main branch. Apply on a branch and merge when you say go.