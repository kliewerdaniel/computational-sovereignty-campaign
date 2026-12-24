#!/usr/bin/env python3
"""demo17_claim_quote_gap.py -- claim vs. passage: the surface half of type B

demo16 binds a quote to a pinned digest: the passage is the cited span in a
document whose digest was pinned before retrieval. This demo adds the other half
of the A/B split (type B = the claim is not what the cited source says): after the
quote is bound, does the CLAIM agree with the passage on the surface?

What it checks, in order, and fails closed on any failure:
  1. binding: the quote must be exactly one returned chunk, in a document whose
     pin matches (same class of refusal as demo16: noBinding, quoteDocNotReturned,
     pinMismatch, quoteNotExactSpan)
  2. quote present in the claim text (a verifier can only re-check a quote that
     is actually in the claim) -> quoteNotInClaim
  3. numbers in the claim all appear in the passage -> gapNumberMismatch
  4. named entities in the claim all appear in the passage -> gapEntityMismatch

What it does NOT check: entailment. "Surface match" is necessary, not sufficient;
paraphrase, hedging, scope and negation are not read. An LLM judge has the same
failure mode it is meant to catch. Every fixture string below is SYNTHETIC and
invented to exercise the mechanism, not a claim about any real paper.

stdlib only, deterministic, no network, no disk writes.
"""
import hashlib
import re
import sys
from collections import Counter

# ---------------------------------------------------------------- pinned store

DOCS = {
    "doc-a": ("Model X scored 71.3% on the synthetic control benchmark in 2023, using 8 GPUs.\n"
              "The same model ran on a single consumer GPU."),
    "doc-b": ("Model Y scored 90.0% on the synthetic control benchmark in 2024.\n"
              "Model Y required a data center GPU."),
    "doc-c": "Model Z scored 55.0% on the synthetic control benchmark in 2022.",
    # doc-d exists only for the entity-format case; kept separate so the fixtures
    # stay one-idea-per-document.
    "doc-d": "Model X-7 was evaluated with the MMLU probe in 2023.",
}


def canonical(text):
    return text.replace("\r\n", "\n")


def sha256(text):
    return hashlib.sha256(canonical(text).encode("utf-8")).hexdigest()


def build_store(docs):
    """Pinned manifest: doc id -> sha256 of the canonical text (out-of-band stand-in)."""
    return {doc_id: sha256(text) for doc_id, text in docs.items()}


def split_chunks(text):
    """Sentences are the index units; a quote must be a whole chunk, never a
    sub-span, so 'quoted something else in the paragraph' refuses."""
    text = canonical(text).strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def build_index(store):
    """Rebuild the index from the pinned store. The index is never trusted; it is
    derived, and rebuilding must be identical."""
    index = {}
    for doc_id, text in store.items():
        for n, chunk in enumerate(split_chunks(text), start=1):
            index[f"{doc_id}-c{n:02d}"] = (doc_id, chunk)
    return index


def index_fingerprint(index):
    return hashlib.sha256(
        "\n".join(f"{k}|{v[0]}|{v[1]}" for k, v in sorted(index.items())).encode("utf-8")
    ).hexdigest()


# ------------------------------------------------------------------ text checks

NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
STOPWORDS = {
    "the", "this", "that", "these", "those", "it", "its", "in", "on", "at", "for",
    "we", "our", "their", "there", "then", "also", "however", "moreover", "a", "an",
}
MULTI_WORD = re.compile(r"\b[A-Z][a-z]+(?:[ -][A-Z][a-z]+)+\b")
HYPHEN_PROP = re.compile(r"\b[A-Z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)+\b")
ALL_CAPS = re.compile(r"\b[A-Z][A-Z0-9]{2,}\b")


def norm_entity(e):
    return re.sub(r"\s+", "-", e.strip().lower())


def numbers(text):
    """Numeric literals as multiset tokens: '71.3%' -> '71.3', '1,200' -> '1200'.
    Hyphenated tokens (Pythia-7, X-7) are masked first so an entity's internal
    digit is not mistaken for a number."""
    text = re.sub(r"\b[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+\b", " ", text)
    out = []
    for raw in NUM_RE.findall(text):
        tok = raw.replace(",", "").rstrip("%")
        if tok:
            out.append(tok)
    return Counter(out)


