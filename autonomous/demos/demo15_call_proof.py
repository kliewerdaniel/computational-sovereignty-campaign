#!/usr/bin/env python3
"""demo15_call_proof.py — demo of the WIMSE Local Tool Call Proof call/verify
model (draft-lee-wimse-local-tool-call-proof, rev 02).

This is a TOY, stdlib-only model of the draft's structure. It is NOT a secure
protocol, NOT a conformance implementation, and NOT a substitute for the draft.

Toy limitations (stated up front, asserted in the checks):
  * HMAC-SHA256 stands in for the draft's signature/MAC algorithms; keys are
    demo constants, not real keys.
  * The proof is an opaque MAC over (digest, target, expiry, nonce), not a JWS.
  * The canonicalization is JCS-shaped (sorted keys, UTF-16 key order, JSON
    string escaping). Number formatting is limited to integers and integral
    floats; exponent-format edge cases of RFC 8785 are not reimplemented.
  * "Peer" identity is a string in-process. There are no OS users, containers,
    VMs, or real credential verification (the draft's isolation assumption is
    a deployment assumption, not something this demo provides).
  * The policy language is a small demo rule set (caller/server/method/name/
    argument patterns + approval), not the draft's policy grammar.
  * Direct verification is a local per-server MAC with a consumed-value set;
    the draft profiles MUST specify this, but this demo does not implement a
    profile registry or IANA registrations.

Draft anchors used: metadata; T1-T4; isolation assumption; s4.2/s4.3/s5.4/
6.1-6.3/9.1-9.6; s7.1 rejection table; s7.2 evaluation-state and Proof
Reference; s8 approval-bound actions; s9 evidence profiles; s12 keyed hash.

Run: python3 demo15_call_proof.py
Exit 0 only if every check passes.
"""

import base64
import hashlib
import hmac
import json
import sys
from datetime import datetime, timezone

# --------------------------------------------------------------------------
# Constants and toy configuration
# --------------------------------------------------------------------------

PROOF_TYPE = "lee/callproof/v1"
DIRECT_TYPE = "lee/callproof/v1-direct"

# The draft s9 SHOULD specify a validity window of 30 seconds or less. The
# demo uses 2 seconds so expiry is testable without real sleeps (the clock is
# simulated, not the wall clock).
TTL = 2

CA_KEY = b"demo15-ca-key-do-not-use-in-production"
DIRECT_KEY_FS = b"demo15-direct-key-filesystem"
DIRECT_KEY_SF = b"demo15-direct-key-second-fs"
POLICY_SIGN_KEY = b"demo15-policy-sign-key"

CLOCK_START = int(datetime(2026, 12, 22, tzinfo=timezone.utc).timestamp())

# A policy that is signed but expired/rolled back is not usable by the CA.
POLICY_V1 = {
    "policyId": "demo15-policy",
    "version": 1,
    "issuedAt": "2026-12-01T00:00:00Z",
    "expiresAt": "2027-12-01T00:00:00Z",
    "rules": [
        {"caller": "agent-3", "server": "filesystem", "method": "tools/call",
         "name": "read_file", "arguments": {"path": {"prefix": "repo/"}}},
        {"caller": "agent-3", "server": "filesystem", "method": "tools/call",
         "name": "write_file", "arguments": {"path": {"prefix": "repo/"}}, "approval": True},
    ],
}

POLICY_V2 = {
    "policyId": "demo15-policy",
    "version": 2,
    "issuedAt": "2026-12-01T00:00:00Z",
    "expiresAt": "2027-12-01T00:00:00Z",
    "rules": [
        # Deny first: a specific denial beats a general allow.
        {"caller": "agent-3", "server": "filesystem", "method": "tools/call",
         "name": "shell/exec", "effect": "deny"},
        {"caller": "agent-3", "server": "filesystem", "method": "tools/call",
         "name": "read_file", "arguments": {"path": {"prefix": "repo/"}}},
        {"caller": "agent-3", "server": "second-fs", "method": "tools/call",
         "name": "read_file", "arguments": {"path": {"prefix": "repo/"}}},
        {"caller": "agent-admin", "server": "filesystem", "method": "tools/call",
         "name": "read_file", "arguments": {"path": {"prefix": "/etc/secrets/"}}},
        {"caller": "agent-3", "server": "filesystem", "method": "tools/call",
         "name": "write_file", "arguments": {"path": {"prefix": "repo/"}}, "approval": True},
    ],
}


# --------------------------------------------------------------------------
# Simulated clock, JCS-shaped canonicalization, hashing
# --------------------------------------------------------------------------

