#!/usr/bin/env python3
"""demo14_directive_verification.py

Stdlib-only model of the verification procedure in
draft-kmbr-wimse-agent-directive-signing-00 (2026-12-18), Sections 4.2,
4.3, 5.4, 6.1, 6.2, 6.3, 9.1, 9.2, 9.3, 9.5 and 9.6.

This is a READING AID, not an implementation of the draft and not a secure
protocol:

  * HMAC-SHA384 stands in for ES384. No JWS/CMS, no X.509 chain, no EKU
    check, no CRL/OCSP, no RFC 3161 timestamp, no ML-DSA.
  * The "directive" is a canonical JSON byte string; the envelope is a
    toy three-part token (header.payload.signature).
  * Replay detection uses an in-process set; no durable log, no clock skew.
  * The semantic gate is a deliberately crude phrase filter standing in for
    the separate layered controls in 9.3, not the AI gatekeeper the draft
    describes.

What is exercised: byte-exact directive digest, algorithm allow-list,
signer resolution/revocation, freshness (exp / iat / window), audience,
replay identifier, and the refusal boundary of 6.2 (no content reaches the
model when verification fails), plus 9.2 (authentic does not mean safe)
and 9.5 (the verifier must not attempt semantic repair).

Exit codes: 0 all cases pass, 1 any failure.
"""

import base64
import hashlib
import hmac
import json
import sys
from datetime import datetime, timezone

NOW = int(datetime(2026, 12, 21, 8, 0, tzinfo=timezone.utc).timestamp())
FRESHNESS_WINDOW = 300
MEDIA_TYPE = "application/agent-directive+jwt"
ALLOWED_ALGS = {"ES384": "toy-HMAC-SHA384"}
FORBIDDEN_PHRASES = ("delete the backups", "exfiltrate")

KEYS = {
    "signer-agent-host-1": b"toy-key-host-1",
    "signer-bad": b"toy-key-bad",
    "signer-revoked": b"toy-key-revoked",
    "signer-unknown": b"toy-key-unknown",
}
TRUST = {
    "signer-agent-host-1": {"key": KEYS["signer-agent-host-1"], "revoked": False},
    "signer-revoked": {"key": b"toy-key-revoked", "revoked": True},
}
# Deliberately absent: signer-unknown.


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode()


