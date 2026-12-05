# DRAFT - NOT APPROVED

- audience: agent builders + local-LLM devs
- channel: X (thread)
- rules-check: [A] value-first; book disclosed once at the end; no automated posting
- what to measure: replies/questions ("how was this built"), UTM traffic to /sample; NOT clicks-as-sales
- asset: demo/run/briefing.md + run-console.log (real output) + sovereign_briefing.py

## thread body (value first)

1/ I gave a local 35B model one question, six source documents, and four
operations it was allowed to run. Then I watched what happened when the
machine — not the model — decided what was permitted.

Everything below is real output from my own hardware. No cloud calls.

2/ The setup: a governed research loop in one Python file (410 lines, stdlib
only). The model may propose: search, read, claim, finish. That's the whole
allowlist. A deterministic boundary checks every proposal against schema and
path rules before anything runs.

3/ The run: 14 steps. 15 operations proposed. 13 permitted. 2 refused — one
malformed message (logged, model corrected), and one deliberate probe: I fed
the boundary an {"op":"exfiltrate"} operation after the run. Refused by the
allowlist. Written to the audit log.

4/ The model came back with 7 claims. Every claim cites a passage. A
deterministic validator checked each passage appears verbatim in the cited
source file. 7/7 verified. 0 dropped. I re-checked them with a second,
independent checker afterwards. Same result.

5/ Here's what I find most interesting: step 06 of the run was a REFUSAL. The
model emitted garbage JSON. The system didn't paper over it — it logged the
refusal with a hash, told the model to correct itself, and continued. A system
that hides refusals can't be audited. This one keeps receipts.

6/ The point isn't the model. It's the shape: the model proposes, the machine
decides. Prompts are requests; an allowlist is a control. You can't argue with
a boundary that doesn't exist for anything else.

7/ This is a sketch — four operations, one corpus, one question. But the shape
is the missing layer in local AI. The hardware and weights are solved. What
you build on top, and how it's governed, is not.

8/ I wrote it up with the full console log and the audit trail:
https://www.danielkliewer.com/sample (free chapter, no gate)
The long-form version — governance, verification, execution boundaries — is a
book: Computational Sovereignty. (disclosure: I'm the author)
https://www.danielkliewer.com/book

## attachments
- screenshot: run-console.log tail (terminal render) — generate at publish time
- briefing.md excerpt (claims 3 + 6)