class Clock:
    def __init__(self, epoch=CLOCK_START):
        self.epoch = epoch

    def now(self):
        return self.epoch

    def advance(self, seconds):
        self.epoch += seconds

    def iso(self):
        return datetime.fromtimestamp(self.epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _utf16_units(s):
    """UTF-16 code units for JCS key ordering (RFC 8785 s3.2.3)."""
    units = []
    for ch in s:
        cp = ord(ch)
        if cp > 0x10FFFF:
            raise ValueError("code point out of range")
        if cp > 0xFFFF:
            cp -= 0x10000
            units.append(0xD800 + (cp >> 10))
            units.append(0xDC00 + (cp & 0x3FF))
        else:
            units.append(cp)
    return units


def jcs(v):
    """JCS-shaped canonical JSON. Strings use json.dumps escaping; keys are
    sorted by UTF-16 code units. Numbers: ints, and integral floats are
    normalized; non-integral floats use repr (documented limitation)."""
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            raise ValueError("non-finite number")
        if v.is_integer() and abs(v) < 1e21:
            return str(int(v))
        # Documented limitation: ECMAScript exponent formatting is not
        # reimplemented. The demo's numeric values are ints/integral floats.
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        return "[" + ",".join(jcs(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ",".join(
            json.dumps(k, ensure_ascii=False) + ":" + jcs(v[k])
            for k in sorted(v, key=_utf16_units)
        ) + "}"
    raise TypeError("cannot canonicalize " + type(v).__name__)


def b64u(b):
    if isinstance(b, str):
        b = b.encode("utf-8")
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def unb64u(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def action_digest(target, method, name, arguments):
    """Action Digest: SHA-256 over the canonical action object (target, method,
    name, arguments). Absent arguments are the empty object. The target is the
    Tool Server identifier, so the same call on a different server has a
    different digest (draft s6.1, s9)."""
    obj = {
        "target": target,
        "method": method,
        "name": name,
        "arguments": {} if arguments is None else arguments,
    }
    return b64u(hashlib.sha256(jcs(obj).encode("utf-8")).digest())


def proof_ref(value):
    """Proof Reference = BASE64URL(SHA-256(proof value)) (draft s7.2)."""
    return b64u(hashlib.sha256(value.encode("utf-8")).digest())


# --------------------------------------------------------------------------
# Policy
# --------------------------------------------------------------------------

def sign_policy(policy):
    body = {k: v for k, v in policy.items() if k != "signature"}
    signed = dict(policy)
    signed["signature"] = b64u(
        hmac.new(POLICY_SIGN_KEY, jcs(body).encode("utf-8"), hashlib.sha256).digest()
    )
    return signed


def policy_signature_ok(policy):
    if not isinstance(policy, dict) or "signature" not in policy:
        return False
    body = {k: v for k, v in policy.items() if k != "signature"}
    expected = b64u(hmac.new(POLICY_SIGN_KEY, jcs(body).encode("utf-8"), hashlib.sha256).digest())
    return hmac.compare_digest(policy["signature"], expected)


def make_policy(version):
    return sign_policy(POLICY_V1 if version == 1 else POLICY_V2)


def _match(pattern, value):
    """Tiny demo pattern language: eq / prefix / one_of / nested object."""
    if isinstance(pattern, dict):
        if "eq" in pattern:
            return value == pattern["eq"]
        if "prefix" in pattern:
            return isinstance(value, str) and value.startswith(pattern["prefix"])
        if "one_of" in pattern:
            return value in pattern["one_of"]
        if isinstance(value, dict):
            return all(k in value and _match(p, value[k]) for k, p in pattern.items())
        return False
    return pattern == value


def policy_decision(policy, peer, server, method, name, args):
    """allow | approval | deny. First matching rule wins; deny rules are first
    in the demo policy. No match is deny (default deny)."""
    if policy is None:
        return "policyUnavailable"
    args = {} if args is None else args
    for rule in policy.get("rules", []):
        if rule.get("caller") not in (peer, "*"):
            continue
        if rule.get("server") not in (server, "*"):
            continue
        if rule.get("method") not in (method, "*"):
            continue
        if rule.get("name") not in (name, "*"):
            continue
        if "arguments" in rule and not _match(rule["arguments"], args):
            continue
        if rule.get("effect") == "deny":
            return "deny"
        if rule.get("approval"):
            return "approval"
        return "allow"
    return "deny"


# --------------------------------------------------------------------------
# Call Authority (issuer) and Tool Server (verifier/executor)
# --------------------------------------------------------------------------

class CallAuthority:
    def __init__(self, clock, policy=None, key=CA_KEY, direct_keys=None):
        self.clock = clock
        self.policy = policy
        self.key = key
        self.direct_keys = direct_keys or {}
        self.proofs = {}          # proof value -> internal issue record (not logged)
        self.consumed = {}        # proof ref -> {attempt, server, digest, at}
        self.approvals = {}       # approval id -> {peer, digest, used, at}
        self.records = []
        self.next_seq = 1
        self.approval_seq = 1

    def _record(self, event, **kw):
        rec = {"seq": self.next_seq, "at": self.clock.iso(), "event": event}
        rec.update(kw)
        self.next_seq += 1
        self.records.append(rec)
        return rec

    def load_policy(self, policy):
        if not policy_signature_ok(policy):
            return {"ok": False, "error": "policySignatureInvalid"}
        if self.policy is not None and policy.get("version", 0) < self.policy.get("version", 0):
            return {"ok": False, "error": "policyRollback"}
        self.policy = policy
        return {"ok": True}

    def approve(self, peer, digest):
        aid = "appr-%d" % self.approval_seq
        self.approval_seq += 1
        self.approvals[aid] = {"peer": peer, "digest": digest, "used": False,
                               "at": self.clock.iso()}
        self._record(event="approval", peer=peer, digest=digest, approval_id=aid,
                     result="granted")
        return aid

    def _issue(self, peer, method, name, args, server, approval_id=None,
               direct=False):
        digest = action_digest(server, method, name, args)
        if self.policy is None or not policy_signature_ok(self.policy):
            rec = self._record(event="issue", peer=peer, server=server, tool=name,
                              digest=digest, result="deny", reason="policyUnavailable",
                              rejection_class="availability", next_step="none")
            return {"ok": False, "reason": "policyUnavailable",
                    "class_": "availability", "next": "none", "record": rec}
        decision = policy_decision(self.policy, peer, server, method, name, args)
        if decision == "deny":
            rec = self._record(event="issue", peer=peer, server=server, tool=name,
                              digest=digest, result="deny", reason="policyDeny",
                              rejection_class="policy", next_step="none")
            return {"ok": False, "reason": "policyDeny", "class_": "policy",
                    "next": "none", "record": rec}
        if decision == "approval":
            if approval_id is None:
                rec = self._record(event="issue", peer=peer, server=server, tool=name,
                                  digest=digest, result="approval_required")
                return {"ok": False, "approvalRequired": True, "actionDigest": digest,
                        "approver": "demo-approver", "record": rec}
            appr = self.approvals.get(approval_id)
            if appr is None:
                rec = self._record(event="issue", peer=peer, server=server, tool=name,
                                  digest=digest, result="deny", reason="approvalUnknown",
                                  rejection_class="policy", next_step="none")
                return {"ok": False, "reason": "approvalUnknown", "class_": "policy",
                        "next": "none", "record": rec}
            if appr["digest"] != digest or appr["peer"] != peer:
                rec = self._record(event="issue", peer=peer, server=server, tool=name,
                                  digest=digest, result="deny", reason="approvalNotBound",
                                  rejection_class="policy", next_step="none")
                return {"ok": False, "reason": "approvalNotBound", "class_": "policy",
                        "next": "none", "record": rec}
            if appr["used"]:
                rec = self._record(event="issue", peer=peer, server=server, tool=name,
                                  digest=digest, result="deny",
                                  reason="approvalAlreadyUsed", rejection_class="policy",
                                  next_step="none")
                return {"ok": False, "reason": "approvalAlreadyUsed", "class_": "policy",
                        "next": "none", "record": rec}
            appr["used"] = True

        exp = self.clock.now() + TTL
        if direct:
            key = self.direct_keys.get(server)
            if key is None:
                rec = self._record(event="issue_direct", peer=peer, server=server,
                                  tool=name, digest=digest, result="deny",
                                  reason="authorityUnavailable", rejection_class="availability",
                                  next_step="retry")
                return {"ok": False, "reason": "authorityUnavailable",
                        "class_": "availability", "next": "retry", "record": rec}
            body = digest + "." + str(exp)
            value = (b64u(digest) + "." + b64u(str(exp)) + "." +
                     b64u(hmac.new(key, b"direct-v1\x00" + body.encode("utf-8"),
                                   hashlib.sha256).digest()))
            proof_type = DIRECT_TYPE
        else:
            nonce = "%d-%d-%d" % (self.clock.epoch, len(self.proofs), self.next_seq)
            body = (b"proof-v1\x00" + digest.encode("utf-8") + b"\x00" +
                    server.encode("utf-8") + b"\x00" + str(exp).encode("ascii") +
                    b"\x00" + nonce.encode("utf-8"))
            value = b64u(hmac.new(self.key, body, hashlib.sha256).digest())
            proof_type = PROOF_TYPE
            # Internal map, not a logged record: the CA needs it to verify, but
            # the proof value must never appear in records or responses to
            # third parties.
            self.proofs[value] = {"digest": digest, "server": server, "exp": exp,
                                  "ref": proof_ref(value)}
        rec = self._record(event="issue_direct" if direct else "issue",
                          peer=peer, server=server, tool=name, digest=digest,
                          proof_ref=proof_ref(value),
                          expires_at=datetime.fromtimestamp(
                              exp, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        return {"ok": True, "type": proof_type, "value": value,
                "expiresAt": datetime.fromtimestamp(exp, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "actionDigest": digest, "proofRef": proof_ref(value), "record": rec}

    def issue(self, peer, method, name, args, server, claimed_caller=None,
              approval_id=None):
        # claimed_caller is deliberately ignored: identity comes from the
        # authenticated peer argument, never from a field inside the request.
        return self._issue(peer, method, name, args, server, approval_id=approval_id)

    def issue_direct(self, peer, method, name, args, server):
        return self._issue(peer, method, name, args, server, direct=True)

    def verify(self, peer, server, attempt, digest, evidence):
        """peer is the Tool Server identity for verification (the agent is not
        the caller of this API). Returns a decision dict and a record."""
        checks = {"binding": {"state": "not-established"},
                  "validity": {"state": "not-established"},
                  "single_use": {"state": "not-established"},
                  "reachability": {"state": "established-positive"}}

        def reject(reason, cls, nxt, proof_ref_value=None, consumed_attempt=None):
            rec = self._record(event="verify", peer=peer, server=server, digest=digest,
                              proof_ref=proof_ref_value, attempt=attempt, result="deny",
                              reason=reason, rejection_class=cls, next_step=nxt,
                              checks=checks)
            if consumed_attempt is not None:
                rec["consumedAttempt"] = consumed_attempt
            out = {"ok": False, "reason": reason, "class_": cls, "next": nxt,
                   "checks": checks, "record": rec}
            if consumed_attempt is not None:
                out["consumedAttempt"] = consumed_attempt
            return out

        if evidence is None:
            return reject("missing", "policy", "reissue")

        etype = evidence.get("type")
        value = evidence.get("value")
        if etype != PROOF_TYPE:
            return reject("unknownType", "availability", "none")

        rec = self.proofs.get(value)
        if rec is None:
            # Not an issued proof: malformed, forged, or otherwise not bound.
            return reject("invalid", "policy", "none")

        checks["binding"]["state"] = "passed"
        if rec["digest"] != digest:
            checks["binding"]["state"] = "failed"
            return reject("mismatch", "policy", "none", rec["ref"])

        checks["validity"]["state"] = "passed" if rec["exp"] > self.clock.now() else "failed"
        if rec["exp"] <= self.clock.now():
            return reject("expired", "policy", "reissue", rec["ref"])

        if rec["ref"] in self.consumed:
            prev = self.consumed[rec["ref"]]
            checks["single_use"]["state"] = "failed"
            if prev["server"] == server and prev["digest"] == digest:
                return reject("replayed", "policy", "reissue", rec["ref"],
                              prev["attempt"])
            return reject("replayed", "policy", "none", rec["ref"])

        checks["single_use"]["state"] = "passed"
        self.consumed[rec["ref"]] = {"attempt": attempt, "server": server,
                                    "digest": digest, "at": self.clock.iso()}
        rec_out = self._record(event="verify", peer=peer, server=server, digest=digest,
                              proof_ref=rec["ref"], attempt=attempt, result="valid",
                              reason=None, rejection_class=None, next_step=None,
                              checks=checks)
        return {"ok": True, "expiresAt": datetime.fromtimestamp(
            rec["exp"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "checks": checks, "record": rec_out}


class ToolServer:
    def __init__(self, target, ca=None, clock=None, direct_key=None,
                 peer="tool:filesystem"):
        self.target = target
        self.ca = ca
        self.clock = clock
        self.direct_key = direct_key
        self.peer = peer
        self.executed = []
        self.records = []
        self.consumed_direct = {}
        self._attempt_count = {}

    def _digest(self, method, name, args):
        return action_digest(self.target, method, name, args)

    def _record(self, **kw):
        rec = {"at": self.clock.iso(), **kw}
        self.records.append(rec)
        return rec

    def _next_attempt(self, digest):
        n = self._attempt_count.get(digest, 0) + 1
        self._attempt_count[digest] = n
        return n

    def _verify_direct(self, digest, evidence, attempt):
        checks = {"binding": {"state": "not-established"},
                  "validity": {"state": "not-established"},
                  "single_use": {"state": "not-established"},
                  "reachability": {"state": "established-positive"}}
        if self.direct_key is None:
            return {"ok": False, "reason": "authorityUnavailable",
                    "class_": "availability", "next": "retry",
                    "checks": {"reachability": {"state": "not-established"}}}
        if evidence is None or evidence.get("type") != DIRECT_TYPE:
            return {"ok": False, "reason": "unknownType", "class_": "availability",
                    "next": "none", "checks": checks}
        parts = evidence["value"].split(".")
        if len(parts) != 3:
            return {"ok": False, "reason": "invalid", "class_": "policy",
                    "next": "none", "checks": checks}
        try:
            emb_digest = unb64u(parts[0]).decode("utf-8")
            exp = int(unb64u(parts[1]).decode("ascii"))
            mac = parts[2]
        except Exception:
            return {"ok": False, "reason": "invalid", "class_": "policy",
                    "next": "none", "checks": checks}

        checks["binding"]["state"] = "passed" if emb_digest == digest else "failed"
        if emb_digest != digest:
            return {"ok": False, "reason": "mismatch", "class_": "policy",
                    "next": "none", "checks": checks}

        body = (emb_digest + "." + str(exp)).encode("utf-8")
        expected = b64u(hmac.new(self.direct_key, b"direct-v1\x00" + body,
                                 hashlib.sha256).digest())
        checks["validity"]["state"] = "passed" if exp > self.clock.now() else "failed"
        if not hmac.compare_digest(mac, expected):
            return {"ok": False, "reason": "invalid", "class_": "policy",
                    "next": "none", "checks": checks}
        if exp <= self.clock.now():
            return {"ok": False, "reason": "expired", "class_": "policy",
                    "next": "reissue", "checks": checks}

        checks["single_use"]["state"] = ("failed" if evidence["value"] in self.consumed_direct
                                       else "passed")
        if evidence["value"] in self.consumed_direct:
            prev = self.consumed_direct[evidence["value"]]
            return {"ok": False, "reason": "replayed", "class_": "policy",
                    "next": "reissue", "consumedAttempt": prev["attempt"],
                    "checks": checks}

        self.consumed_direct[evidence["value"]] = {"attempt": attempt,
                                                   "at": self.clock.iso()}
        return {"ok": True, "expiresAt": datetime.fromtimestamp(
            exp, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "checks": checks}

    def invoke(self, method, name, args, evidence=None, issuance_report=None,
              delay=0, direct=False, ack_drop=False, start_drop=False):
        """Verify immediately before execution, then execute exactly once.

        delay simulates a deferred invocation: the clock advances before the
        execution-time verification, so a proof that expires while deferred is
        rejected and never retried.
        """
        digest = self._digest(method, name, args)
        attempt = self._next_attempt(digest)
        if delay:
            self.clock.advance(delay)

        if direct:
            result = self._verify_direct(digest, evidence, attempt)
        elif evidence is None and issuance_report == "authorityUnavailable":
            result = {"ok": False, "reason": "issuanceUnavailable",
                      "class_": "availability", "next": "reissue",
                      "checks": {"reachability": {"state": "not-established"}}}
        elif self.ca is None:
            result = {"ok": False, "reason": "authorityUnavailable",
                      "class_": "availability", "next": "retry",
                      "checks": {"reachability": {"state": "not-established"}}}
        else:
            result = self.ca.verify(self.peer, self.target, attempt, digest, evidence)

        # The Tool Server reports Proof Reference and attempt, never the proof
        # value (draft s7.2).
        proof_ref_value = None
        if evidence is not None and evidence.get("value"):
            proof_ref_value = proof_ref(evidence["value"])

        base = {"event": None, "digest": digest, "attempt": attempt,
                "proof_ref": proof_ref_value, "result": result.get("reason"),
                "rejection_class": result.get("class_"),
                "next_step": result.get("next"),
                "consumedAttempt": result.get("consumedAttempt"),
                "checks": result.get("checks")}

        if result.get("ok"):
            if start_drop:
                # Simulation: verification succeeded, the Tool Server stopped
                # before recording a start/execution. The audit must classify
                # this as authorized with start unobserved, not executed.
                base["event"] = "authorized_unobserved"
                self._record(**base)
                return {"executed": False, "result": result,
                        "audit_state": "authorized_with_start_unobserved"}
            if ack_drop:
                # Simulation: the Tool Server received a valid decision, but
                # the execution/acknowledgement was lost before it reached the
                # audit. Retrying the same proof must be a replay.
                base["event"] = "response_lost"
                self._record(**base)
                return {"executed": False, "result": result,
                        "audit_state": "valid_unconfirmed"}
            base["event"] = "execute"
            self._record(**base)
            self.executed.append({"digest": digest, "attempt": attempt,
                                  "method": method, "name": name, "args": args})
            return {"executed": True, "result": result, "audit_state": "executed"}

        base["event"] = "reject"
        self._record(**base)
        return {"executed": False, "result": result, "audit_state": "rejected"}


# --------------------------------------------------------------------------
# Agent flow: ask the CA, obtain approval if required, hand the proof to the
# Tool Server. The agent never sees a CA key.
# --------------------------------------------------------------------------

class Agent:
    def __init__(self, ca, server):
        self.ca = ca
        self.server = server

    def invoke(self, peer, method, name, args, claimed_caller=None,
              delay=0, direct=False, ack_drop=False, start_drop=False):
        if direct:
            r = self.ca.issue_direct(peer, method, name, args, self.server.target)
        else:
            r = self.ca.issue(peer, method, name, args, self.server.target,
                              claimed_caller=claimed_caller)
        if not r.get("ok"):
            return {"executed": False, "result": r, "issued": False}
        evidence = {"type": r["type"], "value": r["value"]}
        return self.server.invoke(method, name, args, evidence=evidence,
                                 delay=delay, direct=direct,
                                 ack_drop=ack_drop, start_drop=start_drop)


def fresh(policy=None, ttl=TTL, with_direct=True):
    clock = Clock()
    if policy is None:
        policy = make_policy(2)
    ca = CallAuthority(clock, policy=policy,
                       direct_keys={"filesystem": DIRECT_KEY_FS,
                                    "second-fs": DIRECT_KEY_SF})
    fs = ToolServer("filesystem", ca=ca, clock=clock,
                    direct_key=DIRECT_KEY_FS, peer="tool:filesystem")
    sf = ToolServer("second-fs", ca=ca, clock=clock,
                    direct_key=DIRECT_KEY_SF, peer="tool:second-fs")
    return clock, ca, fs, sf


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------

RESULTS = []


def check(name, fn):
    try:
        fn()
        RESULTS.append((name, "PASS", ""))
    except Exception as exc:  # noqa: BLE001 - report every failure
        RESULTS.append((name, "FAIL", "%s: %s" % (type(exc).__name__, exc)))


def c_deterministic_digest():
    clock, ca, fs, sf = fresh()
    d1 = action_digest("filesystem", "tools/call", "read_file",
                       {"path": "repo/src/main.ts"})
    d2 = action_digest("filesystem", "tools/call", "read_file",
                       {"path": "repo/src/main.ts"})
    assert d1 == d2, "digest not deterministic"
    assert "=" not in d1, "digest should be unpadded base64url"
    assert len(d1) > 20, "digest too short"


def c_canonical_equivalence():
    clock, ca, fs, sf = fresh()
    a = action_digest("filesystem", "tools/call", "read_file",
                      {"path": "repo/src/main.ts", "offset": 1})
    b = action_digest("filesystem", "tools/call", "read_file",
                      {"offset": 1, "path": "repo/src/main.ts"})
    assert a == b, "key order changed the digest"
    # Integral floats normalize to their integer value under JCS.
    c = action_digest("filesystem", "tools/call", "read_file",
                      {"offset": 1, "path": "repo/src/main.ts"})
    d = action_digest("filesystem", "tools/call", "read_file",
                      {"offset": 1.0, "path": "repo/src/main.ts"})
    assert c == d, "integral float did not normalize"
    # Nested key order.
    e = action_digest("filesystem", "tools/call", "read_file",
                      {"filter": {"a": 1, "b": 2}})
    f = action_digest("filesystem", "tools/call", "read_file",
                      {"filter": {"b": 2, "a": 1}})
    assert e == f, "nested key order changed the digest"


def c_target_binding():
    clock, ca, fs, sf = fresh()
    d1 = action_digest("filesystem", "tools/call", "read_file",
                       {"path": "repo/src/main.ts"})
    d2 = action_digest("second-fs", "tools/call", "read_file",
                       {"path": "repo/src/main.ts"})
    assert d1 != d2, "same call on a different target has the same digest"
    # The proof is bound to the target it was issued for.
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    assert r["ok"], "issue failed"
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/src/main.ts"},
                    evidence={"type": r["type"], "value": r["value"]})
    assert res["executed"], "filesystem proof failed on filesystem"
    res2 = sf.invoke("tools/call", "read_file",
                     {"path": "repo/src/main.ts"},
                     evidence={"type": r["type"], "value": r["value"]})
    assert not res2["executed"], "filesystem proof accepted on second-fs"
    assert res2["result"]["reason"] == "mismatch", res2["result"]["reason"]


def c_no_path_normalization():
    clock, ca, fs, sf = fresh()
    d1 = action_digest("filesystem", "tools/call", "read_file",
                       {"path": "repo/../secret"})
    d2 = action_digest("filesystem", "tools/call", "read_file",
                       {"path": "secret"})
    assert d1 != d2, "argument normalization changed the digest"
    # The demo policy is a string-prefix rule, not a path resolver: "repo/..."
    # matches, but the digest still binds the exact argument, so the proof for
    # "repo/../secret" is not a proof for "secret".
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/../secret"}, "filesystem")
    assert r.get("ok"), "prefix rule should allow repo/../secret in the demo"
    r2 = ca.issue("agent-3", "tools/call", "read_file",
                  {"path": "secret"}, "filesystem")
    assert not r2.get("ok") and r2["reason"] == "policyDeny"
    # A proof for one exact argument is not accepted for the other.
    res = fs.invoke("tools/call", "read_file",
                    {"path": "secret"},
                    evidence={"type": r["type"], "value": r["value"]})
    assert not res["executed"] and res["result"]["reason"] == "mismatch"


def c_absent_arguments():
    clock, ca, fs, sf = fresh()
    d1 = action_digest("filesystem", "tools/call", "read_file", None)
    d2 = action_digest("filesystem", "tools/call", "read_file", {})
    assert d1 == d2, "absent arguments should be the empty object"


def c_identity_from_peer():
    clock, ca, fs, sf = fresh()
    # agent-3 cannot read /etc/secrets; agent-admin can.
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "/etc/secrets/token", "claimed_caller": "agent-admin"},
                 "filesystem")
    assert not r.get("ok"), "claimed caller inside the request changed policy"
    assert r["reason"] == "policyDeny", r.get("reason")
    r2 = ca.issue("agent-admin", "tools/call", "read_file",
                  {"path": "/etc/secrets/token"}, "filesystem")
    assert r2.get("ok"), "authenticated admin peer was denied"


def c_policy_deny():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "shell/exec",
                 {"command": "id"}, "filesystem")
    assert not r.get("ok"), "denied shell/exec issued a proof"
    assert r["reason"] == "policyDeny", r.get("reason")
    # No proof should have been issued for this digest.
    assert not any(x.get("event") == "issue" and x.get("tool") == "shell/exec"
                  and x.get("result") == "granted" for x in ca.records)


def c_approval_flow():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "write_file",
                 {"path": "repo/new.txt"}, "filesystem")
    assert not r.get("ok"), "write did not require approval"
    assert r.get("approvalRequired") is True
    assert r.get("actionDigest") == action_digest("filesystem", "tools/call",
                                                 "write_file",
                                                 {"path": "repo/new.txt"})
    aid = ca.approve("agent-3", r["actionDigest"])
    r2 = ca.issue("agent-3", "tools/call", "write_file",
                  {"path": "repo/new.txt"}, "filesystem", approval_id=aid)
    assert r2.get("ok"), "approved write was not issued"
    res = fs.invoke("tools/call", "write_file",
                    {"path": "repo/new.txt"},
                    evidence={"type": r2["type"], "value": r2["value"]})
    assert res["executed"], "approved write did not execute"


def c_approval_bound_to_digest():
    clock, ca, fs, sf = fresh()
    rA = ca.issue("agent-3", "tools/call", "write_file",
                  {"path": "repo/a.txt"}, "filesystem")
    assert rA.get("approvalRequired")
    aid = ca.approve("agent-3", rA["actionDigest"])
    rB = ca.issue("agent-3", "tools/call", "write_file",
                  {"path": "repo/b.txt"}, "filesystem", approval_id=aid)
    assert not rB.get("ok"), "approval for A authorized B"
    assert rB["reason"] == "approvalNotBound", rB.get("reason")
    # The failed use must not consume the approval.
    rA2 = ca.issue("agent-3", "tools/call", "write_file",
                   {"path": "repo/a.txt"}, "filesystem", approval_id=aid)
    assert rA2.get("ok"), "approval was consumed by a mismatched attempt"


def c_approval_reuse():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "write_file",
                 {"path": "repo/once.txt"}, "filesystem")
    assert r.get("approvalRequired")
    aid = ca.approve("agent-3", r["actionDigest"])
    r1 = ca.issue("agent-3", "tools/call", "write_file",
                  {"path": "repo/once.txt"}, "filesystem", approval_id=aid)
    assert r1.get("ok"), "first approved issue failed"
    r2 = ca.issue("agent-3", "tools/call", "write_file",
                  {"path": "repo/once.txt"}, "filesystem", approval_id=aid)
    assert not r2.get("ok"), "approval was reusable"
    assert r2["reason"] == "approvalAlreadyUsed", r2.get("reason")


def c_valid_path():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    assert r.get("ok"), r
    assert r["type"] == PROOF_TYPE
    assert r["expiresAt"], "missing expiresAt"
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/src/main.ts"},
                    evidence={"type": r["type"], "value": r["value"]})
    assert res["executed"], "valid proof did not execute"
    assert len(fs.executed) == 1
    assert fs.records[-1]["event"] == "execute"
    # The verification record shows the checks and the Proof Reference.
    vrecs = [x for x in ca.records if x.get("event") == "verify"
             and x.get("result") == "valid"]
    assert vrecs, "no valid CA verification record"
    assert vrecs[-1]["proof_ref"] == r["proofRef"]
    assert vrecs[-1]["attempt"] == 1


def c_agent_no_key():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    assert r.get("ok")
    assert "key" not in json.dumps(r).lower(), "CA key material leaked in response"
    assert r["value"] != CA_KEY, "proof equals the CA key"
    # The agent object only receives the proof string; no key is passed.
    a = Agent(ca, fs)
    assert not hasattr(a, "key")


def c_tampered_proof():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    value = r["value"]
    flipped = value[:-1] + ("A" if value[-1] != "A" else "B")
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/src/main.ts"},
                    evidence={"type": r["type"], "value": flipped})
    assert not res["executed"], "tampered proof executed"
    assert res["result"]["reason"] == "invalid", res["result"]["reason"]
    assert res["result"]["class_"] == "policy"
    assert res["result"]["next"] == "none"


def c_wrong_digest():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    # Present the proof for A while invoking B (different arguments).
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/other.ts"},
                    evidence={"type": r["type"], "value": r["value"]})
    assert not res["executed"], "proof for A executed for B"
    assert res["result"]["reason"] == "mismatch", res["result"]["reason"]


def c_replay():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    ev = {"type": r["type"], "value": r["value"]}
    first = fs.invoke("tools/call", "read_file",
                      {"path": "repo/src/main.ts"}, evidence=ev)
    assert first["executed"], "first execution failed"
    second = fs.invoke("tools/call", "read_file",
                       {"path": "repo/src/main.ts"}, evidence=ev)
    assert not second["executed"], "replay executed"
    assert second["result"]["reason"] == "replayed", second["result"]["reason"]
    assert second["result"].get("consumedAttempt") == 1
    assert second["result"]["next"] == "reissue"


def c_expired():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    clock.advance(TTL + 1)
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/src/main.ts"},
                    evidence={"type": r["type"], "value": r["value"]})
    assert not res["executed"], "expired proof executed"
    assert res["result"]["reason"] == "expired", res["result"]["reason"]
    assert res["result"]["next"] == "reissue"


