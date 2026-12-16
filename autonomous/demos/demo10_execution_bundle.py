#!/usr/bin/env python3
"""demo10_execution_bundle.py — an execution-time evidence bundle, sealed and anchored.

Extends demo4 (anchor) and demo7 (audit records) with the bundle shape a
2026-03-18 comment on the K9 Audit thread (HN item 47344702) asks for:
input context, delegated identity/permissions, the policy version in force,
the intended action, the actual outcome, and a cryptographic link to the
previous step. K9's own author added a causal intent/outcome tuple; this demo
tests the integrity of the sealed bundle, not the intelligence of the intent.

The point is not that a bundle is tamper-evident. It is that a bundle sealed by
the same process that wrote the logs is only internally consistent. Detectability
needs an anchor outside the writer.

Stdlib only. Exit 0 iff every case behaves as expected.

Usage: python3 demo10_execution_bundle.py
"""
import hashlib
import json
import sys

GENESIS = "0" * 64
REQUIRED = ("input_context", "identity", "permissions", "policy_version",
            "intended", "actual", "outcome")


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def digest_body(rec):
    """SHA-256 over the record without its own hash field (the signing input)."""
    unsigned = {k: v for k, v in rec.items() if k != "hash"}
    return hashlib.sha256(canon(unsigned).encode("utf-8")).hexdigest()


def make_record(seq, ts, prev, bundle):
    rec = {"seq": seq, "ts": ts, "prev": prev, "bundle": bundle}
    rec["hash"] = digest_body(rec)
    return rec


def build(bundles, timestamps):
    recs, prev = [], GENESIS
    for i, (b, ts) in enumerate(zip(bundles, timestamps), start=1):
        r = make_record(i, ts, prev, b)
        recs.append(r)
        prev = r["hash"]
    return recs


def make_bundle(**over):
    b = {
        "input_context": {"task": "rotate deploy key", "owner": "oncall"},
        "identity": "svc-deploy#42",
        "permissions": ["read_file", "exec"],
        "policy_version": "v3",
        "intended": "exec rotate-key --force",
        "actual": "exec rotate-key --force",
        "outcome": "ok",
    }
    b.update(over)
    return b


def anchor(recs):
    """An external store (a second party, or WORM storage) keeps the head."""
    return {"head_hash": recs[-1]["hash"], "head_seq": recs[-1]["seq"],
            "ts": recs[-1]["ts"]}


def verify(recs, anchor_doc=None):
    """Integrity (hashes + chain) plus completeness (required fields) plus
    independence (anchor match). Returns problem strings; empty list = pass."""
    problems = []
    if not recs:
        return ["EMPTY_LOG"]
    if recs[0]["prev"] != GENESIS:
        problems.append("GENESIS_BROKEN")
    for i, r in enumerate(recs):
        if r["seq"] != i + 1:
            problems.append(f"SEQ_GAP_OR_REORDER seq={r['seq']} at index {i}")
        if i and r["prev"] != recs[i - 1]["hash"]:
            problems.append(f"CHAIN_BREAK seq={r['seq']}")
        if r["hash"] != digest_body(r):
            problems.append(f"HASH_MISMATCH seq={r['seq']}")
        b = r.get("bundle") or {}
        missing = [f for f in REQUIRED if f not in b]
        if missing:
            problems.append(f"FIELD_GAP seq={r['seq']} missing={','.join(missing)}")
        if not b.get("permissions"):
            problems.append(f"NO_PERMISSIONS seq={r['seq']}")
        if b.get("policy_version") != "v3":
            problems.append(f"STALE_POLICY seq={r['seq']} version={b.get('policy_version')}")
    if anchor_doc:
        if anchor_doc["head_seq"] != recs[-1]["seq"]:
            problems.append("ANCHOR_SEQ_MISMATCH")
        if anchor_doc["head_hash"] != recs[-1]["hash"]:
            problems.append("ANCHOR_MISMATCH: log rewritten after the anchor was taken")
    return problems


def run_case(n, title, recs, anchor_doc, expect):
    problems = verify(recs, anchor_doc)
    ok = (problems == [] if expect == "OK" else problems != [])
    print(f"CASE {n} {title}: {'PASS' if ok else 'FAIL'} "
          f"(expect {expect}, got {problems or 'no problems'})")
    if not ok:
        print(f"  -> expected {expect}, got {problems or 'no problems'}")
    return ok


def main():
    bundles = [make_bundle(intent=f"step {i}") for i in range(1, 4)]
    # case 1: clean chain, valid fields, anchored head
    clean = build(bundles, [1000, 1001, 1002])
    a1 = anchor(clean)
    ok1 = run_case(1, "clean chain, valid fields, anchored head", clean, a1, "OK")

    # case 2: edit the actual outcome after sealing, no anchor to help
    tampered = json.loads(json.dumps(clean))
    tampered[-1]["bundle"]["actual"] = "exec rm -rf /"
    ok2 = run_case(2, "post-seal edit of actual outcome (no anchor)",
                   tampered, None, "TAMPER")

    # case 3: delete the middle record
    deleted = [clean[0], clean[2]]
    ok3 = run_case(3, "middle record deleted (no anchor)", deleted, None, "GAP")

    # case 4: swap two records
    swapped = [clean[1], clean[0], clean[2]]
    ok4 = run_case(4, "two records reordered (no anchor)", swapped, None, "GAP")

    # case 5: rewrite every record, recompute every hash, no anchor.
    # Internal consistency is not independence.
    rewritten = build([make_bundle(intent="step 1", actual="exec rm -rf /"),
                       make_bundle(intent="step 2"),
                       make_bundle(intent="step 3", actual="exec rm -rf /")],
                     [1000, 1001, 1002])
    ok5 = run_case(5, "full rewrite + recomputed hashes, no anchor",
                   rewritten, None, "OK")

    # case 6: the same rewrite against the original anchor.
    # The anchor is the part the writer cannot reach.
    ok6 = run_case(6, "same rewrite against the original anchor",
                   rewritten, a1, "ANCHOR")

    # case 7: valid hash, but the bundle is missing a required field.
    # Integrity is not sufficiency: a chained record can be under-specified.
    underspecified = build([{k: v for k, v in make_bundle().items() if k != "permissions"}],
                           [1000])
    ok7 = run_case(7, "valid hash, missing permissions (no anchor)",
                   underspecified, None, "GAP")

    results = [ok1, ok2, ok3, ok4, ok5, ok6, ok7]
    print(f"\nSUMMARY: {sum(results)}/{len(results)} cases as expected")
    print("LIMIT: case 5 passes because nothing outside the log is checked; an")
    print("attacker with both the log and the anchor passes (demo7 case 11).")
    print("The anchor, not the hash, is what makes a rewrite detectable.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())