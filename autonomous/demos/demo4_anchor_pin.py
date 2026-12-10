#!/usr/bin/env python3
"""demo4_anchor_pin.py — a witness outside the agent closes the completeness gap, and shows where it doesn't.

Extends demo3_runtime_identity.py. Demo 3 proved: a self-held hash chain proves edits,
not omissions (delete the final row -> chain verifies). This demo adds an external anchor
(pinned chain head) that the agent's credentials cannot rewrite, and then demonstrates the
boundary honestly: if the same credentials can rewrite the anchor, the anchor is a narrative,
not a control.

Single-process demo: the trust boundary is modeled by which store the witness uses,
not enforced by the OS. The point is the check and the failure mode, not a claim about
filesystem permissions.

Stdlib only. Exit 0 iff every case behaves as expected.

Usage: python3 demo4_anchor_pin.py
"""
import hashlib
import json
import sys
from pathlib import Path

GENESIS = "GENESIS"


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_entry(seq, kind, payload, prev):
    body = {"seq": seq, "kind": kind, "payload": payload, "prev": prev}
    body["hash"] = sha256(canon(body))
    return body


def build_log(n=3):
    """A clean run receipt: alternate decision and tool_call rows."""
    entries, prev = [], GENESIS
    for seq in range(1, n + 1):
        kind = "decision" if seq % 2 else "tool_call"
        entries.append(make_entry(seq, kind, {"seq": seq, "note": f"row {seq}"}, prev))
        prev = entries[-1]["hash"]
    return entries


def head(log):
    return log[-1]["hash"] if log else GENESIS


def verify_chain(log):
    """Recompute every hash and every prev link. Integrity only: says nothing about omissions."""
    prev = GENESIS
    for e in log:
        body = {k: e[k] for k in ("seq", "kind", "payload", "prev")}
        if sha256(canon(body)) != e["hash"]:
            return False, f"hash mismatch at seq {e['seq']}"
        if e["prev"] != prev:
            return False, f"prev mismatch at seq {e['seq']}"
        prev = e["hash"]
    return True, "chain intact"


class Witness:
    """External anchor store. The meaningful case is one the agent's credentials cannot
    write; this single-process demo cannot enforce that, so it models the boundary by
    which store is used. Case 7 shows the limit: an attacker who also controls the
    anchor store passes every check."""

    def __init__(self):
        self.pinned = None

    def pin(self, log):
        self.pinned = {"head": head(log), "seq": len(log)}

    def check(self, log):
        ok, reason = verify_chain(log)
        if not ok:
            return False, reason
        if self.pinned is None:
            return False, "no anchor pinned"
        if self.pinned["head"] != head(log):
            return False, (
                "anchor mismatch: chain head != pinned head "
                f"(pinned seq {self.pinned['seq']}, log seq {len(log)}) — omission or rewrite"
            )
        return True, "chain intact and head pinned"


def rechain(log):
    """Recompute every hash and relink every prev from genesis. Chain-valid, not
    evidence-valid: this is exactly the rewrite an attacker would perform."""
    prev = GENESIS
    for e in log:
        e["prev"] = prev
        e["hash"] = sha256(canon({k: e[k] for k in ("seq", "kind", "payload", "prev")}))
        prev = e["hash"]
    return log


def run_case(name, log, witness, expect_ok, expect_reason_substr=None):
    ok, reason = witness.check(log)
    good = ok == expect_ok and (
        expect_reason_substr is None or expect_reason_substr.lower() in reason.lower()
    )
    print(f"[{'PASS' if good else 'FAIL'}] {name}")
    print(f"    expected ok={expect_ok} ({expect_reason_substr or 'any reason'})")
    print(f"    actual   ok={ok} — {reason}")
    return good


def main():
    results = []

    # 1. Clean run: three rows, anchor pinned by the witness.
    log = build_log(3)
    w = Witness()
    w.pin(log)
    results.append(run_case("clean run: chain verifies and head is pinned", log, w, True))

    # 2. Tamper a middle payload: the recomputed hash no longer matches.
    log = build_log(3)
    log[1]["payload"]["note"] = "row 2 (edited)"
    w = Witness()
    w.pin(build_log(3))
    results.append(
        run_case("tamper a middle row", log, w, False, "hash mismatch")
    )

    # 3. Delete a middle row: the next row still points at the deleted hash.
    log = build_log(3)
    del log[1]
    w = Witness()
    w.pin(build_log(3))
    results.append(run_case("delete a middle row", log, w, False, "prev mismatch"))

    # 4. Delete the final row: the chain verifies. This is the completeness gap.
    log = build_log(3)
    del log[-1]
    w = Witness()
    w.pin(build_log(3))
    results.append(
        run_case(
            "delete the final row (chain passes — completeness gap)",
            log,
            w,
            False,
            "anchor mismatch",
        )
    )

    # 5. Rewrite a row and rechain from genesis: chain passes, anchor still catches it.
    log = build_log(3)
    log[0]["payload"]["note"] = "row 1 (rewritten)"
    rechain(log)
    w = Witness()
    w.pin(build_log(3))
    results.append(
        run_case("rewrite + rechain from genesis (anchor catches it)", log, w, False, "anchor mismatch")
    )

    # 6. Correct workflow: append, then let the witness re-pin. Both checks pass.
    log = build_log(3)
    w = Witness()
    w.pin(log)
    prev = head(log)
    log.append(make_entry(4, "tool_call", {"seq": 4, "note": "row 4"}, prev))
    w.pin(log)  # witness sees the append and re-pins
    results.append(run_case("legitimate append, witness re-pins", log, w, True))

    # 7. Compromised boundary: same credentials rewrite log and anchor. Checks pass.
    #    The anchor only helps if it is genuinely outside the agent's write scope.
    log = build_log(3)
    log[0]["payload"]["note"] = "row 1 (rewritten)"
    rechain(log)
    w = Witness()
    w.pin(log)  # attacker also controls the anchor store
    results.append(run_case("compromised witness rewrites log + anchor (passes — limit)", log, w, True))

    print()
    print(f"{sum(results)}/{len(results)} cases behaved as expected")
    print()
    print("What this shows:")
    print("  - A chain proves edits. It does not prove omissions. The anchor is what makes a")
    print("    missing final row visible.")
    print("  - The anchor is a control only relative to a trust boundary. If the same credentials")
    print("    can rewrite it, the demo passes — and so would the attack.")
    print("  - Practical rule: pin the head somewhere the agent's credentials cannot reach, and")
    print("    re-pin after every append through a separate process or witness.")
    print()
    print("Note: this single-process demo cannot enforce the boundary; it models which")
    print("store is used. Case 7 is the limit: an attacker with the anchor store passes.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())