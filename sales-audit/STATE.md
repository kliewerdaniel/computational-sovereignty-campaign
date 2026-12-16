# SALES AUDIT STATE (max 30 lines)
done: P0-P6 complete; proposals written; demo BUILT+RUN+VERIFIED (run-02, 7/7 claims, independent re-check); /go/amazon MERGED + production-verified; essay PUBLISHED 2026-12-05 (ee43ef5, browser-verified, CI green); security upgrade MERGED (PR #18: Next 16.5.0 + cross-spawn, CI green); campaign repo pushed (4114158); X thread d6 drafted; ledger created (campaigns/ledger.md); concept-CTA MERGED + production-verified 2026-12-16 (site e6fc5ab: article→CTA 51→149/214, CI+smoke green, ledger E06, E01 closed)
decisions: KDP counts start now (author); no analytics; redirect=YES (branch-ready); banner fixes=YES; email capture=NO
next: (a) xurl one-time auth by author (X thread d6 ready), (b) dev.to + Reddit credentials (none exist), (c) optional: owner-verified BOOK_LINKS entry for the essay context CTA, (d) start weekly loop
blockers: none
open questions: none; author to fill weekly-metrics.csv units

## findings
- 206 posts; 8 /sample,5 /book,10 amazon -> internal funnel gap
- /sample leads to purchase; no email capture; no UTM
- 0 per-post banners in source; old-book links footer/about (labeled)
- assets 43 matches; no analytics locally
- demo repos present; ollama context 1M
- NEW: governed-agent demo verified 7/7 claims, 15 hashed audit records, exfiltrate probe refused
- NEW: /go/amazon 302-verified live on :3100; all 5 CTA surfaces render hop href; machine-readable resources keep canonical Amazon URL
- NEW: Next.js build prints a one-time security-upgrade nudge (advisory); retry passes; upgrade decision is the author's
- NEW: banner-leak [U] RESOLVED by sampling: deployed /, /book, /sample, /research, one 2025 post -> 0 "From the Book" banners