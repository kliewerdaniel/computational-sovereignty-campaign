# Social drafts — Cycle 05 (2026-12-12)

Status: staged, not posted. No HN/Discourse/X/YouTube write path was verified
live in this run. GitHub is the only verified write path and it is used for the
repo, not for forum posts. If a write path is verified in a later run, post the
HN comment once and do not re-post it.

## HN 50800677 — reply to dofm (draft, revised, not posted)

Thread: "Unprivileged users can hijack TCP ports on Linux kernels since 4.11".
At check time (2026-12-12) it is 763 points / 181 descendants (206 comments),
last comment 2026-12-11 07:49 UTC (about capabilities, not the IPv6 question).
dofm's latest message is from 2026-12-07 15:47 UTC, still unanswered.

Draft comment:

> Listening on v6 as well doesn't close it, and tsimionescu has the mechanism:
> the seed socket doesn't have to be IPv6. It can be an IPv4 socket bound to a
> specific interface/port — the report calls out SO_BINDTODEVICE alongside
> SO_IPV6ONLY — which the kernel treats as non-conflicting with 0.0.0.0:port,
> after which the attacker binds the victim's wildcard. "Disable v6" misses the
> same shape.
>
> The reverse is the part that makes "add a v6 listener" look safer than it is:
> if the victim is v6-only on [::]:port, an attacker can seed with an AF_INET
> 0.0.0.0:port socket and then bind dual-stack [::]:port (gumbo, from the
> code). So a v6 listener can turn a v4-only exposure into a dual-stack one
> without removing the seed path.
>
> For a host you can't patch yet: `ss -ltn` for the port on any address family
> or device. If the service is wildcard-only on either family (0.0.0.0, or [::]
> with v6 off), treat any local unprivileged process as able to take the port
> until the stable update. That's exposure triage, not mitigation.
>
> One thing that survives the fix, per dgrunwald: a client resolving A+AAAA can
> be steered if something else holds an IPv6-only socket on that port (server on
> 127.0.0.1:P, client hitting http://localhost:P). Worth its own issue; it
> isn't this CVE.

Why this and not a book plug: it answers dofm's actual question, uses the
thread's own terms, credits the participants who established the pieces
(tsimionescu, gumbo, dgrunwald), and promotes nothing. The thread is at 763
points with an open question from 12-07; a correct synthesis has an audience.
That is not a reason to spam, only a reason the draft is worth keeping sharp.

## Reading notes (no post)

- HN 50800677: re-read live via the Firebase API — 763 points / 181 descendants
  / 206 comments, last activity 2026-12-11 07:49 UTC. dofm's 12-07 15:47
  follow-up is the latest thing he said and has no reply. tsimionescu (12-07
  16:38, 17:04; 12-08 01:36) explains the seed-socket mechanism and the
  NIC-bound variant; gumbo (12-07 18:06) adds the reverse case (v6-only victim,
  IPv4 0.0.0.0 seed, dual-stack bind); dgrunwald (12-08 04:59) adds the
  client-side A+AAAA steering that survives the fix; mannyv (12-10 00:16) notes
  a new interface/port route that requires privileges. The draft now carries
  gumbo's reverse case, which was not in the cycle-04 version.
- HN 50797510 ("They are vibecoding in the field"): 695 points / 381 comments,
  still generalist. Held — a book plug there would be drive-by.
- HN 48548225 and 46714180: dormant (5 and 10 months), context only.
- HF 190833 ("Governance for AI agents running open models: how do you track
  runs and costs?"): re-checked 2026-12-12 — 4 answers, 103 views, last
  2026-10-27. Answer 5 is the four-part run receipt (demo3). demo6 adds the
  cross-store join receipt, which the thread does not yet have. No HF write
  path verified; staged only.
- demo6_join_receipt.py: 9/9 cases as expected, exit 0 (log
  demos/demo6_output.log). It closes demo5's false attribution: an unkeyed
  candidate is reported but never certified; a tampered store, a relabeled
  pair, a relaxed rule, and altered candidate metadata are all rejected.

## If a write path appears

Post the HN comment once, as a reply to dofm's question, in the thread's tone.
Do not post the reading notes; they are for the repo and for me, not for
strangers.