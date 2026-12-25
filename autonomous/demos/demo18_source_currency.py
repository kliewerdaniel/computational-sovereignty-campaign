#!/usr/bin/env python3
"""demo18_source_currency.py -- source currency: the gate the quote check cannot see.

demo17 proves a quoted passage is inside the cited document and that the claim
agrees with it on the surface. It cannot see whether the cited revision is still
the current one, or whether the mechanism the quote describes was defined
differently in the revision the artifact was built against.

This is that missing gate. A manifest is supplied out of band (the same role
demo17's pins play). The gate refuses an artifact whose citation is stale, whose
canonicalization predates a change, or whose sections were touched. It never
converts missing evidence into a pass.

What it does NOT do (stated, not hidden):
  * no network, no registry lookup, no signature/attestation check -- the
    manifest is trusted input, exactly as the pinned store is in demo17.
  * it cannot see a retraction, errata or supersession notice that was never
    supplied. That is UNKNOWN, never a pass.
  * it does not read document text; section ids come from the manifest.
  * it does not judge which revision is better, only whether the artifact's
    citation is current relative to the manifest.

Fixtures are SYNTHETIC strings and synthetic draft ids exercising the mechanism.
The real-world analogue that motivated the shape: a per-call-proof draft whose
Action Digest definition gained a target identifier between revisions, so a proof
computed under the earlier canonicalization is not comparable to the later one.
"""

import hashlib
import importlib.util
import sys
from datetime import date
from pathlib import Path

DIGEST_SECTION = "5"  # section defining the Action Digest / canonicalization

# Synthetic manifest: revision history, the canonicalization that revision defines,
# and which sections that revision changed. Expiry is inclusive (valid through
# the expiry date), so a snapshot equal to it is still current.
SPECS = {
    "draft-exa-agent-digest": {
        "current_rev": 2,
        "expiry": "2027-06-18",
        "status": "I-D",
        "sections": ["5", "7.2", "11"],
        "canonicalization": {"1": "sha256:target-included",
                             "2": "sha256:target-included-v2",
                             "3": "sha256:target-included-v3"},
        "changes": {2: {"5", "7.2"}},
    },
    "draft-exa-agent-directive": {
        "current_rev": 2,
        "expiry": "2027-06-21",
        "status": "I-D",
        "sections": ["5", "11"],
        "canonicalization": {"1": "jws-det", "2": "jws-det"},
        "changes": {2: {"11"}},
    },
    "draft-exa-agent-obsoleted": {
        "current_rev": 1,
        "expiry": "2026-12-01",
        "status": "Obsoleted",
        "sections": ["5"],
        "canonicalization": {"1": "jws-det"},
        "changes": {},
    },
}


def as_date(value):
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def art(spec_id, cited_rev, canonicalization, sections, snapshot):
    return {
        "spec_id": spec_id,
        "cited_rev": cited_rev,
        "canonicalization": canonicalization,
        "sections": sections,
        "snapshot": snapshot,
    }