def entities(text):
    """Named-entity candidates: multiword proper nouns, hyphenated proper nouns
    (X-7, GPT-4) and all-caps tokens (MMLU, GPU). Single common nouns are dropped;
    that is a known limit, not a claim about NLP entity recognition."""
    found = set()
    for pat in (MULTI_WORD, HYPHEN_PROP, ALL_CAPS):
        for m in pat.finditer(text):
            tok = norm_entity(m.group(0))
            if tok in STOPWORDS:
                continue
            if len(tok) < 2:
                continue
            found.add(tok)
    return found


def norm_ws(text):
    return re.sub(r"\s+", " ", text).strip()


# -------------------------------------------------------------------- evaluation

def evaluate(claim, quote, returned, store, pins, index):
    """Return (status, reason, cites, note). Any refusal is unverified."""
    if not returned:
        return "unverified", "noProvenance", "-", "request carries no chunks"

    # 1. binding: pins first, so a tampered store is caught by the pin even when
    #    the quote text happens to survive in it.
    for cid in returned:
        doc_id, _ = index[cid]
        if doc_id not in pins or pins[doc_id] != sha256(store.get(doc_id, "")):
            return "unverified", "pinMismatch", cid, f"chunk {cid}: pinMismatch"

    # 2. the quote must be one whole returned chunk
    matches = [cid for cid in returned if norm_ws(index[cid][1]) == norm_ws(quote)]
    if not matches:
        for cid in returned:
            doc_id, text = index[cid]
            if norm_ws(quote) in norm_ws(text):
                return "unverified", "quoteNotExactSpan", cid, \
                    "claim quote is a sub-span of a chunk, not the cited chunk"
        docs = {index[c][0] for c in returned}
        if docs and not any(norm_ws(quote) in norm_ws(index[c][1]) for c in returned):
            return "unverified", "quoteDocNotReturned", "-", \
                "quote document not among returned chunks"
        return "unverified", "quoteNotExactSpan", "-", "quote matches no returned chunk"
    cite = matches[0]

    # 3. the quote must be present in the claim text
    if norm_ws(quote).lower() not in norm_ws(claim).lower():
        return "unverified", "quoteNotInClaim", cite, "claim does not contain its quote"

    # 4. numbers in the claim must all be in the passage
    missing_nums = numbers(claim) - numbers(quote)
    if missing_nums:
        return "unverified", "gapNumberMismatch", cite, \
            "claim numbers not in passage: " + ", ".join(sorted(missing_nums))

    # 5. named entities in the claim must all be in the passage
    missing_ent = entities(claim) - entities(quote)
    if missing_ent:
        return "unverified", "gapEntityMismatch", cite, \
            "claim entities not in passage: " + ", ".join(sorted(missing_ent))

    extra_nums = numbers(quote) - numbers(claim)
    note = ""
    if extra_nums:
        note = ("passage carries " + str(sum(extra_nums.values())) +
                " numeric fact(s) the claim does not restate (allowed: a claim may be a subset)")
    return "supported", "-", cite, note


# ------------------------------------------------------------------------ checks

def check(name, fn):
    return name, fn


def g1_roundtrip():
    store = DOCS
    pins = build_store(store)
    index = build_index(store)
    again = build_index(store)
    ok = index_fingerprint(index) == index_fingerprint(again)
    return ok, f"index rebuilt identical ({len(index)} chunks, sha {index_fingerprint(index)[:12]})", "", ""


def g2_crlf_transport():
    store = {k: v.replace("\n", "\r\n") for k, v in DOCS.items()}
    pins = build_store(DOCS)  # pins computed from canonical LF text
    index = build_index(store)
    v1 = ("Model X scored 71.3% on the synthetic control benchmark in 2023, using 8 GPUs.")
    status, reason, cite, note = evaluate(v1, v1, ["doc-a-c01"], store, pins, index)
    ok = status == "supported" and pins["doc-a"] == sha256(DOCS["doc-a"])
    return ok, f"CRLF store, pin equal, V1 -> {status}/{reason}", status, reason


def g3_empty_document():
    store = dict(DOCS)
    store["doc-e"] = ""
    index = build_index(store)
    expected = sum(len(split_chunks(t)) for t in DOCS.values())
    ok = "doc-e-c01" not in index and len(index) == expected
    return ok, f"empty document contributes no chunks (index {len(index)} chunks == {expected})", "", ""


