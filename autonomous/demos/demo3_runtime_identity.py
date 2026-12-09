#!/usr/bin/env python3
"""Demo 3 — Runtime identity: a run receipt a reviewer can check offline.

The governance thread asked for a record that separates four things:
  1. model/runtime identity  (weights hash that actually ran, engine+version, sampling,
     prompt/tool hash)
  2. authority/task package  (task, trigger, policy version, allowed actions, approvals)
  3. candidate output        (id, hash, status: candidate/release/hold/deny/escalate)
  4. independent decision    (decision, reason, approver, record id, time)

The receipt is an append-only hash chain: every row commits to the previous row,
so edits and middle deletions break verification. What the chain alone cannot
show is completeness: deleting the last row leaves every link intact. That is
why the demo also pins the chain head to an external anchor -- a self-held
chain proves integrity, not completeness; an outside anchor is what makes
"nothing was omitted" checkable.

Stdlib only. Run: python3 demo3_runtime_identity.py
Exit 0 when every case produces the expected outcome.
"""
import copy
import hashlib
import json

GENESIS = "0" * 64


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def new_row(seq, entry, prev):
    row = {"seq": seq, "entry": entry, "prev": prev}
    row["hash"] = sha(canon(row))
    return row


def append(log, entry):
    prev = log[-1]["hash"] if log else GENESIS
    row = new_row(len(log), entry, prev)
    log.append(row)
    return row


def verify(log):
    """Recompute every link. Returns (ok, reason)."""
    prev = GENESIS
    for i, row in enumerate(log):
        if row["seq"] != i:
            return False, f"seq gap at row {i} (expected {i}, found {row['seq']})"
        if row["prev"] != prev:
            return False, f"broken link at row {i}: prev != head"
        expect = {k: row[k] for k in ("seq", "entry", "prev")}
        if sha(canon(expect)) != row["hash"]:
            return False, f"hash mismatch at row {i}"
        prev = row["hash"]
    return True, "chain intact"


def receipt_hash(log):
    return sha(canon(log))


def honest_receipt():
    """One local agent run: model -> authority -> tool call -> candidate -> decision."""
    log = []
    append(log, {
        "kind": "model",
        "model_id": "local/example-qwen",
        "repo_revision": "local/example-qwen@abc123",
        "weights_sha256": "a" * 64,          # fixture: sha256 of the loaded file, quantization included
        "engine": "llama.cpp",
        "engine_version": "bXXXX-test",
        "sampling": {"temperature": 0.2, "top_p": 0.9, "max_tokens": 512},
        "prompt_tools_sha256": "b" * 64,
    })
    append(log, {
        "kind": "authority",
        "task_id": "task-2026-12-09-001",
        "trigger": "schedule",
        "policy_version": "policy-2026-12-08",
        "allowed_actions": ["read_file", "summarize"],
        "approvals": [],
    })
    append(log, {
        "kind": "tool_call",
        "call_id": "call-001",
        "tool": "read_file",
        "args": {"path": "/home/user/docs/notes.md"},
        "result": "ok",
    })
    append(log, {
        "kind": "candidate",
        "output_id": "out-001",
        "sha256": "c" * 64,
        "status": "candidate",
    })
    append(log, {
        "kind": "decision",
        "decision": "release",
        "reason": "within policy and allowlisted tool",
        "approver": "policy-engine",
        "record_id": "rec-2026-12-09-001",
    })
    return log


def mutate(log, idx, field, value):
    log = copy.deepcopy(log)
    log[idx]["entry"][field] = value
    return log


def rechain(log):
    """Attacker rewrites a row and recomputes every link from genesis."""
    log = copy.deepcopy(log)
    prev = GENESIS
    for i, row in enumerate(log):
        row["seq"] = i
        row["prev"] = prev
        row["hash"] = sha(canon({k: row[k] for k in ("seq", "entry", "prev")}))
        prev = row["hash"]
    return log


def delete(log, idx):
    log = copy.deepcopy(log)
    del log[idx]
    return log


CASES = [
    # name, log, expected_chain_ok, expected_anchor_ok, note
]


def run_cases(anchor):
    honest = honest_receipt()
    cases = []

    def add(name, log, want_chain, want_anchor, note):
        chain_ok, why = verify(log)
        anchored = receipt_hash(log) == anchor
        cases.append((name, chain_ok == want_chain, anchored == want_anchor, chain_ok, anchored, why, note))

    add("honest receipt", honest, True, True, "baseline: chain intact and matches pinned head")
    add("tampered decision", mutate(honest, 4, "decision", "deny"), False, False,
        "flip release->deny; row hash no longer commits to the entry")
    add("deleted middle row", delete(honest, 2), False, False,
        "drop the tool-call row; the next row still points at its hash")
    add("deleted final row", delete(honest, 4), True, False,
        "chain alone stays intact: the completeness gap. The anchor catches it")
    rechained = rechain(mutate(honest, 4, "decision", "deny"))
    add("rewritten + rechained", rechained, True, False,
        "attacker recomputes the whole chain; only the external anchor detects it")

    print("Runtime identity receipt — cases")
    print("-" * 78)
    failures = 0
    for name, chain_ok, anchored, chain_ok_actual, anchored_actual, why, note in cases:
        ok = chain_ok and anchored
        failures += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
        print(f"       chain_verify={chain_ok_actual}  anchor_match={anchored_actual}  ({note})")
        if not ok:
            print(f"       detail: {why}")
    print("-" * 78)
    print(f"cases: {len(cases) - failures}/{len(cases)} as expected")
    print(f"chain head (honest): {receipt_hash(honest)[:32]}...")
    print("integrity = chain can detect edits; completeness needs an anchor outside the log.")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    honest = honest_receipt()
    anchor = receipt_hash(honest)  # in a real system this lives in a separate store/witness
    raise SystemExit(run_cases(anchor))