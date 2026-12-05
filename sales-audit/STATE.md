# SALES AUDIT STATE (max 30 lines)
done: P0-P6 complete; proposals written; demo BUILT+RUN+VERIFIED (run-02, 7/7 claims, independent re-check); /go/amazon MERGED to main (413e7af) + production-verified; essay STAGED on branch post/governed-demo-essay (9cd412d, NOT merged); security upgrade done (Next 16.5.0 + cross-spawn fix, draft PR #18, CI fully green); flagship essay staged; X thread draft d6; ledger created (campaigns/ledger.md)
decisions: KDP counts start now (author); no analytics; redirect=YES (branch-ready); banner fixes=YES; email capture=NO
next: author go to (a) merge essay branch + push campaign repo (essay points at the demo repo — push it first), (b) merge PR #18 (restores green CI on main), (c) external channel authorization, (d) start weekly loop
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