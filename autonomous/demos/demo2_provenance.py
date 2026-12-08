#!/usr/bin/env python3
"""Demo 2 — A passage is not a claim: provenance joiner.

Retrieval returns passages. Knowledge needs claims joined to their evidence.
This checker: each claim must cite a source id + an exact evidence span that
hash-matches the source text. Unsupported or misquoted claims FAIL — loudly.
Stdlib only. Run: python3 demo2_provenance.py
Companion: Computational Sovereignty (knowledge compilation), https://danielkliewer.com/sample
"""
import hashlib

SOURCES = {
    "site": "Systems that run on your hardware, and can prove what they did. Agent runtimes "
            "separate what a model proposes from what the machine is permitted to do.",
    "book": "Computational Sovereignty: Building Local-First AI Systems. 214 pages, 24 chapters, "
            "working code throughout. Run serious AI on hardware you own.",
}

def digest(text: str) -> str: return hashlib.sha256(text.encode()).hexdigest()[:16]

def check(claim: str, source_id: str, span: str) -> tuple[bool, str]:
    src = SOURCES.get(source_id)
    if src is None: return False, f"unknown source {source_id!r}"
    if span not in src: return False, "evidence span NOT FOUND in source (misquote or invention)"
    return True, f"span verified sha256:{digest(span)} in {source_id}"

CLAIMS = [
    ("Runtimes separate proposal from permission.", "site",
     "separate what a model proposes from what the machine is permitted to do"),
    ("The book has 24 chapters.", "book", "24 chapters"),
    ("The book has 40 chapters.", "book", "40 chapters"),                     # unsupported -> FAIL
    ("The book endorses a specific cloud vendor.", "book", "cloud vendor"),  # not in source -> FAIL
    ("Working code throughout.", "book", "working code throughout"),
]

if __name__ == "__main__":
    passed = 0
    for claim, sid, span in CLAIMS:
        ok, why = check(claim, sid, span)
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {claim}\n      -> {why}")
    print(f"\nsupported {passed}/{len(CLAIMS)} — failures are the point: unsupported claims do not ship.")
    assert passed == 3
    print("OK")
