#!/usr/bin/env python3
"""demo16_retrieval_citation_ledger.py — a toy ledger that refuses to treat a
retrieved passage as evidence for a claim.

Scope: stdlib-only, deterministic, no network, no model calls. It models one
failure mode from autonomous/research/03_RESEARCH_NOTES.md: "Retrieval returned
it, so the claim is supported." (No: passage != claim; provenance must join
them.) The ledger checks provenance (pinned document digest, chunk digests
recomputed from the stored document, offset bounds, chunk digest pinned in the
index) and binding (the claim must quote the exact span of a chunk that was
returned AND verified). A passage without a binding is reported as
"unverified", never as "supported".

What this does NOT do — stated up front, asserted by the LIMIT lines:
  * It does not decide whether a quoted claim is true or entailed by the span.
    It answers "is this claim tied to verified text?", not "is it true?".
  * The document store is in-memory; there is no disk, no permissions model,
    and no trusted time. The pin is a stand-in for a manifest supplied out of
    band (release artifact, signed manifest, hash from a review record).
  * Chunking is paragraph-based and naive. No embeddings, no ranking, no
    dedup, no multi-hop synthesis. Retrieval is a supplied list of chunk ids.
  * Text is Unicode strings hashed as UTF-8; no byte-level normalization
    (NFC/NFKC) and no locale handling.

Run: python3 demo16_retrieval_citation_ledger.py
Exit 0 only if every check passes.
"""

import hashlib
import sys

LIMITATIONS = [
    "LIMIT no entailment: a claim that quotes the span verbatim is 'supported' "
    "even if the span does not say what the claim says. Provenance is not truth.",
    "LIMIT in-memory store: no disk, permissions, or trusted time; the pin stands "
    "in for an out-of-band manifest.",
    "LIMIT naive chunking: paragraphs only, no embeddings/ranking/dedup; "
    "retrieval is a supplied chunk-id list, not a search.",
    "LIMIT text-level: UTF-8 hashing of a canonicalized string; no NFC/NFKC, no "
    "locale handling, no binary or encoded documents.",
]


# --------------------------------------------------------------------------
# Hashing and canonicalization
# --------------------------------------------------------------------------

def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(text: str) -> str:
    """Normalize line endings and a leading BOM so the same document has one
    digest regardless of how it was transported."""
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def doc_hash(store, doc_id: str) -> str:
    return sha(canonical(store[doc_id]))


# --------------------------------------------------------------------------
# Index construction
# --------------------------------------------------------------------------

def paragraphs(text: str):
    """Yield (start, end) char spans for each non-empty paragraph."""
    out = []
    pos = 0
    for para in text.split("\n\n"):
        if not para.strip():
            pos += len(para) + 2  # skip the blank line(s) after it
            continue
        i = text.find(para, pos)
        if i < 0:
            raise ValueError("paragraph not found in text")
        out.append((i, i + len(para)))
        pos = i + len(para)
    return out


def build_index(text: str, doc_id: str):
    """Build chunk entries from a document. Raises on an empty document."""
    if not text.strip():
        raise ValueError(f"empty document: {doc_id}")
    text = canonical(text)
    digest = sha(text)
    entries = []
    for n, (start, end) in enumerate(paragraphs(text), 1):
        chunk = text[start:end]
        entries.append({
            "chunkId": f"{doc_id}-c{n:02d}",
            "docId": doc_id,
            "start": start,
            "end": end,
            "text": chunk,
            "textHash": sha(chunk),
            "docHash": digest,
            "seq": n,
        })
    return entries


# --------------------------------------------------------------------------
# Verification
# --------------------------------------------------------------------------

def verify_chunk(entry, store, pins):
    """Return (ok, reason). Order matters: pin before bytes, so a document the
    pin does not cover can never be verified by any index entry."""
    doc_id = entry["docId"]
    if doc_id not in store:
        return False, "documentMissing"
    if pins.get(doc_id) != doc_hash(store, doc_id):
        return False, "pinMismatch"
    text = canonical(store[doc_id])
    start, end = entry["start"], entry["end"]
    if not (0 <= start < end <= len(text)):
        return False, "offsetInvalid"
    if entry["text"] != text[start:end]:
        return False, "chunkDigestMismatch"
    if sha(entry["text"]) != entry["textHash"]:
        return False, "chunkDigestMismatch"
    if entry["docHash"] != sha(text):
        return False, "documentDigestStale"
    return True, ""


