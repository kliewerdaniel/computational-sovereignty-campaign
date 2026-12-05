# SALES AUDIT STATE (max 30 lines)
done: P0-P6 complete; proposals written; demo BUILT+RUN+VERIFIED (run-02, 7/7 claims, independent re-check); /go/amazon IMPLEMENTED on branch feat/go-amazon-redirect (site-code 413e7af, gates green, 302 verified live, NOT pushed); flagship essay staged; X thread draft d6; ledger created (campaigns/ledger.md)
decisions: KDP counts start now (author); no analytics; redirect=YES (branch-ready); banner fixes=YES; email capture=NO
next: author go to (a) push/merge site branch, (b) stage demo+essay post for publish, (c) start weekly loop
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