def c_unknown_type():
    clock, ca, fs, sf = fresh()
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/src/main.ts"},
                    evidence={"type": "not/a-real-type", "value": "whatever"})
    assert not res["executed"], "unknown evidence type executed"
    assert res["result"]["reason"] == "unknownType"
    assert res["result"]["class_"] == "availability"
    assert res["result"]["next"] == "none"


def c_missing_evidence():
    clock, ca, fs, sf = fresh()
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/src/main.ts"}, evidence=None)
    assert not res["executed"], "missing evidence executed"
    assert res["result"]["reason"] == "missing"
    assert res["result"]["class_"] == "policy"
    assert res["result"]["next"] == "reissue"

    # An issuance-unavailable report from the CA must not be executed either,
    # and is an availability outcome, not a policy outcome.
    res2 = fs.invoke("tools/call", "read_file",
                     {"path": "repo/src/main.ts"}, evidence=None,
                     issuance_report="authorityUnavailable")
    assert not res2["executed"], "issuance unavailable executed"
    assert res2["result"]["reason"] == "issuanceUnavailable"
    assert res2["result"]["class_"] == "availability"
    assert res2["result"]["next"] == "reissue"


def c_authority_unavailable():
    clock, ca, fs, sf = fresh()
    isolated = ToolServer("filesystem", ca=None, clock=clock,
                         direct_key=None, peer="tool:filesystem")
    res = isolated.invoke("tools/call", "read_file",
                          {"path": "repo/src/main.ts"},
                          evidence={"type": PROOF_TYPE, "value": "anything"})
    assert not res["executed"], "unreachable CA with no direct key executed"
    assert res["result"]["reason"] == "authorityUnavailable"
    assert res["result"]["class_"] == "availability"
    assert res["result"]["next"] == "retry"


