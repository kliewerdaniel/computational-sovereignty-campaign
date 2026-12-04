#!/usr/bin/env python3
"""Computational Sovereignty campaign design system.

Palette + fonts + drawing helpers derived from the actual book cover:
brutalist monolith, warm amber windows, cyan knowledge-graph nodes on
near-black teal. Original compositions only; no copyrighted artwork.
"""
import math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ---- palette (sampled from cover) ----
BG      = (7, 11, 14)
BG2     = (10, 18, 22)
PANEL   = (13, 26, 32)
PANEL2  = (17, 33, 40)
TEAL    = (45, 212, 191)
TEAL_BR = (94, 234, 212)
AMBER   = (224, 176, 85)
AMBER_DP= (200, 150, 60)
WHITE   = (244, 247, 247)
MUTED   = (148, 168, 173)
RED     = (235, 87, 87)
GREEN   = (62, 207, 142)
LINE    = (32, 52, 60)

F_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
F_SANS  = "/System/Library/Fonts/Helvetica.ttc"
F_MONO  = "/System/Library/Fonts/Menlo.ttc"
F_SERIF = "/System/Library/Fonts/Supplemental/Georgia.ttf"

COVER = "/Users/danielkliewer/Projects/comp-sovereignty-campaign/assets/book_cover.jpg"

def font(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)

def wrap(draw, text, f, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def fit(draw, text, path, max_w, max_size, min_size=22, index=0):
    size = max_size
    while size > min_size:
        f = font(path, size, index)
        lines = wrap(draw, text, f, max_w)
        if all(draw.textlength(l, font=f) <= max_w for l in lines):
            return f, lines
        size -= 2
    f = font(path, min_size, index)
    return f, wrap(draw, text, f, max_w)

def vgrad(size, top, bottom):
    w, h = size
    base = Image.new("RGB", (w, h), top)
    d = ImageDraw.Draw(base)
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=c)
    return base

def constellation(size, seed=7, n=26, alpha=70, color=TEAL):
    """Seeded knowledge-graph node network, evocative of the cover."""
    w, h = size
    rnd = random.Random(seed)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    pts = [(rnd.uniform(0, w), rnd.uniform(0, h)) for _ in range(n)]
    # connect near neighbours
    for i, (x, y) in enumerate(pts):
        for j in range(i + 1, n):
            x2, y2 = pts[j]
            if math.hypot(x2 - x, y2 - y) < min(w, h) * 0.28:
                d.line([(x, y), (x2, y2)], fill=color + (alpha // 2,), width=1)
    for (x, y) in pts:
        r = rnd.choice([2, 3, 3, 4, 5])
        d.ellipse([x - r, y - r, x + r, y + r], fill=color + (alpha,))
        if r >= 4:
            d.ellipse([x - r*2, y - r*2, x + r*2, y + r*2], outline=color + (alpha // 3,), width=1)
    return overlay

def vignette(img, strength=0.55):
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([-w*0.25, -h*0.25, w*1.25, h*1.25], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(min(w, h) * 0.18))
    dark = Image.new("RGB", (w, h), (0, 0, 0))
    out = Image.composite(img, dark, mask)
    return Image.blend(img, out, strength)

def rule(draw, x, y, w, color=TEAL, thick=4):
    draw.rectangle([x, y, x + w, y + thick], fill=color)

def footer(img, text, color=MUTED, size=26, margin=44):
    d = ImageDraw.Draw(img)
    f = font(F_MONO, size)
    d.text((margin, img.size[1] - margin - size), text, font=f, fill=color)

def book_cover(target_h, margin=0):
    im = Image.open(COVER).convert("RGB")
    w = int(im.size[0] * target_h / im.size[1])
    return im.resize((w, target_h), Image.LANCZOS)

def save(img, path):
    img.save(path, "PNG")
    return path