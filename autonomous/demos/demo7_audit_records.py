#!/usr/bin/env python3
"""demo7_audit_records.py — paired gate/execution records, 1:1 by invocation_id,
and a periodic external anchor. Extends demo6 (receipts) toward the provenance
section of draft-ezell-wimse-delegation-interop-profile-00 (11 Dec 2026).

The draft (s6.1/s6.2) specifies two immutable records per invocation:
  * gate_decision, emitted synchronously at T=0 (allow or deny);
  * execution_outcome, emitted only when the decision was allow, on completion,
    error, or gate-enforced timeout.
It pairs them 1:1 by (chain_id, invocation_id): chain_id groups repeated calls
under one grant, invocation_id is generated per request at T=0 and is the only
thing that can pair a decision with its outcome. It also specifies prev_record_hash
chaining over the previous record's compact serialization, plus periodic external
anchoring of the chain head, sequence number and UTC timestamp, because hash
chaining alone cannot detect deletion of the final records. s8.4 requires an
allow whose outcome is missing beyond max_execution_ttl to be treated as an
indeterminate ("unknown") execution for forensic review, not as a denial.

This demo models that contract with stdlib only:
  * HMAC-SHA256 over the canonical record stands in for the draft's ES256 JWS
    envelope. It is a stand-in, not a JWS, and the key is shared in-process.
  * The witness anchor is a separate store. Single-process, so independence is
    modeled by which store is used, not enforced by the OS. Case 11 shows the
    limit: an attacker who controls both the log and the anchor passes.
  * "now" and the TTL are explicit parameters; nothing is inferred from wall time.

Stdlib only. Exit 0 iff every case behaves as expected.

Usage: python3 demo7_audit_records.py
"""
import base64
import hashlib
import hmac
import json
import sys

