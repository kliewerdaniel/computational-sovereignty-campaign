# Cycle 08 — staged reply draft (not posted)

Target: the oauth.wtf review "Per-Call Proofs for Local MCP Tools, -02 Update"
(2026-12-15) and, if a write path is ever verified, `wimse@ietf.org`.

Status: **staged only.** No IETF/wg or oauth.wtf write path was verified this
run (Bluesky is read-only; X 403/absent `xurl`; YouTube creds absent; HN login
interactive). Do not send without operator sign-off and a live-verified write
path. No promotion; this is a review contribution.

Topic: direct verification in stdio, restart/replay semantics, attempt
assignment, the reserved extension prefix, and the OAuth mapping.

- The -02 fixes are real: the Action Digest now includes the Target Identifier,
  lost verify answers get `attempt`/`replayed`/`consumedAttempt`/`reissue`, and
  the audit records link through a Proof Reference. Those close the previous
  interop gaps.

- Direct verification with a shared secret is a problem in the deployment stdio
  actually uses. Section 3.3 admits the agent "can read the Tool Server's
  environment"; the Tool Server is a child of the agent host, same user and
  environment. A shared secret there is readable by the agent, so the agent can
  mint its own proof. In a toy model of the draft's mechanics (demo9, 7/7),
  case 3 has the agent read the provisioned secret from its environment and
  mint a valid proof for an unauthorized destructive action; the Tool Server
  accepts it (`forge-accepted`). Case 4, with the secret absent from the agent
  environment, rejects. Recommendation: restrict direct verification to
  asymmetric keys (the Tool Server verifies with a public key; the CA holds the
  signing key) or move it to a profile, as the review suggests.

- Restart semantics are still unresolved. In direct mode the Tool Server
  enforces single use itself; a restart clears its in-memory replay cache.
  demo9 case 5 accepts a proof that was consumed and executed once, after the
  Tool Server restarts (`replay-accepted`). The draft should say who owns
  consumption across restarts and what a restarted server's attempt counter
  means.

- Attempt assignment: the Tool Server assigns `attempt` and starts again at 1
  after a restart. The Call Authority should assign it, or the draft should
  define the restarted-server case and the `(Proof Reference, attempt)`
  uniqueness key explicitly. Otherwise a restarted server can reuse attempt
  numbers in a way the current text does not foreclose.

- The extension identifier still uses the reserved `io.modelcontextprotocol/`
  prefix next to a note telling implementers to use a vendor prefix. Use a
  vendor prefix in the example.

- The OAuth parallel is now worth citing: delegated verification is token
  introspection, direct verification is a locally checked access token, and
  RAR/Transaction Tokens address the same freshness/audience problems. The
  draft works through the trade-offs without citing any of them.

- The most useful next step is still running code: a public Call Authority plus
  one MCP tool server, testing the Target Identifier, attempt numbering, record
  linking, and the stdio binding. demo9 is a toy HMAC model over a canonical
  JSON digest, single process, trust boundary modeled not enforced; it is not a
  secure protocol and does not implement the asymmetric alternative. Its useful
  result is the split: delegation, target binding, and consumption state hold
  (cases 1, 2, 4, 6, 7), while co-located shared secrets and restart-cleared
  replay state do not (cases 3, 5).