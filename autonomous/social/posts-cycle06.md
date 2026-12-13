# Social drafts — Cycle 06 (2026-12-13)

Status: **nothing posted.** No forum/write path was verified live in this run.
GitHub is the only verified write path and it was used for the repo, not for
forum posts. If a write path is verified in a later run, post only what the
thread still needs — do not re-post a cycle-05 draft whose question has been
answered.

## HN 50800677 — reply to dofm: HELD (draft superseded in-thread)

Thread: "Unprivileged users can hijack TCP ports on Linux kernels since 4.11".
At check time (2026-12-13) it is **764 points / 181 descendants**, last activity
2026-12-12 06:16 UTC (mannyv, privileged new-interface route).

The cycle-05 draft's premise is gone. dofm's 12-07 15:47 question — does listening
on IPv6 as well stop the exploit? — was answered in-thread by wolrah (12-07
21:42) with three mitigations (fix the service to listen on v6; a dummy listener
on the equivalent v6 ports; disable v6, which he explicitly argued against), and
dofm acknowledged it (12-07 21:47) before arguing that disabling v6 may be an
acceptable short-term move on a closed shared host. The mechanism is also
documented: tsimionescu (12-08 07:36) walks the seed-socket conflict-cache step
by step; gumbo (12-08 00:06) gives the reverse (v6-only victim seeded with an
AF_INET 0.0.0.0:port socket, then dual-stack bind); dgrunwald (12-08 10:59) has
the client-side A+AAAA steering that survives the fix; mannyv (12-10 06:16) has
the privileged new-interface route.

**Decision: do not post.** The reply would restate wolrah's mitigation list and
add no new fact. The cycle-05 draft remains in `posts-cycle05.md` as a reference
for the next time this thread opens, not as a queued post.

## HN 50797510 — "They are vibecoding in the field"

695 points / 381 comments, still generalist. Held. A book plug would be drive-by.

## WIMSE reading notes (no post)

Two live drafts, different gaps:

- **Ezell, "Interoperability Profile for Cross-Runtime Agentic Delegation and
  Execution Provenance" (draft-00, 11 Dec 2026, expires 14 Jun 2027)** — read in
  full. s6.1/6.2: `chain_id` (one-way SHA-256 over length-framed DT_0.iss,
  DT_n.iss, leaf_digest) plus a per-request `invocation_id` (UUIDv7 at T=0);
  two immutable records (`gate_decision` at T=0; `execution_outcome` only on
  allow); `prev_record_hash` chaining with a 32-byte zero genesis; periodic
  external anchoring of head + monotonic seq + UTC; an allow with no outcome
  beyond `max_execution_ttl` is indeterminate, not a denial. s8.4: ES256
  mandatory-to-implement for audit signing, MCP pinned to 2025-03-26, non-HTTP
  transports out of scope. NEG-01..NEG-12 is a deterministic negative matrix.
- **Reddy/Tschofenig/Sheffer, "Authenticated Provenance for WIMSE Delegation
  Chains" (review 2026-11-20)** — extends RFC 9421 HTTP signatures with lineage
  digests and an aggregate signature so the destination sees every hop. Review
  limits: BLS only and the WIT algorithm identifier is undefined; the
  individual-signature fallback has no wire format; earlier hops' verification
  rules are missing (their signatures may have expired); fan-out breaks the
  response chain; the first hop's "aggregate" is its own signature and can be
  subtracted from two consecutive messages. This is a different gap from Ezell's:
  Ezell pairs gate/execution records, Reddy aggregates the signature path.

`demo7_audit_records.py` implements Ezell's paired-record contract and its limits:
12/12 cases, exit 0 (`demos/demo7_output.log`). It covers clean pairs, deny
without outcome, two invocations under one chain_id, stale allow -> indeterminate,
fresh allow -> pending, orphan outcome, outcome-for-deny, tamper, resealed
rewrite under a stale anchor, truncation, unanchored tail, and the limit where
rewriting log and anchor together still passes (witness independence, not
cryptography). HMAC stands in for ES256 JWS and is labelled as such.

## HF 190833 — reading only

Re-read 2026-12-13: five answers unchanged, answer 5 still the four-part run
receipt (demo3). The page extract did not expose reply/view counts, so the last
observed values (4 answers / 103 views, 2026-10-27) are carried forward, not
re-measured. No HF write path.

## Bluesky — read-only

Three posts, all WIMSE: the Ezell share (2026-12-11 21:00, 0 replies),
the datatracker announcement (2026-12-11 10:42, threadgate allow=[]), and the
Reddy review share (2026-12-13 13:00, 0 engagement). No write path verified.