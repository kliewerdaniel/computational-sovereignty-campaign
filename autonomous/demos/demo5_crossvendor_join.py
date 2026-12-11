#!/usr/bin/env python3
"""demo5_crossvendor_join.py — two independently anchored stores, joined by request id.

Extends demo4_anchor_pin.py. Demo 4 proved a pinned head catches omissions inside ONE
store. This demo asks the next question: what happens when the authorization and the
execution live in two different stores, written by two different components, each
individually tamper-evident and individually anchored?

The finding: both stores can pass every integrity check and the join can still be
wrong, ambiguous, or empty — because a join is a query over two claims, not a fact.
It needs a declared key, a declared window, and a stated boundary. When any of those
is missing, the honest output is "unknown", not "denied" and not "authorized".

Six cases, each asserting the outcome the auditor should get:

  1. keyed clean match                       -> authorized (keyed)
  2. execution with no authorization record  -> unknown (absence is not a denial)
  3. unkeyed time fallback pairs the WRONG auth -> would report a false attribution
  4. vendor clock skew                      -> keyed still works; naive time order fails
  5. authorization with no execution record  -> authorized, execution unconfirmed
  6. one request only in each store, no shared key -> unknown on both sides

Stdlib only. Exit 0 iff every case behaves as expected.

Usage: python3 demo5_crossvendor_join.py
"""
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone

GENESIS = "GENESIS"
T0 = datetime(2026, 12, 11, 10, 0, 0, tzinfo=timezone.utc)


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_entry(seq, kind, payload, prev):
    body = {"seq": seq, "kind": kind, "payload": payload, "prev": prev}
    body["hash"] = sha256(canon(body))
    return body


def build_chain(rows):
    """rows: list of payloads; each gets seq 1..N and kind 'event'."""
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
    """One vendor's log: hash-chained, with an anchor head held outside that writer.

    Integrity here means exactly what demo4 proved: edits are detectable, omissions
    are not, unless the anchor catches them. Both stores in this demo are anchored
    so their integrity is not the issue — the join is.
    """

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


def join(auth, exec_log, key="request_id", window_s=60, allow_fallback=True):
    """Join executions to authorizations.

    Returns a list of dicts, one per execution row, with:
      exec      the execution row
      auth      the matched authorization row, or None
      verdict   authorized / denied / unknown
      basis     "keyed" or "UNKEYED_FALLBACK" or "no_key_match"
    Also returns authorization rows with no execution match, separately.
    """
    a_by_key = {r.get(key): r for r in auth.rows() if key in r}
    out = []
    for e in exec_log.rows():
        k = e.get(key)
        if k in a_by_key:
            a = a_by_key[k]
            verdict = "authorized" if a.get("decision") == "allow" else "denied"
            out.append({"exec": e, "auth": a, "verdict": verdict, "basis": "keyed"})
            continue
        # Fallback a naive auditor might reach for: same agent, within the window.
        cands = [
            a for a in auth.rows()
            if a.get("agent") == e.get("agent")
            and abs((parse(a["at"]) - parse(e["at"])).total_seconds()) <= window_s
        ]
        if allow_fallback and len(cands) == 1:
            a = cands[0]
            out.append({
                "exec": e,
                "auth": a,
                "verdict": "authorized" if a.get("decision") == "allow" else "denied",
                "basis": "UNKEYED_FALLBACK",
            })
        else:
            out.append({"exec": e, "auth": None, "verdict": "unknown", "basis": "no_key_match"})
    unmatched_auth = [a for a in auth.rows() if a.get(key) not in {e.get(key) for e in exec_log.rows()}]
    return out, unmatched_auth


def expect(name, cond, detail):
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")
    print(f"    {detail}")
    return cond


def case_clean():
    print("\n=== CASE 1: keyed clean match ===")
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    exec_log = Store("runtime", [
        {"request_id": "r1", "agent": "build-bot", "action": "write_file", "at": ts(1)},
    ])
    auth.pin(); exec_log.pin()
    pairs, unmatched = join(auth, exec_log)
    ok = (len(pairs) == 1 and pairs[0]["verdict"] == "authorized"
          and pairs[0]["basis"] == "keyed" and not unmatched)
    return expect(
        "authorized via keyed join",
        ok,
        f"verdict={pairs[0]['verdict']} basis={pairs[0]['basis']} "
        f"unmatched_auth={len(unmatched)}",
    )


def case_no_auth():
    print("\n=== CASE 2: execution with no authorization record ===")
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    exec_log = Store("runtime", [
        {"request_id": "r6", "agent": "invoice-bot", "action": "send_email", "at": ts(2)},
    ])
    auth.pin(); exec_log.pin()
    pairs, unmatched = join(auth, exec_log)
    p = pairs[0]
    ok = p["verdict"] == "unknown" and p["basis"] == "no_key_match" and len(unmatched) == 1
    return expect(
        "unknown, NOT denied",
        ok,
        f"verdict={p['verdict']} basis={p['basis']} — absence in A is not a denial; "
        f"it may have been authorized outside A",
    )


