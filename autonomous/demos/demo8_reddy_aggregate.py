#!/usr/bin/env python3
"""demo8_reddy_aggregate.py — the aggregate's subtraction gap and the aud-chain alternative.

Grounds:
  * draft-reddy-wimse-aggregate-signatures-01 (28 Sep 2026, expires 1 Apr 2027),
    s5.3 "Non-Removability of Interior Signatures" and Appendix A.
  * The oauth.wtf review (20 Nov 2026): the first hop's "aggregate" is just its own
    signature, sent in the clear to the second hop; anyone who sees two consecutive
    messages can subtract and recover an individual signature. The same review notes
    that each hop already signs wimse-aud, naming the next recipient, so a stripped
    hop can leave a visible gap with ordinary signatures.
  * The draft's s5.3 argument: "To make a verifier accept a chain with one hop
    removed, an attacker needs the aggregate for the remaining hops. Producing that
    value means subtracting the removed hop's individual signature from the
    aggregate. That signature was never sent, so the attacker cannot do this."

What this models:
  * A three-hop request chain H1 -> H2 -> H3 -> D. H2 is a pass-through that
    forwards the body unchanged. That is exactly the case Appendix A says the
    aggregate closes: removing a hop that signed but did not change the message
    leaves the lineage digests aligned.
  * Lineage digests: each hop records the body digest it received and the body
    digest it forwarded. H2's input and output digests are equal, so dropping H2
    keeps the digest chain intact.
  * An additively homomorphic aggregate A = sum(s_i) over Z_P. This is the
    algebraic shape of BLS aggregation (additive in the exponent group). It uses a
    scalar stand-in for the group element, not BLS, and makes no claim about BLS
    security parameters or about any real signature scheme.
  * The per-hop "signature" is a toy Schnorr-like scalar: s_i = sk_i * m_i mod P,
    with public key pk_i = sk_i * G mod P and check s_i * G == pk_i * m_i mod P.
    It is legible, not secure, and not a signature scheme anyone should deploy.
    What matters for the demo is the property it needs: s_i is known to hop i and
    can be subtracted from the aggregate.

Cases (each is checked against its expected outcome; the demo exits 0 only if all
match):

  1. Full chain. Aggregate verifies and the digest chain is consistent. (accept)
  2. An external remover who does NOT have s2 deletes H2's entry and leaves the
     aggregate alone. The aggregate no longer matches H1+H3. (reject)
     This is the draft's s5.3 claim holding for a remover without s_k.
  3. H2 itself removes its own entry and subtracts its own s2: A' = A - s2. The
     result verifies over H1+H3, and because H2 passed the body through, the
     lineage still lines up. (accept — the gap: the signer can remove its own
     contribution, and for a pass-through this is the silent-forwarder case.)
  4. An observer sees A1 = s1 on H1->H2 and A2 = s1+s2 on H2->H3. It computes
     s2 = A2 - A1 and recovers H2's individual signature exactly.
     (disclose — the "never sent" claim is false on the wire; the first hop's
     aggregate is its own signature.)
  5. Aud-chain mode with individual signatures: each hop signs (body digest,
     aud = next identity). H2 removes its entry; the verifier walks aud from H1
     and finds H1's aud=H2 with no presented H2. (reject — the gap is visible.)
  6. H3 re-origins as a one-hop chain to D (only H3 presented, aud=D). The
     arithmetic verifies, but the destination's policy says only H1 may originate.
     (reject — policy/anchor is needed for the ends; the aud chain alone does not
     stop re-origination.)
  7. Tamper: H2 claims out=body2 but forwards body3, and H3 signs in=body3.
     The aggregate over the presented entries can be consistent, but the digest
     chain H2.out != H3.in breaks it. (reject — lineage attribution works.)

Stdlib only. Exit 0 iff every case behaves as expected.

Book tie-in: the book's local-first thesis is that a system must separate what a
model proposes from what the machine is permitted to do, and must own its execution
environment to trust what it produces. This demo tests the machine-side half: what
a destination can verify from a message alone, and what it cannot.

Usage: python3 demo8_reddy_aggregate.py
"""
from __future__ import annotations

import hashlib
import sys