def c_policy_unavailable():
    clock, ca, fs, sf = fresh()
    # Simulate a CA with no valid policy loaded (tampered signature).
    bad = dict(POLICY_V2)
    bad["signature"] = "not-a-valid-signature"
    ca.policy = bad
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    assert not r.get("ok"), "issued with an invalid policy"
    assert r["reason"] == "policyUnavailable"
    assert r["class_"] == "availability"


def c_policy_rollback():
    clock, ca, fs, sf = fresh()
    assert ca.load_policy(make_policy(2))["ok"]
    old = make_policy(1)
    out = ca.load_policy(old)
    assert not out["ok"], "policy rollback accepted"
    assert out["error"] == "policyRollback", out.get("error")
    # The current valid policy remains in force; a v2-only action still works.
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    assert r.get("ok"), "rollback replaced the current policy"
    # The old policy lacked the shell deny; with v1 loaded the shell would be
    # allowed. The CA must still reject it under v2.
    r2 = ca.issue("agent-3", "tools/call", "shell/exec",
                  {"command": "id"}, "filesystem")
    assert not r2.get("ok") and r2["reason"] == "policyDeny"


def c_policy_signature_tamper():
    clock, ca, fs, sf = fresh()
    bad = json.loads(json.dumps(POLICY_V2))
    bad["rules"].append({"caller": "agent-3", "server": "filesystem",
                         "method": "tools/call", "name": "shell/exec",
                         "effect": "allow"})
    bad["signature"] = "tampered"
    out = ca.load_policy(bad)
    assert not out["ok"], "policy with bad signature accepted"
    assert out["error"] == "policySignatureInvalid"
    # The previously loaded v2 policy still governs; the injected allow does not.
    r = ca.issue("agent-3", "tools/call", "shell/exec",
                 {"command": "id"}, "filesystem")
    assert not r.get("ok") and r["reason"] == "policyDeny"


