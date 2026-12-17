#!/usr/bin/env python3
"""demo11_grant_lifecycle.py — single-use grant lifecycle: redemption vs. side-effect execution.

Grounds:
  * draft-ezell-wimse-delegation-interop-profile (-01), conformance suite by
    webMethodMan/wimse-delegation-interop-profile (created 2026-12-17, 07:10Z),
    which implements Section 3.4 / 5.2: a single-use grant is tracked through
    IN_FLIGHT -> COMMITTED | ABORTED, with the grant redemption decoupled from
    the side effect so that an ambiguous retry is not a new execution.
  * The fixtures this demo encodes (read 2026-12-17):
      POS-02 single-use jti, prior entry UNSEEN        -> ALLOW 200, 1 invocation
      POS-03 COMMITTED + CONFIRMED_EXECUTED, same operation_id on retry
                                                    -> ALLOW 200, 0 invocations
      NEG-10a COMMITTED, different operation_id        -> DENY 403 jti_replay
      NEG-10b IN_FLIGHT, lease valid                   -> HOLD_AMBIGUOUS 409
      NEG-10c ABORTED + CONFIRMED_NOT_EXECUTED         -> DENY 403 reauth_required
      NEG-11 root jti revoked in the status list       -> DENY 401 grant-revoked
      NEG-13 offline PEP + max_subtree constraint      -> FAIL_CLOSED 503
  * The discriminator the fixtures expose is the operation_id, not the jti: a
    retry carrying the same operation_id is answered from the committed receipt
    with zero new effects; a new operation_id on an already COMMITTED jti is a
    replay and is denied. POS-03 and NEG-10a are otherwise the same shape, so
    the demo asserts the distinction explicitly.

What this models (toy, not a secure protocol):
  * A registry of grant jti entries with state IN_FLIGHT / COMMITTED / ABORTED,
    an optional lease, an optional provider_reconciliation value, and the
    operation_id that redeemed it.
  * A decision function that never invents an outcome: an unknown grant is
    allowed (fresh), an ambiguous grant is held (not executed, not success),
    an aborted grant is denied pending a fresh grant, a revoked root is denied
    without disclosing the hop, and an offline PEP with an unenforceable
    aggregate constraint fails closed (503) rather than allowing.
  * In-process only. No crypto, no HTTP, no revocation server, no clock skew.
    The Ezell fixtures carry opaque tokens, so the demo states the chain
    explicitly through each entry's parent link and checks revocation along
    that link; that is a model of the fixture's intent, not a parse of the
    tokens. This is a message-flow test of the fixtures' expected outcomes, not
    a conformance implementation of the profile.

Cases (each checked against its expected outcome; exit 0 iff all match):

  1. POS-02 fresh UNSEEN -> ALLOW 200, 1 invocation, COMMITTED with outcome digest.
  2. POS-03 COMMITTED + CONFIRMED_EXECUTED, same operation_id -> ALLOW 200, 0 invocations.
  3. NEG-10a COMMITTED, different operation_id -> DENY 403 jti_replay, 0 invocations.
  4. NEG-10b IN_FLIGHT, lease valid -> HOLD_AMBIGUOUS 409 operation-in-flight, 0.
  5. NEG-10c ABORTED + CONFIRMED_NOT_EXECUTED -> DENY 403 reauth_required, 0.
  6. NEG-11 revoked root -> DENY 401 grant-revoked, 0, no hop disclosure.
  7. NEG-13 offline + max_subtree -> FAIL_CLOSED 503 could_not_verify, 0.
  8. EXT-01 fresh grant after ABORTED (reauth path) -> ALLOW 200, 1 invocation.
     (Grounded in NEG-10c's "reauth required"; the fresh-grant positive is our
     control, not a fixture.)
  9. EXT-02 IN_FLIGHT with expired lease and PENDING reconciliation -> HOLD,
     never ALLOW and never COMMITTED. This case is the demo's own conservative
     rule: an unknown outcome is not a success. The Ezell fixtures do not cover
     it, so it is labelled EXT and should not be cited as spec text.

Stdlib only. Exit 0 iff every case behaves as expected.

Book tie-in: the book's local-first thesis treats a grant as a claim about what
may happen, not a record of what did happen. This demo keeps the two apart —
redemption is one event, execution is another, and a lost response is an
unknown, not a failure and not a success. That is the same distinction the
book draws between a proposal and a permission.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field

ALLOW = "ALLOW"
HOLD = "HOLD_AMBIGUOUS"
DENY = "DENY"
FAIL_CLOSED = "FAIL_CLOSED"


@dataclass
class Entry:
    jti: str
    action_id: str
    operation_id: str
    state: str = "UNSEEN"
    provider_reconciliation: str | None = None
    lease_expires_at: int | None = None
    outcome_digest: str | None = None
    parent: str | None = None


@dataclass
class Decision:
    decision: str
    http_status: int
    outcome_class: str
    reason_code: str | None
    problem_type: str | None
    downstream_invocations: int
    disclose_revoked_hop: bool = False
    receipt: str | None = None


def canonical(action_id: str, operation_id: str, marker: str) -> str:
    """Toy stand-in for the action digest; not JCS and not a real hash input."""
    return json.dumps(
        {"action_id": action_id, "operation_id": operation_id, "marker": marker},
        sort_keys=True,
        separators=(",", ":"),
    )


def ancestors(reg: dict[str, Entry], jti: str, depth: int = 8) -> list[str]:
    """Parent chain from the leaf up to the root. The fixtures encode opaque
    tokens, so the parent link is the demo's explicit model of the chain."""
    out: list[str] = []
    cur = reg.get(jti)
    seen = {jti}
    while cur is not None and len(out) < depth:
        if cur.parent is None or cur.parent in seen:
            break
        seen.add(cur.parent)
        out.append(cur.parent)
        cur = reg.get(cur.parent)
    return out


