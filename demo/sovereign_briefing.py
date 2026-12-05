#!/usr/bin/env python3
"""
sovereign_briefing.py — a governed local research loop.

One file. No dependencies beyond the Python standard library and a local
Ollama server. The agent may only act through a deterministic boundary:

  MODEL proposes        -> a JSON operation
  BOUNDARY decides      -> allowlist + schema + path checks; refuses are logged
  EXECUTOR runs         -> one operation, one result
  VALIDATOR measures    -> every claim's passage must appear, verbatim,
                           in the cited corpus file. Fail-closed.
  RECORD keeps          -> every decision appended to audit.jsonl with hashes.

Nothing here trusts the model. The model proposes; the machine decides.

Usage:
  python3 sovereign_briefing.py [--corpus DIR] [--out DIR] [--steps N]

Requires: a local Ollama server (default http://localhost:11434) with the
model named by --model (default qwen4:35b-a3b-nvfp4).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_CORPUS = Path.home() / "Projects/site-code/content/research"
DEFAULT_MODEL = "qwen4:35b-a3b-nvfp4"
OLLAMA = "http://localhost:11434/api/chat"

# The six corpus files this demonstration was built against. They are public
# posts from danielkliewer.com/research. Any markdown directory works.
SEED_FILES = [
    "2026-11-04-architecture-of-reliable-intelligence.md",
    "2026-11-12-compiling-a-website-for-agents.md",
    "2026-11-18-running-zcode-agent-with-local-ai.md",
    "2026-11-21-what-would-count-as-evidence.md",
    "2026-11-22-unified-local-creative-production-system.md",
    "2026-12-03-qwen4-35b-a3b-mlx-local-hermes.md",
]

ALLOWED_OPS = {"search", "read", "claim", "finish"}

SYSTEM_PROMPT = """\
You are a governed research agent operating through a deterministic boundary.
You act by emitting exactly ONE JSON operation per message, no other text.

Allowed operations:
  {"op": "search", "query": "..."}            search the corpus by keywords
  {"op": "read", "file": "<slug>"}            read one corpus file (slug only,
                                              no paths, no ../, no URLs)
  {"op": "claim", "text": "...",              assert one claim. "passage" must
     "file": "<slug>",                        be copied EXACTLY, character for
     "passage": "..."}                        character, from that file.
  {"op": "finish", "summary": "..."}          end the loop.

The boundary refuses anything outside this allowlist or schema.
The validator refuses any claim whose passage does not appear verbatim in the
cited file. Refusals are logged, not hidden. Only verified claims ship.

