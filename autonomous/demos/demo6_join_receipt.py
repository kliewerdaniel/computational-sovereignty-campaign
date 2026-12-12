#!/usr/bin/env python3
"""demo6_join_receipt.py — a receipt for a cross-store join, and a verifier for it.

Extends demo5. Demo 5 showed that a join over two anchored stores can be right,
ambiguous, or empty, and that a naive same-agent/time fallback can attribute an
execution to the WRONG authorization. Demo 6 adds the missing piece: a receipt a
third party can verify without trusting the joiner.

The receipt commits to:
  - each store's pinned head and the seq/hash of every row it holds
  - the join rule (key, window, and that unkeyed matches may not certify)
  - each pair: exec seq/hash, auth seq/hash, verdict, basis, and any candidates
  - one-sided rows (authorization with no execution, execution with no authorization)
  - explicit limits

Rule: only a keyed match may produce a verdict of authorized/denied. An unkeyed
candidate is reported as a candidate, never as a verdict. Absence is unknown.

Stdlib only. Exit 0 iff every case behaves as expected.

Usage: python3 demo6_join_receipt.py
"""
import copy
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone

GENESIS = "GENESIS"
T0 = datetime(2026, 12, 11, 10, 0, 0, tzinfo=timezone.utc)

LIMITS = [
    "A receipt proves what two stores recorded, not that either record is true.",
    "It does not prove the authorization was genuine, or that the executor is the runtime.",
    "Absence of a row is unknown, not a denial; it may mean out-of-scope systems or filtering.",
    "It does not prove clocks are correct; a keyed match does not depend on time order.",
    "It does not prove the stores are isolated or the anchor is protected (see demo4).",
]


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_entry(seq, kind, payload, prev):
    body = {"seq": seq, "kind": kind, "payload": payload, "prev": prev}
    body["hash"] = sha256(canon(body))
    return body


def build_chain(rows):
    entries, prev = [], GENESIS
    for i, payload in enumerate(rows, start=1):
        e = make_entry(i, "event", payload, prev)
        entries.append(e)
        prev = e["hash"]
    return entries