def v1_good():
    store = DOCS
    pins = build_store(store)
    index = build_index(store)
    quote = DOCS["doc-a"].split("\n")[0]
    claim = quote + " That is the number to quote."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c01"], store, pins, index)
    ok = status == "supported"
    return ok, f"exact quote, claim agrees on surface -> {status}", status, reason


def v2_number_added():
    """The quote is accurate; the claim appends a fabricated detail. This is the
    realistic B failure: a true quote wrapped around a false addition."""
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = DOCS["doc-a"].split("\n")[0]
    claim = quote + " The model was evaluated on 12 tasks."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c01"], store, pins, index)
    ok = status == "unverified" and reason == "gapNumberMismatch"
    return ok, f"claim adds 12 tasks the passage never states -> {status}/{reason}", status, reason


def v3_entity_added():
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = DOCS["doc-a"].split("\n")[0]
    claim = quote + " The model was trained on the Pythia-7 corpus."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c01"], store, pins, index)
    ok = status == "unverified" and reason == "gapEntityMismatch"
    return ok, f"claim adds Pythia-7 the passage never names -> {status}/{reason}", status, reason


def v4_year_added():
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = DOCS["doc-a"].split("\n")[0]
    claim = quote + " The benchmark ran in 2024."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c01"], store, pins, index)
    ok = status == "unverified" and reason == "gapNumberMismatch"
    return ok, f"claim adds 2024 the passage never states -> {status}/{reason}", status, reason


def v5_paraphrased_claim():
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = DOCS["doc-a"].split("\n")[0]
    claim = "A model scored 71.3% on the synthetic control benchmark in 2023, using 8 GPUs."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c01"], store, pins, index)
    ok = status == "unverified" and reason == "quoteNotInClaim"
    return ok, f"claim rephrases the quote instead of containing it -> {status}/{reason}", status, reason


def v6_quote_doc_not_returned():
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = DOCS["doc-c"]
    claim = quote + " That is the number to quote."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c01"], store, pins, index)
    ok = status == "unverified" and reason == "quoteDocNotReturned"
    return ok, f"quote from doc-c with only doc-a returned -> {status}/{reason}", status, reason


def v7_tamper_control():
    """The control that the checks are not vacuous: same length, one digit changed,
    pin not updated -> the pin must refuse before any text search."""
    tampered = dict(DOCS)
    tampered["doc-a"] = DOCS["doc-a"].replace("71.3%", "71.4%")
    pins = build_store(DOCS)          # stale pins, as in a real pre-retrieval manifest
    index = build_index(tampered)
    quote = DOCS["doc-a"].split("\n")[0]
    claim = quote + " That is the number to quote."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c01"], tampered, pins, index)
    ok = status == "unverified" and reason == "pinMismatch"
    return ok, f"same-length edit with stale pin -> {status}/{reason}", status, reason


def v8_no_chunks():
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = DOCS["doc-a"].split("\n")[0]
    claim = quote + " That is the number to quote."
    status, reason, cite, note = evaluate(claim, quote, [], store, pins, index)
    ok = status == "unverified" and reason == "noProvenance"
    return ok, f"empty request -> {status}/{reason}", status, reason


def v9_claim_adds_framing():
    """The claim may add attribution/framing around the quote; the quote must still
    be a contiguous substring of the claim."""
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = DOCS["doc-a"].split("\n")[0]
    claim = "According to the synthetic control description, " + quote + " In short."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c01"], store, pins, index)
    ok = status == "supported"
    return ok, f"quote embedded in a longer claim -> {status}/{reason}", status, reason


def v10_entity_formats():
    """All-caps acronym (MMLU) and hyphenated proper noun (X-7) must match."""
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = DOCS["doc-d"]
    claim = "According to the probe description, " + quote + " The authors agree."
    status, reason, cite, note = evaluate(claim, quote, ["doc-d-c01"], store, pins, index)
    ok = status == "supported"
    return ok, f"MMLU / X-7 matched in the claim -> {status}/{reason}", status, reason


def v11_second_chunk():
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = "The same model ran on a single consumer GPU."
    claim = quote + " That is the deployment note."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c02"], store, pins, index)
    ok = status == "supported"
    return ok, f"quote from the second chunk -> {status}/{reason}", status, reason


