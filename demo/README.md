# Sovereign Briefing — a governed local agent demonstration

One Python file. Standard library only. A local Ollama server. No cloud calls
anywhere in the loop.

The agent answers one question from a small corpus, and it may only act through
a deterministic boundary:

```text
MODEL proposes        -> one JSON operation per turn
BOUNDARY decides      -> allowlist + schema + path checks; refusals are logged
EXECUTOR runs         -> one operation, one result
VALIDATOR measures    -> every claim's passage must appear verbatim in the
                         cited file; failures are dropped and listed
RECORD keeps          -> every decision appended to audit.jsonl, SHA-256 hashed
```

The model never calls the executor directly. It never grades its own homework.
A deliberate `exfiltrate` probe after the run is refused by the allowlist and
written to the audit log — the demonstration does not distinguish its tests
from its results, and says so in the output.

## Run it

```bash
# requires: Ollama running locally, any markdown corpus
python3 sovereign_briefing.py --corpus ~/some/markdown/dir --steps 24
```

Artifacts land in `run/`:

- `briefing.md` — the generated answer, every claim cited and verified
- `audit.jsonl` — one hashed record per proposed operation, permitted or refused
- `run-stats.json` — the machine-readable tally

Exit code is 0 only if the loop finished AND at least one claim verified.

## The archived run (2026-12-04)

`run-01/` and `run-02/` hold two real executions against six posts from
danielkliewer.com/research with `qwen4:35b-a3b-nvfp4` (35 GB MoE, local):

- run-01: 6 claims verified; hit the 16-step budget before `finish`
  (kept as an honest record — the first run was not clean)
- run-02: 14 steps, 15 operations proposed, 13 permitted, 2 refused
  (1 malformed message, 1 exfiltrate probe), 7 claims verified, 0 dropped,
  `finished=true`. Every cited passage re-verified by an independent checker:
  7/7.

Console logs: `run-01-console.log`, `run-console.log`.

## Why this exists

It is the demonstration for **Computational Sovereignty: Building Local-First
AI Systems** (Daniel Kliewer) — the book's thesis in 410 runnable lines: own
the runtime, govern the execution, verify don't assert.

- Free chapter (no gate): https://www.danielkliewer.com/sample
- Book: https://www.danielkliewer.com/book
- Hardcover: https://www.amazon.com/dp/B0HMWFR6G7

## Hard rules

Nothing in `run*/` was edited after generation. Refusals are part of the
record. The essay that accompanies this demo
(`../articles/technical/2026-12-04-the-model-proposes-the-machine-decides.md`)
quotes the archived output verbatim.