class Result:
    def __init__(self, status, reason, citations, notes):
        self.status = status
        self.reason = reason
        self.citations = citations
        self.notes = notes

    def key(self):
        return (self.status, self.reason, tuple(self.citations), tuple(self.notes))

    def line(self):
        cit = ",".join(self.citations) if self.citations else "-"
        return f"  status={self.status} reason={self.reason or '-'} cites={cit}"


def evaluate(request, store, pins, index_by_id):
    """Return a Result. Never raises on bad input: it fails closed."""
    ids = request.get("chunkIds") or []
    claim = request.get("claim") or {}

    if not ids:
        return Result("unverified", "noProvenance", [], ["request carries no chunks"])
    if len(set(ids)) != len(ids):
        return Result("rejected", "requestRejected", [], ["duplicate chunk ids in request"])

    verified = []
    for cid in ids:
        entry = index_by_id.get(cid)
        if entry is None:
            return Result("unverified", "chunkMissing", [], [f"chunk {cid} not in index"])
        ok, why = verify_chunk(entry, store, pins)
        if not ok:
            return Result("unverified", why, [], [f"chunk {cid}: {why}"])
        verified.append(entry)

    quote = claim.get("quote") or ""
    ids = [e["chunkId"] for e in verified]
    if not quote.strip():
        return Result("unverified", "noBinding", ids, ["claim has no quote"])

    same_doc = [e for e in verified if e["docId"] == claim.get("quoteDocId")]
    if not same_doc:
        return Result("unverified", "quoteDocNotReturned", ids,
                      [f"quote document {claim.get('quoteDocId')} not among returned chunks"])
    if not any(e["text"] == quote for e in same_doc):
        return Result("unverified", "quoteNotExactSpan", ids,
                      ["claim quote is not an exact span of any returned chunk"])
    return Result("supported", "", [e["chunkId"] for e in same_doc if e["text"] == quote], [])


# --------------------------------------------------------------------------
# Fixtures (synthetic, not from the book)
# --------------------------------------------------------------------------

DOC_A = """The battery holds 54 watt-hours when new. After two hundred charge cycles it holds about 51.

Charging above 80 percent in a hot room is what most often shortens a pack's life."""

DOC_B = """The vendor's service bulletin lists a firmware update for the charging controller.

The update is not available for units manufactured before 2021."""

STORE = {"doc-a": DOC_A, "doc-b": DOC_B}
PINS = {"doc-a": sha(DOC_A), "doc-b": sha(DOC_B)}
INDEX_A = build_index(DOC_A, "doc-a")
INDEX_B = build_index(DOC_B, "doc-b")
INDEX = {e["chunkId"]: e for e in INDEX_A + INDEX_B}

BAD_STORE = dict(STORE)
BAD_STORE["doc-a"] = DOC_A.replace("54 watt-hours", "55 watt-hours")


def req(chunk_ids, quote, quote_doc, claim_id="c1"):
    return {"requestId": "r1", "queryId": "q1", "chunkIds": chunk_ids,
            "claim": {"claimId": claim_id, "claimText": "see note",
                      "quote": quote, "quoteDocId": quote_doc}}


CASES = []


def case(name, fn):
    CASES.append((name, fn))


def show(name, fn, expect=None):
    """Runner helper: fn returns a Result; expect is an optional (status, reason)."""
    res = fn()
    ok = True
    if expect is not None:
        ok = (res.status, res.reason) == expect
    detail = res.line()
    for n in res.notes:
        detail += f" | {n}"
    print(f"{'PASS' if ok else 'FAIL'} {name}\n{detail}")
    if expect is not None and not ok:
        print(f"     expected status={expect[0]} reason={expect[1]}")
    return ok


# --- G: the store and the index are the same document ----------------------

def g1():
    return evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"), STORE, PINS, INDEX)


def g2():
    rebuilt = {e["chunkId"]: e for e in build_index(DOC_A, "doc-a")}
    same = all(rebuilt[k] == v for k, v in INDEX.items() if k.startswith("doc-a"))
    return Result("checkPassed" if same else "checkFailed",
                  "" if same else "indexMismatch",
                  ["doc-a-c01"] if same else [], ["roundtrip rebuild identical" if same else "rebuild differs"])


def g3():
    crlf = DOC_A.replace("\n", "\r\n")
    s = {"doc-a": crlf}
    p = {"doc-a": sha(DOC_A)}
    r = evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"), s, p,
                 {e["chunkId"]: e for e in build_index(crlf, "doc-a")})
    ok = (r.status, r.reason) == ("supported", "")
    return Result("checkPassed" if ok else "checkFailed", r.reason, r.citations,
                  ["CRLF store verified against LF pin"] if ok else ["CRLF store failed"])


