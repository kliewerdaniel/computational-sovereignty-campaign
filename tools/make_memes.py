#!/usr/bin/env python3
"""Meme factory: original, legible, on-theme memes for the CS campaign.
Every meme is an original composition (no copied artwork). Categories:
developer / ai-satire / sovereignty. Some are pure ideas; some lead to the book.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from cs_design import *

ROOT = "/Users/danielkliewer/Projects/computational-sovereignty-campaign/memes"
SQ = (1080, 1080)

# ---------- templates ----------
def t_statement(spec):
    img = vgrad(SQ, BG, (4, 7, 9))
    img = img.convert("RGBA")
    img.alpha_composite(constellation(SQ, seed=spec.get("seed", 3)))
    img = img.convert("RGB")
    d = ImageDraw.Draw(img)
    f, lines = fit(d, spec["text"], F_BLACK, SQ[0] - 160, spec.get("size", 96))
    lh = int(f.size * 1.16)
    total = lh * len(lines)
    y = (SQ[1] - total) // 2 - 20
    for l in lines:
        w = d.textlength(l, font=f)
        d.text(((SQ[0] - w) / 2, y), l, font=f, fill=spec.get("color", WHITE))
        y += lh
    rule(d, SQ[0]//2 - 70, y + 26, 140, TEAL, 5)
    if spec.get("sub"):
        fs = font(F_MONO, 30)
        ws = d.textlength(spec["sub"], font=fs)
        d.text(((SQ[0]-ws)/2, y + 60), spec["sub"], font=fs, fill=AMBER)
    return img

def t_split(spec):
    img = vgrad(SQ, BG, BG2); d = ImageDraw.Draw(img)
    half = SQ[0] // 2
    d.rectangle([0, 0, half-3, SQ[1]], fill=PANEL)
    d.rectangle([half+3, 0, SQ[0], SQ[1]], fill=(20, 14, 14))
    d.rectangle([half-3, 0, half+3, SQ[1]], fill=TEAL)
    for i, side in enumerate([spec["left"], spec["right"]]):
        x0 = 60 if i == 0 else half + 60
        col = side.get("color") or (GREEN if i == 0 else RED)
        d.text((x0, 70), side["label"], font=font(F_BLACK, 64), fill=col)
        rule(d, x0, 150, 120, col, 5)
        f, lines = fit(d, side["line"], F_SANS, half - 120, 54)
        y = 220
        for l in lines:
            d.text((x0, y), l, font=f, fill=WHITE); y += int(f.size*1.3)
        if side.get("note"):
            d.text((x0, y+30), side["note"], font=font(F_MONO, 28), fill=MUTED)
    d.text((60, SQ[1]-110), spec.get("foot", ""), font=font(F_MONO, 28), fill=MUTED)
    return img

def t_terminal(spec):
    img = vgrad(SQ, (5, 8, 10), BG); d = ImageDraw.Draw(img)
    m = 70; w = SQ[0]-2*m; top = 150
    n = len(spec["lines"])
    h = min(SQ[1]-2*top-40, 120 + n*56 + 30)
    d.rounded_rectangle([m, top, m+w, top+h], 18, fill=(10, 16, 20), outline=LINE, width=2)
    d.ellipse([m+28, top+26, m+52, top+50], fill=(255, 95, 86))
    d.ellipse([m+66, top+26, m+90, top+50], fill=(255, 189, 46))
    d.ellipse([m+104, top+26, m+128, top+50], fill=(39, 201, 63))
    d.text((m+150, top+24), spec.get("title", "sovereignty@local: ~"), font=font(F_MONO, 28), fill=MUTED)
    y = top + 90
    for line in spec["lines"]:
        kind, text = line[0], line[1]
        col = {"$": TEAL_BR, "#": MUTED, ">": AMBER, "ok": GREEN, "err": RED}.get(kind, WHITE)
        pre = {"$": "$ ", "#": "# ", ">": "> ", "ok": "✓ ", "err": "✗ "}.get(kind, "")
        d.text((m+40, y), pre + text, font=font(F_MONO, 34), fill=col)
        y += 56
    if spec.get("foot"):
        d.text((m, top+h+30), spec["foot"], font=font(F_MONO, 28), fill=MUTED)
    return img

def t_invoice(spec):
    img = vgrad(SQ, (12, 10, 8), BG); d = ImageDraw.Draw(img)
    m = 90; w = SQ[0]-2*m; top = 130; h = SQ[1]-2*top-60
    d.rounded_rectangle([m, top, m+w, top+h], 14, fill=(24, 22, 18), outline=AMBER_DP, width=3)
    d.text((m+40, top+36), "INVOICE", font=font(F_BLACK, 64), fill=AMBER)
    d.text((m+40, top+112), spec.get("subj", "Intelligence — monthly"), font=font(F_SANS, 40), fill=WHITE)
    y = top + 190
    for label, val in spec["rows"]:
        d.text((m+40, y), label, font=font(F_MONO, 32), fill=MUTED)
        d.text((m+w-40-d.textlength(val, font=font(F_MONO,32)), y), val, font=font(F_MONO, 32), fill=WHITE)
        d.line([(m+40, y+44), (m+w-40, y+44)], fill=LINE, width=1)
        y += 62
    d.line([(m+40, y+8), (m+w-40, y+8)], fill=AMBER_DP, width=2)
    d.text((m+40, y+26), "TOTAL", font=font(F_BLACK, 44), fill=WHITE)
    d.text((m+w-40-d.textlength(spec["total"], font=font(F_BLACK,44)), y+26), spec["total"], font=font(F_BLACK, 44), fill=RED)
    d.text((m+40, top+h-40), spec.get("foot", "Landlord: [redacted]   Tenant: you"), font=font(F_MONO, 28), fill=MUTED)
    return img

def t_twopanel(spec):
    img = vgrad(SQ, BG, BG2); d = ImageDraw.Draw(img)
    ph = (SQ[1]-140)//2
    for i, p in enumerate(spec["panels"]):
        y0 = 60 + i*(ph+20)
        col = TEAL if i == 0 else AMBER
        d.rounded_rectangle([60, y0, SQ[0]-60, y0+ph], 16, fill=PANEL, outline=col, width=3)
        d.text((90, y0+26), p["label"], font=font(F_BLACK, 44), fill=col)
        f, lines = fit(d, p["line"], F_SANS, SQ[0]-200, 46)
        y = y0 + 100
        for l in lines:
            d.text((90, y), l, font=f, fill=WHITE); y += int(f.size*1.28)
    return img

TEMPLATES = {"statement": t_statement, "split": t_split, "terminal": t_terminal,
             "invoice": t_invoice, "twopanel": t_twopanel}

MEMES = [
 # developer
 dict(cat="developer", tpl="statement", text="It runs on my machine.\nMy machine. Not a datacenter you rent.", sub="local-first", seed=11),
 dict(cat="developer", tpl="terminal", title="dev@local: ~", lines=[
   ("$", "ollama pull qwen4:35b"), ("ok", "pulled. 0 tokens sent."),
   ("$", "ollama run qwen4"), ("ok", "answer at 3am, wifi off."),
   ("#", "no rate limit. no invoice. no landlord.")], foot="the whole point"),
 dict(cat="developer", tpl="split", left=dict(label="LOCAL", line="Runs at 3 a.m. with the wifi off.", note="48 GB, one box"),
   right=dict(label="CLOUD", line="429 Too Many Requests.", note="try again in 60s"), foot="same question, two architectures"),
 dict(cat="developer", tpl="statement", text="Rate limits are a landlord raising rent.", seed=5),
 dict(cat="developer", tpl="terminal", lines=[
   ("$", "whoami"), (">", "the person who owns the GPU."),
   ("$", "git clone your-own-mind"), ("ok", "cloned. weights are yours.")], foot="sovereignty, portably"),
 dict(cat="developer", tpl="split", left=dict(label="YOUR PROMPT", line="yours, on your disk", color=TEAL),
   right=dict(label="THEIR LOGS", line="somebody's training data", color=AMBER), foot="read the fine print"),
 # ai-satire
 dict(cat="ai-satire", tpl="statement", text="The model updated overnight.\nNo changelog. No consent.", seed=9, color=AMBER),
 dict(cat="ai-satire", tpl="invoice", subj="Intelligence — monthly", rows=[
   ("Reasoning, per token", "$$$"), ("Personality", "subscription"),
   ("Memory of you", "retained"), ("Right to disagree", "revoked")], total="YOU",
   foot="Landlord: [redacted]   Tenant: you"),
 dict(cat="ai-satire", tpl="twopanel", panels=[
   dict(label="ME", line="Builds a local agent in an afternoon."),
   dict(label="ALSO ME", line="Waits six hours for the weights to download.")]),
 dict(cat="ai-satire", tpl="statement", text="Your AI personality is a subscription.", seed=13),
 dict(cat="ai-satire", tpl="split", left=dict(label="LOCAL AI", line="'we updated our terms' — never happens"),
   right=dict(label="CLOUD AI", line="'we updated our terms' — happens nightly"), foot="one of these is a habit"),
 dict(cat="ai-satire", tpl="statement", text="Someone else's computer is doing your thinking. Cool.", seed=17),
 # sovereignty
 dict(cat="sovereignty", tpl="statement", text="Own the weights.\nOwn the box.\nOwn the outcome.", sub="computational sovereignty", seed=21),
 dict(cat="sovereignty", tpl="split", left=dict(label="RENT", line="intelligence, by the month", color=RED),
   right=dict(label="OWN", line="intelligence, by the box", color=GREEN), foot="the only real choice"),
 dict(cat="sovereignty", tpl="statement", text="Intelligence without a landlord.", sub="the book", seed=23, color=TEAL_BR),
 dict(cat="sovereignty", tpl="terminal", lines=[
   ("$", "ssh home"), ("ok", "connected. the box is mine."),
   ("$", "think --private"), ("ok", "thoughts never left the building.")], foot="private by architecture"),
 dict(cat="sovereignty", tpl="statement", text="The cloud is someone else's computer.\nThat's a liability.", seed=29, color=AMBER),
 dict(cat="sovereignty", tpl="split", left=dict(label="API KEY", line="a lease on thinking", color=RED),
   right=dict(label="ROOT ACCESS", line="ownership of thinking", color=GREEN), foot="know which you hold"),
 dict(cat="sovereignty", tpl="statement", text="Local-first isn't a constraint.\nIt's the architecture.", sub="build it locally", seed=31),
 # additional (reach 22)
 dict(cat="ai-satire", tpl="statement", text="A model you can't inspect is a landlord you can't evict.", seed=37, color=AMBER),
 dict(cat="sovereignty", tpl="statement", text="Sovereignty: the right to compute your own thoughts.", sub="computational sovereignty", seed=41, color=TEAL_BR),
 dict(cat="developer", tpl="terminal", lines=[
   ("$", "df -h /dev/agency"), (">", "48 GB, all yours"),
   ("#", "mount point: /mind"), ("ok", "read-write")], foot="private by architecture"),
]

def main():
    made = []
    for i, m in enumerate(MEMES):
        img = TEMPLATES[m["tpl"]](m)
        name = f"{i+1:02d}_{m['cat']}_{m['tpl']}.png"
        path = os.path.join(ROOT, m["cat"], name)
        save(img, path)
        made.append(path)
        print("MADE", path)
    print("TOTAL", len(made))

if __name__ == "__main__":
    main()