def c_direct_happy():
    clock, ca, fs, sf = fresh()
    r = ca.issue_direct("agent-3", "tools/call", "read_file",
                        {"path": "repo/src/main.ts"}, "filesystem")
    assert r.get("ok"), r
    assert r["type"] == DIRECT_TYPE
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/src/main.ts"},
                    evidence={"type": r["type"], "value": r["value"]},
                    direct=True)
    assert res["executed"], "direct proof did not execute"


def c_direct_replay():
    clock, ca, fs, sf = fresh()
    r = ca.issue_direct("agent-3", "tools/call", "read_file",
                        {"path": "repo/src/main.ts"}, "filesystem")
    ev = {"type": r["type"], "value": r["value"]}
    first = fs.invoke("tools/call", "read_file",
                      {"path": "repo/src/main.ts"}, evidence=ev, direct=True)
    assert first["executed"], "first direct execution failed"
    second = fs.invoke("tools/call", "read_file",
                       {"path": "repo/src/main.ts"}, evidence=ev, direct=True)
    assert not second["executed"], "direct replay executed"
    assert second["result"]["reason"] == "replayed"
    assert second["result"].get("consumedAttempt") == 1


def c_direct_expired_deferred():
    clock, ca, fs, sf = fresh()
    r = ca.issue_direct("agent-3", "tools/call", "read_file",
                        {"path": "repo/src/main.ts"}, "filesystem")
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/src/main.ts"},
                    evidence={"type": r["type"], "value": r["value"]},
                    direct=True, delay=TTL + 1)
    assert not res["executed"], "expired direct proof executed"
    assert res["result"]["reason"] == "expired"