def g4():
    try:
        build_index("", "doc-empty")
    except ValueError:
        return Result("checkPassed", "", [], ["empty document rejected at index time"])
    return Result("checkFailed", "indexBuiltOnEmpty", [], ["empty document was accepted"])


# --- V: normal operation ----------------------------------------------------

def v1():
    return evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"), STORE, PINS, INDEX)


def v2():
    return evaluate(req(["doc-a-c01", "doc-a-c02"], DOC_A.split("\n\n")[1], "doc-a"),
                    STORE, PINS, INDEX)


def v3():
    # Same retrieval, different claim, no quote: the passage is not the claim.
    r = evaluate(req(["doc-a-c01"], "", "doc-a", claim_id="c2"), STORE, PINS, INDEX)
    return r


def v4():
    # Same retrieval, claim with a quote from the other document.
    return evaluate(req(["doc-a-c01"], DOC_B.split("\n\n")[0], "doc-b"),
                    STORE, PINS, INDEX)


# --- V: the binder ----------------------------------------------------------

def v5():
    # Quote is a proper substring of the cited paragraph, not the span.
    para = DOC_A.split("\n\n")[0]
    return evaluate(req(["doc-a-c01"], para[:40], "doc-a"), STORE, PINS, INDEX)


def v6():
    # Quote from a chunk in the same document that was not returned.
    return evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[1], "doc-a"),
                    STORE, PINS, INDEX)


def v7():
    # Empty quote, whitespace-only quote, missing quote field.
    r1 = evaluate(req(["doc-a-c01"], "", "doc-a"), STORE, PINS, INDEX)
    r2 = evaluate(req(["doc-a-c01"], "   ", "doc-a"), STORE, PINS, INDEX)
    r3 = evaluate({"requestId": "r9", "queryId": "q9", "chunkIds": ["doc-a-c01"],
                   "claim": {"claimId": "c3", "claimText": "x", "quoteDocId": "doc-a"}},
                  STORE, PINS, INDEX)
    ok = (r1.status, r2.status, r3.status) == ("unverified", "unverified", "unverified")
    return Result("checkPassed" if ok else "checkFailed", "" if ok else "bindingNotClosed",
                 [], [f"empty={r1.reason} whitespace={r2.reason} absent={r3.reason}"])


def v8():
    # Claim quotes a span in a document that was verified but is not in the request.
    return evaluate(req(["doc-a-c01"], DOC_B.split("\n\n")[0], "doc-b"),
                    STORE, PINS, INDEX)


# --- V: the index is not the trust anchor ------------------------------------

def v9():
    # Store replaced with a same-length different document, pin still old.
    swapped = dict(STORE)
    swapped["doc-a"] = "x" * len(DOC_A)
    return evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"),
                    swapped, PINS, INDEX)


def v10():
    # Store deleted.
    s = {k: v for k, v in STORE.items() if k != "doc-a"}
    return evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"),
                    s, PINS, INDEX)


def v11():
    # Index built from an older revision; store is the newer one; pin is the new one.
    old = build_index(DOC_A.replace("54 watt-hours", "50 watt-hours"), "doc-a")
    return evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"),
                    STORE, PINS, {e["chunkId"]: e for e in old})


def v12():
    # Index updated to the tampered store too, pin not updated: pin still wins.
    tampered_index = {e["chunkId"]: e for e in build_index(BAD_STORE["doc-a"], "doc-a")}
    return evaluate(req(["doc-a-c01"], BAD_STORE["doc-a"].split("\n\n")[0], "doc-a"),
                    BAD_STORE, PINS, tampered_index)


def v13():
    # Pin missing for the document in the index: fail closed.
    p = {"doc-b": PINS["doc-b"]}
    return evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"),
                    STORE, p, INDEX)


def v14():
    # Index entry whose stored text digest disagrees with its own text.
    bad = {e["chunkId"]: dict(e) for e in INDEX.values()}
    bad["doc-a-c01"]["textHash"] = sha("something else")
    return evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"),
                    STORE, PINS, bad)


def v15():
    # Crafted index entry with offsets past the end of the document.
    bad = {e["chunkId"]: dict(e) for e in INDEX.values()}
    bad["doc-a-c02"]["end"] = len(DOC_A) + 100
    return evaluate(req(["doc-a-c02"], DOC_A.split("\n\n")[1], "doc-a"),
                    STORE, PINS, bad)


def v16():
    # Chunk id absent from the index.
    return evaluate(req(["doc-a-c99"], DOC_A.split("\n\n")[0], "doc-a"),
                    STORE, PINS, INDEX)


