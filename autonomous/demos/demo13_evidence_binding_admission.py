#!/usr/bin/env python3
"""demo13_evidence_binding_admission.py -- executable model of the admission
procedure in draft-thaha-wimse-agent-evidence-binding-05, Section 5.2.1-5.2.7.

This is a small, explicit model of one serving party's call-time decision, built
from the draft's own steps, not from a reading of its prose alone:

  R1  PoP: where aee_evidence.agent_credential_digest is present, the cnf key is
      the key that proved possession for THIS request; if the SP cannot establish
      that, it refuses. (5.2.1)
  R2  Assurance status: the token's cached assurance_level/assurance_status may be
      used only when status_checked_at is present, is not later than the SP clock
      plus skew, and is no older than the freshness the policy requires for the
      operation -- independent of the token's lifetime. High-risk operations MUST
      check the status list themselves. If the cache is unusable, the SP checks
      the status list itself; if neither is available it refuses. (5.2.2, 5.3)
  R3  Registration/assurance validity: accepted Agent Registration Authority,
      valid registration, assurance level at or above the policy minimum for the
      operation, status VALID (or RESTRICTED inside the restricted class the
      scheme defines). (5.2.3)
  R4  Principal and CURRENT actor (outermost act) only. Prior actors are audit
      history and MUST NOT be used to decide admission. (5.2.4, RFC 8693 4.1)
  R5  AEE-Caller-Ref: compute call_digest over the request RECEIVED, never the
      value the caller presents; refuse if cd differs, if cd is absent while
      policy requires linking, if a signed request leaves a known caller-ref
      member uncovered, or if the SP has already admitted that caller reference.
      (5.2.5)
  R6  Every call produces an admission receipt recording the decision, the
      computed call_digest, the admission_basis (the status observation relied
      on -- status_checked_at from the cache, or the SP's own check time) and
      whether that status came from the cache or the SP's own check. (5.2.6)
  R7  Any failure refuses; absence of evidence does not satisfy a policy that
      requires it. (5.3)
  R8  egress_host is NOT checked at admission: the SP does not see the caller's
      receipt. That check belongs to Linked Verification (SCITT draft 9.1). (5.4)

Boundaries recorded here on purpose:
  * A cd mismatch that may be a representation divergence is DEFERRED, not a
    pass or a fail: the draft says the representation rules need vectors of
    their own (Security Considerations; changes since -04).
  * Admission is per-serving-party. A caller reference already admitted by a
    DIFFERENT serving party is not refused here -- the replay rule names "an
    earlier admission of this Serving Party". That is expected behaviour, and it
    is recorded as a case so nobody "fixes" it into a cross-SP replay detector.

What this is: a decision-model conformance harness over hand-built cases. It is
NOT a secure protocol and implements no signatures: the signed/un-signed and
covered/not-covered cases model the verification decision only.

Usage: python3 demo13_evidence_binding_admission.py [--verbose]
Exit 0 only if every executable case matches its declared outcome.
"""

import hashlib
import json
import os
import sys

NOW = 1798000000          # fixed "now" so runs are deterministic
SKEW = 60                 # SP clock skew allowance (seconds)
RECEIPT_SEQ = 0
LEVEL_RANK = {"low": 0, "medium": 1, "high": 2}


def _caller_key(cr):
    """Identity of a caller reference for replay purposes: the tuple the receipt
    is keyed on, not its digest and not the receipt id."""
    return hashlib.sha256(
        json.dumps({k: cr.get(k) for k in ("es", "seq", "h", "txn")}, sort_keys=True).encode()
    ).hexdigest()


