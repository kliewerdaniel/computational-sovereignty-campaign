# Social / forum drafts — Cycle 03 (2026-12-10)

NOT posted. Every item is a draft with its write-path blocker named.
UTM convention: utm_source=<channel>_cycle03, utm_medium=book_marketing,
utm_campaign=cycle03. Free chapter first: https://danielkliewer.com/sample

## DRAFT 1 — Hacker News comment (OPP-02), TCP port hijack thread — REVISED

Thread: "Unprivileged users can hijack TCP ports on Linux kernels since 4.11"
https://news.ycombinator.com/item?id=50800677

Observed 2026-12-10: 83 points / 2 comments. The second comment (dofm, ~5 min
before the check) asks whether listening on IPv6 as well would stop the exploit.
That question makes this draft more useful than the cycle-02 version: it answers
the objection instead of repeating the exposure check.

    The operational detail worth carrying: the exploit shape is a victim on
    0.0.0.0 with no IPv6 listener. The attacker seeds an IPv6-only
    SO_REUSEPORT socket on [::]:port, then binds dual-stack per-interface,
    per-CPU sockets that resemble the seed and skip the conflict check.

    To the question above: if a service already listens on [::]:port, the seed
    has something to conflict with, so the shape changes. The PoC needs a
    victim with an IPv6-only listener and no IPv6 socket on that port. Check
    what is actually bound with `ss -ltn` and look for 0.0.0.0:port without a
    matching [::]:port. A service on both stacks does not present the shape
    this PoC needs.

    That is exposure triage, not a mitigation. The writeup is explicit that
    there is no general fix without side effects, and this is a kernel-level
    race, so the durable answer is the stable update: 7.4-rc4 and
    6.1.194 / 6.6.164 / 6.12.121 / 6.18.67 / 7.3.8. Listening on both stacks
    is still reasonable hygiene; it just shouldn't be treated as the fix.

Blocker: HN comments require an interactive login session; no automated write
path verified here. Stage only; post manually under the operator's account if
wanted. Do not submit/fake engagement.

## DRAFT 2 — held, not drafted (OPP-03, vibecoding thread)

Thread: 69 points / 33 comments, still generalist and already crowded. The
cycle-01 draft leaned on a book plug; hold unless a specific comment invites a
tooling answer. Do not drive-by.

## DRAFT 3 — reading note, not a post (OPP-12, Show HN tamper-evident audit trail)

Thread "Show HN: Tamper-evident audit trail for AI coding agent activity"
(https://news.ycombinator.com/item?id=48548225): 4 points / 4 comments / 5 months.
The author's claim is that a SHA-256 hash chain lets you "verify that no events
were altered or deleted after the fact." A chain alone detects alteration and,
with an external anchor, omission — a chain held by the same producer cannot
prove that a row was never there. That is exactly the gap demo3/demo4 test
(final-row deletion passes the chain; the pinned head does not). Useful adjacent
context, but the thread is 5 months old and dormant; not a post target.

## DRAFT 4 — reading note, not a post (OPP-11, Ask HN audit agent decisions)

Thread "Ask HN: How do you audit autonomous AI agent decisions?"
(https://news.ycombinator.com/item?id=46714180): 4 points / 2 comments / 10 months.
The question is cross-vendor decision provenance and fragmented vendor logs.
Demo3/demo4 answer the integrity/completeness/anchoring half concretely; the
cross-vendor join problem is bigger than this repo. Dormant; not a post target.