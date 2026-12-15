#!/usr/bin/env python3
"""demo9_direct_verification.py — direct verification of per-call MCP proofs.

Grounds:
  * draft-lee-wimse-local-tool-call-proof-02 (15 Dec 2026, 24 pages, expires
    18 Jun 2027): s6.4 direct verification, where the Tool Server verifies the
    proof itself with "verification material provisioned by the Call Authority,
    such as a public key or a secret shared only between the Call Authority and
    that Tool Server." The draft requires that material to be specific to the
    Tool Server and "MUST NOT be accessible to the Agent", and requires the Tool
    Server to enforce single use itself.
  * s5: the Action Digest is JCS({target, method, name, arguments}) and the Tool
    Server MUST use its own Target Identifier, so a proof for one server fails
    at another even when both expose the same tool name and arguments.
  * s7.1: a successful verification consumes the proof; a later attempt returns
    "replayed" with consumedAttempt.
  * The oauth.wtf review (15 Dec 2026, "Per-Call Proofs for Local MCP Tools,
    -02 Update"): direct verification puts key material next to the agent. In
    stdio the Tool Server is a child of the agent host, running as the same user
    with the same environment, and s3.3 admits the agent "can read the Tool
    Server's environment." A shared secret there can be read and minted by the
    agent. The review also notes a Tool Server restart loses its in-process
    replay/counter state, and recommends restricting direct verification to
    asymmetric keys or moving it to a profile.

What this models (toy, not a secure protocol):
  * An action is {target, method, name, arguments}; its digest is
    BASE64URL(SHA-256(canonical_json(action))). Canonical JSON here is sorted-key
    compact JSON, a modeling stand-in for JCS/RFC 8785, not a JCS implementation.
  * A proof is BASE64URL(HMAC-SHA256(key, digest)) for the symmetric cases.
    HMAC-SHA256 is a real MAC; the key handling is the toy.
  * Delegated mode: the Call Authority holds the key and owns the replay/consumption
    state. The agent never sees it.
  * Direct mode: the Tool Server holds the key and its own in-memory replay cache.
    In the co-located case the same key is present in the agent's environment,
    modeling s3.3's stdio reality (same user, same environment).
  * Single process. The trust boundary is modeled, not enforced. This is a
    message-flow test of the review's claims, not a cryptanalysis and not a
    secure protocol; it makes no claim about production deployments or about
    the asymmetric alternative (which this demo does not implement).

Cases (each checked against its expected outcome; exit 0 iff all match):

  1. Delegated, legitimate: CA-issued proof verifies at the Tool Server via the CA.
     (accept)
  2. Delegated, forged: the agent presents a proof it could not have minted
     (wrong key). The CA rejects. (reject — delegated mode keeps the key out of
     the agent's reach.)
  3. Direct, shared secret, co-located (stdio): the agent reads the provisioned
     secret from its environment and mints a valid proof for a destructive
     action it was never authorized for. The Tool Server accepts and executes.
     (FORGERY ACCEPTED — the review's forgery risk, under s3.3.)
  4. Direct, shared secret, isolated: the same attack, but the agent environment
     does not contain the secret. The forgery is rejected. (reject — isolation
     is load-bearing, not optional.)
  5. Direct, shared secret, tool-server restart: a proof consumed and executed
     once is presented after the Tool Server restarts with its replay cache
     cleared. The Tool Server accepts it again and executes again.
     (REPLAY ACCEPTED AFTER RESTART — the unresolved restart gap the review
     flags.)
  6. Delegated, replay: a proof already consumed by the CA is presented again.
     The CA returns replayed with consumedAttempt=1 and the Tool Server must not
     execute. (reject — the fix works.)
  7. Target mismatch: a proof issued for target "filesystem" is presented to a
     Tool Server whose target is "git". The digests differ, so the CA rejects
     with mismatch. (reject — the -02 target-binding fix works.)

Stdlib only. Exit 0 iff every case behaves as expected.

Book tie-in: the book's local-first thesis separates what a model proposes from
what the machine is permitted to do, and says owning the execution environment
is a precondition for trusting what it produces. This demo tests the machine-side
half: what a co-located verifier can be talked out of its own boundary by, and
which checks actually hold without the operator's help.

Usage: python3 demo9_direct_verification.py
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import sys


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def canonical_json(obj: dict) -> bytes:
    # Modeling stand-in for JCS/RFC 8785: sorted keys, compact separators.
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def action_digest(action: dict) -> str:
    return b64url(hashlib.sha256(canonical_json(action)).digest())


def hmac_proof(key: bytes, digest: str) -> str:
    """proof = base64url(digest || HMAC(key, digest)).

    The digest is committed explicitly so a verifier can return "mismatch" when
    the proof commits to a different Action Digest (the draft's s7.1 reason),
    rather than collapsing every bad proof into "invalid".
    """
    digest_b = b64url_decode(digest)
    mac = hmac.new(key, digest.encode(), hashlib.sha256).digest()
    return b64url(digest_b + mac)


def parse_proof(proof: str) -> tuple[str, bytes] | None:
    raw = b64url_decode(proof)
    if len(raw) <= 32:
        return None
    digest_b, mac = raw[:-32], raw[-32:]
    return b64url(digest_b), mac


class DelegatedCA:
    """Call Authority: holds the key, owns consumption/replay state."""

    def __init__(self, key: bytes) -> None:
        self.key = key
        self.consumed: dict[str, int] = {}  # proof -> attempt

    def issue(self, action: dict) -> str:
        return hmac_proof(self.key, action_digest(action))

    def verify(self, action: dict, proof: str, attempt: int) -> tuple[bool, str, int | None]:
        parsed = parse_proof(proof)
        if parsed is None:
            return False, "invalid", None
        proof_digest, mac = parsed
        expected_mac = hmac.new(self.key, proof_digest.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(mac, expected_mac):
            return False, "invalid", None
        if proof_digest != action_digest(action):
            return False, "mismatch", None
        if proof in self.consumed:
            return False, "replayed", self.consumed[proof]
        self.consumed[proof] = attempt
        return True, "valid", None


class DirectToolServer:
    """Tool Server: verifies directly with provisioned material and its own cache."""

    def __init__(self, target: str, key: bytes, restart_cache: bool = True) -> None:
        self.target = target
        self.key = key
        self.replayed: set[str] = set()
        self.restart_cache = restart_cache

    def restart(self) -> None:
        if self.restart_cache:
            self.replayed.clear()

    def verify(self, action: dict, proof: str) -> tuple[bool, str]:
        parsed = parse_proof(proof)
        if parsed is None:
            return False, "invalid"
        proof_digest, mac = parsed
        expected_mac = hmac.new(self.key, proof_digest.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(mac, expected_mac):
            return False, "invalid"
        if proof_digest != action_digest(action):
            return False, "mismatch"
        if proof_digest in self.replayed:
            return False, "replayed"
        self.replayed.add(proof_digest)
        return True, "valid"


def action(target: str, name: str, arguments: dict) -> dict:
    return {"target": target, "method": "tools/call", "name": name, "arguments": arguments}


def run_case(number: int, title: str, expected: str, actual: str, detail: str) -> bool:
    ok = expected == actual
    print(f"\nCase {number}: {title}")
    print(f"  expected: {expected}")
    print(f"  actual:   {actual}")
    print(f"  {detail}")
    print(f"  -> {'PASS' if ok else 'FAIL'}")
    return ok


def main() -> int:
    ca_key = b"ca-demo-shared-key-not-for-the-agent"
    tool_key = b"tool-demo-shared-key-provisioned"
    results: list[bool] = []

    # 1. Delegated, legitimate.
    ca = DelegatedCA(ca_key)
    a = action("filesystem", "read_file", {"path": "/tmp/report.txt"})
    proof = ca.issue(a)
    ok, reason, _ = ca.verify(a, proof, attempt=1)
    results.append(run_case(
        1, "Delegated, legitimate proof", "accept",
        "accept" if ok else "reject",
        "The Call Authority issues and consumes the proof; the Tool Server delegates "
        f"verification and executes only on valid. Reason: {reason}.",
    ))

    # 2. Delegated, forged by the agent (it does not have the CA key).
    forged = hmac_proof(b"guessed-key", action_digest(a))
    ok, reason, _ = ca.verify(a, forged, attempt=1)
    results.append(run_case(
        2, "Delegated, forged proof", "reject",
        "reject" if not ok else "accept",
        "The agent cannot mint a delegated proof without the Call Authority key. "
        f"Reason: {reason}.",
    ))

    # 3. Direct, shared secret, co-located stdio: the agent reads the secret.
    agent_env = {"MCP_CALL_AUTH_SECRET": tool_key.decode()}
    ts = DirectToolServer("filesystem", tool_key)
    destructive = action("filesystem", "delete_file", {"path": "/workspace/important.txt"})
    forged_for_destructive = hmac_proof(agent_env["MCP_CALL_AUTH_SECRET"].encode(),
                                       action_digest(destructive))
    ok, reason = ts.verify(destructive, forged_for_destructive)
    results.append(run_case(
        3, "Direct, shared secret, co-located stdio", "forge-accepted",
        "forge-accepted" if ok else "reject",
        "The agent reads the provisioned secret from its environment (same user, "
        "same environment, s3.3) and mints a valid proof for an unauthorized "
        f"destructive action. The Tool Server has no way to tell it from the CA. "
        f"Reason: {reason}.",
    ))

    # 4. Direct, shared secret, isolated: the agent does not have the secret.
    agent_env_isolated: dict[str, str] = {}
    ts2 = DirectToolServer("filesystem", tool_key)
    forged_isolated = hmac_proof(agent_env_isolated.get("MCP_CALL_AUTH_SECRET", "").encode(),
                                action_digest(destructive))
    ok, reason = ts2.verify(destructive, forged_isolated)
    results.append(run_case(
        4, "Direct, shared secret, isolated", "reject",
        "reject" if not ok else "accept",
        "Without the secret in the agent's environment the forgery fails. "
        "Isolation is what makes direct verification safe; it is not automatic. "
        f"Reason: {reason}.",
    ))

    # 5. Direct, shared secret, tool-server restart loses replay state.
    ts3 = DirectToolServer("filesystem", tool_key)
    ok1, _ = ts3.verify(a, hmac_proof(tool_key, action_digest(a)))
    ts3.restart()  # in-memory replay cache cleared, as after a restart
    ok2, reason2 = ts3.verify(a, hmac_proof(tool_key, action_digest(a)))
    results.append(run_case(
        5, "Direct, shared secret, replay after Tool Server restart", "replay-accepted",
        "replay-accepted" if ok2 else "reject",
        "The proof was consumed and executed once; the restart clears the "
        "Tool Server's replay cache, so the same proof is accepted again. "
        "This is the unresolved restart gap the review flags. "
        f"Reason: {reason2}.",
    ))

    # 6. Delegated, replay: the CA remembers consumption.
    ca2 = DelegatedCA(ca_key)
    b = action("git", "status", {})
    p2 = ca2.issue(b)
    ca2.verify(b, p2, attempt=1)
    ok_b, reason_b, consumed = ca2.verify(b, p2, attempt=2)
    results.append(run_case(
        6, "Delegated, replay with consumedAttempt", "reject",
        "reject" if not ok_b else "accept",
        "The second attempt is refused with consumedAttempt=1; the Tool Server "
        f"must not execute on that result. Reason: {reason_b}, consumedAttempt={consumed}.",
    ))

    # 7. Target mismatch: proof for filesystem, verifier target git.
    ca3 = DelegatedCA(ca_key)
    fs_action = action("filesystem", "read_file", {"path": "/etc/passwd"})
    fs_proof = ca3.issue(fs_action)
    git_action = action("git", "read_file", {"path": "/etc/passwd"})
    ok, reason, _ = ca3.verify(git_action, fs_proof, attempt=1)
    results.append(run_case(
        7, "Target mismatch: proof for filesystem presented to git", "reject",
        "reject" if not ok else "accept",
        "The Action Digest includes the Target Identifier, so the proof does not "
        f"commit to the git target and the CA rejects. The -02 fix holds. Reason: {reason}.",
    ))

    passed = sum(results)
    total = len(results)
    print("\n" + "=" * 72)
    print(f"SUMMARY: {passed}/{total} cases as expected")
    print("Findings: case 3 (shared-secret direct verification is forgeable by a "
          "co-located agent) and case 5 (restart loses replay state).")
    print("Cases 2, 4, 6, 7 reject as expected; case 1 accepts.")
    print("Toy model: HMAC-SHA256 over a canonical JSON digest; single process; "
          "trust boundary modeled, not enforced; not a secure protocol or "
          "cryptanalysis; the asymmetric alternative is not implemented.")
    print("=" * 72)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())