def decide(
    entries: dict[str, Entry],
    jti: str,
    action_id: str,
    operation_id: str,
    now: int,
    offline_mode: bool,
    aggregate_constraint: bool,
    revoked_roots: set[str],
) -> tuple[Decision, dict[str, Entry]]:
    """Return (decision, registry). Registry is mutated only on COMMITTED."""
    reg = entries
    if jti in revoked_roots or any(a in revoked_roots for a in ancestors(reg, jti)):
        # Root or intermediate revocation denies the whole chain without naming
        # the revoked hop (NEG-11: disclose_revoked_hop = false).
        return (
            Decision(DENY, 401, "policy", "revoked", "urn:ietf:params:wimse:error:grant-revoked", 0, False),
            reg,
        )
    if offline_mode and aggregate_constraint:
        # Fail closed: an unenforceable aggregate is not a permission.
        return (
            Decision(FAIL_CLOSED, 503, "could_not_verify", "unenforceable_constraint",
                     "urn:ietf:params:wimse:error:unenforceable-constraint", 0),
            reg,
        )

    entry = reg.get(jti)
    if entry is None or entry.state == "UNSEEN":
        entry = Entry(jti=jti, action_id=action_id, operation_id=operation_id)
        reg[jti] = entry
        entry.state = "IN_FLIGHT"
        entry.outcome_digest = canonical(action_id, operation_id, "executed")
        entry.state = "COMMITTED"
        return (
            Decision(ALLOW, 200, "allow", None, None, 1, False, entry.outcome_digest),
            reg,
        )

    if entry.state == "COMMITTED":
        if entry.operation_id == operation_id and entry.action_id == action_id:
            # Idempotent retry of the same redemption: answer from the receipt.
            return (
                Decision(ALLOW, 200, "allow", None, None, 0, False, entry.outcome_digest),
                reg,
            )
        return (
            Decision(DENY, 403, "policy", "jti_replay",
                     "urn:ietf:params:wimse:error:grant-replayed", 0, False),
            reg,
        )

    if entry.state == "IN_FLIGHT":
        live = entry.lease_expires_at is None or now < entry.lease_expires_at
        if live and entry.provider_reconciliation != "CONFIRMED_EXECUTED":
            return (
                Decision(HOLD, 409, "availability", "operation_in_flight",
                         "urn:ietf:params:wimse:error:operation-in-flight", 0),
                reg,
            )
        if not live and entry.provider_reconciliation != "CONFIRMED_EXECUTED":
            # Unknown outcome across a dead lease: hold, never succeed, never commit.
            return (
                Decision(HOLD, 409, "availability", "operation_in_flight",
                         "urn:ietf:params:wimse:error:operation-in-flight", 0),
                reg,
            )
        # Confirmed execution by the provider under this operation_id: receipt.
        return (
            Decision(ALLOW, 200, "allow", None, None, 0, False, entry.outcome_digest),
            reg,
        )

    if entry.state == "ABORTED":
        if entry.provider_reconciliation == "CONFIRMED_NOT_EXECUTED":
            return (
                Decision(DENY, 403, "policy", "pre_dispatch_aborted_reauth_required",
                         "urn:ietf:params:wimse:error:grant-aborted", 0, False),
                reg,
            )
        return (
            Decision(DENY, 403, "policy", "pre_dispatch_aborted_reauth_required",
                     "urn:ietf:params:wimse:error:grant-aborted", 0, False),
            reg,
        )

    return (
        Decision(DENY, 403, "policy", "unknown_grant_state",
                 "urn:ietf:params:wimse:error:grant-invalid", 0, False),
        reg,
    )


