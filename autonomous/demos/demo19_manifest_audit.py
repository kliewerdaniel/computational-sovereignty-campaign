#!/usr/bin/env python3
"""demo19_manifest_audit.py -- audit the manifest the currency gate trusts.

demo18 refuses a stale or non-current citation, but it takes its manifest as
trusted input. A manifest with a hole can make the gate answer the wrong way
instead of refusing: if the current revision has no canonicalization entry,
demo18 reports reissueRequired/digestChanged for a perfectly current artifact.
This demo audits the manifest BEFORE any currency check runs and fails closed
on structural holes. It never repairs anything and never invents a revision.

What it checks (fail closed on any defect, name the first offender):
  * manifest is a non-empty object; every value is an object; ids non-empty
  * required fields present; current_rev an integer >= 1
  * expiry is YYYY-MM-DD; sections non-empty, unique, strings
  * canonicalization non-empty, positive-integer rev keys, string values,
    and an entry for every revision in 1..current_rev (revisionGapInHistory)
  * revisions above current are allowed (published-but-not-current, demo18's
    C10 shape) but must be positive ints; no zero/negative keys
  * changes keys are revisions 2..current_rev (changesKeyOutOfRange: rev 1 has
    no predecessor; a revision above current cannot have happened)
  * every changed section exists in the spec's sections
  * an I-D spec whose expiry has passed is not a usable current manifest
    (activeSpecExpired)

What it does NOT do: it cannot know whether a manifest is *complete* with
respect to reality (it has no registry), only whether it is internally
consistent and usable. That residual is stated, not hidden.

Fixtures are SYNTHETIC ids/strings. The real analogue is a WIMSE per-call-proof
draft whose Action Digest gained a target identifier between revisions.

Stdlib only, deterministic, no network, no disk writes.
"""

import copy
import datetime
import importlib.util
import sys
from pathlib import Path

DIGEST_SECTION = "5"
DATE_FMT = "%Y-%m-%d"

REQUIRED_FIELDS = ("current_rev", "expiry", "status", "sections",
                  "canonicalization", "changes")


# ---------------------------------------------------------------- helpers

def parse_date(value):
    if not isinstance(value, str):
        return None
    try:
        return datetime.datetime.strptime(value, DATE_FMT).date()
    except ValueError:
        return None


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def rev_key(raw):
    """JSON manifests carry string keys; accept those, reject anything else."""
    if is_int(raw):
        return raw
    if isinstance(raw, str) and raw.isdigit():
        return int(raw)
    return None


def finding(code, spec_id, detail):
    return {"code": code, "spec": spec_id, "detail": detail}


# ---------------------------------------------------------------- audit