GENESIS = base64.urlsafe_b64encode(b"\x00" * 32).decode().rstrip("=")
KEY = b"demo-audit-signing-key"  # stand-in for the gate's audit-signing key
TTL = 300  # max_execution_ttl, seconds


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def digest(record):
    """SHA-256 over the canonical record, base64url (no padding)."""
    raw = hashlib.sha256(canon(record).encode("utf-8")).digest()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def sign(record):
    """HMAC over the canonical record minus its own sig field (the 'signing input')."""
    unsigned = {k: v for k, v in record.items() if k != "sig"}
    raw = hmac.new(KEY, canon(unsigned).encode("utf-8"), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def make_record(event_type, chain_id, invocation_id, at, **fields):
    rec = {
        "event_type": event_type,
        "chain_id": chain_id,
        "invocation_id": invocation_id,
        "at": at,  # integer seconds; stands in for RFC 3339 UTC
    }
    rec.update(fields)
    return rec


def seal(records):
    """Set prev_record_hash and sig in order. Returns the same list."""
    prev = GENESIS
    for rec in records:
        rec["prev_record_hash"] = prev
        rec["sig"] = sign(rec)
        prev = digest(rec)
    return records


def anchor(records, anchored_at, anchor_id):
    """External anchor: chain head, monotonic sequence, UTC timestamp."""
    return {
        "seq": len(records),
        "head": digest(records[-1]) if records else GENESIS,
        "anchored_at": anchored_at,
        "anchor_id": anchor_id,
    }


def verify(records, anchor, now, ttl=TTL):
    """Return (status, detail) with status in valid|invalid|indeterminate|pending|unanchored."""
    prev = GENESIS
    seen_inv = set()
    decisions = {}
    outcomes = []

    for i, rec in enumerate(records, 1):
        if rec.get("prev_record_hash") != prev:
            return "invalid", f"prev mismatch at seq {i} (chain broken)"
        if not hmac.compare_digest(str(rec.get("sig", "")), sign(rec)):
            return "invalid", f"bad signature at seq {i} (tampered or unchained)"
        prev = digest(rec)
        et = rec.get("event_type")
        if et not in ("gate_decision", "execution_outcome"):
            return "invalid", f"unknown event_type at seq {i}: {et!r}"
        if rec.get("invocation_id") in seen_inv and et == "gate_decision":
            return "invalid", f"duplicate gate_decision invocation_id at seq {i}: {rec['invocation_id']}"
        seen_inv.add(rec["invocation_id"])
        if et == "gate_decision":
            if rec.get("decision") not in ("allow", "deny"):
                return "invalid", f"bad decision at seq {i}: {rec.get('decision')!r}"
            decisions[rec["invocation_id"]] = rec
        else:
            if rec.get("outcome_status") not in ("success", "error", "timeout", "unknown"):
                return "invalid", f"bad outcome_status at seq {i}: {rec.get('outcome_status')!r}"
            outcomes.append(rec)

    # Anchor first: an unanchored tail is not a denial, and a stale anchor
    # must not be masked by an indeterminate-pair message.
    n = len(records)
    if anchor["seq"] > n:
        return "invalid", f"anchor ahead of log: expected seq {anchor['seq']}, log has {n} (truncation or rewrite)"
    if anchor["seq"] < n:
        return "unanchored", (
            f"anchored through seq {anchor['seq']}, log has {n}; "
            "tail is outside the anchor (periodic lag, not a denial)"
        )
    if anchor["head"] != prev:
        return "invalid", "anchor mismatch: chain head != anchored head (truncation or rewrite)"

    # Pairing is 1:1 by invocation_id, never by chain_id.
    for out in outcomes:
        dec = decisions.get(out["invocation_id"])
        if dec is None:
            return "invalid", f"outcome without gate_decision: {out['invocation_id']}"
        if dec["decision"] != "allow":
            return "invalid", f"outcome emitted for a deny: {out['invocation_id']}"

    for inv, dec in decisions.items():
        if dec["decision"] != "allow":
            continue  # a deny correctly has no outcome
        if any(o["invocation_id"] == inv for o in outcomes):
            continue
        if now - dec["at"] > ttl:
            return "indeterminate", (
                f"allow {inv} with no outcome beyond TTL ({now - dec['at']}s > {ttl}s): "
                "indeterminate, requires forensic review - not a denial"
            )
        return "pending", f"allow {inv} with no outcome yet (within TTL)"

    paired = []
    for inv, d in decisions.items():
        if d["decision"] == "deny":
            paired.append(f"{inv}:deny(no outcome)")
        else:
            out = next(o for o in outcomes if o["invocation_id"] == inv)
            paired.append(f"{inv}:allow->{out['outcome_status']}")
    return "valid", "records paired 1:1 (" + ", ".join(paired) + ") and head anchored"


def expect(name, ok, detail):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    print(f"    {detail}")
    return ok


def build(records, anchored_at, anchor_id="witness-1", now=None):
    recs = seal(records)
    anc = anchor(recs, anchored_at, anchor_id)
    return recs, anc, anchored_at + 1000 if now is None else now


def pair(inv, chain, at, decision, outcome=None, target="transfer"):
    recs = [make_record(
        "gate_decision", chain, inv, at,
        decision=decision,
        outcome_class="policy",
        reason_code=None if decision == "allow" else "policy_deny",
        target={"aud": "gate-a", "tool": target},
        policy_ref="p1",
    )]
    if outcome is not None:
        recs.append(make_record(
            "execution_outcome", chain, inv, at + 1,
            outcome_status=outcome, downstream_status="ok", latency_ms=12,
        ))
    return recs


def main():
    results = []

    # 1. Clean allow + success, anchored.
    recs, anc, now = build(pair("i1", "c1", 10, "allow", "success"), 100, now=200)
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "1 clean allow+success, anchored -> valid",
        status == "valid" and "i1" in detail,
        f"status={status}; detail={detail}",
    ))

    # 2. Deny, no outcome: correct, not a missing pair.
    recs, anc, now = build(pair("i2", "c1", 20, "deny"), 200, now=300)
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "2 deny with no outcome -> valid (outcomes are allow-only)",
        status == "valid",
        f"status={status}; detail={detail}",
    ))

    # 3. One chain, two invocations: chain_id groups, invocation_id pairs.
    recs = pair("i1", "c1", 10, "allow", "success") + pair("i2", "c1", 30, "allow", "timeout")
    recs, anc, now = build(recs, 300, now=400)
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "3 shared chain_id, two invocations paired 1:1 -> valid",
        status == "valid" and "i1" in detail and "i2" in detail,
        f"status={status}; detail={detail}",
    ))

    # 4. Allow with no outcome beyond TTL: indeterminate, not "not executed".
    recs, anc, now = build(pair("i3", "c2", 0, "allow"), 100, "witness-2", now=1000)
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "4 stale allow with no outcome -> indeterminate (forensic review)",
        status == "indeterminate" and "indeterminate" in detail,
        f"status={status}; detail={detail}",
    ))

    # 5. Allow with no outcome inside TTL: pending, not denied.
    recs, anc, now = build(pair("i4", "c2", 100, "allow"), 200, "witness-3", now=220)
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "5 fresh allow with no outcome -> pending, not denied",
        status == "pending",
        f"status={status}; detail={detail}",
    ))

    # 6. Outcome under the wrong invocation_id: orphan, rejected.
    recs = [make_record("gate_decision", "c3", "i5", 10, decision="allow",
                        outcome_class="policy", target={"aud": "gate-a", "tool": "x"},
                        policy_ref="p1"),
            make_record("execution_outcome", "c3", "i6", 11,
                        outcome_status="success", downstream_status="ok", latency_ms=9)]
    recs, anc, now = build(recs, 200)
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "6 outcome under wrong invocation_id -> invalid (orphan)",
        status == "invalid" and "without gate_decision" in detail,
        f"status={status}; detail={detail}",
    ))

    # 7. Outcome for a deny: rejected.
    recs = pair("i7", "c4", 10, "deny")[:1] + [make_record(
        "execution_outcome", "c4", "i7", 11, outcome_status="success",
        downstream_status="ok", latency_ms=5)]
    recs, anc, now = build(recs, 200)
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "7 outcome emitted for a deny -> invalid",
        status == "invalid" and "for a deny" in detail,
        f"status={status}; detail={detail}",
    ))

    # 8. Tampered payload, not resealed: signature/prev mismatch.
    recs, anc, now = build(pair("i8", "c5", 10, "allow", "success"), 300)
    recs[1]["latency_ms"] = 99999
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "8 tampered outcome not resealed -> invalid (signature)",
        status == "invalid" and "signature" in detail,
        f"status={status}; detail={detail}",
    ))

    # 9. Rewritten and resealed, but the anchor predates the rewrite.
    recs = pair("i9", "c6", 10, "allow", "success")
    recs, anc, now = build(recs, 300)
    recs[1]["outcome_status"] = "error"
    seal(recs)
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "9 resealed rewrite under a stale anchor -> invalid (anchor mismatch)",
        status == "invalid" and "anchor mismatch" in detail,
        f"status={status}; detail={detail}",
    ))

    # 10. Truncated tail: chain still internally valid, anchor head no longer matches.
    recs = pair("i10", "c7", 10, "allow", "success") + pair("i11", "c7", 20, "allow", "success")
    recs, anc, now = build(recs, 400)
    truncated = recs[:-1]  # drop the final outcome, keep the anchor at seq 4
    status, detail = verify(truncated, anc, now)
    results.append(expect(
        "10 deleted final record under a stale anchor -> invalid (truncation caught)",
        status == "invalid" and "truncation or rewrite" in detail,
        f"status={status}; detail={detail}",
    ))

    # 11. New record appended after the anchor: unanchored, not denied.
    full = pair("i12", "c8", 10, "allow", "success") + pair("i13", "c8", 20, "allow")
    recs, anc, now = build(full[:2], 400)  # anchor at seq 2
    recs = seal(full)  # extend the log, keep the old anchor
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "11 appended record outside the anchor -> unanchored, not denied",
        status == "unanchored" and "outside the anchor" in detail,
        f"status={status}; detail={detail}",
    ))

    # 12. The limit: an attacker with both stores rewrites the log and the anchor.
    recs = pair("i14", "c9", 10, "allow", "success")
    recs, anc, now = build(recs, 500, "witness-4")
    recs[1]["outcome_status"] = "error"
    seal(recs)
    anc = anchor(recs, 501, "witness-4")  # attacker re-anchors
    status, detail = verify(recs, anc, now)
    results.append(expect(
        "12 log+anchor both rewritten -> passes (limit: witness independence)",
        status == "valid",
        f"status={status}; detail={detail} - the anchor is only as strong as the witness's independence",
    ))

    passed = sum(1 for r in results if r)
    print(f"\n{passed}/{len(results)} cases as expected")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())