def _call_digest(received):
    """SHA-256 over the representation the SP actually received, exactly as the
    draft says: computed from the request received, never the caller's value."""
    return hashlib.sha256(
        json.dumps(received, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def admit(sp, policy, req, now=NOW):
    """Run the Section 5.2 steps in order. Returns a receipt dict."""
    global RECEIPT_SEQ
    RECEIPT_SEQ += 1
    receipt_id = f"adm-{RECEIPT_SEQ:03d}"

    def refuse(reason):
        return {
            "receipt_id": receipt_id,
            "decision": "BLOCK",
            "reason": reason,
            "call_digest": None,
            "admission_basis": None,
            "status_source": None,
            "note": "refused before acting",
        }

    tok = req["token"]
    ev = tok.get("aee_evidence")
    if ev is None:
        # 5.3: absence of evidence does not satisfy a policy that requires it.
        return refuse("evidence_absent")

    # 5.2.1 -- proof of possession is the cnf key when a credential digest is
    # bound; a key that cannot be tied to that digest refuses the call.
    if ev.get("agent_credential_digest") and not tok.get("pop_key_matches_cnf"):
        return refuse("credential_key_mismatch")

    # 5.2.2 -- status freshness is about the observation, not the token lifetime.
    checked_at = ev.get("status_checked_at")
    cache_usable = (
        checked_at is not None
        and checked_at <= now + SKEW
        and (now - checked_at) <= policy["freshness_s"]
    )
    if policy["risk"] == "high" or not cache_usable:
        listed = sp["status_list"].get(ev["logical_agent_id"])
        if listed is None:
            # No status list to check either -> refuse; do not fall back to the
            # token's cached value.
            return refuse("status_unavailable")
        status_source, basis = "serving_party_check", now
        status = listed["status"]
        restricted_ok = (
            status == "RESTRICTED"
            and ev.get("restricted_class") in policy["restricted_classes"]
        )
    else:
        status_source, basis = "token_cache", checked_at
        status = ev["assurance_status"]
        restricted_ok = (
            status == "RESTRICTED"
            and ev.get("restricted_class") in policy["restricted_classes"]
        )

    # 5.2.3 -- accepted registration authority, valid registration, level floor.
    if ev.get("ara") not in policy["accepted_aras"]:
        return refuse("unaccepted_agent_registration_authority")
    if not ev.get("registration_valid", True):
        return refuse("registration_invalid")
    if LEVEL_RANK.get(ev.get("assurance_level", "low"), 0) < \
            LEVEL_RANK.get(policy["min_level"], 0):
        return refuse("assurance_insufficient")
    if status != "VALID" and not restricted_ok:
        return refuse(f"assurance_{status.lower()}")

    # 5.2.4 -- principal and current actor only; prior actors are history.
    if not req.get("current_actor_entitled", True):
        return refuse("principal_not_entitled")

    # 5.2.5 -- caller reference binds this one call.
    cr = req.get("caller_ref")
    if cr is not None:
        computed = _call_digest(req["received"])
        if cr.get("cd") is not None and cr["cd"] != computed:
            if req.get("cd_divergent_repr"):
                # Representation divergence: the draft says these need their own
                # vectors. Report DEFERRED; never guess a pass or a fail.
                return {
                    "receipt_id": receipt_id,
                    "decision": "DEFERRED",
                    "reason": "cd_representation_divergence",
                    "call_digest": computed,
                    "admission_basis": basis,
                    "status_source": status_source,
                    "note": "cd differs but may be representation divergence; "
                            "vectors not available",
                }
            return refuse("caller_ref_digest_mismatch")
        if cr.get("cd") is None and policy["requires_linking"]:
            return refuse("caller_ref_unlinked")
        uncovered = req.get("uncovered_member") or cr.get("uncovered_member")
        if req.get("signed") and uncovered:
            # A known member present and not covered MUST be rejected (6.1.4).
            return refuse("caller_ref_not_covered")
        key = _caller_key(cr)
        if key in sp["admitted"]:
            return refuse("caller_ref_replay")
        sp["admitted"][key] = receipt_id
    elif policy["requires_linking"]:
        # No reference at all while policy requires linking: absence of evidence.
        return refuse("caller_ref_absent")

    return {
        "receipt_id": receipt_id,
        "decision": "ALLOW",
        "reason": None,
        "call_digest": _call_digest(req["received"]) if cr is not None else None,
        "admission_basis": basis,
        "status_source": status_source,
        "note": "admitted; acting",
    }


def _receipt_line(r):
    return (f"{r['decision']:<9} reason={str(r['reason'] or '-'):<42} "
            f"basis={str(r['admission_basis']):<12} source={str(r['status_source'] or '-')}")


def run_cases(verbose=False):
    cases = []

    def add(cid, expect, sp, policy, req, note="", deferred=False,
        expect_defer_reason=None, tamper_control=False):
        cases.append(dict(id=cid, expect=expect, sp=sp, policy=policy, req=req,
                          note=note, deferred=deferred, defer_reason=expect_defer_reason,
                          tamper_control=tamper_control))

    def sp_with(statuses=None, admitted=None):
        return {"status_list": statuses or {}, "admitted": admitted or {}}

    # ---- positive: linked call, fresh token cache, low risk ----
    add("POS-01", "ALLOW",
        sp_with({"agent-a": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": True, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:1", "logical_agent_id": "agent-a",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "aa"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "bb"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 10},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": {"es": "es:1", "seq": 7, "h": "hh", "txn": "txn-1",
                        "cd": _call_digest({"method": "POST", "path": "/tool/one"})},
         "received": {"method": "POST", "path": "/tool/one"},
         "signed": False},
        note="baseline: cache usable, admitted from token cache")

    # ---- positive: stale cache, high risk, SP's own check says VALID ----
    add("POS-02", "ALLOW",
        sp_with({"agent-b": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "high",
         "requires_linking": False, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:2", "logical_agent_id": "agent-b",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "cc"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "dd"},
                             "assurance_level": "high", "assurance_status": "SUSPENDED",
                             "status_checked_at": NOW - 3600},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/two"}},
        note="high risk: cache not relied on, own check wins over stale cache")

    # ---- positive: high risk, fresh cache, but SP checks anyway and sees RESTRICTED ----
    add("POS-03", "ALLOW",
        sp_with({"agent-c": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "high",
         "requires_linking": False, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:3", "logical_agent_id": "agent-c",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "ee"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "ff"},
                             "assurance_level": "high", "assurance_status": "RESTRICTED",
                             "restricted_class": "class-r",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/three"}},
        note="RESTRICTED inside the scheme's restricted class; own check VALID")

    # ---- positive: prior hop expired, current actor valid (R4) ----
    add("POS-04", "ALLOW",
        sp_with({"agent-d": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": False, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:4", "logical_agent_id": "agent-d",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "11"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "22"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 20},
            "pop_key_matches_cnf": True},
         "actor_chain": [{"actor": "operator-1", "delegation_valid": False},
                         {"actor": "agent-d", "delegation_valid": True}],
         "current_actor_entitled": True,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/four"}},
        note="expired prior hop must NOT block: prior actors are audit history")

    # ---- positive: egress_host mismatch, not an admission check (R8) ----
    add("POS-05", "ALLOW",
        sp_with({"agent-e": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": False, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:5", "logical_agent_id": "agent-e",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "33"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "44"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 30},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "egress_host_mismatch": True,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/five"}},
        note="egress_host is Linked Verification's job, not admission's (5.4)")

    # ---- negative: assurance below the policy floor ----
    add("NEG-01", "BLOCK",
        sp_with({"agent-f": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": False, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:6", "logical_agent_id": "agent-f",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "55"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "66"},
                             "assurance_level": "low", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/one"}},
        note="level low against a high minimum")

    # ---- negative: assurance suspended in both cache and list ----
    add("NEG-02", "BLOCK",
        sp_with({"agent-g": {"status": "SUSPENDED"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": False, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:7", "logical_agent_id": "agent-g",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "77"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "88"},
                             "assurance_level": "high", "assurance_status": "SUSPENDED",
                             "status_checked_at": NOW - 1000},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/one"}},
        note="suspended in cache and in the status list")

    # ---- negative: non-accepted Agent Registration Authority ----
    add("NEG-03", "BLOCK",
        sp_with({"agent-h": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": False,
         "accepted_aras": {"ara:trust.example"}, "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:8", "logical_agent_id": "agent-h",
                             "ara": "ara:unaccepted.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "99"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "10"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/one"}},
        note="registration from an authority this SP does not accept")

    # ---- negative: credential digest bound to a different key than PoP ----
    add("NEG-04", "BLOCK",
        sp_with({"agent-i": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": False, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:9", "logical_agent_id": "agent-i",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "12"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "13"},
                             "agent_credential_digest": {"alg": "sha-256", "value": "14"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": False},
         "current_actor_entitled": True,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/one"}},
        note="cnf key did not prove possession for this request")

    # ---- negative: current actor not entitled ----
    add("NEG-05", "BLOCK",
        sp_with({"agent-j": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": False, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:10", "logical_agent_id": "agent-j",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "15"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "16"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": False,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/one"}},
        note="outermost act is not entitled for this operation")

    # ---- negative: no aee_evidence at all ----
    add("NEG-06", "BLOCK",
        sp_with({"agent-k": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": False, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {"subject": "agent-k"},
         "current_actor_entitled": True,
         "caller_ref": None,
         "received": {"method": "GET", "path": "/tool/one"}},
        note="no evidence claim: absence of evidence does not satisfy policy (5.3)")

    # ---- negative: cd tampered relative to the received request ----
    add("NEG-07", "BLOCK",
        sp_with({"agent-l": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": True, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:11", "logical_agent_id": "agent-l",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "17"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "18"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": {"es": "es:11", "seq": 9, "h": "hh2", "txn": "txn-2",
                        "cd": "0" * 64},
         "received": {"method": "POST", "path": "/tool/one"},
         "signed": False},
        note="cd present but does not match the request the SP received")

    # ---- negative: cd absent while policy requires linking ----
    add("NEG-08", "BLOCK",
        sp_with({"agent-m": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": True, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:12", "logical_agent_id": "agent-m",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "19"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "20"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": {"es": "es:12", "seq": 10, "h": "hh3", "txn": "txn-3"},
         "received": {"method": "POST", "path": "/tool/one"},
         "signed": False},
        note="caller reference without cd while linking is required")

    # ---- negative: signed request with a known member not covered ----
    add("NEG-09", "BLOCK",
        sp_with({"agent-n": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": True, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:13", "logical_agent_id": "agent-n",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "21"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "22"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": {"es": "es:13", "seq": 11, "h": "hh4", "txn": "txn-4",
                        "cd": _call_digest({"method": "POST", "path": "/tool/one"})},
         "received": {"method": "POST", "path": "/tool/one"},
         "signed": True, "uncovered_member": "h"},
        note="RFC 9421 signature does not cover the present 'h' member")

    # ---- negative: replay of a caller reference this SP already admitted ----
    cr10 = {"es": "es:14", "seq": 12, "h": "hh5", "txn": "txn-5",
            "cd": _call_digest({"method": "POST", "path": "/tool/one"})}
    add("NEG-10", "BLOCK",
        sp_with({"agent-o": {"status": "VALID"}}, admitted={_caller_key(cr10): "adm-000"}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": True, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:14", "logical_agent_id": "agent-o",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "23"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "24"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": cr10,
         "received": {"method": "POST", "path": "/tool/one"},
         "signed": False},
        note="this SP already admitted exactly this caller reference")

    # ---- positive: same receipt, DIFFERENT serving party (documented scope) ----
    add("POS-06", "ALLOW",
        sp_with({"agent-p": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": True, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:15", "logical_agent_id": "agent-p",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "25"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "26"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": {"es": "es:14", "seq": 12, "h": "hh5", "txn": "txn-5",
                        "cd": _call_digest({"method": "POST", "path": "/tool/one"})},
         "received": {"method": "POST", "path": "/tool/one"},
         "signed": False},
        note="no cross-SP replay detection at admission; rule is per-serving-party")

    # ---- deferred: cd differs, possibly a representation divergence ----
    add("DEF-01", "DEFERRED",
        sp_with({"agent-q": {"status": "VALID"}}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": True, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:16", "logical_agent_id": "agent-q",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "27"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "28"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": {"es": "es:16", "seq": 13, "h": "hh6", "txn": "txn-6",
                        "cd": "f" * 64},
         "received": {"method": "POST", "path": "/tool/one"},
         "signed": False, "cd_divergent_repr": True},
        note="cd differs but may be representation divergence; vectors open",
        deferred=True, expect_defer_reason="cd_representation_divergence")

    # ---- tamper control: NEG-10 with the prior admission removed ----
    add("NEG-10R", "ALLOW",
        sp_with({"agent-o": {"status": "VALID"}}, admitted={}),
        {"min_level": "high", "freshness_s": 300, "risk": "low",
         "requires_linking": True, "accepted_aras": {"ara:trust.example"},
         "restricted_classes": {"class-r"}},
        {"token": {
            "aee_evidence": {"evidence_service": "es:14", "logical_agent_id": "agent-o",
                             "ara": "ara:trust.example", "registration_valid": True,
                             "policy_pack_digest": {"alg": "sha-256", "value": "23"},
                             "assurance_statement_digest": {"alg": "sha-256", "value": "24"},
                             "assurance_level": "high", "assurance_status": "VALID",
                             "status_checked_at": NOW - 5},
            "pop_key_matches_cnf": True},
         "current_actor_entitled": True,
         "caller_ref": {"es": "es:14", "seq": 12, "h": "hh5", "txn": "txn-5",
                        "cd": _call_digest({"method": "POST", "path": "/tool/one"})},
         "received": {"method": "POST", "path": "/tool/one"},
         "signed": False},
        note="tamper control: replay rule is state-driven, not receipt-id-driven",
        tamper_control=True)

    results = []
    for c in cases:
        r = admit(c["sp"], c["policy"], c["req"])
        if c["deferred"]:
            ok = r["decision"] == "DEFERRED" and r["reason"] == c["defer_reason"]
            verdict = "PASS" if ok else "FAIL"
        elif c.get("tamper_control"):
            ok = r["decision"] == c["expect"]
            verdict = "PASS" if ok else "FAIL"
        else:
            ok = r["decision"] == c["expect"]
            verdict = "PASS" if ok else "FAIL"
        results.append(dict(c, receipt=r, ok=ok, verdict=verdict))
    return results


def main():
    verbose = "--verbose" in sys.argv
    results = run_cases()
    print("demo13_evidence_binding_admission.py -- admission model, draft-thaha-wimse-agent-evidence-binding-05 s5.2")
    print(f"fixed clock NOW={NOW}, skew={SKEW}s\n")
    print(f"{'CASE':<8} {'EXPECT':<9} {'GOT':<9} {'VERDICT':<7} DETAIL")
    print("-" * 100)
    for r in results:
        rec = r["receipt"]
        print(f"{r['id']:<8} {r['expect']:<9} {rec['decision']:<9} {r['verdict']:<7} "
              f"{_receipt_line(rec)}")
        if verbose:
            print(json.dumps(rec, indent=2, sort_keys=True))
            print(f"  note: {r['note']}\n")

    passed = sum(1 for r in results
                 if r["verdict"] == "PASS" and r["receipt"]["decision"] != "DEFERRED")
    failed = sum(1 for r in results if r["verdict"] == "FAIL")
    deferred = sum(1 for r in results if r["receipt"]["decision"] == "DEFERRED")
    exec_count = len(results) - deferred
    print("-" * 100)
    print(f"executable: {exec_count} ({passed} pass, {failed} fail), deferred: {deferred}, "
          f"total: {len(results)}")
    if failed == 0:
        print("\nTamper control: removing the prior admission from the serving-party "
              "state turns NEG-10's BLOCK into ALLOW, so the replay rule is driven "
              "by recorded admissions, not by the receipt id.")
    print("Exit 0" if failed == 0 else "Exit 1 (a case failed)")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())