def v17():
    # Duplicate chunk ids in the request.
    return evaluate(req(["doc-a-c01", "doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"),
                    STORE, PINS, INDEX)


def v18():
    # Request with no chunks at all.
    return evaluate(req([], DOC_A.split("\n\n")[0], "doc-a"), STORE, PINS, INDEX)


# --- recovery ---------------------------------------------------------------

def r1():
    # Fix the store back to the pinned text and rebuild the index: supported.
    fixed = {e["chunkId"]: e for e in build_index(DOC_A, "doc-a")}
    fixed.update({e["chunkId"]: e for e in INDEX_B})
    return evaluate(req(["doc-a-c01"], DOC_A.split("\n\n")[0], "doc-a"),
                    STORE, PINS, fixed)


def r2():
    # Determinism: the same inputs produce the same result tuple twice.
    a = evaluate(req(["doc-a-c01", "doc-a-c02"], DOC_A.split("\n\n")[1], "doc-a"),
                 STORE, PINS, INDEX)
    b = evaluate(req(["doc-a-c01", "doc-a-c02"], DOC_A.split("\n\n")[1], "doc-a"),
                 STORE, PINS, INDEX)
    ok = a.key() == b.key()
    return Result("checkPassed" if ok else "checkFailed", "" if ok else "nonDeterministic",
                 a.citations, ["two runs identical" if ok else "runs differ"])


def main():
    print("demo16_retrieval_citation_ledger.py — toy ledger: passage != evidence")
    print(f"  doc-a pin {PINS['doc-a'][:16]}...  chunks {[e['chunkId'] for e in INDEX_A]}")
    print(f"  doc-b pin {PINS['doc-b'][:16]}...  chunks {[e['chunkId'] for e in INDEX_B]}")
    print("  trust anchor = pin (out-of-band manifest); the index is not trusted")
    print()

    results = []

    def add(name, fn, expect=None):
        results.append(show(name, fn, expect))

    add("G1 roundtrip: index rebuilt from store is identical", g2,
        ("checkPassed", ""))
    add("G2 CRLF transport does not change the digest", g3, ("checkPassed", ""))
    add("G3 empty document rejected at index time", g4, ("checkPassed", ""))
    add("V1 good document, exact quote, verified span -> supported", v1,
        ("supported", ""))
    add("V2 two chunks, quote the second -> supported", v2, ("supported", ""))
    add("V3 same retrieval, claim without a quote -> unverified/noBinding", v3,
        ("unverified", "noBinding"))
    add("V4 quote from a document not in the request -> unverified/quoteDocNotReturned", v4,
        ("unverified", "quoteDocNotReturned"))
    add("V5 quote is a substring, not the cited span -> unverified/quoteNotExactSpan", v5,
        ("unverified", "quoteNotExactSpan"))
    add("V6 quote from a non-returned chunk in the same document -> quoteNotExactSpan", v6,
        ("unverified", "quoteNotExactSpan"))
    add("V7 empty/whitespace/absent quotes all fail closed", v7, ("checkPassed", ""))
    add("V8 quote document not returned at all -> quoteDocNotReturned", v8,
        ("unverified", "quoteDocNotReturned"))
    add("V9 replaced document, same length, stale pin -> pinMismatch", v9,
        ("unverified", "pinMismatch"))
    add("V10 deleted document -> documentMissing", v10, ("unverified", "documentMissing"))
    add("V11 stale index (older revision) -> chunkDigestMismatch", v11,
        ("unverified", "chunkDigestMismatch"))
    add("V12 tampered store AND tampered index, stale pin -> pinMismatch", v12,
        ("unverified", "pinMismatch"))
    add("V13 unpinned document -> pinMismatch (fail closed)", v13,
        ("unverified", "pinMismatch"))
    add("V14 index textHash disagrees with its own text -> chunkDigestMismatch", v14,
        ("unverified", "chunkDigestMismatch"))
    add("V15 offset past end of document -> offsetInvalid", v15,
        ("unverified", "offsetInvalid"))
    add("V16 chunk id absent from index -> chunkMissing", v16,
        ("unverified", "chunkMissing"))
    add("V17 duplicate chunk ids -> rejected/requestRejected", v17,
        ("rejected", "requestRejected"))
    add("V18 request with no chunks -> unverified/noProvenance", v18,
        ("unverified", "noProvenance"))
    add("R1 restore pinned store and rebuild index -> supported (recovery)", r1,
        ("supported", ""))
    add("R2 determinism: two runs produce the same result tuple", r2, ("checkPassed", ""))

    passed = sum(1 for ok in results if ok)
    print()
    print(f"{passed}/{len(results)} executable pass, {len(results) - passed} fail")
    print()
    for line in LIMITATIONS:
        print(line)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())