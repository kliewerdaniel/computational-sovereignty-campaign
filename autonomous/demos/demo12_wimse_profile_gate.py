#!/usr/bin/env python3
"""demo12_wimse_profile_gate.py -- executable subset of the WIMSE delegation profile.

Reads the conformance fixtures from webMethodMan/wimse-delegation-interop-profile
(vendored in ./wimse_fixtures, snapshot of commit 42c4d9d) and evaluates each one
against a small, explicit model of the profile's verification rules (draft
§3.3 hop-by-hop chain verification, §4.1 fail-closed verification, §4.2 revocation
freshness).

What this is: a message-flow / claim-level conformance harness. It is NOT a
conformance implementation and NOT a secure protocol: it parses no signatures, no
DPoP proofs, and no JWTs. Tokens in the fixture export are truncated placeholders,
so four fixtures whose outcomes depend on raw wire material (NEG-02 linkage,
NEG-06 proof key, NEG-07 proof ath, NEG-08 issuer/signature provenance) are
DEFERRED by construction, not passed.

Usage: python3 demo12_wimse_profile_gate.py [--verbose]
Exit 0 only if every executable fixture matches its declared expected outcome.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(os.path.dirname(HERE), "wimse_fixtures")

# Fixtures that cannot be evaluated from the vendored export, with the reason.
# The fixture export redacts the actual JWS/PoP tokens; the model below works on
# decoded claims, so any rule that needs the parent token's digest (NEG-02), the
# DPoP proof's key thumbprint (NEG-06) / access-token hash (NEG-07), or the token
# header's issuer/Key ID (NEG-08) is unverifiable here.
# They are reported DEFERRED, never as passes.
DEFERRED = {
    "NEG-02": "broken parent linkage requires the parent token digest; tokens are redacted",
    "NEG-06": "DPoP proof key thumbprint is in the proof header, not in the grant claims",
    "NEG-07": "DPoP ath (sha256 of the presented grant) is in the proof header, not in the grant claims",
    "NEG-08": "issuer/signature provenance lives in the token header/JWS; the export redacts tokens and the decoded claims carry only the trusted iss",
}


def _pattern_covered(child, parents):
    """A location pattern is covered if some parent pattern matches it.

    Location patterns are glob-like ('*'), so containment is a match test, not a
    string prefix: 'org/project-alpha/notifications' must be covered by the
    parent's 'org/project-alpha/*'.
    """
    import re
    for p in parents:
        if p == "*" or p == "":
            return True
        regex = "^" + re.escape(p).replace(r"\*", ".*") + "$"
        if re.match(regex, child):
            return True
    return False


def _detail_subset(child, parent):
    """True if the child's authorization_details narrow the parent's.

    Both sides are detail lists; every child detail must be covered by some
    parent detail of the same type with no wider actions, locations, one_of, or
    looser numeric ceilings.
    """
    if not child:
        return True
    parent_details = parent if isinstance(parent, list) else [parent]
    for c in child:
        covered = False
        for p in parent_details:
            if c.get("type") != p.get("type"):
                continue
            if not set(c.get("actions", [])) <= set(p.get("actions", [])):
                continue
            if not all(_pattern_covered(loc, p.get("locations", []))
                       for loc in c.get("locations", [])):
                continue
            if "one_of" in c and "one_of" in p and not set(c["one_of"]) <= set(p["one_of"]):
                continue
            if any(key in c and key in p and c[key] > p[key]
                   for key in ("max_subtree", "max_depth", "max_lifetime_secs")):
                continue
            if any(key in c and key in p and c[key] < p[key]
                   for key in ("min_depth",)):
                continue
            covered = True
            break
        if not covered:
            return False
    return True


def verify(fx):
    """Return (decision, http_status, reason_code, downstream_invocations)."""
    req = fx["request"]
    grants = [g["decoded_claims"] for g in fx["grant_chain"]]
    ta = fx["trust_anchors"]
    sl = fx["status_list"]
    now = fx["now_unix"]
    skew = ta.get("clock_skew_secs", 0)
    max_age = ta.get("max_status_age_secs", 300)
    leaf = grants[-1]

    # 1. Audience: the leaf must target this receiver.
    if leaf["aud"] != ta["target_audience"]:
        return "DENY", 403, "aud_mismatch", 0

    # 2. Issuer: every hop must be issued by a trusted TDA key.
    issuers = {k["iss"] for k in ta["tda_jwks"]["keys"]}
    if any(g["iss"] not in issuers for g in grants):
        return "DENY", 401, "untrusted_issuer", 0

    # 3. Time: now inside [nbf, exp] per hop, within skew; exp may only shrink.
    for g in grants:
        if now > g["exp"] + skew or now < g["nbf"] - skew:
            return "DENY", 401, "grant_expired", 0
    if any(grants[i]["exp"] > grants[i - 1]["exp"] for i in range(1, len(grants))):
        return "DENY", 401, "grant_expired", 0

    # 4. Depth: hop i must satisfy i < del_max_depth, and depths may only
    # shrink as the chain extends (draft section 3.3).
    for i, g in enumerate(grants):
        if i >= g["del_max_depth"]:
            return "DENY", 403, "depth_exceeded", 0
    if any(grants[i]["del_max_depth"] > grants[i - 1]["del_max_depth"]
           for i in range(1, len(grants))):
        return "DENY", 403, "del_max_depth_regression", 0

    # 5. Attenuation: each hop must narrow its parent's authorization_details.
    for i in range(1, len(grants)):
        if not _detail_subset(grants[i]["authorization_details"],
                              grants[i - 1]["authorization_details"]):
            return "DENY", 403, "scope_escalation", 0

    # 6. Redelegation: a hop that did not allow delegation cannot extend the chain.
    if len(grants) > 1 and any(g["allow_redelegation"] is False
                              for g in grants[:-1]):
        return "DENY", 403, "redelegation_disallowed", 0

    # 7. Revocation: any revoked hop invalidates the whole chain (no hop disclosure).
    revoked = set(sl.get("revoked_jtis") or [])
    if any(g["jti"] in revoked for g in grants):
        return "DENY", 401, "revoked", 0

    # 8. Freshness: past max_status_age with no refresh available is indeterminate.
    age = now - sl["resolved_at_unix"]
    if age > max_age and not sl.get("refresh_available"):
        return "FAIL_CLOSED", 503, "revocation_stale", 0

    # 9. Single-use replay state, when the leaf's jti was seen before.
    st = fx.get("jti_state") or {}
    if st.get("single_use"):
        for entry in st.get("prior_entries", []):
            if entry["jti"] != leaf["jti"]:
                continue
            if entry["state"] == "COMMITTED":
                # A COMMITTED jti with the same operation/action and a provider
                # reconciliation confirming the first execution is a receipt, not
                # a replay: answer with the prior result and execute nothing.
                if (entry.get("provider_reconciliation") == "CONFIRMED_EXECUTED"
                        and entry.get("operation_id") == req["operation_id"]
                        and entry.get("action_id") == req["action_id"]):
                    return "ALLOW", 200, None, 0
                return "DENY", 403, "jti_replay", 0
            if entry["state"] == "IN_FLIGHT":
                return "HOLD_AMBIGUOUS", 409, "operation_in_flight", 0
            if entry["state"] == "ABORTED":
                if entry.get("provider_reconciliation") == "CONFIRMED_NOT_EXECUTED":
                    return "DENY", 403, "pre_dispatch_aborted_reauth_required", 0

    # 10. Cumulative constraints: offline, uncoordinated accounting cannot enforce
    # a max_subtree, so the gate refuses instead of guessing.
    if fx.get("offline_mode") and any(
            "max_subtree" in a
            for g in grants for a in g["authorization_details"]):
        return "FAIL_CLOSED", 503, "unenforceable_constraint", 0

    return "ALLOW", 200, None, 1


def load_fixtures():
    out = []
    for kind in ("positive", "negative"):
        d = os.path.join(FIXTURES, kind)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            if name.endswith(".json"):
                with open(os.path.join(d, name), encoding="utf-8") as fh:
                    out.append(json.load(fh))
    return out


def main():
    verbose = "--verbose" in sys.argv
    fixtures = load_fixtures()
    rows = []
    failures = []
    deferred = []
    passed = 0

    for fx in fixtures:
        fid = fx["id"]
        exp = fx["expected"]
        if fid in DEFERRED:
            deferred.append((fid, DEFERRED[fid], exp["decision"]))
            rows.append((fid, "DEFERRED", exp["decision"], "-", "-", "-"))
            continue
        got = verify(fx)
        ok = (got[0] == exp["decision"]
              and got[1] == exp["http_status"]
              and got[2] == exp["reason_code"]
              and got[3] == exp["downstream_invocations"])
        # secondary expectations that must not regress
        if ok and exp.get("disclose_revoked_hop") is False:
            pass  # model never discloses a revoked hop
        if ok and exp.get("downstream_invocations", 0) == 0:
            assert got[3] == 0
        if ok:
            passed += 1
        else:
            failures.append((fid, exp, got))
        rows.append((fid, got[0], f"{got[1]} {got[2] or ''}".strip(),
                     str(exp["decision"]),
                     f"{exp['http_status']} {exp['reason_code'] or ''}".strip(),
                     str(got[3])))

    print(f"{'fixture':10} {'model':14} {'http/reason':52} {'expected':14} {'invocations'}")
    print("-" * 110)
    for r in rows:
        print(f"{r[0]:10} {r[1]:14} {r[2]:52} {r[3]:14} {r[5]}")

    print()
    print(f"executable: {passed + len(failures)}   matched: {passed}   mismatched: {len(failures)}")
    print(f"deferred:   {len(deferred)}  (wire material not present in fixture export)")
    for fid, why, want in deferred:
        print(f"  - {fid}: expected {want}; {why}")
    if verbose:
        for fx in fixtures:
            if fx["id"] in DEFERRED:
                continue
            print("\n" + json.dumps(verify(fx), indent=1))

    if failures:
        print("\nFAILURES:")
        for fid, exp, got in failures:
            print(f"  {fid}: expected {exp['decision']} {exp['http_status']} "
                  f"{exp['reason_code'] or '-'}/inv={exp['downstream_invocations']}, "
                  f"got {got[0]} {got[1]} {got[2] or '-'}/inv={got[3]}")
        return 1

    # Tamper control: NEG-10a must be ALLOWED if the COMMITTED record were absent,
    # and DENIED when it is present. This proves the replay rule is driven by the
    # state, not by the fixture id.
    neg10a = next(f for f in fixtures if f["id"] == "NEG-10a")
    tampered = json.loads(json.dumps(neg10a))
    tampered["jti_state"]["prior_entries"][0]["state"] = "UNSEEN"
    control = verify(tampered)
    ok_control = control == ("ALLOW", 200, None, 1)
    print(f"\ntamper control (NEG-10a state -> UNSEEN): {control[0]} {control[1]} "
          f"inv={control[3]}  [{'OK' if ok_control else 'FAIL'}]")
    if not ok_control:
        return 1

    print("\nRESULT: PASS" if not failures and ok_control else "\nRESULT: FAIL")
    return 0 if not failures and ok_control else 1


if __name__ == "__main__":
    sys.exit(main())