def currency(artifact, specs=SPECS):
    """Return (status, reason, detail). status is 'current' or 'reissueRequired'."""
    if not isinstance(artifact, dict):
        return "unknown", "malformedArtifact", "artifact is not an object"

    spec = specs.get(artifact.get("spec_id"))
    if spec is None:
        return "unknown", "unknownSpec", "no manifest entry for %r" % (artifact.get("spec_id"),)

    snap = as_date(artifact.get("snapshot"))
    if snap is None:
        return "unknown", "unknownSnapshot", "snapshot missing or not YYYY-MM-DD"

    # Status before expiry: an obsoleted spec is not citable however recent it is.
    if spec.get("status") != "I-D":
        return "obsolete", "obsoleteSpec", "manifest status is %r" % (spec.get("status"),)

    expiry = as_date(spec.get("expiry"))
    if expiry is None:
        return "unknown", "unknownExpiry", "manifest expiry missing or unparseable"
    if snap > expiry:
        return "expired", "expired", "snapshot %s after expiry %s" % (snap, expiry)

    cited = artifact.get("cited_rev")
    if not isinstance(cited, int) or isinstance(cited, bool):
        return "unknown", "noRevisionCited", "cited_rev missing or not an integer"

    canon = spec.get("canonicalization") or {}
    canon_by_rev = {int(k): v for k, v in canon.items()}
    if cited not in canon_by_rev:
        return "unknown", "unknownRevision", "revision %s is not in the manifest history" % cited
    current = spec.get("current_rev")
    if not isinstance(current, int) or cited > current:
        return "unknown", "revisionInFuture", "cited %s > current %s" % (cited, current)
    declared = canon_by_rev[cited]

    sections = artifact.get("sections")
    if not isinstance(sections, list) or not sections:
        return "unknown", "noSectionsDeclared", "artifact declares no sections"
    known = set(spec.get("sections") or [])
    bad = [s for s in sections if s not in known]
    if bad:
        return "unknown", "unknownSection", "sections not in manifest: %s" % ",".join(map(str, bad))

    declared = canon.get(str(cited))
    if declared != artifact.get("canonicalization"):
        return "unknown", "canonicalizationUndeclared", (
            "artifact says %r, manifest rev %s says %r"
            % (artifact.get("canonicalization"), cited, declared))

    # A digest whose canonicalization changed after the cited revision is
    # incomparable with anything computed under the current one.
    if canon_by_rev.get(current) != declared:
        touched = any(DIGEST_SECTION in (spec.get("changes") or {}).get(r, set())
                      for r in range(cited + 1, current + 1))
        if touched:
            return "reissueRequired", "digestChanged", (
                "canonicalization %r -> %r after rev %s"
                % (declared, canon_by_rev.get(current), cited))

    changed = set()
    for r in range(cited + 1, current + 1):
        changed |= set((spec.get("changes") or {}).get(r, set()))
    affected = sorted(set(sections) & changed)
    if affected:
        return "reissueRequired", "affectedSection", (
            "revision(s) after the cited revision touched: " + ", ".join(map(str, affected)))

    note = "no revision after the cited revision touched these sections"
    return "current", "-", note


def check_bundle(artifacts, specs=SPECS):
    """All artifacts must be current; the first offender is named."""
    bad = [(i, currency(a, specs)) for i, a in enumerate(artifacts)]
    offenders = [(i, st, rs, det) for i, (st, rs, det) in bad if st != "current"]
    if not offenders:
        return "current", "-", "all %d artifacts current" % len(artifacts)
    i, st, rs, det = offenders[0]
    return "blocked", "artifact[%d] %s/%s" % (i, rs, det), ""


def check(name, fn):
    return name, fn


