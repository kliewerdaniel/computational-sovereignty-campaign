# Social / forum drafts — Cycle 02 (2026-12-09)

NOT posted. Every item here is a draft with its write-path blocker named.
UTM convention: utm_source=<channel>_cycle02, utm_medium=book_marketing,
utm_campaign=cycle02. Free chapter first: https://danielkliewer.com/sample

## DRAFT 1 — Hugging Face forum reply (OPP-01), value-first, no book plug

Thread: "Governance for AI agents running open models: how do you track runs and costs?"
https://discuss.huggingface.co/t/governance-for-ai-agents-running-open-models-how-do-you-track-runs-and-costs/190833

Observed: 4 answers, 103 views, last 2026-10-27. Answer 5 already separates
model/runtime, authority+task package, candidate output, and the independent
decision. This reply adds the executable failure modes, not a fifth list.

    Adding the executable version of the four-part receipt, since the thread
    keeps describing it and nobody has shown the failure modes.

    A run receipt with four rows: model/runtime (weights sha256 + repo revision,
    engine + version + sampling, prompt/tool hash); authority/task package
    (trigger, policy version, allowed actions, approvals); candidate output
    (id + hash + status); and the independent decision (decision, reason,
    approver, record id) — appended to a hash chain.

    I tested it against four failure cases:
      - tamper a decision field: chain verify fails.
      - delete a middle row: the next row's prev still points at the deleted
        hash, so verify fails.
      - delete the final row: chain verify passes. That is the completeness
        gap — a self-held chain proves edits, not omissions.
      - rewrite a row and rechain from genesis: chain verify passes, but the
        chain head no longer matches the externally pinned head, so the anchor
        check fails.

    The last two are the point for this thread: a longer chain is not the fix.
    Pin the head somewhere the agent's credentials cannot rewrite, or use a
    witness that notices missing entries. Stdlib demo (5/5 cases as expected):
    https://github.com/kliewerdaniel/computational-sovereignty-campaign/tree/autonomous-cycle02/autonomous/demos/demo3_runtime_identity.py

    No affiliation; this is a demo I ran, not a product.

Blocker: no verified Hugging Face write path (Discourse API needs a session /
account credential; none present). Stage only; post through an authorized
session if the operator wants it live.

## DRAFT 2 — Hacker News comment (OPP-02), TCP port hijack thread

Thread: "Unprivileged users can hijack TCP ports on Linux kernels since 4.11"
https://news.ycombinator.com/item?id=50800677

Observed: 83 points, 2 comments, ~35 minutes old at research time. Writeup
read: CVE-2026-143532, kernels v4.11–v7.4-rc3, fixed in 7.4-rc4 and stable
6.1.194 / 6.6.164 / 6.12.121 / 6.18.67 / 7.3.8.

    The operational detail worth carrying: the exploit shape is a victim on
    0.0.0.0 with no IPv6 listener. The attacker seeds an IPv6-only
    SO_REUSEPORT socket on [::]:port, then binds dual-stack per-interface,
    per-CPU sockets that resemble the seed and skip the conflict check.

    So before updating, check what is actually listening: `ss -ltn` and look
    for 0.0.0.0:port without a matching [::]:port. A service on both stacks
    does not have the shape this PoC needs. That is not a general mitigation
    — the writeup is explicit that there is none without side effects — but
    it changes the exposure list tonight.

    Fixed in 7.4-rc4 and the stable releases listed above (6.1.194, 6.6.164,
    6.12.121, 6.18.67, 7.3.8). Worth a kernel bump before the next audit.

Blocker: HN comments require an interactive login session; no automated write
path verified here. Stage only; post manually under the operator's account if
wanted. Do not submit/fake engagement.

## DRAFT 3 — held, not drafted (OPP-03, vibecoding thread)

Thread is 69 points / 33 comments / 1 hour old. The existing cycle-01 draft
leans on a book plug; the thread is generalist and already has 33 comments.
Hold unless a specific comment in the thread invites a tooling answer. Do not
drive-by.

## DRAFT 4 — held (OPP-04, Cohere open-weight speech)

No direct contribution; ecosystem momentum only. Do not insert.

## DRAFT 5 — reading note, not a post (Halo thread, 5 months old)

Show HN "Halo" (37 points / 23 comments) already covers hash-chained append-only
evidence and its own disclaimer: integrity, not completeness. The thread's
witness gap is the same gap demo3 tests. Not a post target now; useful adjacent
context for the next runtime-identity piece.