#!/usr/bin/env python3
"""Image advertising / infographics / posters / book-promotions for CS campaign.
Original compositions; real book cover used for integration. No fabricated claims.
"""
import sys, os, random
sys.path.insert(0, os.path.dirname(__file__))
from cs_design import *

ROOT = "/Users/danielkliewer/Projects/computational-sovereignty-campaign/images"
HIREZ = "/Users/danielkliewer/Projects/site-code/public/images/book-front.png"
AMZ = "amazon.com/dp/B0HMWFR6G7"
SAMPLE = "danielkliewer.com/sample"

def cover(h):
    p = HIREZ if os.path.exists(HIREZ) else COVER
    im = Image.open(p).convert("RGB")
    w = int(im.size[0] * h / im.size[1])
    return im.resize((w, h), Image.LANCZOS)

def monolith(d, cx, base_y, w, h, seed=4):
    rnd = random.Random(seed)
    x0 = cx - w//2; x1 = cx + w//2; y0 = base_y - h
    # side face
    d.polygon([(x1, y0), (x1 + w//6, y0 + h//12), (x1 + w//6, base_y + h//12), (x1, base_y)],
              fill=(16, 26, 30))
    # front face
    d.rectangle([x0, y0, x1, base_y], fill=(24, 36, 41))
    # window grid
    cols, rows = 5, 9
    gw, gh = w//(cols+2), h//(rows+2)
    for r in range(rows):
        for c in range(cols):
            wx = x0 + gw + c*(w-2*gw)//cols
            wy = y0 + gh + r*(h-2*gh)//rows
            lit = rnd.random() < 0.55
            col = AMBER if lit else (30, 42, 47)
            d.rectangle([wx, wy, wx+gw//2, wy+gh//2], fill=col)
    # antenna
    d.line([(cx, y0), (cx, y0 - h//10)], fill=(40, 55, 60), width=3)

def cta_strip(img, y=None):
    d = ImageDraw.Draw(img)
    W = img.size[0]
    f = font(F_MONO, 30)
    lt = "Free chapter: " + SAMPLE
    rt = "The book: " + AMZ
    lw = d.textlength(lt, font=f); rw = d.textlength(rt, font=f)
    single = (lw + rw + 88) <= W
    h = 86 if single else 128
    y = y if y is not None else img.size[1]-h
    d.rectangle([0, y, W, img.size[1]], fill=(10, 20, 24))
    d.line([(0, y), (W, y)], fill=TEAL, width=3)
    if single:
        d.text((44, y+26), lt, font=f, fill=TEAL_BR)
        d.text((W-44-rw, y+26), rt, font=f, fill=AMBER)
    else:
        d.text((44, y+18), lt, font=f, fill=TEAL_BR)
        d.text((44, y+66), rt, font=f, fill=AMBER)
    return img

def headline_block(img, lines, size, x, y, color=WHITE, path=F_BLACK, maxw=None):
    d = ImageDraw.Draw(img)
    f, ls = fit(d, "\n".join(lines), path, maxw or img.size[0]-2*x, size)
    for l in ls:
        d.text((x, y), l, font=f, fill=color); y += int(f.size*1.15)
    return f, y

# ---------- templates ----------
def a_editorial(spec):
    W, H = spec["size"]; img = vgrad((W, H), BG, (4, 7, 9))
    img = img.convert("RGBA"); img.alpha_composite(constellation((W, H), seed=spec.get("seed", 5))); img = img.convert("RGB")
    d = ImageDraw.Draw(img)
    cv = cover(spec.get("cover_h", 560))
    img.paste(cv, (W - cv.size[0] - 60, (H - cv.size[1])//2 - 20))
    x = 60; maxw = W - cv.size[0] - 140
    f, y = headline_block(img, spec["head"], spec.get("size_h", 92), x, 90, color=spec.get("color", WHITE), maxw=maxw)
    rule(d, x, y+10, 140, TEAL, 5)
    fs, tlines = fit(d, spec.get("tag", ""), F_SANS, maxw, 40)
    y += 40
    for l in tlines:
        d.text((x, y), l, font=fs, fill=MUTED); y += int(fs.size*1.3)
    d.text((x, y+20), "DANIEL KLIEWER", font=font(F_BLACK, 40), fill=AMBER)
    return cta_strip(img)

def a_poster(spec):
    W, H = spec["size"]; img = vgrad((W, H), (5, 9, 12), (3, 5, 7))
    img = img.convert("RGBA"); img.alpha_composite(constellation((W, H), seed=spec.get("seed", 8), n=40)); img = img.convert("RGB")
    d = ImageDraw.Draw(img)
    monolith(d, W//2, H-140, int(W*0.34), int(H*0.5), seed=spec.get("seed", 4))
    f, y = headline_block(img, spec["head"], spec.get("size_h", 100), 60, 70, color=spec.get("color", WHITE))
    rule(d, 60, y+14, 160, TEAL, 6)
    d.text((60, y+44), spec.get("tag", ""), font=font(F_SANS, 42), fill=MUTED)
    d.text((60, H-90), "DANIEL KLIEWER  ·  " + AMZ, font=font(F_MONO, 30), fill=AMBER)
    return img

def a_infra_stack(spec):
    W, H = spec["size"]; img = vgrad((W, H), BG, BG2); d = ImageDraw.Draw(img)
    layers = spec["layers"]; n = len(layers)
    top = 150; gap = 16; lh = (H - top - 120 - gap*(n-1))//n
    d.text((60, 60), spec["title"], font=font(F_BLACK, 60), fill=WHITE)
    y = top
    for i, (name, desc) in enumerate(layers):
        col = TEAL if i % 2 == 0 else AMBER
        d.rounded_rectangle([60, y, W-60, y+lh], 12, fill=PANEL, outline=col, width=2)
        d.text((90, y+lh//2-24), name, font=font(F_BLACK, 40), fill=col)
        d.text((90, y+lh//2+22), desc, font=font(F_MONO, 28), fill=MUTED)
        if i < n-1:
            d.line([(W//2, y+lh), (W//2, y+lh+gap)], fill=LINE, width=3)
        y += lh + gap
    return cta_strip(img)

def a_compare(spec):
    W, H = spec["size"]; img = vgrad((W, H), BG, BG2); d = ImageDraw.Draw(img)
    d.text((60, 50), spec["title"], font=font(F_BLACK, 56), fill=WHITE)
    cols = spec["cols"]; rows = spec["rows"]
    x0 = 60; keyw = 320
    vx0 = x0 + keyw
    colw = (W - 60 - vx0) // len(cols)
    y = 160
    # header
    for i, c in enumerate(cols):
        d.text((vx0 + i*colw + 16, y), c["label"], font=font(F_BLACK, 42), fill=c["color"])
    y += 84
    for r in rows:
        d.text((x0+16, y), r["k"].upper(), font=font(F_MONO, 30), fill=MUTED)
        for i, c in enumerate(cols):
            d.text((vx0 + i*colw + 16, y), c["v"][r["k"]], font=font(F_SANS, 32), fill=WHITE)
        d.line([(x0, y+50), (W-60, y+50)], fill=LINE, width=1)
        y += 64
    return cta_strip(img)

def a_quote(spec):
    W, H = spec["size"]; img = vgrad((W, H), (6, 10, 13), BG)
    img = img.convert("RGBA"); img.alpha_composite(constellation((W, H), seed=spec.get("seed", 12))); img = img.convert("RGB")
    d = ImageDraw.Draw(img)
    d.text((70, 90), "“", font=font(F_BLACK, 160), fill=TEAL)
    f, ls = fit(d, spec["quote"], F_BLACK, W-160, spec.get("size_h", 84))
    y = 240
    for l in ls:
        d.text((80, y), l, font=f, fill=WHITE); y += int(f.size*1.18)
    rule(d, 80, y+20, 140, AMBER, 5)
    d.text((80, y+50), "— " + spec.get("attrib", "Computational Sovereignty, Daniel Kliewer"), font=font(F_SANS, 38), fill=AMBER)
    return cta_strip(img)

TPL = {"editorial": a_editorial, "poster": a_poster, "stack": a_infra_stack,
       "compare": a_compare, "quote": a_quote}

SQ = (1080, 1080); PORT = (1080, 1350); STORY = (1080, 1920); LAND = (1600, 900)

ADS = [
 dict(cat="advertisements", tpl="editorial", size=SQ, head=["You don't own", "the intelligence."], tag="Rent access, or own the box. There is a third option: build it.", cover_h=520, seed=2),
 dict(cat="advertisements", tpl="editorial", size=PORT, head=["Intelligence", "without", "a landlord."], tag="Local inference, data ownership, agents with explicit boundaries.", cover_h=560, seed=3),
 dict(cat="advertisements", tpl="poster", size=STORY, head=["COMPUTATIONAL", "SOVEREIGNTY"], tag="The future of intelligence is local-first.", seed=6),
 dict(cat="advertisements", tpl="quote", size=SQ, quote="Every dependency you don't own is a bill you haven't been sent yet.", seed=14),
 dict(cat="advertisements", tpl="editorial", size=PORT, head=["Build AI you", "actually", "control."], tag="A practical guide, not a manifesto.", cover_h=520, seed=7),
 dict(cat="advertisements", tpl="poster", size=PORT, head=["OWN THE", "WEIGHTS."], tag="Own the box. Own the outcome.", seed=9),
 dict(cat="infographics", tpl="stack", size=PORT, title="The local-first stack", layers=[
   ("HARDWARE", "the box you own (M4 / GPU / mini-PC)"),
   ("ENGINE", "llama.cpp · MLX · vLLM"),
   ("MODEL", "open weights: Qwen · Llama · DeepSeek"),
   ("RETRIEVAL", "graphs + evidence you can inspect"),
   ("AGENTS", "persistent, governed, stateful"),
   ("GOVERNANCE", "deterministic authorization")]),
 dict(cat="infographics", tpl="compare", size=LAND, title="Rent vs own", cols=[
   dict(label="CLOUD", color=RED, v={"cost":"per token, forever","control":"someone else's","privacy":"their logs","uptime":"their problem"}),
   dict(label="LOCAL", color=GREEN, v={"cost":"fixed hardware","control":"yours","privacy":"never leaves","uptime":"your problem"})], rows=[
   dict(k="cost"), dict(k="control"), dict(k="privacy"), dict(k="uptime")]),
 dict(cat="infographics", tpl="quote", size=SQ, quote="Local-first isn't a constraint. It's the architecture.", seed=16),
 dict(cat="infographics", tpl="stack", size=SQ, title="Why local changes the economics", layers=[
   ("RENTED", "every query is a metered cost"),
   ("LOCAL", "fixed hardware, marginal cost ~0"),
   ("PRIVATE", "data never leaves the building"),
   ("SOVEREIGN", "you control the upgrade path")]),
 dict(cat="posters", tpl="poster", size=PORT, head=["THE FUTURE", "IS LOCAL-"], tag="Stop building your intelligence around API keys.", seed=19),
 dict(cat="posters", tpl="poster", size=STORY, head=["INTELLIGENCE", "YOU OWN."], tag="Computational Sovereignty — Daniel Kliewer", seed=21),
 dict(cat="posters", tpl="quote", size=SQ, quote="The cloud is someone else's computer. That's a liability.", seed=24),
 dict(cat="book-promotions", tpl="editorial", size=PORT, head=["Read the", "free", "chapter."], tag="No gate. No email. Just the first chapter.", cover_h=560, seed=26),
 dict(cat="book-promotions", tpl="editorial", size=SQ, head=["Computational", "Sovereignty"], tag="Building Local-First AI Systems — Daniel Kliewer.", cover_h=470, seed=28),
 dict(cat="book-promotions", tpl="quote", size=PORT, quote="Build it locally. Keep your data. Govern your systems.", seed=30),
]

def main():
    made = []
    for i, a in enumerate(ADS):
        img = TPL[a["tpl"]](a)
        name = f"{i+1:02d}_{a['cat']}_{a['tpl']}.png"
        path = os.path.join(ROOT, a["cat"], name)
        save(img, path); made.append(path); print("MADE", path)
    print("TOTAL", len(made))

if __name__ == "__main__":
    main()