def _load_demo17():
    path = Path(__file__).with_name("demo17_claim_quote_gap.py")
    spec = importlib.util.spec_from_file_location("demo17_claim_quote_gap", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --------------------------------------------------------------------- checks

def c1_current_revision():
    st, rs, det = currency(art("draft-exa-agent-digest", 2,
                              "sha256:target-included-v2", ["5"], "2026-12-20"))
    ok = st == "current"
    return ok, "cite current rev 2, snapshot before expiry -> %s/%s" % (st, rs), st, rs


def c2_digest_changed():
    """The realistic failure: exact quote from rev 1, rev 2 changed the digest."""
    st, rs, det = currency(art("draft-exa-agent-digest", 1,
                              "sha256:target-included", ["5"], "2026-12-20"))
    ok = st == "reissueRequired" and rs == "digestChanged"
    return ok, "cite rev 1 after a digest change -> %s/%s" % (st, rs), st, rs


def c3_untouched_section():
    """Newer revision exists but does not touch the cited section."""
    st, rs, det = currency(art("draft-exa-agent-directive", 1, "jws-det",
                              ["5"], "2026-12-20"))
    ok = st == "current" and rs == "-"
    return ok, "rev 2 changed section 11 only, cite rev 1 section 5 -> %s/%s" % (st, rs), st, rs


def c4_affected_section():
    st, rs, det = currency(art("draft-exa-agent-directive", 1, "jws-det",
                              ["11"], "2026-12-20"))
    ok = st == "reissueRequired" and rs == "affectedSection"
    return ok, "rev 2 changed section 11, cite it -> %s/%s" % (st, rs), st, rs


def c5_expired():
    st, rs, det = currency(art("draft-exa-agent-digest", 2,
                              "sha256:target-included-v2", ["5"], "2027-07-01"))
    ok = st == "expired" and rs == "expired"
    return ok, "snapshot 2027-07-01 after 2027-06-18 expiry -> %s/%s" % (st, rs), st, rs


def c6_expiry_boundary():
    """Expiry inclusive: a snapshot equal to it is still current."""
    st, rs, det = currency(art("draft-exa-agent-digest", 2,
                              "sha256:target-included-v2", ["5"], "2027-06-18"))
    ok = st == "current"
    return ok, "snapshot == expiry date -> %s/%s" % (st, rs), st, rs


def c7_bad_snapshot():
    st, rs, det = currency(art("draft-exa-agent-digest", 2,
                              "sha256:target-included-v2", ["5"], "20/12/2026"))
    ok = st == "unknown" and rs == "unknownSnapshot"
    return ok, "unparseable snapshot -> %s/%s" % (st, rs), st, rs


def c8_unknown_spec():
    st, rs, det = currency(art("draft-exa-unknown", 1, "jws-det", ["5"], "2026-12-20"))
    ok = st == "unknown" and rs == "unknownSpec"
    return ok, "spec id not in manifest -> %s/%s" % (st, rs), st, rs


def c9_unknown_revision():
    st, rs, det = currency(art("draft-exa-agent-digest", 9,
                              "sha256:target-included-v2", ["5"], "2026-12-20"))
    ok = st == "unknown" and rs == "unknownRevision"
    return ok, "rev 9 not in manifest -> %s/%s" % (st, rs), st, rs


def c10_revision_in_future():
    st, rs, det = currency(art("draft-exa-agent-digest", 3,
                              "sha256:target-included-v2", ["5"], "2026-12-20"))
    ok = st == "unknown" and rs == "revisionInFuture"
    return ok, "cite rev 3 while current is 2 -> %s/%s" % (st, rs), st, rs


def c11_no_sections():
    st, rs, det = currency(art("draft-exa-agent-digest", 2,
                              "sha256:target-included-v2", [], "2026-12-20"))
    ok = st == "unknown" and rs == "noSectionsDeclared"
    return ok, "no sections declared -> %s/%s" % (st, rs), st, rs


def c12_unknown_section():
    st, rs, det = currency(art("draft-exa-agent-digest", 2,
                              "sha256:target-included-v2", ["9"], "2026-12-20"))
    ok = st == "unknown" and rs == "unknownSection"
    return ok, "section 9 not in manifest -> %s/%s" % (st, rs), st, rs


def c13_malformed_artifact():
    st, rs, det = currency(None)
    ok = st == "unknown" and rs == "malformedArtifact"
    return ok, "artifact is None -> %s/%s" % (st, rs), st, rs


def c14_determinism():
    a = art("draft-exa-agent-digest", 1, "sha256:target-included", ["5"], "2026-12-20")
    first = currency(a)
    second = currency(a)
    ok = first == second
    return ok, "same input twice -> identical %s/%s" % first[:2], "-", "-"


def c15_obsolete_spec():
    st, rs, det = currency(art("draft-exa-agent-obsoleted", 1, "jws-det",
                              ["5"], "2026-12-20"))
    ok = st == "obsolete" and rs == "obsoleteSpec"
    return ok, "obsoleted spec -> %s/%s" % (st, rs), st, rs


def c16_bundle_mixed():
    artifacts = [
        art("draft-exa-agent-digest", 2, "sha256:target-included-v2", ["5"], "2026-12-20"),
        art("draft-exa-agent-directive", 1, "jws-det", ["11"], "2026-12-20"),
    ]
    st, rs, det = check_bundle(artifacts)
    ok = st == "blocked" and "artifact[1]" in rs and "affectedSection" in rs
    return ok, "one stale in a two-artifact bundle -> %s" % rs, st, rs


def c17_canonicalization_mismatch():
    """Artifact claims the rev 2 canonicalization but cites rev 1: undeclared."""
    st, rs, det = currency(art("draft-exa-agent-digest", 1,
                              "sha256:target-included-v2", ["5"], "2026-12-20"))
    ok = st == "unknown" and rs == "canonicalizationUndeclared"
    return ok, "claimed canon not defined for cited rev -> %s/%s" % (st, rs), st, rs


def c18_multi_section_change():
    st, rs, det = currency(art("draft-exa-agent-digest", 2,
                              "sha256:target-included-v2", ["5", "7.2"], "2026-12-20"))
    ok = st == "current"
    return ok, "current rev cites the two sections it changed -> %s/%s" % (st, rs), st, rs


def c19_second_spec_boundary():
    st, rs, det = currency(art("draft-exa-agent-directive", 2, "jws-det",
                              ["5"], "2027-06-21"))
    ok = st == "current" and rs == "-"
    return ok, "second spec at its own expiry -> %s/%s" % (st, rs), st, rs


def c20_ignored_newer_revision():
    """A newer revision exists and is current, but the artifact cites the older
    one for a section that did not change and under the same canonicalization."""
    st, rs, det = currency(art("draft-exa-agent-directive", 1, "jws-det",
                              ["5"], "2026-12-20"))
    ok = st == "current"
    return ok, "cite rev 1 for untouched section 5, rev 2 current -> %s/%s" % (st, rs), st, rs


def c21_defense_in_depth():
    """demo17 passes on the pinned rev-1 text; currency refuses the same artifact."""
    try:
        m = _load_demo17()
    except Exception as exc:  # pragma: no cover - environment problem, not a finding
        return False, "could not import demo17: %s" % exc, "", ""
    rev1_text = ("Action Digest: canonical hash of tool name and arguments, "
                 "without the target identifier.")
    store = {"spec1-sec5": rev1_text}
    pins = m.build_store(store)
    index = m.build_index(store)
    claim = "The draft states: " + rev1_text
    status, reason, cite, note = m.evaluate(claim, rev1_text, ["spec1-sec5-c01"],
                                           store, pins, index)
    surface_ok = status == "supported"
    st, rs, det = currency(art("draft-exa-agent-digest", 1,
                              "sha256:target-included", ["5"], "2026-12-20"))
    ok = surface_ok and st == "reissueRequired" and rs == "digestChanged"
    return ok, ("demo17 %s/%s on the pinned rev-1 text; currency %s/%s"
                % (status, reason, st, rs)), st, rs


CHECKS = [
    check("C1  current revision, snapshot before expiry", c1_current_revision),
    check("C2  digest changed after the cited revision", c2_digest_changed),
    check("C3  newer revision exists, cited section untouched", c3_untouched_section),
    check("C4  newer revision touched the cited section", c4_affected_section),
    check("C5  snapshot after expiry", c5_expired),
    check("C6  snapshot equal to expiry (inclusive)", c6_expiry_boundary),
    check("C7  unparseable snapshot", c7_bad_snapshot),
    check("C8  spec id not in manifest", c8_unknown_spec),
    check("C9  revision not in manifest history", c9_unknown_revision),
    check("C10 cited revision in the future", c10_revision_in_future),
    check("C11 artifact declares no sections", c11_no_sections),
    check("C12 section not in manifest", c12_unknown_section),
    check("C13 malformed artifact", c13_malformed_artifact),
    check("C14 determinism: same input twice", c14_determinism),
    check("C15 obsoleted spec", c15_obsolete_spec),
    check("C16 bundle with one stale artifact", c16_bundle_mixed),
    check("C17 claimed canonicalization not defined for cited rev", c17_canonicalization_mismatch),
    check("C18 current revision citing the sections it changed", c18_multi_section_change),
    check("C19 second spec at its own expiry", c19_second_spec_boundary),
    check("C20 older revision current for an untouched section", c20_ignored_newer_revision),
    check("C21 defense in depth: demo17 passes, currency refuses", c21_defense_in_depth),
]


def main():
    print("demo18_source_currency.py -- source currency: the gate the quote check cannot see")
    print("  manifest entries: %d  (trusted input, as demo17's pins are)" % len(SPECS))
    print("  output: current | reissueRequired | obsolete | expired | unknown")
    print("  fixtures are SYNTHETIC ids/strings, exercising the mechanism only")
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
    print("LIMIT the manifest is trusted input: a manifest that is itself stale")
    print("  cannot be detected here, only by an out-of-band refresh.")
    print("LIMIT a revision that changes text but not a listed section id is invisible;")
    print("  the manifest must map revisions to sections or this gate is blind.")
    print("LIMIT no text, no signatures, no network: this is a gate over declared")
    print("  metadata, not an evidence collector.")
    print("LIMIT synthetic fixtures: the mechanism is tested, not any real draft.")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())