def ts(minutes=0, seconds=0):
    return (T0 + timedelta(minutes=minutes, seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


class Store:
    """One vendor's log: hash-chained, with an anchor head held outside that writer."""

    def __init__(self, name, rows):
        self.name = name
        self.entries = build_chain(rows)
        self.pinned = None

    def head(self):
        return self.entries[-1]["hash"] if self.entries else GENESIS

    def pin(self):
        self.pinned = {"head": self.head(), "seq": len(self.entries)}

    def verify(self):
        prev = GENESIS
        for e in self.entries:
            body = {k: e[k] for k in ("seq", "kind", "payload", "prev")}
            if sha256(canon(body)) != e["hash"]:
                return False, f"hash mismatch at seq {e['seq']}"
            if e["prev"] != prev:
                return False, f"prev mismatch at seq {e['seq']}"
            prev = e["hash"]
        if self.pinned is None:
            return False, "no anchor pinned"
        if self.pinned["head"] != self.head():
            return False, "anchor mismatch"
        return True, "chain intact and head pinned"

    def rows(self):
        return [e["payload"] for e in self.entries]


def _row_index(store):
    return {i + 1: e for i, e in enumerate(store.entries)}


def _candidates(auth_rows, exec_row, window_s):
    """Same-agent records inside the window. A keyed match is not a candidate."""
    out = []
    for j, a in enumerate(auth_rows, start=1):
        if a.get("agent") != exec_row.get("agent"):
            continue
        if abs((parse(a["at"]) - parse(exec_row["at"])).total_seconds()) > window_s:
            continue
        out.append((j, a))
    return out


def build_receipt(auth, runtime, key="request_id", window_s=60):
    """Build a strict join receipt. Only keyed matches may certify a verdict."""
    a_rows, e_rows = auth.rows(), runtime.rows()
    a_by_key = {r.get(key): r for r in a_rows if key in r}
    e_keys = {e.get(key) for e in e_rows if key in e}
    a_idx, e_idx = _row_index(auth), _row_index(runtime)
    a_seq_by_id = {id(a): j for j, a in enumerate(a_rows, start=1)}

    pairs = []
    for i, e in enumerate(e_rows, start=1):
        k = e.get(key)
        if k in a_by_key:
            a = a_by_key[k]
            aseq = a_seq_by_id[id(a)]
            pairs.append({
                "exec_seq": i, "exec_hash": e_idx[i]["hash"],
                "auth_seq": aseq, "auth_hash": a_idx[aseq]["hash"],
                "verdict": "authorized" if a.get("decision") == "allow" else "denied",
                "basis": "keyed",
                "candidates": [],
            })
            continue

        cands = _candidates(a_rows, e, window_s)
        if len(cands) == 1:
            basis = "candidate_unkeyed"
        elif len(cands) > 1:
            basis = "ambiguous_candidate"
        else:
            basis = "no_key_match"
        pairs.append({
            "exec_seq": i, "exec_hash": e_idx[i]["hash"],
            "auth_seq": None, "auth_hash": None,
            "verdict": "unknown",  # never authorized/denied without a key
            "basis": basis,
            "candidates": [
                {"seq": j, "hash": a_idx[j]["hash"], "request_id": a.get(key)}
                for j, a in cands
            ],
        })

    unmatched_auth = []
    for j, a in enumerate(a_rows, start=1):
        if a.get(key) not in e_keys:
            unmatched_auth.append({
                "seq": j, "hash": a_idx[j]["hash"], "request_id": a.get(key),
                "reason": "no_execution_in_scope",
            })

    receipt = {
        "schema": "join-receipt/1",
        "rule": {"key": key, "window_s": window_s, "unkeyed_can_certify": False},
        "stores": {
            "authorizer": {"head": auth.head(), "seq": len(auth.entries),
                           "rows": [{"seq": i + 1, "hash": e["hash"]}
                                    for i, e in enumerate(auth.entries)]},
            "runtime": {"head": runtime.head(), "seq": len(runtime.entries),
                        "rows": [{"seq": i + 1, "hash": e["hash"]}
                                 for i, e in enumerate(runtime.entries)]},
        },
        "pairs": pairs,
        "unmatched_auth": unmatched_auth,
        "limits": LIMITS,
    }
    receipt["receipt_hash"] = sha256(canon(receipt))
    return receipt


def _receipt_body(receipt):
    return {k: v for k, v in receipt.items() if k != "receipt_hash"}


def _pairs_shape(pairs):
    return [
        (p["exec_seq"], p["exec_hash"], p["auth_seq"], p["auth_hash"],
         p["verdict"], p["basis"], tuple(canon(c) for c in p["candidates"]))
        for p in pairs
    ]


def verify_receipt(receipt, auth, runtime, key="request_id", window_s=60):
    """Return (ok, reason). Checks the receipt against the stores and the strict rule."""
    if receipt.get("schema") != "join-receipt/1":
        return False, "schema mismatch"
    rule = receipt.get("rule") or {}
    if (rule.get("key") != key or rule.get("window_s") != window_s
            or rule.get("unkeyed_can_certify") is not False):
        return False, "join rule does not match the strict rule"
    if sha256(canon(_receipt_body(receipt))) != receipt.get("receipt_hash"):
        return False, "receipt hash mismatch"

    for name, store in (("authorizer", auth), ("runtime", runtime)):
        meta = receipt["stores"].get(name)
        if meta is None:
            return False, f"missing store metadata: {name}"
        if meta["head"] != store.head():
            return False, f"{name} head mismatch (record changed or re-pinned)"
        if meta["seq"] != len(store.entries):
            return False, f"{name} seq mismatch"
        ok, reason = store.verify()
        if not ok:
            return False, f"{name} chain invalid: {reason}"
        expected_rows = [{"seq": i + 1, "hash": e["hash"]}
                         for i, e in enumerate(store.entries)]
        if meta["rows"] != expected_rows:
            return False, f"{name} row list is incomplete or altered"

    if receipt.get("limits") != LIMITS:
        return False, "limits changed"

    rebuilt = build_receipt(auth, runtime, key=key, window_s=window_s)
    if _pairs_shape(receipt["pairs"]) != _pairs_shape(rebuilt["pairs"]):
        return False, "pair list does not match the strict rebuild"
    if receipt["unmatched_auth"] != rebuilt["unmatched_auth"]:
        return False, "unmatched authorization list does not match"

    for p in receipt["pairs"]:
        if p["basis"] != "keyed" and p["verdict"] in ("authorized", "denied"):
            return False, f"non-keyed pair carries a verdict ({p['basis']})"
    return True, "receipt valid; keyed verdicts only, candidates not certified"


def expect(name, cond, detail):
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")
    print(f"    {detail}")
    return cond


def case_clean():
    print("\n=== CASE 1: keyed clean match ===")
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    runtime = Store("runtime", [
        {"request_id": "r1", "agent": "build-bot", "action": "write_file", "at": ts(1)},
    ])
    auth.pin(); runtime.pin()
    rec = build_receipt(auth, runtime)
    ok, why = verify_receipt(rec, auth, runtime)
    p = rec["pairs"][0]
    return expect(
        "valid receipt, authorized via keyed join",
        ok and p["verdict"] == "authorized" and p["basis"] == "keyed",
        f"verify={why}; verdict={p['verdict']} basis={p['basis']} "
        f"receipt={rec['receipt_hash'][:16]}...",
    )


def case_no_auth():
    print("\n=== CASE 2: execution with no authorization record ===")
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    runtime = Store("runtime", [
        {"request_id": "r6", "agent": "invoice-bot", "action": "send_email", "at": ts(2)},
    ])
    auth.pin(); runtime.pin()
    rec = build_receipt(auth, runtime)
    ok, why = verify_receipt(rec, auth, runtime)
    p = rec["pairs"][0]
    return expect(
        "valid receipt, unknown; absence in A is not a denial",
        ok and p["verdict"] == "unknown" and p["basis"] == "no_key_match"
        and len(rec["unmatched_auth"]) == 1,
        f"verify={why}; verdict={p['verdict']} basis={p['basis']}; "
        f"unmatched_auth={len(rec['unmatched_auth'])}",
    )


def case_unkeyed_candidate():
    print("\n=== CASE 3: unkeyed candidate exists, but may not certify ===")
    # demo5's trap: r1 is the only same-agent record 30s earlier, but the
    # execution is for an untracked request. A strict receipt must not call it authorized.
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    runtime = Store("runtime", [
        {"request_id": "L2", "agent": "build-bot", "action": "write_file", "at": ts(0, 30)},
    ])
    auth.pin(); runtime.pin()
    rec = build_receipt(auth, runtime)
    ok, why = verify_receipt(rec, auth, runtime)
    p = rec["pairs"][0]
    return expect(
        "valid receipt, unknown with candidate listed — not 'authorized(r1)'",
        ok and p["verdict"] == "unknown" and p["basis"] == "candidate_unkeyed"
        and len(p["candidates"]) == 1 and p["candidates"][0]["request_id"] == "r1",
        f"verify={why}; verdict={p['verdict']} basis={p['basis']}; "
        f"candidate={p['candidates'][0]['request_id'] if p['candidates'] else None}",
    )


def case_clock_skew():
    print("\n=== CASE 4: vendor clock skew ===")
    # B's clock is 25 s behind A's. Same request, same key.
    auth = Store("authorizer", [
        {"request_id": "r5", "agent": "bot2", "decision": "allow", "at": ts(0, 25)},
    ])
    runtime = Store("runtime", [
        {"request_id": "r5", "agent": "bot2", "action": "query_db", "at": ts(0, 0)},
    ])
    auth.pin(); runtime.pin()
    rec = build_receipt(auth, runtime)
    ok, why = verify_receipt(rec, auth, runtime)
    p = rec["pairs"][0]
    return expect(
        "valid receipt, authorized via key despite skew",
        ok and p["verdict"] == "authorized" and p["basis"] == "keyed",
        f"verify={why}; verdict={p['verdict']} basis={p['basis']}; "
        f"exec {runtime.rows()[0]['at']} vs auth {auth.rows()[0]['at']} "
        f"(exec precedes auth in vendor clocks, not by cause)",
    )


def case_auth_no_exec():
    print("\n=== CASE 5: authorization with no execution record ===")
    auth = Store("authorizer", [
        {"request_id": "r3", "agent": "deploy-bot", "decision": "allow", "at": ts(30)},
    ])
    runtime = Store("runtime", [
        {"request_id": "r7", "agent": "backup-bot", "action": "snapshot", "at": ts(31)},
    ])
    auth.pin(); runtime.pin()
    rec = build_receipt(auth, runtime)
    ok, why = verify_receipt(rec, auth, runtime)
    unmatched = rec["unmatched_auth"][0] if rec["unmatched_auth"] else None
    return expect(
        "valid receipt; authorization unconfirmed, not 'not executed'",
        ok and unmatched is not None and unmatched["request_id"] == "r3"
        and rec["pairs"][0]["verdict"] == "unknown",
        f"verify={why}; unmatched_auth={unmatched['request_id'] if unmatched else None}; "
        f"execution for r3: unconfirmed",
    )


def case_tampered_store():
    print("\n=== CASE 6: tampered store, stale receipt ===")
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    runtime = Store("runtime", [
        {"request_id": "r1", "agent": "build-bot", "action": "write_file", "at": ts(1)},
    ])
    auth.pin(); runtime.pin()
    rec = build_receipt(auth, runtime)
    # A compromised runtime writer edits one row and rechains/pins. The receipt
    # still commits to the old head, so verification must fail closed.
    tampered = Store("runtime", [
        {"request_id": "r1", "agent": "build-bot", "action": "delete_file", "at": ts(1)},
    ])
    tampered.pin()
    ok, why = verify_receipt(rec, auth, tampered)
    return expect(
        "receipt rejected after the store it commits to changes",
        not ok and "head mismatch" in why,
        f"verify ok={ok}; reason={why}",
    )


def case_receipt_claims_unkeyed_verdict():
    print("\n=== CASE 7: self-consistent receipt that certifies an unkeyed pair ===")
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    runtime = Store("runtime", [
        {"request_id": "L2", "agent": "build-bot", "action": "write_file", "at": ts(0, 30)},
    ])
    auth.pin(); runtime.pin()
    rec = build_receipt(auth, runtime)
    # A buggy joiner relabels the candidate as an authorization. Rehash the body so
    # the receipt is internally consistent; the strict verifier must still reject it.
    rec["pairs"][0]["verdict"] = "authorized"
    rec["pairs"][0]["basis"] = "candidate_unkeyed"
    rec["receipt_hash"] = sha256(canon(_receipt_body(rec)))
    ok, why = verify_receipt(rec, auth, runtime)
    return expect(
        "self-consistent but non-keyed certification rejected",
        not ok and "pair list does not match" in why,
        f"verify ok={ok}; reason={why}",
    )


def case_rule_tamper():
    print("\n=== CASE 8: receipt that relaxes the rule but keeps a valid hash ===")
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    runtime = Store("runtime", [
        {"request_id": "r1", "agent": "build-bot", "action": "write_file", "at": ts(1)},
    ])
    auth.pin(); runtime.pin()
    rec = build_receipt(auth, runtime)
    rec["rule"]["unkeyed_can_certify"] = True
    rec["receipt_hash"] = sha256(canon(_receipt_body(rec)))
    ok, why = verify_receipt(rec, auth, runtime)
    return expect(
        "rule relaxation rejected even with a valid receipt hash",
        not ok and "join rule" in why,
        f"verify ok={ok}; reason={why}",
    )


def case_candidate_tamper():
    print("\n=== CASE 9: candidate metadata altered, receipt rehashed ===")
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    runtime = Store("runtime", [
        {"request_id": "L2", "agent": "build-bot", "action": "write_file", "at": ts(0, 30)},
    ])
    auth.pin(); runtime.pin()
    rec = build_receipt(auth, runtime)
    rec["pairs"][0]["candidates"][0]["hash"] = "0" * 64
    rec["pairs"][0]["candidates"][0]["request_id"] = "rX"
    rec["receipt_hash"] = sha256(canon(_receipt_body(rec)))
    ok, why = verify_receipt(rec, auth, runtime)
    return expect(
        "candidate hash/request_id tampering rejected",
        not ok and "pair list does not match" in why,
        f"verify ok={ok}; reason={why}",
    )


def main():
    results = []
    print("demo6_join_receipt.py — strict cross-store join receipts")
    print("Keyed matches certify; candidates do not. Absence is unknown.\n")

    results.append(case_clean())
    results.append(case_no_auth())
    results.append(case_unkeyed_candidate())
    results.append(case_clock_skew())
    results.append(case_auth_no_exec())
    results.append(case_tampered_store())
    results.append(case_receipt_claims_unkeyed_verdict())
    results.append(case_rule_tamper())
    results.append(case_candidate_tamper())

    print()
    print(f"{sum(results)}/{len(results)} cases behaved as expected")
    print()
    print("What this shows:")
    print("  - A receipt can commit to which rows were used, so a third party can")
    print("    re-verify the join without trusting the joiner.")
    print("  - The strict rule closes demo5's false attribution: an unkeyed candidate")
    print("    is reported, but never certified as authorization.")
    print("  - Tampering with a store after the fact is caught by the pinned head;")
    print("    a self-consistent receipt that overstates a verdict is caught by the rule.")
    print("  - What remains open: authenticity of each record, store isolation, and")
    print("    anchor protection are trust-boundary questions, not receipt-format ones.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())