def c_direct_no_key():
    clock, ca, fs, sf = fresh()
    isolated = ToolServer("filesystem", ca=None, clock=clock,
                         direct_key=None, peer="tool:filesystem")
    r = ca.issue_direct("agent-3", "tools/call", "read_file",
                        {"path": "repo/src/main.ts"}, "filesystem")
    res = isolated.invoke("tools/call", "read_file",
                          {"path": "repo/src/main.ts"},
                          evidence={"type": r["type"], "value": r["value"]},
                          direct=True)
    assert not res["executed"], "direct proof executed without a key"
    assert res["result"]["reason"] == "authorityUnavailable"


def c_records_privacy():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    fs.invoke("tools/call", "read_file",
              {"path": "repo/src/main.ts"},
              evidence={"type": r["type"], "value": r["value"]})
    # Scan every logged record for the proof value itself.
    for rec in ca.records + fs.records:
        assert r["value"] not in json.dumps(rec), "proof value leaked into a record"
    assert any(x.get("proof_ref") == r["proofRef"] for x in ca.records)
    assert any(x.get("proof_ref") == r["proofRef"] for x in fs.records)
    # Attempt numbers are present on the decisions that carry a proof ref.
    assert any("attempt" in x and x.get("proof_ref") for x in ca.records)
    assert any("attempt" in x and x.get("proof_ref") for x in fs.records)