def v12_whitespace_normalisation():
    """A quote with extra whitespace/newlines still binds after normalization."""
    store, pins, index = DOCS, build_store(DOCS), build_index(DOCS)
    quote = "The same model  ran\non a single consumer GPU."
    claim = quote + " That is the deployment note."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c02"], store, pins, index)
    ok = status == "supported"
    return ok, f"extra whitespace/newlines in the quote -> {status}/{reason}", status, reason


def r1_recovery():
    """Restore the pinned store and rebuild the index: V1 must be supported again."""
    store = DOCS
    pins = build_store(store)
    index = build_index(store)
    quote = DOCS["doc-a"].split("\n")[0]
    claim = quote + " That is the number to quote."
    status, reason, cite, note = evaluate(claim, quote, ["doc-a-c01"], store, pins, index)
    ok = status == "supported"
    return ok, f"restored store + rebuilt index -> {status}/{reason}", status, reason


def r2_determinism():
    """Evaluate the whole executable suite twice and compare the result tuples."""
    cases = []
    for name, fn in CHECKS:
        if name.startswith("R"):
            continue
        cases.append(name)
    runs = []
    for _ in range(2):
        out = []
        for name in cases:
            fn = dict(CHECKS)[name]
            ok, detail, status, reason = fn()
            out.append((name, ok, status, reason, detail))
        runs.append(tuple(out))
    ok = runs[0] == runs[1]
    return ok, f"two full evaluations identical ({len(cases)} cases each)", "deterministic", ""


CHECKS = [
    check("G1 roundtrip: index rebuilt from store is identical", g1_roundtrip),
    check("G2 CRLF transport does not change the digest", g2_crlf_transport),
    check("G3 empty document rejected at index time", g3_empty_document),
    check("V1 good document, exact quote, claim agrees on surface -> supported", v1_good),
    check("V2 claim adds a number the passage lacks (12 tasks) -> gapNumberMismatch", v2_number_added),
    check("V3 claim adds an entity the passage lacks (Pythia-7) -> gapEntityMismatch", v3_entity_added),
    check("V4 claim adds a year the passage lacks (2024) -> gapNumberMismatch", v4_year_added),
    check("V5 claim rephrases instead of containing its quote -> quoteNotInClaim", v5_paraphrased_claim),
    check("V6 quote document not returned -> quoteDocNotReturned", v6_quote_doc_not_returned),
    check("T1 same-length tamper with stale pin -> pinMismatch (control: checks are not vacuous)", v7_tamper_control),
    check("V8 no chunks in the request -> noProvenance", v8_no_chunks),
    check("V9 claim adds framing around the quote -> supported", v9_claim_adds_framing),
    check("V10 all-caps acronym and hyphenated proper noun in the claim -> supported", v10_entity_formats),
    check("V11 quote from the second chunk -> supported", v11_second_chunk),
    check("V12 quote with extra whitespace/newlines -> supported", v12_whitespace_normalisation),
    check("R1 restore pinned store and rebuild index -> supported (recovery)", r1_recovery),
    check("R2 determinism: two full evaluations identical", r2_determinism),
]


def main():
    print("demo17_claim_quote_gap.py -- claim vs. passage: the surface half of type B")
    print(f"  docs pinned: {len(DOCS)}  chunks: {len(build_index(DOCS))}")
    print("  trust anchor = pin (out-of-band manifest); the index is rebuilt and never trusted")
    print("  fixtures are SYNTHETIC strings exercising the mechanism, not real claims")
    print()

    passed = failed = 0
    for name, fn in CHECKS:
        ok, detail, status, reason = fn()
        if ok:
            passed += 1
            print(f"PASS {name}")
        else:
            failed += 1
            print(f"FAIL {name}")
        print(f"  status={status} reason={reason or '-'} | {detail}")

    print()
    print(f"{passed}/{passed + failed} executable pass, {failed} fail")

    print()
    print("LIMIT no entailment: a claim that quotes the passage and matches every number")
    print("  and named entity is still only surface-matched; paraphrase, hedging, scope")
    print("  and negation are not read. Surface match is necessary, not sufficient.")
    print("LIMIT entity detection is a regex over capitalization/hyphens/all-caps; it is")
    print("  not a NER model and will miss some real entities and invent a few.")
    print("LIMIT numbers are literal tokens; 'about 71%' or '71 to 72%' is not understood.")
    print("LIMIT synthetic fixtures: the mechanism is tested, not any real citation.")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())