def audit_spec(spec_id, spec, today):
    """Return a list of findings (empty == usable)."""
    out = []

    def add(code, detail):
        out.append(finding(code, spec_id, detail))

    if not isinstance(spec, dict):
        return [finding("specNotObject", spec_id,
                        "manifest value is not an object")]

    for field in REQUIRED_FIELDS:
        if field not in spec:
            add("missingField", "missing %r" % (field,))

    current = spec.get("current_rev")
    if "current_rev" in spec and (not is_int(current) or current < 1):
        add("currentRevInvalid",
            "current_rev=%r must be an integer >= 1" % (current,))

    expiry = spec.get("expiry")
    expiry_date = parse_date(expiry)
    if "expiry" in spec and expiry_date is None:
        add("expiryNotDate", "expiry=%r is not YYYY-MM-DD" % (expiry,))

    if "status" in spec and not isinstance(spec.get("status"), str):
        add("statusNotString", "status must be a string")

    sections = spec.get("sections")
    if "sections" in spec:
        if not isinstance(sections, list) or not sections:
            add("sectionsEmpty", "sections must be a non-empty list")
        else:
            if any(not isinstance(s, str) for s in sections):
                add("sectionsNotString", "every section id must be a string")
            dupes = sorted({s for s in sections
                            if isinstance(s, str) and sections.count(s) > 1},
                           key=str)
            if dupes:
                add("sectionsDuplicated",
                    "duplicate section ids: %s" % ", ".join(map(str, dupes)))

    canon = spec.get("canonicalization")
    canon_by_rev = {}
    if "canonicalization" in spec:
        if not isinstance(canon, dict) or not canon:
            add("canonicalizationEmpty",
                "canonicalization must be a non-empty object")
        else:
            for raw_key, value in canon.items():
                rev = rev_key(raw_key)
                if rev is None:
                    add("canonicalizationInvalidKey",
                        "canonicalization key %r is not a positive revision"
                        % (raw_key,))
                elif rev < 1:
                    add("canonicalizationInvalidKey",
                        "canonicalization key %r is not >= 1" % (raw_key,))
                else:
                    if not isinstance(value, str) or not value.strip():
                        add("canonicalizationInvalidValue",
                            "canonicalization for rev %d must be a non-empty "
                            "string" % (rev,))
                    canon_by_rev[rev] = value
            if is_int(current) and current >= 1:
                missing = sorted(r for r in range(1, current + 1)
                                 if r not in canon_by_rev)
                if missing:
                    add("revisionGapInHistory",
                        "no canonicalization entry for current-history "
                        "revision(s): %s" % ", ".join(map(str, missing)))

    changes = spec.get("changes")
    change_map = {}
    if "changes" in spec:
        if not isinstance(changes, dict):
            add("changesNotObject", "changes must be an object")
        else:
            for raw_key, raw_sections in changes.items():
                rev = rev_key(raw_key)
                if rev is None:
                    add("changesKeyInvalid",
                        "changes key %r is not a revision" % (raw_key,))
                    continue
                if not is_int(rev) or rev < 1:
                    add("changesKeyInvalid",
                        "changes key %r is not a revision >= 1" % (raw_key,))
                    continue
                if rev == 1 or (is_int(current) and current >= 1
                                and rev > current):
                    add("changesKeyOutOfRange",
                        "changes for rev %d is out of range (must be "
                        "2..%s)" % (rev, current))
                    continue
                if not isinstance(raw_sections, (list, set, tuple)):
                    add("changesNotCollection",
                        "changes for rev %d must be a list/set of sections"
                        % (rev,))
                    continue
                for section in raw_sections:
                    if not isinstance(section, str):
                        add("changesNotString",
                            "changes for rev %d contains a non-string "
                            "section %r" % (rev, section))
                        continue
                    if (isinstance(sections, list)
                            and section not in sections):
                        add("changedSectionUnknown",
                            "changes for rev %d reference section %r, which "
                            "is not in the spec's sections"
                            % (rev, section))
                    change_map.setdefault(rev, set()).add(section)

    # An active (I-D) spec whose expiry has passed cannot be manifest truth.
    if (isinstance(spec.get("status"), str) and spec.get("status") == "I-D"
            and expiry_date is not None
            and expiry_date < today):
        add("activeSpecExpired",
            "I-D spec expired %s on %s" % (expiry_date.isoformat(),
                                           today.isoformat()))

    # Deterministic ordering regardless of manifest ordering.
    out.sort(key=lambda f: (f["spec"], f["code"], f["detail"]))
    return out


def audit_manifest(manifest, today=None):
    """Return (status, findings). status is 'pass' or 'fail'."""
    if today is None:
        today = datetime.date.today()
    if not isinstance(manifest, dict) or not manifest:
        return "fail", [finding("manifestNotObject", "-",
                                "manifest must be a non-empty object")]
    findings = []
    for spec_id, spec in manifest.items():
        if not isinstance(spec_id, str) or not spec_id.strip():
            findings.append(finding("specIdEmpty", repr(spec_id),
                                   "spec id must be a non-empty string"))
        findings.extend(audit_spec(spec_id, spec, today))
    # Stable order for output: spec, then code.
    findings.sort(key=lambda f: (f["spec"], f["code"], f["detail"]))
    return ("pass" if not findings else "fail"), findings