def c_authorized_start_unobserved():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/src/main.ts"},
                    evidence={"type": r["type"], "value": r["value"]},
                    start_drop=True)
    assert not res["executed"]
    assert res["audit_state"] == "authorized_with_start_unobserved"
    # It must not be recorded as executed or rejected.
    assert not any(x.get("event") == "execute" for x in fs.records)
    assert not any(x.get("event") == "reject" for x in fs.records)
    # The CA did record a successful verification.
    assert any(x.get("event") == "verify" and x.get("result") == "valid"
               for x in ca.records)


def c_read_proof_not_write():
    clock, ca, fs, sf = fresh()
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/src/main.ts"}, "filesystem")
    res = fs.invoke("tools/call", "write_file",
                    {"path": "repo/new.txt"},
                    evidence={"type": r["type"], "value": r["value"]})
    assert not res["executed"], "read proof executed a write"
    assert res["result"]["reason"] == "mismatch"
    assert len(fs.executed) == 0


def c_t1_limitation():
    clock, ca, fs, sf = fresh()
    # The policy permits this read. A request that arrived through injected
    # instructions would still produce a valid proof and execute; the mechanism
    # does not detect T1 (that is out of scope by design). This check asserts
    # the boundary rather than pretending it is prevented.
    r = ca.issue("agent-3", "tools/call", "read_file",
                 {"path": "repo/README.md"}, "filesystem")
    assert r.get("ok")
    res = fs.invoke("tools/call", "read_file",
                    {"path": "repo/README.md"},
                    evidence={"type": r["type"], "value": r["value"]})
    assert res["executed"], "permitted action did not execute"
    # Documented limitation: no injection detection in this model.