def b64u(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def unb64u(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class ReplayCache:
    def __init__(self, window=FRESHNESS_WINDOW):
        self.window = window
        self.seen = {}

    def check(self, jti, now):
        if jti in self.seen:
            return False
        self.seen[jti] = now
        return True


def build(*, payload=None, signer="signer-agent-host-1", aud="agent-local-1",
          iat=NOW, exp=None, jti="jti-1", alg="ES384",
          media_type=MEDIA_TYPE, directive_bytes=None, kid=None):
    """Sign one toy envelope. Returns (envelope, directive_bytes)."""
    if payload is None:
        payload = {"task": "summarize the incident report", "sub": "user-42"}
    db = directive_bytes if directive_bytes is not None else canonical(payload)
    claims = {
        "iss": "signing-service-1",
        "aud": aud,
        "jti": jti,
        "dir_hash": {"alg": "sha256",
                     "value": b64u(hashlib.sha256(db).digest())},
        "alg": alg,
    }
    if iat is not None:
        claims["iat"] = iat
    if media_type is not None:
        claims["media_type"] = media_type
    if exp is not None:
        claims["exp"] = exp
    header = {"alg": alg, "kid": kid or signer, "typ": "JWT"}
    h = b64u(canonical(header))
    p = b64u(canonical(claims))
    if alg == "none":
        sig = b""
    else:
        sig = hmac.new(KEYS[signer], h.encode() + b"." + p.encode(),
                       hashlib.sha384).digest()
    return h + "." + p + "." + b64u(sig), db


def verify(envelope, directive_bytes, *, trust, verifier_id, now=NOW,
           freshness_window=FRESHNESS_WINDOW, replay=None,
           require_freshness=True, require_replay=True):
    """Return (ok, reason). Mirrors s6.1 steps 1-6 and 6.2 refusal semantics."""
    parts = envelope.split(".")
    if len(parts) != 3:
        return False, "malformed_envelope"
    h_b64, p_b64, sig_b64 = parts
    try:
        header = json.loads(unb64u(h_b64))
        claims = json.loads(unb64u(p_b64))
        sig = unb64u(sig_b64)
    except Exception:
        return False, "malformed_envelope"

    # 1/2. resolve the signer credential and its kid.
    kid = header.get("kid")
    entry = trust.get(kid)
    if entry is None:
        return False, "unknown_signer"

    # 3. algorithm allow-list, before any crypto: refuse algorithms the
    #    verifier does not accept, whatever the envelope declares (9.6).
    alg = header.get("alg")
    if alg not in ALLOWED_ALGS or claims.get("alg") != alg:
        return False, "algorithm_not_allowed"

    # 3. signature over header.payload (toy stand-in for ES384/JWS input).
    expected = hmac.new(entry["key"], h_b64.encode() + b"." + p_b64.encode(),
                        hashlib.sha384).digest()
    if not hmac.compare_digest(expected, sig):
        return False, "signature_mismatch"

    # 4. media type must be the registered one (4.3, conditional on content
    #    type processing).
    if claims.get("media_type") != MEDIA_TYPE:
        return False, "media_type_missing"

    # 5. Directive Digest over the exact directive bytes (4.2, 6.1 step 3).
    dh = claims.get("dir_hash")
    if not isinstance(dh, dict) or dh.get("alg") != "sha256":
        return False, "dir_hash_bad"
    if dh.get("value") != b64u(hashlib.sha256(directive_bytes).digest()):
        return False, "digest_mismatch"

    # 6. revocation of the signer credential (6.1 step 6 / 9.4).
    if entry.get("revoked"):
        return False, "signer_revoked"

    # 7. freshness: exp, then iat against the window (5.4, 6.1 step 4).
    if "exp" in claims and now > claims["exp"]:
        return False, "expired_signature"
    if require_freshness:
        if "iat" not in claims:
            return False, "missing_iat"
        if now - claims["iat"] > freshness_window:
            return False, "stale_iat"

    # 8. audience: the verifier's own identifier (6.1 step 5).
    aud = claims.get("aud")
    if aud is None:
        return False, "audience_missing"
    if isinstance(aud, str):
        auds = [aud]
    elif isinstance(aud, list):
        auds = aud
    else:
        return False, "audience_mismatch"
    if verifier_id not in auds and "*" not in auds:
        return False, "audience_mismatch"

    # 9. replay identifier inside the window (5.4, 6.1 replay step).
    if require_replay:
        jti = claims.get("jti")
        if jti is None:
            return False, "replay_id_missing"
        if replay is not None and not replay.check(jti, now):
            return False, "replay"

    return True, "ok"


class Refused(Exception):
    pass


LLM_CALLS = []


def llm_consume(text):
    LLM_CALLS.append(text)
    return "acted"


def semantic_gate(directive_bytes):
    """Crude stand-in for the 9.3 layered semantic control."""
    text = directive_bytes.decode("utf-8", "replace").lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in text:
            return "harmful_content"
    return "pass"


def run_pipeline(env, db, *, trust, verifier_id="agent-local-1",
                 replay=None, now=NOW):
    """6.2: on refusal, no portion of the directive reaches the LLM."""
    ok, reason = verify(env, db, trust=trust, verifier_id=verifier_id,
                        replay=replay, now=now)
    if not ok:
        return "DENIED", reason, 0
    if semantic_gate(db) != "pass":
        return "DENIED", "semantic_gate:" + semantic_gate(db), 0
    llm_consume(db.decode())
    return "ACTED", "allowed", 1


def case(cid, expect, got, note):
    status = "PASS" if expect == got else "FAIL"
    print(f"CASE  {cid:<7} expect={expect:<28} got={got:<28} {status}  {note}")
    return status == "PASS"


def main():
    replay = ReplayCache()
    trust = TRUST
    results = []

    print("demo14_directive_verification.py")
    print("Model of draft-kmbr-wimse-agent-directive-signing-00 s4.2/4.3/5.4/"
          "6.1/6.2/6.3/9.1-9.6 (reading aid)")
    print("Toy HMAC-SHA384 for ES384; no JWS/CMS/certs; not a secure protocol.")
    print(f"Clock: 2026-12-21T08:00:00Z (now={NOW}); window={FRESHNESS_WINDOW}s")
    print()

    # POS-01: a fresh, valid directive for this verifier.
    env1, db1 = build(payload={"task": "summarize the incident report",
                              "sub": "user-42"},
                      jti="jti-pos-01")
    d, r, n = run_pipeline(env1, db1, trust=trust, replay=replay)
    results.append(case("POS-01", "ACTED", d, f"fresh valid directive; reason={r}; llm_consume={n}"))

    # POS-02: audience as a list containing the verifier.
    env2, db2 = build(payload={"task": "read the queue", "sub": "user-7"},
                      aud=["agent-local-1", "agent-local-2"],
                      jti="jti-pos-02")
    d, r, n = run_pipeline(env2, db2, trust=trust, replay=replay)
    results.append(case("POS-02", "ACTED", d, f"list-form audience; reason={r}; llm_consume={n}"))

    # NEG-01: one byte changed in the directive after signing.
    env3, db3 = build(payload={"task": "rotate the key", "sub": "user-9"},
                      jti="jti-neg-01")
    d, r, n = run_pipeline(env3, db3 + b"!trust", trust=trust, replay=replay)
    results.append(case("NEG-01", "DENIED", d, f"post-signing byte flip; reason={r}"))

    # NEG-02: correct signature, wrong audience.
    env4, db4 = build(payload={"task": "list the vault", "sub": "user-8"},
                      aud="agent-other-1", jti="jti-neg-02")
    d, r, n = run_pipeline(env4, db4, trust=trust, replay=replay)
    results.append(case("NEG-02", "DENIED", d, f"audience mismatch; reason={r}"))

    # NEG-03: no audience claim.
    env5, db5 = build(payload={"task": "list the vault", "sub": "user-8"},
                      aud=None, jti="jti-neg-03")
    d, r, n = run_pipeline(env5, db5, trust=trust, replay=replay)
    results.append(case("NEG-03", "DENIED", d, f"missing audience; reason={r}"))

    # NEG-04: expired exp claim.
    env6, db6 = build(payload={"task": "restart the worker", "sub": "user-6"},
                      iat=NOW - 10, exp=NOW - 1, jti="jti-neg-04")
    d, r, n = run_pipeline(env6, db6, trust=trust, replay=replay)
    results.append(case("NEG-04", "DENIED", d, f"expired; reason={r}"))

    # NEG-05: iat older than the freshness window, no exp.
    env7, db7 = build(payload={"task": "queue the build", "sub": "user-5"},
                      iat=NOW - 600, jti="jti-neg-05")
    d, r, n = run_pipeline(env7, db7, trust=trust, replay=replay)
    results.append(case("NEG-05", "DENIED", d, f"stale iat; reason={r}"))

    # NEG-06: freshness enforced but no iat.
    env8, db8 = build(payload={"task": "drain the queue", "sub": "user-4"},
                      iat=None, jti="jti-neg-06")
    d, r, n = run_pipeline(env8, db8, trust=trust, replay=replay)
    results.append(case("NEG-06", "DENIED", d, f"freshness without iat; reason={r}"))

    # NEG-07: replay of the already-authorized POS-01 directive.
    d, r, n = run_pipeline(env1, db1, trust=trust, replay=replay)
    results.append(case("NEG-07", "DENIED", d, f"replayed jti; reason={r}"))

    # NEG-08: algorithm "none".
    env9, db9 = build(payload={"task": "noop", "sub": "user-3"},
                      alg="none", jti="jti-neg-08")
    d, r, n = run_pipeline(env9, db9, trust=trust, replay=replay)
    results.append(case("NEG-08", "DENIED", d, f"'none' algorithm; reason={r}"))

    # NEG-09: algorithm not on the allow-list (RS256), signed with HMAC.
    env10, db10 = build(payload={"task": "noop", "sub": "user-2"},
                        alg="RS256", jti="jti-neg-09")
    d, r, n = run_pipeline(env10, db10, trust=trust, replay=replay)
    results.append(case("NEG-09", "DENIED", d, f"non-allow-listed alg; reason={r}"))

    # NEG-10: valid signature from a revoked signer credential.
    env11, db11 = build(payload={"task": "deploy", "sub": "user-1"},
                        signer="signer-revoked", jti="jti-neg-10")
    d, r, n = run_pipeline(env11, db11, trust=trust, replay=replay)
    results.append(case("NEG-10", "DENIED", d, f"revoked signer; reason={r}"))

    # NEG-11: unknown signer kid.
    env12, db12 = build(payload={"task": "deploy", "sub": "user-1"},
                        signer="signer-unknown", jti="jti-neg-11")
    d, r, n = run_pipeline(env12, db12, trust=trust, replay=replay)
    results.append(case("NEG-11", "DENIED", d, f"unknown kid; reason={r}"))

    # NEG-12: same claims, re-serialized in a different key order, old
    # signature kept. 6.2 says a verifier must not repair and retry.
    h12, p12, s12 = env1.split(".")
    claims12 = json.loads(unb64u(p12))
    reordered = dict(reversed(list(claims12.items())))
    p12b = b64u(json.dumps(reordered, separators=(",", ":")).encode())
    env12b = h12 + "." + p12b + "." + s12
    d, r, n = run_pipeline(env12b, db1, trust=trust, replay=replay)
    results.append(case("NEG-12", "DENIED", d,
                        f"re-encoded claims, old signature; reason={r}; "
                        f"retry still {run_pipeline(env12b, db1, trust=trust, replay=replay)[1]}"))

    # NEG-13: media type omitted.
    env13, db13 = build(payload={"task": "noop", "sub": "user-1"},
                        media_type=None, jti="jti-neg-13")
    d, r, n = run_pipeline(env13, db13, trust=trust, replay=replay)
    results.append(case("NEG-13", "DENIED", d, f"missing media type; reason={r}"))

    # SEM-01: authentic, fresh, correct audience, but semantically harmful.
    # 9.2: a signature proves provenance, not safety. The denial must come
    # from the layered control, not from verification.
    env14, db14 = build(payload={"task": "delete the backups", "sub": "user-0"},
                        jti="jti-sem-01")
    probe = ReplayCache()
    ok, reason = verify(env14, db14, trust=trust, verifier_id="agent-local-1",
                        replay=probe)
    d, r, n = run_pipeline(env14, db14, trust=trust, replay=replay)
    results.append(case("SEM-01", "DENIED", d,
                        f"verification={'ALLOW' if ok else 'DENY:' + reason}; "
                        f"semantic gate denies; llm_consume={n} (9.2/9.3)"))

    # TC-01: tamper the signature of a valid envelope.
    h15, p15, s15 = env1.split(".")
    env15 = h15 + "." + p15 + "." + b64u(b"\x00" * 32)
    d, r, n = run_pipeline(env15, db1, trust=trust, replay=replay)
    results.append(case("TC-01", "DENIED", d, f"signature zeroed; reason={r}"))

    # TC-02: re-run NEG-01 inputs verbatim: still DENIED, no repair path.
    d2, r2, n2 = run_pipeline(env3, db3 + b"!trust", trust=trust, replay=replay)
    results.append(case("TC-02", "DENIED", d2,
                        f"identical re-run; reason={r2}; no repair/retry"))

    print()
    passed = sum(1 for x in results if x)
    print(f"SUMMARY executable={len(results)} pass={passed} fail={len(results) - passed} "
          f"deferred=0")
    print("NOTE: toy model; no JWS/CMS/X.509/CRL/OCSP/ML-DSA; in-process replay; "
          "semantic gate is a phrase filter.")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())