P = (1 << 61) - 1  # Mersenne prime; the toy additive group is Z_P
G = 2              # toy generator (not a claim about a cryptographic group)


def mod(x):
    return x % P


def digest(body: bytes) -> int:
    """Stable body digest used by the lineage layer (truncated to the toy group)."""
    return int.from_bytes(hashlib.sha256(body).digest()[:8], "big") % P


def toy_sign(sk: int, m: int) -> int:
    return (sk * m) % P


def toy_verify(pk: int, m: int, s: int) -> bool:
    return (s * G) % P == (pk * m) % P


class Hop:
    def __init__(self, name: str, sk: int, body: bytes, aud: str):
        self.name = name
        self.sk = sk
        self.body = body
        self.in_digest: int | str = 0
        self.out_digest: int = 0
        self.s: int = 0
        self.aud = aud
        self.pk = (sk * G) % P

    def sign(self):
        self.s = toy_sign(self.sk, self.out_digest)
        return self

    def set_lineage(self, in_digest: int | str, out_digest: int) -> "Hop":
        self.in_digest = in_digest
        self.out_digest = out_digest
        return self


def build_pass_chain():
    """H1 -> H2 (pass-through) -> H3 -> D, all over the same body."""
    body = b"task: summarize the local stack"
    h1 = Hop("H1", 101, body, "H2")
    h2 = Hop("H2", 202, body, "H3")
    h3 = Hop("H3", 303, body, "D")
    d = digest(body)
    h1.set_lineage("origin", d)
    h2.set_lineage(h1.out_digest, h1.out_digest)  # pass-through: in == out
    h3.set_lineage(h2.out_digest, h2.out_digest)
    for h in (h1, h2, h3):
        h.sign()
    return [h1, h2, h3], d


def aggregate(hops):
    return sum(h.s for h in hops) % P


def verify_aggregate(presented, aggregate_value):
    """Verify each presented signature and the single aggregate over the set."""
    total = 0
    for h in presented:
        if not toy_verify(h.pk, h.out_digest, h.s):
            return False, f"bad signature for {h.name}"
        total = (total + h.s) % P
    if total != aggregate_value:
        return False, f"aggregate mismatch: presented sum {total} != carried {aggregate_value}"
    return True, "aggregate verifies over presented set"


def check_lineage(presented):
    """Walk the presented hops in order; each out must equal the next in."""
    for a, b in zip(presented, presented[1:]):
        if a.out_digest != b.in_digest:
            return False, f"lineage break: {a.name}.out != {b.name}.in"
    return True, "lineage consistent"


def verify_aud_chain(presented, initiator):
    """Walk aud from the initiator; every named hop must be presented and valid."""
    entries = {h.name: h for h in presented}
    cur = initiator
    seen = set()
    while cur != "D":
        if cur not in entries:
            return False, f"aud gap: previous hop names {cur}, not presented"
        h = entries[cur]
        if not toy_verify(h.pk, h.out_digest, h.s):
            return False, f"bad signature for {h.name}"
        if cur in seen:
            return False, f"aud cycle at {cur}"
        seen.add(cur)
        cur = h.aud
    return True, "aud chain complete to D"


def outcome_accept():
    return "accept"


