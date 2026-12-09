#!/usr/bin/env python3
"""Runtime identity checklist - cycle 02 graphic.

Original composition using the campaign design system (palette sampled from
the book cover). 1080x1350 for social/link posts. ASCII only: the PIL font
may lack glyphs, so arrows/operators are spelled out.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from cs_design import *

OUT = "/Users/danielkliewer/Projects/computational-sovereignty-campaign/autonomous/images/runtime-checklist-cycle02.png"
W, H = 1080, 1350
M = 64


def panel(d, y, h, accent, number, title, body):
    d.rounded_rectangle([M, y, W - M, y + h], 20, fill=PANEL, outline=LINE, width=2)
    d.rectangle([M, y + 14, M + 10, y + h - 14], fill=accent)
    d.text((M + 34, y + 18), number, font=font(F_MONO, 26), fill=accent)
    d.text((M + 92, y + 14), title, font=font(F_BLACK, 34), fill=WHITE)
    fb, lines = fit(d, body, F_SANS, W - 2 * M - 150, 28)
    lh = int(fb.size * 1.3)
    yy = y + 74
    for line in lines[:2]:
        d.text((M + 92, yy), line, font=fb, fill=(225, 232, 232))
        yy += lh


def main():
    img = vgrad((W, H), BG, (3, 6, 8)).convert("RGBA")
    img.alpha_composite(constellation((W, H), seed=11, n=30, alpha=55))
    img = vignette(img.convert("RGB"), 0.45).convert("RGBA")
    d = ImageDraw.Draw(img)

    d.text((M, 66), "RUNTIME IDENTITY", font=font(F_BLACK, 62), fill=WHITE)
    fs, sub_lines = fit(d, "What a reviewer can check offline - and what they still cannot.",
                       F_SANS, W - 2 * M, 32)
    d.text((M, 148), sub_lines[0], font=fs, fill=MUTED)
    rule(d, M, 208, 180, TEAL, 6)

    y = 240
    panel(d, y, 160, TEAL, "1", "IDENTITY",
          "weights sha256 + repo revision; engine + version + sampling")
    y += 180
    panel(d, y, 160, AMBER, "2", "RECORD",
          "prompt/tool hash; tool calls with joinable request IDs")
    y += 180
    panel(d, y, 160, TEAL_BR, "3", "DECISION",
          "release/hold/deny/escalate; approver + record ID")
    y += 180
    panel(d, y, 160, AMBER, "4", "VERIFY",
          "chain catches edits; external anchor catches omissions")

    cy = 984
    d.rounded_rectangle([M, cy, W - M, cy + 210], 20, fill=(24, 18, 14), outline=AMBER_DP, width=2)
    d.text((M + 34, cy + 18), "THE HONEST LIMIT", font=font(F_BLACK, 30), fill=AMBER)
    fb, lines = fit(d, "A self-held chain proves integrity, not completeness. "
                       "Deleting the last row leaves every link intact. "
                       "Only an outside witness or anchor can show nothing was omitted.",
                    F_SANS, W - 2 * M - 90, 24)
    lh = int(fb.size * 1.3)
    yy = cy + 66
    for line in lines[:4]:
        d.text((M + 34, yy), line, font=fb, fill=(232, 220, 205))
        yy += lh

    d.text((M, H - 118), "Computational Sovereignty - local-first AI systems",
           font=font(F_MONO, 25), fill=MUTED)
    d.text((M, H - 76), "Free chapter: danielkliewer.com/sample",
           font=font(F_MONO, 23), fill=MUTED)
    save(img.convert("RGB"), OUT)
    print(OUT)


if __name__ == "__main__":
    main()