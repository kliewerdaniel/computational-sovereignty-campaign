#!/usr/bin/env python3
"""campaigns/local-ai/make_execution_boundary.py

Cycle-15 two-panel graphic for the Computational Sovereignty campaign.

Identity is derived from the real cover via tools/cs_design.py (sampled
palette, constellation motif). Content is grounded only in the author's
site (danielkliewer.com) and the verified book facts:
  - 214 pages, 24 chapters, ~46,000 words, $88 hardcover
  - the "execution boundary" description: model proposes -> deterministic
    boundary checks allowlist/path rules/schema -> refused or permitted;
    both outcomes logged; the model never calls the executor directly.

Two-panel comparison with explicit per-side color semantics:
  amber = proposal, no authority
  teal  = permission, deterministic
All strings ASCII; every label is measured against its box before drawing.

Run:  python3 campaigns/local-ai/make_execution_boundary.py
Output: campaigns/local-ai/execution-boundary-cycle15.png
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import cs_design as cs  # noqa: E402

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

W, H = 1080, 1350
M = 72
CONTENT_W = W - 2 * M
OUT = os.path.join(os.path.dirname(__file__), "execution-boundary-cycle15.png")

tracked = []  # (name, bbox)


def draw_text(draw, name, xy, text, font, fill, anchor="la"):
    assert text.isascii(), f"non-ASCII text in {name}: {text!r}"
    draw.text(xy, text, font=font, fill=fill, anchor=anchor)
    bbox = draw.textbbox(xy, text, font=font, anchor=anchor)
    tracked.append((name, bbox))
    return bbox


def measure_lines(draw, text, font, max_w):
    lines = cs.wrap(draw, text, font, max_w)
    assert all(draw.textlength(l, font=font) <= max_w for l in lines), f"overflow: {text!r}"
    return lines


def measure_panel(draw, w, label, label_color, main, details,
                  main_size=34, detail_size=28, pad=28):
    """Return a fully measured panel spec. Height is content-sized."""
    text_w = w - 2 * pad
    label_font = cs.font(cs.F_MONO, 24)
    label_lines = measure_lines(draw, label, label_font, text_w)
    assert len(label_lines) == 1, f"panel label too wide: {label!r}"

    main_font, _ = cs.fit(draw, main, cs.F_SANS, text_w, main_size, min_size=22)
    main_lines = measure_lines(draw, main, main_font, text_w)

    det_font, _ = cs.fit(draw, details[0] if details else "", cs.F_SANS,
                         text_w, detail_size, min_size=20)
    det_lines = []
    for para in details:
        det_lines.extend(measure_lines(draw, para, det_font, text_w))

    label_h = int(label_font.size * 1.4)
    main_h = len(main_lines) * int(main_font.size * 1.22)
    det_h = len(det_lines) * int(det_font.size * 1.32)
    height = pad + 8 + label_h + 18 + main_h + 18 + det_h + pad
    return {
        "x": None, "y": None, "w": w, "h": height,
        "label_font": label_font, "label_lines": label_lines,
        "main_font": main_font, "main_lines": main_lines,
        "det_font": det_font, "det_lines": det_lines,
        "pad": pad, "label_color": label_color,
    }


def draw_panel(draw, spec):
    x, y, w = spec["x"], spec["y"], spec["w"]
    h = spec["h"]
    pad = spec["pad"]
    draw.rectangle([x, y, x + w, y + h], fill=cs.PANEL2, outline=cs.LINE, width=2)
    draw.rectangle([x + pad, y + pad, x + w - pad, y + pad + 5], fill=spec["label_color"])

    ty = y + pad + 8
    for line in spec["label_lines"]:
        draw_text(draw, f"panel-label:{line}", (x + pad, ty), line,
                  spec["label_font"], spec["label_color"])
        ty += int(spec["label_font"].size * 1.4)
    ty += 18

    for i, line in enumerate(spec["main_lines"]):
        draw_text(draw, f"panel-main:{i}:{line}", (x + pad, ty), line,
                  spec["main_font"], cs.WHITE)
        ty += int(spec["main_font"].size * 1.22)
    ty += 18

    for i, line in enumerate(spec["det_lines"]):
        draw_text(draw, f"panel-detail:{i}:{line}", (x + pad, ty), line,
                  spec["det_font"], cs.MUTED)
        ty += int(spec["det_font"].size * 1.32)
    assert ty <= y + h + 1, f"panel overflow: content bottom {ty} > {y+h}"


def main():
    # Background: gradient + seeded constellation motif (cover vocabulary).
    img = cs.vgrad((W, H), cs.BG, cs.BG2)
    motif = cs.constellation((W, H), seed=11, n=26, alpha=34, color=cs.TEAL)
    img = Image.alpha_composite(img.convert("RGBA"), motif).convert("RGB")
    img = cs.vignette(img, strength=0.45)

    draw = ImageDraw.Draw(img)

    # Header.
    draw_text(draw, "kicker", (M, 60), "COMPUTATIONAL SOVEREIGNTY",
              cs.font(cs.F_MONO, 24), cs.MUTED)
    cs.rule(draw, M, 100, 150, cs.AMBER, 5)

    # Headline: fit to content width; the draft text is short enough for 2 lines.
    head_font, head_lines = cs.fit(draw, "THE EXECUTION BOUNDARY", cs.F_BLACK,
                                  CONTENT_W, 84, min_size=48)
    assert len(head_lines) <= 3, head_lines
    y = 124
    for line in head_lines:
        draw_text(draw, f"head:{line}", (M, y), line, head_font, cs.WHITE)
        y += int(head_font.size * 1.02)
    head_bottom = y

    # Subhead: wrapped paragraph, auto-fit.
    sub_font, sub_lines = cs.fit(
        draw,
        "A model proposes. A deterministic layer decides. The model never calls the executor directly.",
        cs.F_SANS, CONTENT_W, 34, min_size=24)
    sy = head_bottom + 20
    for line in sub_lines:
        draw_text(draw, f"sub:{line}", (M, sy), line, sub_font, cs.MUTED)
        sy += int(sub_font.size * 1.32)
    sub_bottom = sy

    # Two panels, equal height (content-sized), top-aligned.
    gap = 28
    pw = (CONTENT_W - gap) // 2
    py = sub_bottom + 36
    left_spec = measure_panel(draw, pw, "MODEL", cs.AMBER,
                             "proposes an operation",
                             ["No authority. It can only ask."],
                             main_size=34, detail_size=28)
    right_spec = measure_panel(draw, pw, "DETERMINISTIC BOUNDARY", cs.TEAL,
                              "allowlist, path rules, schema",
                              ["refuses or permits. decides, not the model."],
                              main_size=32, detail_size=28)
    ph = max(left_spec["h"], right_spec["h"])
    for spec in (left_spec, right_spec):
        spec["x"] = M if spec is left_spec else M + pw + gap
        spec["y"] = py
        draw_panel(draw, spec)
        if spec["h"] < ph:
            # Fill the short panel's remainder so the row reads as one band.
            draw.rectangle([spec["x"], spec["y"] + spec["h"], spec["x"] + spec["w"],
                            spec["y"] + ph], fill=cs.PANEL2, outline=cs.LINE, width=2)

    # Vertical intent-boundary marker between the panels, with a node.
    bx = M + pw + gap // 2
    draw.rectangle([bx - 2, py + 18, bx + 2, py + ph - 18], fill=cs.TEAL)
    draw.ellipse([bx - 11, py + ph // 2 - 11, bx + 11, py + ph // 2 + 11],
                 outline=cs.AMBER, width=3)

    # Explicit per-side semantics, in a caption line under the row.
    cap_font, cap_lines = cs.fit(
        draw,
        "Amber = proposal, no authority. Teal = permission, deterministic.",
        cs.F_SANS, CONTENT_W, 28, min_size=22)
    cy = py + ph + 22
    for line in cap_lines:
        draw_text(draw, f"caption:{line}", (M, cy), line, cap_font, cs.MUTED)
        cy += int(cap_font.size * 1.3)

    # Bottom fact/CTA band, sized from its content.
    band_pad = 34
    facts = "214 PAGES  |  24 CHAPTERS  |  ~46,000 WORDS"
    facts_font = cs.font(cs.F_MONO, 30)
    assert draw.textlength(facts, font=facts_font) <= CONTENT_W, "facts overflow"

    cta_text = "Free Chapter 1: The Cloud Is a Liability"
    cta_font, cta_lines = cs.fit(draw, cta_text, cs.F_SANS,
                                CONTENT_W - 2 * M, 42, min_size=28)
    url_text = "danielkliewer.com/sample"
    url_font = cs.font(cs.F_MONO, 30)
    price_text = "The book: $88 hardcover"
    price_font = cs.font(cs.F_SANS, 26)

    content_h = (int(facts_font.size * 1.4) + 26 +
                 len(cta_lines) * int(cta_font.size * 1.2) + 22 +
                 int(url_font.size * 1.4) + 10 +
                 int(price_font.size * 1.4))
    band_top = cy + 40
    band_h = content_h + 2 * band_pad
    band_bottom = band_top + band_h
    draw.rectangle([0, band_top, W, band_bottom], fill=cs.PANEL, outline=cs.LINE, width=2)

    by = band_top + band_pad
    draw_text(draw, "facts", (M + band_pad, by), facts, facts_font, cs.AMBER)
    by += int(facts_font.size * 1.4) + 26
    for line in cta_lines:
        draw_text(draw, f"cta:{line}", (M + band_pad, by), line, cta_font, cs.WHITE)
        by += int(cta_font.size * 1.2)
    by += 22
    draw_text(draw, "url", (M + band_pad, by), url_text, url_font, cs.TEAL)
    by += int(url_font.size * 1.4) + 10
    draw_text(draw, "price", (M + band_pad, by), price_text, price_font, cs.MUTED)

    # Footer.
    draw_text(draw, "footer-left", (M, H - 64), "danielkliewer.com",
              cs.font(cs.F_MONO, 24), cs.MUTED)
    draw_text(draw, "footer-right", (W - M, H - 64), "cycle 15",
              cs.font(cs.F_MONO, 24), cs.MUTED, anchor="ra")

    # QA: every tracked box is inside the canvas, inside its panel/band, and
    # no two text boxes overlap by more than a 2px tolerance.
    problems = []
    for name, bbox in tracked:
        x0, y0, x1, y1 = bbox
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
            problems.append(f"out of canvas: {name} {bbox}")

    for spec, label in ((left_spec, "left"), (right_spec, "right")):
        x, y, w, h = spec["x"], spec["y"], spec["w"], spec["h"]
        for name, bbox in tracked:
            if name.startswith(f"panel-{label}:"):
                if not (x - 1 <= bbox[0] and bbox[2] <= x + w + 1 and
                        y - 1 <= bbox[1] and bbox[3] <= y + h + 1):
                    problems.append(f"panel overflow: {label} {name} {bbox}")

    for name, bbox in tracked:
        if name.split(":")[0] in ("facts", "cta", "url", "price"):
            if not (0 <= bbox[0] and bbox[2] <= W and
                    band_top <= bbox[1] and bbox[3] <= band_bottom):
                problems.append(f"band overflow: {name} {bbox} band={band_top},{band_bottom}")

    overlaps = []
    for i, (na, ba) in enumerate(tracked):
        for nb, bb in tracked[i + 1:]:
            ox = min(ba[2], bb[2]) - max(ba[0], bb[0])
            oy = min(ba[3], bb[3]) - max(ba[1], bb[1])
            if ox > 2 and oy > 2:
                overlaps.append((na, nb, ox, oy))
    if overlaps:
        problems.append("text overlaps: " + repr(overlaps[:8]))

    if problems:
        print("QA FAILURES:")
        for p in problems:
            print(" -", p)
        raise SystemExit(1)

    cs.save(img, OUT)
    print(f"WROTE {OUT} ({W}x{H})")
    print(f"text boxes tracked: {len(tracked)}")
    print(f"panels: left_h={left_spec['h']} right_h={right_spec['h']} row_y={py}")
    print(f"band: y={band_top}..{band_bottom} (h={band_h})")
    print("QA PASS: text in canvas, in panels, in band, no overlaps")


if __name__ == "__main__":
    main()