def main():
    hops, body_digest = build_pass_chain()
    h1, h2, h3 = hops
    full_A = aggregate(hops)
    results = []

    def record(cid, description, expected, actual, detail):
        results.append((cid, description, expected, actual, detail))

    # 1. Full chain
    ok, detail = verify_aggregate(hops, full_A)
    ok2, detail2 = check_lineage(hops)
    record("1", "full chain: aggregate + lineage", "accept",
           "accept" if ok and ok2 else "reject", f"{detail}; {detail2}")

    # 2. External remover without s2: drops H2's entry, keeps the aggregate.
    presented = [h1, h3]
    ok, detail = verify_aggregate(presented, full_A)
    ok2, detail2 = check_lineage(presented)
    record("2", "external remover without s2 drops H2, keeps A",
           "reject", "accept" if ok and ok2 else "reject", f"{detail}; {detail2}")

    # 3. H2 self-removes: it knows s2, so it can subtract its own contribution.
    a_primed = (full_A - h2.s) % P
    presented_self = [h1, h3]
    ok, detail = verify_aggregate(presented_self, a_primed)
    ok2, detail2 = check_lineage(presented_self)
    record("3", "H2 self-removes (pass-through) with A' = A - s2",
           "accept", "accept" if ok and ok2 else "reject",
           f"{detail}; {detail2} — SELF-REMOVAL SUCCEEDS (the finding)")

    # 4. Observer sees A1 = s1 and A2 = s1 + s2, then subtracts.
    a1 = h1.s
    a2 = (h1.s + h2.s) % P
    recovered = (a2 - a1) % P
    record("4", "observer recovers H2 signature from consecutive aggregates",
           "disclose", "disclose" if recovered == h2.s else "fail",
           f"A1={a1}, A2={a2}, s2_recovered={recovered}, s2={h2.s}")

    # 5. Aud-chain mode with individual signatures; H2 removes its entry.
    presented_aud = [h1, h3]
    ok, detail = verify_aud_chain(presented_aud, "H1")
    record("5", "H2 self-removes in aud-chain mode",
           "reject", "accept" if ok else "reject", detail)

    # 6. H3 re-origins as a one-hop chain to D; arithmetic valid, policy rejects.
    presented_reorigin = [h3]
    ok, detail = verify_aud_chain(presented_reorigin, "H3")
    policy_ok = h3.name == "H1"  # only H1 may originate, per destination policy
    record("6", "H3 re-origins as initiator (policy: only H1)",
           "reject", "accept" if ok and policy_ok else "reject",
           f"aud_chain={'ok' if ok else 'fail'}; policy={'ok' if policy_ok else 'reject'}")

    # 7. Tamper: H2 claims out=body2 but forwards body3; H3 signs in=body3.
    body2 = b"task: summarize the local stack (H2 claimed)"
    body3 = b"task: summarize the local stack (H3 actual)"
    t1 = Hop("H1", 101, body2, "H2")
    t2 = Hop("H2", 202, body2, "H3")
    t3 = Hop("H3", 303, body3, "D")
    t1.set_lineage("origin", digest(body2))
    t2.set_lineage(t1.out_digest, digest(body2))  # H2 claims body2
    t3.set_lineage(digest(body3), digest(body3))  # H3 saw body3
    t1.sign()
    t2.sign()
    t3.sign()
    presented_t = [t1, t2, t3]
    ok, detail = verify_aggregate(presented_t, aggregate(presented_t))
    ok2, detail2 = check_lineage(presented_t)
    record("7", "tamper: H2 claims body2, forwards body3",
           "reject", "accept" if ok and ok2 else "reject",
           f"{detail}; {detail2}")

    # 8. Informational: element count in the toy model.
    results.append(("8", "size (informational)", "info", "info",
                   "1 aggregate element vs 3 individual elements in the model"))

    width = 78
    print("=" * width)
    print("demo8_reddy_aggregate.py — additive aggregate subtraction / aud-chain gap")
    print("Toy scalar model over Z_P, not BLS. No real signature scheme is implemented.")
    print("=" * width)
    for cid, desc, expected, actual, detail in results:
        mark = "PASS" if (expected == actual or (expected == "info" and actual == "info")) else "FAIL"
        print(f"\n[{cid}] {desc}")
        print(f"  expected: {expected:8s}  actual: {actual:8s}  {mark}")
        print(f"  {detail}")

    failures = [r for r in results if not (r[2] == r[3] or (r[2] == "info" and r[3] == "info"))]
    print("\n" + "=" * width)
    print(f"{len(results) - len(failures)}/{len(results)} cases behaved as expected")
    if failures:
        print("FAILURES:")
        for r in failures:
            print(f"  [{r[0]}] expected {r[2]}, got {r[3]}: {r[4]}")
        return 1
    print("All cases behaved as expected. Cases 3 and 4 are the findings:")
    print("  * the signer can remove its own contribution from the aggregate;")
    print("  * an observer can recover an interior signature from consecutive aggregates.")
    print("The aud-chain mode (case 5) catches self-removal by making the gap visible.")
    return 0


if __name__ == "__main__":
    sys.exit(main())