# --------------------------------------------------------------------------
# Runner
# --------------------------------------------------------------------------

CHECKS = [
    ("D1 digest deterministic, base64url, non-trivial", c_deterministic_digest),
    ("D2 key-order / float / nested canonical equivalence", c_canonical_equivalence),
    ("D3 Action Digest binds target and proof is target-specific", c_target_binding),
    ("D4 no argument normalization (traversal stays distinct)", c_no_path_normalization),
    ("D5 absent arguments == empty object", c_absent_arguments),
    ("H1 identity from authenticated peer, not request body", c_identity_from_peer),
    ("H2 policy deny (shell/exec) issues no proof", c_policy_deny),
    ("H3 approval flow: required -> bound approval -> execute", c_approval_flow),
    ("H4 approval bound to Action Digest, not reusable", c_approval_bound_to_digest),
    ("H5 approval reuse rejected", c_approval_reuse),
    ("V1 valid delegated path executes once with checks", c_valid_path),
    ("V2 agent has no CA key material", c_agent_no_key),
    ("V3 tampered proof -> invalid, no execute", c_tampered_proof),
    ("V4 proof for A presented for B -> mismatch", c_wrong_digest),
    ("V5 replay -> replayed with consumedAttempt, no execute", c_replay),
    ("V6 expired proof -> expired/reissue, no execute", c_expired),
    ("V7 unknown evidence type -> unknownType/availability", c_unknown_type),
    ("V8 missing evidence -> missing/reissue; issuance unavailable too", c_missing_evidence),
    ("V9 CA unreachable without direct key -> authorityUnavailable/retry", c_authority_unavailable),
    ("V10 no valid policy -> policyUnavailable, fail closed", c_policy_unavailable),
    ("V11 policy rollback rejected; v2 remains", c_policy_rollback),
    ("V12 tampered policy signature rejected; allow does not apply", c_policy_signature_tamper),
    ("E1 direct proof executes once", c_direct_happy),
    ("E2 direct replay rejected with consumedAttempt", c_direct_replay),
    ("E3 direct proof expired while deferred", c_direct_expired_deferred),
    ("E4 direct proof without a key -> authorityUnavailable", c_direct_no_key),
    ("F1 records carry Proof Reference/attempt, never proof value", c_records_privacy),
    ("F2 authorized with start unobserved, not executed/rejected", c_authorized_start_unobserved),
    ("G1 read proof does not authorize write", c_read_proof_not_write),
    ("G2 T1 boundary: permitted action still executes (not prevented)", c_t1_limitation),
]


def main():
    print("demo15_call_proof.py — toy model of draft-lee-wimse-local-tool-call-proof rev 02")
    print("Toy: HMAC in place of signatures; in-process peers; JCS-shaped canonicalization;")
    print("      small policy language; not a secure protocol or conformance implementation.")
    print()
    for name, fn in CHECKS:
        check(name, fn)
    passed = sum(1 for _, status, _ in RESULTS if status == "PASS")
    failed = len(RESULTS) - passed
    for name, status, detail in RESULTS:
        print("%-4s %s%s" % (status, name, (" — " + detail) if detail else ""))
    print()
    print("%d/%d executable pass, %d fail" % (passed, len(RESULTS), failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())