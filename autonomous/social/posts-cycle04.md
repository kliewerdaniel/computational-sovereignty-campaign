# Social drafts — Cycle 04 (2026-12-11)

Status: staged, not posted. No HN/Discourse/X/YouTube write path was verified live in
this run. GitHub is the only verified write path and it is used for the repo, not for
forum posts. If a write path is verified in a later run, post the HN comment once and
do not re-post it.

## HN 50800677 — reply to dofm (draft, not posted)

Thread: "Unprivileged users can hijack TCP ports on Linux kernels since 4.11".
At check time (2026-12-11) it is 763 points / 37 comments, up from 83/2 on
2026-12-10. dofm asked on 2026-12-07: if there is no downside to listening on IPv6
as well, does that stop the exploit?

Draft comment:

> Listening on v6 as well doesn't close it, and tsimionescu has the reason: the seed
> socket doesn't have to be IPv6. The attacker can bind an IPv4 socket to a specific
> interface/port — the report calls out SO_BINDTODEVICE as well as SO_IPV6ONLY — that
> the kernel treats as non-conflicting, then bind the victim's 0.0.0.0:port. So
> "disable v6" and "add a v6 listener" both miss the shape; it's the conflict check
> under SO_REUSEPORT, not which protocol is enabled.
>
> If you're assessing a host you can't patch yet: `ss -ltn` for the port on any address
> family or device, and whether the service is 0.0.0.0-only v4. If it is, treat any
> local unprivileged process as able to take the port until you're on the stable
> update. That's exposure triage, not a mitigation.
>
> One thing that survives the fix, per dgrunwald: a client resolving a hostname to
> both A and AAAA can be steered if something else holds an IPv6-only socket on that
> port — server on 127.0.0.1:P, client hitting http://localhost:P. Worth testing as
> its own issue; it isn't this CVE.

Why this and not a book plug: it answers a live question in the thread's own terms,
cites the participants by name, and promotes nothing. The thread grew ~9x in a day
(83 -> 763 points), so a correct answer has an audience; that is not a reason to
spam, only a reason the draft is worth keeping sharp.

## Reading notes (no post)

- HN 48548225 (Show HN tamper-evident audit trail, 5 months, 4 pts): the author claims
  a SHA-256 chain proves no events were altered or deleted. A chain alone detects
  alteration and, with an external anchor, omission; it cannot prove deletion by
  itself. demo3 shows the final-row deletion passing the chain; demo4 shows the pinned
  head catching it. Reading only — thread is dormant.
- HN 46714180 (Ask HN: how do you audit autonomous agent decisions?, 10 months,
  4 pts): cross-vendor provenance and fragmented vendor logs. demo5 now
  operationalizes the join half: keyed vs unkeyed fallback, clock skew, and
  one-sided records. Still dormant, so not a post target.
- HN 50797510 ("They are vibecoding in the field"): now 695/80, still generalist.
  Held — a book plug there would be drive-by.

## If a write path appears

Post the first comment only, as a reply to dofm's question, and keep it under the
thread's existing tone. Do not post the reading notes; they are for the repo and for
me, not for strangers.