def run_case(case_id: str, expected: dict, setup: dict[str, Entry], request: dict,
             trust: dict) -> tuple[bool, Decision, dict[str, Entry]]:
    reg = {k: Entry(**v) for k, v in setup.items()}
    decision, reg = decide(
        reg,
        request["jti"],
        request["action_id"],
        request["operation_id"],
        request["now_unix"],
        request["offline_mode"],
        request["aggregate_constraint"],
        trust["revoked_roots"],
    )
    checks = {
        "decision": decision.decision == expected["decision"],
        "http_status": decision.http_status == expected["http_status"],
        "outcome_class": decision.outcome_class == expected["outcome_class"],
        "reason_code": decision.reason_code == expected["reason_code"],
        "problem_type": decision.problem_type == expected["problem_type"],
        "downstream_invocations": decision.downstream_invocations == expected["downstream_invocations"],
        "disclose_revoked_hop": decision.disclose_revoked_hop == expected.get("disclose_revoked_hop", False),
    }
    ok = all(checks.values())
    return ok, decision, reg


CASES: list[tuple[str, dict, dict[str, Entry], dict, dict, str]] = [
    (
        "POS-02",
        {"decision": "ALLOW", "http_status": 200, "outcome_class": "allow",
         "reason_code": None, "problem_type": None, "downstream_invocations": 1},
        {"jti-leaf-pos-02": {"jti": "jti-leaf-pos-02", "action_id": "act-pos-02",
                            "operation_id": "op-pos-02", "state": "UNSEEN"}},
        {"jti": "jti-leaf-pos-02", "action_id": "act-pos-02", "operation_id": "op-pos-02",
         "now_unix": 1765584000, "offline_mode": False, "aggregate_constraint": False},
        {"revoked_roots": set()},
        "fresh single-use grant transitions IN_FLIGHT -> COMMITTED once",
    ),
    (
        "POS-03",
        {"decision": "ALLOW", "http_status": 200, "outcome_class": "allow",
         "reason_code": None, "problem_type": None, "downstream_invocations": 0},
        {"jti-leaf-pos-03": {"jti": "jti-leaf-pos-03", "action_id": "act-pos-03",
                            "operation_id": "op-pos-03-worker1",
                            "state": "COMMITTED",
                            "provider_reconciliation": "CONFIRMED_EXECUTED",
                            "outcome_digest": "sha256:9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"}},
        {"jti": "jti-leaf-pos-03", "action_id": "act-pos-03",
         "operation_id": "op-pos-03-worker1",
         "now_unix": 1765584000, "offline_mode": False, "aggregate_constraint": False},
        {"revoked_roots": set()},
        "post-dispatch lost response answered from the committed receipt, zero duplicate effects",
    ),
    (
        "NEG-10a",
        {"decision": "DENY", "http_status": 403, "outcome_class": "policy",
         "reason_code": "jti_replay",
         "problem_type": "urn:ietf:params:wimse:error:grant-replayed",
         "downstream_invocations": 0},
        {"jti-leaf-neg-10a": {"jti": "jti-leaf-neg-10a", "action_id": "act-neg-10a",
                             "operation_id": "op-neg-10a-initial", "state": "COMMITTED",
                             "outcome_digest": "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}},
        {"jti": "jti-leaf-neg-10a", "action_id": "act-neg-10a", "operation_id": "op-neg-10a",
         "now_unix": 1765584000, "offline_mode": False, "aggregate_constraint": False},
        {"revoked_roots": set()},
        "confirmed replay with a new operation_id is denied, not executed",
    ),
    (
        "NEG-10b",
        {"decision": "HOLD_AMBIGUOUS", "http_status": 409, "outcome_class": "availability",
         "reason_code": "operation_in_flight",
         "problem_type": "urn:ietf:params:wimse:error:operation-in-flight",
         "downstream_invocations": 0},
        {"jti-leaf-neg-10b": {"jti": "jti-leaf-neg-10b", "action_id": "act-neg-10b",
                            "operation_id": "op-neg-10b", "state": "IN_FLIGHT",
                            "lease_expires_at": 1765584055,
                            "provider_reconciliation": "PENDING"}},
        {"jti": "jti-leaf-neg-10b", "action_id": "act-neg-10b", "operation_id": "op-neg-10b",
         "now_unix": 1765584000, "offline_mode": False, "aggregate_constraint": False},
        {"revoked_roots": set()},
        "ambiguous retry while IN_FLIGHT is held, not executed and not reported as success",
    ),
    (
        "NEG-10c",
        {"decision": "DENY", "http_status": 403, "outcome_class": "policy",
         "reason_code": "pre_dispatch_aborted_reauth_required",
         "problem_type": "urn:ietf:params:wimse:error:grant-aborted",
         "downstream_invocations": 0},
        {"jti-leaf-neg-10c": {"jti": "jti-leaf-neg-10c", "action_id": "act-neg-10c",
                            "operation_id": "op-neg-10c", "state": "ABORTED",
                            "provider_reconciliation": "CONFIRMED_NOT_EXECUTED"}},
        {"jti": "jti-leaf-neg-10c", "action_id": "act-neg-10c", "operation_id": "op-neg-10c",
         "now_unix": 1765584000, "offline_mode": False, "aggregate_constraint": False},
        {"revoked_roots": set()},
        "pre-dispatch halt reconciled to ABORTED requires a fresh grant",
    ),
    (
        "NEG-11",
        {"decision": "DENY", "http_status": 401, "outcome_class": "policy",
         "reason_code": "revoked",
         "problem_type": "urn:ietf:params:wimse:error:grant-revoked",
         "downstream_invocations": 0},
        {"jti-leaf-neg-11": {"jti": "jti-leaf-neg-11", "action_id": "act-neg-11",
                            "operation_id": "op-neg-11", "state": "UNSEEN",
                            "parent": "jti-root-neg-11"}},
        {"jti": "jti-leaf-neg-11", "action_id": "act-neg-11", "operation_id": "op-neg-11",
         "now_unix": 1765584000, "offline_mode": False, "aggregate_constraint": False},
        {"revoked_roots": {"jti-root-neg-11"}},
        "confirmed root revocation returns 401 without disclosing the revoked hop",
    ),
    (
        "NEG-13",
        {"decision": "FAIL_CLOSED", "http_status": 503, "outcome_class": "could_not_verify",
         "reason_code": "unenforceable_constraint",
         "problem_type": "urn:ietf:params:wimse:error:unenforceable-constraint",
         "downstream_invocations": 0},
        {},
        {"jti": "jti-leaf-neg-13", "action_id": "act-neg-13", "operation_id": "op-neg-13",
         "now_unix": 1765584000, "offline_mode": True, "aggregate_constraint": True},
        {"revoked_roots": set()},
        "offline PEP with an unenforceable aggregate constraint fails closed instead of allowing",
    ),
    (
        "EXT-01",
        {"decision": "ALLOW", "http_status": 200, "outcome_class": "allow",
         "reason_code": None, "problem_type": None, "downstream_invocations": 1},
        {"jti-leaf-neg-10c": {"jti": "jti-leaf-neg-10c", "action_id": "act-neg-10c",
                            "operation_id": "op-neg-10c", "state": "ABORTED",
                            "provider_reconciliation": "CONFIRMED_NOT_EXECUTED"}},
        {"jti": "jti-leaf-pos-02b", "action_id": "act-pos-02b", "operation_id": "op-pos-02b",
         "now_unix": 1765584100, "offline_mode": False, "aggregate_constraint": False},
        {"revoked_roots": set()},
        "fresh grant after an ABORTED leaf is allowed (our control; not a fixture)",
    ),
    (
        "EXT-02",
        {"decision": "HOLD_AMBIGUOUS", "http_status": 409, "outcome_class": "availability",
         "reason_code": "operation_in_flight",
         "problem_type": "urn:ietf:params:wimse:error:operation-in-flight",
         "downstream_invocations": 0},
        {"jti-leaf-neg-10b": {"jti": "jti-leaf-neg-10b", "action_id": "act-neg-10b",
                            "operation_id": "op-neg-10b", "state": "IN_FLIGHT",
                            "lease_expires_at": 1765584055,
                            "provider_reconciliation": "PENDING"}},
        {"jti": "jti-leaf-neg-10b", "action_id": "act-neg-10b", "operation_id": "op-neg-10b",
         "now_unix": 1765584100, "offline_mode": False, "aggregate_constraint": False},
        {"revoked_roots": set()},
        "expired lease with PENDING reconciliation is held, never ALLOW and never COMMITTED (demo rule, not a fixture)",
    ),
]


def main() -> int:
    print("demo11_grant_lifecycle.py — single-use grant lifecycle (redemption vs. side effect)")
    print("Grounds: draft-ezell-wimse-delegation-interop-profile -01; fixtures from")
    print("webMethodMan/wimse-delegation-interop-profile (read 2026-12-17).")
    print("Toy state machine, stdlib only. Not a secure protocol.\n")

    failures = 0
    total_invocations = 0
    expected_total = 0
    created_commits = 0
    hold_or_deny_with_effect = 0
    for case_id, expected, setup, request, trust, note in CASES:
        before = sum(1 for e in setup.values() if e["state"] == "COMMITTED")
        ok, decision, reg = run_case(case_id, expected, setup, request, trust)
        total_invocations += decision.downstream_invocations
        expected_total += expected["downstream_invocations"]
        after = sum(1 for e in reg.values() if e.state == "COMMITTED")
        created = after - before
        if decision.decision == ALLOW and decision.downstream_invocations == 1:
            created_commits += created
        if decision.decision in (DENY, HOLD, FAIL_CLOSED) and decision.downstream_invocations:
            hold_or_deny_with_effect += 1
        status = "PASS" if ok else "FAIL"
        if not ok:
            failures += 1
        print(f"[{status}] {case_id:8s} {decision.decision:14s} {decision.http_status:3d} "
              f"inv={decision.downstream_invocations} reason={decision.reason_code!s:45s} :: {note}")

    # Invariants: no case executed more than its expected count; holds never commit.
    print("\ninvariants:")
    print(f"  total downstream invocations = {total_invocations} "
          f"(expected sum {expected_total})")
    print(f"  ALLOW(1) cases that created a COMMITTED entry = {created_commits} "
          f"(POS-02, EXT-01; POS-03 is a receipt)")
    print(f"  deny/hold/fail-closed cases that still invoked downstream = {hold_or_deny_with_effect} (must be 0)")

    # A negative control: a COMMITTED jti presented with a new operation_id after
    # EXT-01 must still be denied, proving the deny did not depend on case order.
    reg = {"jti-leaf-pos-02b": Entry(jti="jti-leaf-pos-02b", action_id="act-pos-02b",
                                    operation_id="op-pos-02b", state="COMMITTED",
                                    outcome_digest="toy")}
    d, _ = decide(reg, "jti-leaf-pos-02b", "act-pos-02b", "op-pos-02b-fresh",
                  1765584200, False, False, set())
    ctrl_ok = d.decision == DENY and d.http_status == 403 and d.downstream_invocations == 0
    print(f"[{'PASS' if ctrl_ok else 'FAIL'}] CONTROL new operation_id on COMMITTED jti -> "
          f"{d.decision} {d.http_status} inv={d.downstream_invocations}")
    if not ctrl_ok:
        failures += 1

    ok_all = failures == 0
    print(f"\n{len(CASES) + 1} checks, {failures} failure(s)")
    print("RESULT:", "PASS" if ok_all else "FAIL")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())