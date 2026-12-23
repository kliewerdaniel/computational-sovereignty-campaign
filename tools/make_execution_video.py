#!/usr/bin/env python3
"""Cycle 16: 'What a signature proves, and what it does not' (30-40s, 9:16).

Resumable: Vox TTS -> designed 1080x1920 frames -> hard-cut ffmpeg concat.
Local-first: Vox :7860 for narration, PIL/cs_design for frames, ffmpeg for mux.
Text is grounded in the book's verification thesis and its verified facts only.
"""
import os, sys, json, wave, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'templates'))
sys.path.insert(0, os.path.dirname(__file__))
import cs_design as cs
from cs_design import vgrad, constellation, font, fit, rule, book_cover, save, TEAL, WHITE, BG

ROOT = "/Users/danielkliewer/Projects/computational-sovereignty-campaign"
WORK = f"{ROOT}/work_video"
AUD, FR, CL = f"{WORK}/audio16", f"{WORK}/frames16", f"{ROOT}/video/short-form"
for d in (AUD, FR, CL):
    os.makedirs(d, exist_ok=True)
VOX = "http://127.0.0.1:7860/api/generate"
FF = "ffmpeg"
W, H = 1080, 1920
NARR = {}


def synth(text, key):
    """Ask Vox for one line; return (wav_path, duration)."""
    if key in NARR:
        return NARR[key]
    import json, urllib.request, time, glob
    data = json.dumps({"text": text, "voice_file": "Me.wav", "speed": 1.0}).encode()
    req = urllib.request.Request(VOX, data=data, headers={"Content-Type": "application/json"})
    res = None
    for _ in range(10):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                res = json.loads(r.read().decode())
            break
        except Exception:
            time.sleep(3)
    if not res:
        raise RuntimeError("vox unavailable")
    fid = res.get("file_id")
    cand = glob.glob(f"/Users/danielkliewer/Documents/Projects/vox/outputs/{fid}*.wav")
    if not cand:
        raise RuntimeError("no wav for " + fid)
    dst = f"{AUD}/{key}.wav"
    subprocess.run([FF, "-y", "-i", cand[0], "-ar", "44100", "-ac", "1", dst],
                   check=True, capture_output=True)
    with wave.open(dst, "rb") as w:
        dur = w.getnframes() / float(w.getframerate())
    NARR[key] = (dst, dur)
    return NARR[key]


def frame(kicker, text, cover=False, accent=TEAL, counter=None):
    """One designed 9:16 frame; sized to content, never a fixed text box."""
    img = vgrad((W, H), BG, (4, 7, 9)).convert("RGBA")
    img.alpha_composite(constellation((W, H), seed=len(text) % 30))
    img = img.convert("RGB")
    d = __import__("PIL.ImageDraw", fromlist=["ImageDraw"]).Draw(img)
    d.text((72, 118), kicker.upper(), font=font(cs.F_MONO, 32), fill=accent)
    d.text((72, 166), "COMPUTATIONAL SOVEREIGNTY", font=font(cs.F_MONO, 26), fill=(150, 168, 186))
    if cover:
        cv = book_cover(520)
        img.paste(cv, ((W - cv.size[0]) // 2, H - 620))
        cap_h = H - 620 - 150
        counter = None
    else:
        cap_h = H - 420
    size = 88
    y0 = 330
    while size > 40:
        f, lines = fit(d, text, cs.F_BLACK, W - 180, size)
        y = y0 + sum(int(f.size * 1.2) for _ in lines)
        if y + 110 <= cap_h:
            break
        size -= 8
    else:
        raise SystemExit(f"frame text will not fit for {kicker!r} (cap_h={cap_h:.0f})")
    y = y0
    for line in lines:
        wl = d.textlength(line, font=f)
        d.text(((W - wl) / 2, y), line, font=f, fill=WHITE)
        y += int(f.size * 1.2)
    rule(d, W // 2 - 70, y + 34, 140, accent, 5)
    if counter:
        d.text((W - 170, H - 140), counter, font=font(cs.F_MONO, 30), fill=(150, 168, 186))
    return img


BEATS = [
    ("what a signature proves", "It proves where a directive came from, and that the bytes are intact."),
    ("what it does not prove", "It does not prove the directive was safe to run."),
    ("the product", "Verification, not trust, is the product."),
    ("the check", "Who signed it, are the bytes intact, and does the policy allow it?"),
    ("the book", "Computational Sovereignty, by Daniel Kliewer. Chapter one is free."),
]


def build():
    clips = []
    for i, (kicker, text) in enumerate(BEATS):
        key = f"b{i:02d}"
        ap, dur = synth(text, key)
        cdur = dur + 1.0
        fp = f"{FR}/{key}.png"
        cp = f"{CL}/{key}.mp4"
        if not os.path.exists(fp):
            save(frame(kicker, text, cover=(i == len(BEATS) - 1),
                      counter=f"{i + 1} / {len(BEATS)}"), fp)
        pad = f"{CL}/{key}_pad.wav"
        subprocess.run([FF, "-y", "-i", ap, "-af", f"apad=whole_dur={cdur:.3f}",
                        "-ar", "44100", "-ac", "1", pad], check=True, capture_output=True)
        if not os.path.exists(cp):
            subprocess.run([FF, "-y", "-loop", "1", "-t", f"{cdur:.3f}", "-i", fp,
                            "-i", pad, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                            "-r", "24", "-c:a", "aac", "-b:a", "160k",
                            "-t", f"{cdur:.3f}", cp], check=True, capture_output=True)
        clips.append(cp)
        print(f"beat {i + 1}/{len(BEATS)}: {dur:.2f}s audio -> {cdur:.2f}s clip")
    outp = f"{CL}/verification-30s.mp4"
    if os.path.exists(outp):
        print("EXISTS", outp)
        return outp
    inp = []
    for c in clips:
        inp += ["-i", c]
    streams = "".join(f"[{i}:v][{i}:a]" for i in range(len(clips)))
    subprocess.run([FF, "-y"] + inp + [
        "-filter_complex", f"{streams}concat=n={len(clips)}:v=1:a=1[v][a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", outp],
        check=True, capture_output=True)
    print("BUILT", outp)
    return outp


if __name__ == "__main__":
    print(build())