# ---------------------------------------------------------------- fixtures

def spec(current=2, expiry="2027-06-18", status="I-D", sections=("5", "11"),
         canon=None, changes=None):
    """Minimal well-formed spec for defect injection."""
    return {
        "current_rev": current,
        "expiry": expiry,
        "status": status,
        "sections": list(sections),
        "canonicalization": dict(canon or {"1": "jws-det", "2": "jws-det-v2"}),
        "changes": dict(changes or {2: {"11"}}),
    }


def manifest_of(specs):
    return {("draft-exa-%s" % i): s for i, s in enumerate(specs, start=1)}


def load_demo18():
    path = Path(__file__).with_name("demo18_source_currency.py")
    spec = importlib.util.spec_from_file_location("demo18_source_currency",
                                                  path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _copied(defect):
    """demo18's real manifest, with one injected defect."""
    m = copy.deepcopy(load_demo18().SPECS)
    spec_id, mutation = defect
    m[spec_id] = mutation(m[spec_id])
    return m


# ---------------------------------------------------------------- checks

def a1_demo18_manifest_audits_clean():
    """The demo18 manifest itself must pass: reuse, no new false alarm."""
    status, findings = audit_manifest(load_demo18().SPECS)
    ok = status == "pass" and not findings
    return ok, "demo18 SPECS -> %s (%d findings)" % (status, len(findings)), \
        status, findings[0]["code"] if findings else "-"


def a2_manifest_not_object():
    status, findings = audit_manifest(None)
    ok = status == "fail" and findings[0]["code"] == "manifestNotObject"
    return ok, "None -> %s/%s" % (status, findings[0]["code"]), status, \
        findings[0]["code"]


def a3_empty_manifest():
    status, findings = audit_manifest({})
    ok = status == "fail" and findings[0]["code"] == "manifestNotObject"
    return ok, "{} -> %s/%s" % (status, findings[0]["code"]), status, \
        findings[0]["code"]


def a4_empty_spec_id():
    status, findings = audit_manifest({"": spec()})
    ok = status == "fail" and any(f["code"] == "specIdEmpty" for f in findings)
    return ok, "empty spec id -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a5_missing_field():
    broken = spec()
    del broken["changes"]
    status, findings = audit_manifest(manifest_of([broken]))
    ok = status == "fail" and any(f["code"] == "missingField" for f in findings)
    return ok, "missing 'changes' -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a6_current_rev_zero():
    status, findings = audit_manifest(manifest_of([spec(current=0)]))
    ok = status == "fail" and any(f["code"] == "currentRevInvalid" for f in findings)
    return ok, "current_rev 0 -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a7_current_rev_bool():
    """bool is an int subclass in Python: must not count as a revision."""
    status, findings = audit_manifest(manifest_of([spec(current=True)]))
    ok = status == "fail" and any(f["code"] == "currentRevInvalid" for f in findings)
    return ok, "current_rev True -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a8_expiry_unparseable():
    status, findings = audit_manifest(manifest_of([spec(expiry="18/12/2027")]))
    ok = status == "fail" and any(f["code"] == "expiryNotDate" for f in findings)
    return ok, "expiry 18/12/2027 -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a9_sections_duplicated():
    status, findings = audit_manifest(manifest_of([spec(sections=("5", "5", "11"))]))
    ok = status == "fail" and any(f["code"] == "sectionsDuplicated" for f in findings)
    return ok, "duplicate section -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a10_canonicalization_gap_current_rev():
    """The case that silently makes demo18 over-report: current rev has no
    canonicalization entry."""
    broken = spec()
    broken["canonicalization"] = {"1": "jws-det"}
    status, findings = audit_manifest(manifest_of([broken]))
    ok = status == "fail" and any(f["code"] == "revisionGapInHistory" for f in findings)
    return ok, "current rev 2 missing from canonicalization -> %s" % \
        ", ".join(f["code"] for f in findings), status, findings[0]["code"]


def a11_changes_on_rev_one():
    """Rev 1 has no predecessor, so a 'change' for it is meaningless."""
    status, findings = audit_manifest(manifest_of([spec(changes={1: {"5"}}) ]))
    ok = status == "fail" and any(f["code"] == "changesKeyOutOfRange" for f in findings)
    return ok, "changes key 1 -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a12_changes_above_current():
    status, findings = audit_manifest(manifest_of([spec(changes={3: {"5"}}) ]))
    ok = status == "fail" and any(f["code"] == "changesKeyOutOfRange" for f in findings)
    return ok, "changes key 3 (current 2) -> %s" % \
        ", ".join(f["code"] for f in findings), status, findings[0]["code"]


def a13_changed_section_unknown():
    status, findings = audit_manifest(manifest_of([spec(changes={2: {"9"}}) ]))
    ok = status == "fail" and any(f["code"] == "changedSectionUnknown" for f in findings)
    return ok, "change to phantom section 9 -> %s" % \
        ", ".join(f["code"] for f in findings), status, findings[0]["code"]


def a14_active_spec_expired():
    status, findings = audit_manifest(
        manifest_of([spec(expiry="2026-12-01", status="I-D")]))
    ok = status == "fail" and any(f["code"] == "activeSpecExpired" for f in findings)
    return ok, "I-D spec expired 2026-12-01 -> %s" % \
        ", ".join(f["code"] for f in findings), status, findings[0]["code"]


def a15_obsoleted_spec_expired_is_fine():
    """An Obsoleted spec may be past expiry; that is its status, not a defect."""
    status, findings = audit_manifest(
        manifest_of([spec(expiry="2026-12-01", status="Obsoleted")]))
    ok = status == "pass"
    return ok, "Obsoleted spec past expiry -> %s" % status, status, "-"


def a16_future_published_revision_allowed():
    """demo18's C10 shape: published rev 3 above current 2 must not fail."""
    m = manifest_of([spec(current=2,
                         canon={"1": "jws-det", "2": "jws-det-v2",
                               "3": "jws-det-v3"},
                         changes={2: {"11"}})])
    status, findings = audit_manifest(m)
    ok = status == "pass"
    return ok, "rev 3 published, current 2 -> %s" % status, status, \
        findings[0]["code"] if findings else "-"


def a17_canonicalization_non_string_value():
    broken = spec()
    broken["canonicalization"] = {"1": "jws-det", "2": 42}
    status, findings = audit_manifest(manifest_of([broken]))
    ok = status == "fail" and any(f["code"] == "canonicalizationInvalidValue"
                                 for f in findings)
    return ok, "canon rev 2 = 42 -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a18_canonicalization_zero_key():
    broken = spec()
    broken["canonicalization"] = {"0": "jws-det", "1": "jws-det"}
    status, findings = audit_manifest(manifest_of([broken]))
    ok = status == "fail" and any(f["code"] == "canonicalizationInvalidKey" for f in findings)
    return ok, "canon key 0 -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a19_changes_not_collection():
    broken = spec()
    broken["changes"] = {2: "11"}
    status, findings = audit_manifest(manifest_of([broken]))
    ok = status == "fail" and any(f["code"] == "changesNotCollection" for f in findings)
    return ok, "changes value is a string -> %s" % ", ".join(f["code"] for f in findings), \
        status, findings[0]["code"]


def a20_false_reissue_without_audit():
    """Prove the hole matters: demo18 on a gapped manifest says reissueRequired
    for a current rev-1 artifact, and the audit would have refused first."""
    m = _copied(("draft-exa-agent-digest",
                 lambda s: dict(s, canonicalization={"1": "sha256:target-included"})))
    status, findings = audit_manifest(m)
    audited = status == "fail" and any(f["code"] == "revisionGapInHistory"
                                     for f in findings)
    demo18 = load_demo18()
    st, rs, det = demo18.currency(
        demo18.art("draft-exa-agent-digest", 1,
                   "sha256:target-included", ["5"], "2026-12-20"))
    over_reports = st == "reissueRequired" and rs == "digestChanged"
    ok = audited and over_reports
    return ok, ("audit %s/%s but demo18 says %s/%s for a current artifact"
                % (status, findings[0]["code"] if findings else "-", st, rs)), \
        st, rs


def a21_audit_is_deterministic():
    m = _copied(("draft-exa-agent-digest",
                 lambda s: dict(s, canonicalization={"1": "x"})))
    first = audit_manifest(m)
    second = audit_manifest(m)
    ok = first == second and first[0] == "fail"
    return ok, "same gapped manifest twice -> identical %s" % first[0], first[0], "-"


def a22_demo18_still_current_on_clean_manifest():
    """No over-blocking: the clean manifest still yields current."""
    demo18 = load_demo18()
    st, rs, _ = demo18.currency(
        demo18.art("draft-exa-agent-directive", 1, "jws-det", ["5"],
                   "2026-12-20"))
    ok = st == "current"
    return ok, "clean manifest, untouched section -> %s/%s" % (st, rs), st, rs


CHECKS = [
    ("A1  demo18's manifest audits clean", a1_demo18_manifest_audits_clean),
    ("A2  manifest is not an object", a2_manifest_not_object),
    ("A3  manifest is empty", a3_empty_manifest),
    ("A4  spec id is empty", a4_empty_spec_id),
    ("A5  required field missing", a5_missing_field),
    ("A6  current_rev is zero", a6_current_rev_zero),
    ("A7  current_rev is a bool (int subclass)", a7_current_rev_bool),
    ("A8  expiry is not YYYY-MM-DD", a8_expiry_unparseable),
    ("A9  duplicate section id", a9_sections_duplicated),
    ("A10 current revision missing from canonicalization", a10_canonicalization_gap_current_rev),
    ("A11 changes key on rev 1 (no predecessor)", a11_changes_on_rev_one),
    ("A12 changes key above current revision", a12_changes_above_current),
    ("A13 change references a phantom section", a13_changed_section_unknown),
    ("A14 active I-D spec past expiry", a14_active_spec_expired),
    ("A15 obsoleted spec past expiry is acceptable", a15_obsoleted_spec_expired_is_fine),
    ("A16 published revision above current is allowed", a16_future_published_revision_allowed),
    ("A17 canonicalization value not a string", a17_canonicalization_non_string_value),
    ("A18 canonicalization key zero", a18_canonicalization_zero_key),
    ("A19 changes value is not a collection", a19_changes_not_collection),
    ("A20 the hole makes demo18 over-report; audit refuses first", a20_false_reissue_without_audit),
    ("A21 audit is deterministic", a21_audit_is_deterministic),
    ("A22 clean manifest still yields current (no over-blocking)", a22_demo18_still_current_on_clean_manifest),
]


def main():
    print("demo19_manifest_audit.py -- audit the manifest the currency gate trusts")
    print("  audit -> pass | fail with named findings (never repairs)")
    print("  pairs with demo18_source_currency.py; fixtures are SYNTHETIC ids")
    print()

    passed = failed = 0
    for name, fn in CHECKS:
        ok, detail, status, reason = fn()
        if ok:
            passed += 1
            print("PASS %s" % name)
        else:
            failed += 1
            print("FAIL %s" % name)
        print("  status=%s reason=%s | %s" % (status or "-", reason or "-", detail))

    print()
    print("%d/%d executable pass, %d fail" % (passed, passed + failed, failed))
    print()
    print("LIMIT structural and internal consistency only: no registry, no")
    print("  network, no proof that a manifest matches reality. A manifest can")
    print("  be perfect here and still be out of date; only an out-of-band")
    print("  refresh can say that. demo18 keeps that limit too.")
    print("LIMIT cannot detect a revision that changed text but was never listed")
    print("  as a change -- the audit needs the change map to exist.")
    print("LIMIT fixtures are SYNTHETIC ids/strings; the mechanism is tested,")
    print("  not any real draft.")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())