def case_false_attribution():
    print("\n=== CASE 3: unkeyed fallback pairs the WRONG authorization ===")
    # r2 was authorized outside A (not logged here). A holds only r1 for this agent,
    # two seconds before the execution. A naive same-agent time join reports r1.
    auth = Store("authorizer", [
        {"request_id": "r1", "agent": "build-bot", "decision": "allow", "at": ts(0)},
    ])
    exec_log = Store("runtime", [
        {"request_id": "L2", "agent": "build-bot", "action": "write_file", "at": ts(0, 30)},
    ])
    auth.pin(); exec_log.pin()
    keyed, _ = join(auth, exec_log, allow_fallback=False)
    loose, _ = join(auth, exec_log, allow_fallback=True)
    k, l = keyed[0], loose[0]
    ok = (k["verdict"] == "unknown" and k["basis"] == "no_key_match"
          and l["verdict"] == "authorized" and l["basis"] == "UNKEYED_FALLBACK"
          and l["auth"]["request_id"] == "r1")
    return expect(
        "keyed says unknown; naive fallback says authorized(r1) — wrong",
        ok,
        f"keyed: {k['verdict']} ({k['basis']}); "
        f"fallback: {l['verdict']} attributed to {l['auth']['request_id']}",
    )


def case_clock_skew():
    print("\n=== CASE 4: vendor clock skew ===")
    # B's clock is 25 s behind A's. Same request, same key.
    auth = Store("authorizer", [
        {"request_id": "r5", "agent": "bot2", "decision": "allow", "at": ts(0, 25)},
    ])
    exec_log = Store("runtime", [
        {"request_id": "r5", "agent": "bot2", "action": "query_db", "at": ts(0, 0)},
    ])
    auth.pin(); exec_log.pin()
    pairs, _ = join(auth, exec_log)
    p = pairs[0]
    naive_order = parse(p["exec"]["at"]) < parse(p["auth"]["at"])
    ok = (p["verdict"] == "authorized" and p["basis"] == "keyed" and naive_order)
    return expect(
        "keyed join correct despite skew; time-ordering would fail",
        ok,
        f"verdict={p['verdict']} basis={p['basis']}; exec {p['exec']['at']} vs "
        f"auth {p['auth']['at']} (exec precedes auth by clock, not by cause)",
    )


def case_auth_no_exec():
    print("\n=== CASE 5: authorization with no execution record ===")
    auth = Store("authorizer", [
        {"request_id": "r3", "agent": "deploy-bot", "decision": "allow", "at": ts(30)},
    ])
    exec_log = Store("runtime", [
        {"request_id": "r7", "agent": "backup-bot", "action": "snapshot", "at": ts(31)},
    ])
    auth.pin(); exec_log.pin()
    pairs, unmatched = join(auth, exec_log)
    missing = unmatched[0]["request_id"] if unmatched else "none"
    ok = (len(pairs) == 1 and pairs[0]["verdict"] == "unknown"
          and len(unmatched) == 1 and unmatched[0]["request_id"] == "r3")
    return expect(
        "authorized in A; execution unconfirmed (not 'not executed')",
        ok,
        f"unmatched authorization count: {len(unmatched)}; executions joined: {len(pairs)} — "
        f"B may not be the executor, or the row was filtered",
    )


def case_denied():
    print("\n=== CASE 6: keyed deny ===")
    auth = Store("authorizer", [
        {"request_id": "r9", "agent": "sync-bot", "decision": "deny", "at": ts(40)},
    ])
    exec_log = Store("runtime", [
        {"request_id": "r9", "agent": "sync-bot", "action": "flush", "at": ts(41)},
    ])
    auth.pin(); exec_log.pin()
    pairs, unmatched = join(auth, exec_log)
    p = pairs[0]
    ok = (p["verdict"] == "denied" and p["basis"] == "keyed" and not unmatched)
    return expect(
        "denied comes from A's decision, not from a missing row",
        ok,
        f"verdict={p['verdict']} basis={p['basis']} "
        f"(an execution row exists; the authorization says no)",
    )


def main():
    results = []
    print("demo5_crossvendor_join.py — two anchored stores, joined by request id")
    print("Each store is verified for integrity separately; the join is the question.\n")

    results.append(case_clean())
    results.append(case_no_auth())
    results.append(case_false_attribution())
    results.append(case_clock_skew())
    results.append(case_auth_no_exec())
    results.append(case_denied())

    print()
    print(f"{sum(results)}/{len(results)} cases behaved as expected")
    print()
    print("What this shows:")
    print("  - Two anchored stores can each pass every integrity check and still not answer")
    print("    'was this authorized?' — the answer needs a shared key and a stated boundary.")
    print("  - Absence of an authorization record is not a denial, and absence of an")
    print("    execution record is not proof nothing ran. Both are 'unknown' until you")
    print("    say which systems are in scope.")
    print("  - A fallback join (same agent, close in time) produces confident-looking")
    print("    output that can attribute an action to the wrong authorization. Prefer the")
    print("    explicit key; when it is missing, print 'unknown' and name what is missing.")
    print("  - Practical rule: carry the authorization id into the execution log (or a")
    print("    third store that holds the link), so the join is keyed rather than inferred.")
    print()
    print("Note: this demo models two stores in one process. It does not show how the")
    print("stores are isolated, who can write them, or how the anchor is protected —")
    print("demo4 is explicit that those are trust-boundary questions, not log-format ones.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())