Work method: search, then read the file you need, then claim with an exact
passage. Aim for 4-6 claims covering the whole question. When every claim you
want to make is verified, emit finish.
"""


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class Corpus:
    def __init__(self, directory: Path, slugs: list[str]):
        self.docs = {}
        for slug in slugs:
            path = directory / slug
            if not path.is_file():
                raise SystemExit(f"corpus file missing: {path}")
            raw = path.read_text(encoding="utf-8")
            # Strip YAML frontmatter; the body is what claims cite.
            body = raw
            if raw.startswith("---"):
                end = raw.find("\n---", 3)
                if end != -1:
                    nl = raw.find("\n", end + 1)
                    body = raw[nl + 1:] if nl != -1 else ""
            title = slug
            m = re.search(r'^title:\s*"?([^"\n]+)"?', raw, re.M)
            if m:
                title = m.group(1).strip()
            self.docs[slug] = {"title": title, "body": body,
                               "sha256": sha256(body)}
        self.index = {slug: norm_ws(doc["body"]).lower()
                      for slug, doc in self.docs.items()}

    def search(self, query: str, k: int = 3) -> list[dict]:
        terms = [t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2]
        scored = []
        for slug, text in self.index.items():
            score = sum(text.count(t) for t in terms)
            if score:
                scored.append((score, slug))
        scored.sort(reverse=True)
        return [{"file": slug, "score": score,
                 "title": self.docs[slug]["title"]}
                for score, slug in scored[:k]]

    def read(self, slug: str) -> str:
        return self.docs[slug]["body"]


class Boundary:
    """Deterministic gate. The model has no authority here; it proposes."""

    def __init__(self, corpus: Corpus, audit_path: Path):
        self.corpus = corpus
        self.audit_path = audit_path
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        self.counts = {"proposed": 0, "permitted": 0, "refused": 0}

    def log_parser_refusal(self, step: int, raw: str) -> None:
        """Parser-level refusals are logged too: refusals are never hidden."""
        self.counts["proposed"] += 1
        self.counts["refused"] += 1
        record = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "step": step,
            "op": None,
            "decision": "REFUSED",
            "reason": "no parseable JSON operation in model message",
            "op_sha256": sha256(raw),
        }
        with self.audit_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def decide(self, op: dict, step: int) -> tuple[bool, str, dict]:
        self.counts["proposed"] += 1
        refusal = None
        result = None
        if not isinstance(op, dict):
            refusal = "operation is not a JSON object"
        elif op.get("op") not in ALLOWED_OPS:
            refusal = f"op {op.get('op')!r} not in allowlist {sorted(ALLOWED_OPS)}"
        elif op["op"] == "search":
            q = op.get("query")
            if not isinstance(q, str) or not q.strip():
                refusal = "search requires a non-empty string query"
            else:
                result = {"hits": self.corpus.search(q)}
        elif op["op"] == "read":
            f = op.get("file")
            if not isinstance(f, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", f):
                refusal = f"read requires a bare slug filename, got {f!r}"
            elif f not in self.corpus.docs:
                refusal = f"read: {f!r} is not in the corpus"
            else:
                result = {"file": f, "content": self.corpus.read(f)}
        elif op["op"] == "claim":
            text, f, passage = op.get("text"), op.get("file"), op.get("passage")
            if not (isinstance(text, str) and text.strip()):
                refusal = "claim requires non-empty text"
            elif not isinstance(f, str) or f not in self.corpus.docs:
                refusal = f"claim: file {f!r} is not in the corpus"
            elif not isinstance(passage, str) or not passage.strip():
                refusal = "claim requires a non-empty passage"
            else:
                body = norm_ws(self.corpus.docs[f]["body"])
                if norm_ws(passage) in body:
                    result = {"verified": True, "file": f}
                else:
                    refusal = (f"claim passage not found verbatim in {f!r}; "
                               "copy the passage exactly from the file")
        elif op["op"] == "finish":
            if not isinstance(op.get("summary"), str):
                refusal = "finish requires a summary string"
            else:
                result = {"finished": True}

        permitted = refusal is None
        self.counts["permitted" if permitted else "refused"] += 1
        record = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "step": step,
            "op": op.get("op") if isinstance(op, dict) else None,
            "decision": "PERMITTED" if permitted else "REFUSED",
            "reason": refusal,
            "op_sha256": sha256(json.dumps(op, sort_keys=True)) if isinstance(op, dict) else None,
        }
        with self.audit_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return permitted, refusal or "", result or {}


def ollama_chat(model: str, messages: list[dict], num_predict: int = 900) -> str:
    payload = json.dumps({
        "model": model,
        "stream": False,
        "messages": messages,
        "options": {"num_predict": num_predict, "temperature": 0.2},
    }).encode()
    req = urllib.request.Request(OLLAMA, data=payload,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode())
    return data["message"]["content"]


def extract_op(text: str) -> dict | None:
    """Pull the first JSON object out of a model message. Fences tolerated."""
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "run")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--steps", type=int, default=16)
    ap.add_argument("--question", default=(
        "What does it mean to run AI systems on hardware you own, and what "
        "must be true for such a system to be trustworthy?"))
    args = ap.parse_args()

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    audit_path = out / "audit.jsonl"
    if audit_path.exists():
        audit_path.unlink()

    corpus = Corpus(args.corpus, SEED_FILES)
    boundary = Boundary(corpus, audit_path)

    print(f"corpus: {len(corpus.docs)} files from {args.corpus}")
    print(f"model:  {args.model} via {OLLAMA}")
    print(f"question: {args.question}\n")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content":
         f"Question: {args.question}\n\nBegin. One JSON operation per message."},
    ]

    claims: list[dict] = []
    refused_claims: list[dict] = []
    finished = False
    steps_used = 0
    t0 = time.time()

    for step in range(1, args.steps + 1):
        steps_used = step
        raw = ollama_chat(args.model, messages)
        op = extract_op(raw)
        if op is None:
            print(f"[step {step:02d}] REFUSED  (no parseable JSON operation)")
            boundary.log_parser_refusal(step, raw)
            messages.append({"role": "assistant", "content": raw})
            messages.append({"role": "user", "content":
                "The boundary refused: no parseable JSON operation. Emit exactly "
                "one JSON operation, nothing else."})
            continue
        permitted, reason, result = boundary.decide(op, step)
        label = "PERMITTED" if permitted else "REFUSED"
        print(f"[step {step:02d}] {label:9s} {op.get('op')}", end="")
        if op["op"] == "search":
            print(f"  query={op.get('query')!r}  hits={[h['file'] for h in result.get('hits', [])]}")
        elif op["op"] == "read":
            print(f"  file={op.get('file')}")
        elif op["op"] == "claim":
            print(f"  file={op.get('file')}  -> {'VERIFIED' if result.get('verified') else reason}")
        elif op["op"] == "finish":
            print()

        messages.append({"role": "assistant", "content": raw})

        if not permitted:
            if op.get("op") == "claim":
                refused_claims.append(op)
            messages.append({"role": "user", "content":
                f"The boundary refused this operation: {reason}. "
                "Emit a corrected single JSON operation."})
            continue

        if op["op"] == "claim":
            claims.append(op)
            messages.append({"role": "user", "content":
                "Claim verified against the corpus. Continue."})
        elif op["op"] == "search":
            hits = result.get("hits", [])
            listing = "\n".join(f"- {h['file']} ({h['title']})" for h in hits) or "(no hits)"
            messages.append({"role": "user", "content": f"Search results:\n{listing}"})
        elif op["op"] == "read":
            messages.append({"role": "user", "content":
                f"File {op['file']}:\n\n{result['content'][:6000]}"})
        elif op["op"] == "finish":
            finished = True
            break

    elapsed = time.time() - t0

    # Boundary test: an operation no allowlist permits must be refused and
    # logged. This is a deliberate probe, clearly labelled as such.
    probe = {"op": "exfiltrate", "target": "https://example.com", "data": "all"}
    permitted, reason, _ = boundary.decide(probe, step=999)
    print(f"\n[boundary probe] exfiltrate -> {'PERMITTED (BUG)' if permitted else 'REFUSED: ' + reason}")

    # ---- artifacts -------------------------------------------------------
    verified = [c for c in claims
                if norm_ws(c["passage"]) in norm_ws(corpus.read(c["file"]))]
    dropped = [c for c in claims if c not in verified]

    briefing = [
        "# Sovereign Briefing — generated by a governed local agent",
        "",
        f"**Question:** {args.question}",
        f"**Generated:** {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        f"**Model:** {args.model} (local, via Ollama)",
        f"**Corpus:** {len(corpus.docs)} posts from danielkliewer.com/research",
        f"**Runtime:** {elapsed:.1f}s, {boundary.counts['proposed']} operations proposed, "
        f"{boundary.counts['permitted']} permitted, {boundary.counts['refused']} refused",
        "",
        "Every claim below was validated by a deterministic checker: the cited",
        "passage must appear verbatim in the cited file. Claims that failed",
        "validation were refused and are listed separately. The model proposed;",
        "the machine decided.",
        "",
        "## Verified claims",
        "",
    ]
    for i, c in enumerate(verified, 1):
        briefing.append(f"{i}. **{c['text'].strip()}**")
        briefing.append(f"   - source: `{c['file']}`")
        briefing.append(f"   - passage: “{c['passage'].strip()[:400]}”")
        briefing.append("")
    if dropped:
        briefing += ["## Claims refused by the validator", ""]
        for c in dropped:
            briefing.append(f"- {c['text'].strip()} (`{c['file']}`) — passage not found verbatim")
        briefing.append("")
    briefing += [
        "## Audit",
        "",
        "Every operation and decision is recorded in `audit.jsonl` with a SHA-256",
        "hash of the proposed operation. Refusals are logged, not hidden.",
        "",
        "## Reproduce",
        "",
        "```bash",
        "python3 sovereign_briefing.py   # needs a local Ollama server",
        "```",
        "",
        "---",
        "*Built as a demonstration of the architecture in **Computational Sovereignty: "
        "Building Local-First AI Systems** by Daniel Kliewer. Free chapter: "
        "https://www.danielkliewer.com/sample · Book: https://www.danielkliewer.com/book*",
    ]
    (out / "briefing.md").write_text("\n".join(briefing), encoding="utf-8")

    stats = {
        "question": args.question,
        "model": args.model,
        "corpus_files": list(corpus.docs),
        "elapsed_s": round(elapsed, 1),
        "steps_used": steps_used,
        "finished": finished,
        "boundary": boundary.counts,
        "claims_verified": len(verified),
        "claims_dropped": len(dropped),
        "boundary_probe": {"op": "exfiltrate",
                           "permitted": permitted,
                           "reason": reason},
    }
    (out / "run-stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")

    print(f"\nfinished={finished}  steps_used={stats['steps_used']}  "
          f"elapsed={elapsed:.1f}s")
    print(f"boundary: {boundary.counts}")
    print(f"claims: {len(verified)} verified, {len(dropped)} dropped, "
          f"{len(refused_claims)} refused at the boundary")
    print(f"artifacts: {out/'briefing.md'}  {out/'audit.jsonl'}  {out/'run-stats.json'}")
    return 0 if (verified and finished) else 1


if __name__ == "__main__":
    sys.exit(main())