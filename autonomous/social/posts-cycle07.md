# Cycle 07 — staged reply draft (not posted)

Target: the oauth.wtf review thread "WIMSE Applicability for AI Agents -04, Shorter
and Cleaner but Still No Credential Format" (shared 2026-12-14 13:00 UTC) and, if a
write path is ever verified, `wimse@ietf.org`.

Status: **staged only.** No IETF/wg, HN, Discourse, X, or YouTube write path was
verified this run; Bluesky is read-only. Do not post without operator sign-off and
a live-verified write path. No promotion; this is a review contribution.

Topic: credential format, hardware attestation, bootstrapping scope, inherit-vs-bind.

- The -04 cleanup is welcome, but the core gaps from -02 are unchanged: section 5
  is "TODO Security", the appendix is "TODO acknowledge", and the dual-identity
  credential is defined only conceptually. A verifier cannot implement a
  credential with no syntax, encoding, or binding rules.
- What is the credential format? If it is an X.509 certificate, say so; the
  removal of the `keyCertSign` sentence removed the only hint. If it is a
  WIT/CWT/custom object, define the members and how the agent and owner
  identifiers/keys are bound.
- Section 4.3 says the owner can sign with an HRoT and that multiple virtual agent
  identities can be derived from one hardware root. How are the derived identities
  certified, and what does a verifier check to distinguish hardware-backed from
  software-backed keys? Two sentences are a statement of possibility, not a
  mechanism.
- Step 3.1 assumes the server and proxy "have established a secure channel," but
  the BRSKI section is gone. Is bootstrapping out of scope? If so, say so and
  point to WIMSE architecture s3.4.1; if not, restore the mechanism or a pointer.
- The campus use case assigns the agent to Alice's R&D VLAN "according to existing
  IAM information (like RBAC)." Does "accountable for" disclaim that inheritance,
  or does the deployment inherit Alice's privileges? Please clarify inherit vs.
  bind vs. merely accountable, and what the network may do with the owner
  identity.
- Trust-anchor provisioning is out of scope, but every issuance model relies on
  owner signatures/trust anchors. Add a pointer or an explicit "after provisioning"
  boundary.