#!/usr/bin/env python3
"""Short-form marketing videos for CS campaign.
Resumable: narration (vox Qwen3-TTS, Daniel's Me.wav clone) -> designed 9:16 frames
-> hard-cut ffmpeg assembly -> optional generated drone bed.
"""
import sys, os, json, time, wave, urllib.request, struct
sys.path.insert(0, os.path.dirname(__file__))
from cs_design import *

ROOT = "/Users/danielkliewer/Projects/computational-sovereignty-campaign"
WORK = f"{ROOT}/work_video"
AUD = f"{WORK}/audio"; FR = f"{WORK}/frames"; CL = f"{WORK}/clips"; OUT = f"{ROOT}/video"
for d in (AUD, FR, CL, OUT, f"{OUT}/short-form", f"{OUT}/explainers", f"{OUT}/advertisements"):
    os.makedirs(d, exist_ok=True)
VOX = "http://127.0.0.1:7860/api/generate"
FF = "ffmpeg"
W, H = 1080, 1920

VIDEOS = {
 "hook-15s": dict(kind="ad", beats=[
   ("You don't own the intelligence.", None),
   ("You rent access to it.", None),
   ("There is a way to own it.", None),
   ("Computational Sovereignty. Free chapter in bio.", True)]),
 "explainer-30s": dict(kind="edu", beats=[
   ("What is computational sovereignty?", None),
   ("Running AI on hardware you own.", None),
   ("Open weights. Local inference. No landlord.", None),
   ("Models you can inspect. Agents you can govern.", None),
   ("The future of intelligence is local-first.", None),
   ("Computational Sovereignty: Building Local-First AI Systems.", True)]),
 "intro-60s": dict(kind="book", beats=[
   ("Every dependency you don't own is a bill you haven't been sent yet.", None),
   ("Your AI runs on someone else's computer.", None),
   ("The model changes without a changelog. The terms change without you.", None),
   ("Build it locally. Keep your data. Govern your systems.", None),
   ("Powerful intelligence without a landlord.", None),
   ("The future of intelligence should not require the surrender of human agency.", None),
   ("Computational Sovereignty. A practical guide to building AI systems you control.", True),
   ("Free chapter: danielkliewer.com/sample", True)]),
 "local-vs-cloud-20s": dict(kind="split", beats=[
   ("Cloud AI: per token, forever.", "cloud"),
   ("Local AI: fixed hardware.", "local"),
   ("Cloud AI: their logs.", "cloud"),
   ("Local AI: never leaves.", "local"),
   ("Know which one you're building.", None)]),
 "independence-60s": dict(kind="drama", beats=[
   ("We built these systems to expand human agency.", None),
   ("Then we gave away the controls.", None),
   ("The cloud is someone else's computer. That's a liability.", None),
   ("Own the weights. Own the box. Own the outcome.", None),
   ("Intelligence without a landlord.", None),
   ("Computational Sovereignty. By Daniel Kliewer.", True)]),
}

def synth(text):
    data = json.dumps({"text": text, "voice_file": "Me.wav", "speed": 1.0}).encode()
    req = urllib.request.Request(VOX, data=data, headers={"Content-Type": "application/json"})
    for attempt in range(10):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read().decode())
        except Exception:
            time.sleep(3)
    raise RuntimeError("vox unavailable")

def narr_path(vid, i):
    return f"{AUD}/{vid}_{i:02d}.wav"

def get_narr(vid, i, text):
    p = narr_path(vid, i)
    if os.path.exists(p):
        return p, wav_dur(p)
    res = synth(text)
    dur = float(res.get("duration", 0))
    src = res.get("path")
    if not src or not os.path.exists(src):
        fid = res.get("file_id")
        cand = [os.path.join(os.path.dirname(VOX.replace("/api/generate","")), "outputs", f) for f in []]
        import glob
        cand = glob.glob(f"/Users/danielkliewer/Documents/Projects/vox/outputs/{fid}*.wav")
        src = cand[0] if cand else None
    if not src:
        raise RuntimeError("no wav")
    # normalize to 44100 mono
    os.system(f'{FF} -y -i "{src}" -ar 44100 -ac 1 "{p}" 2>/dev/null')
    return p, wav_dur(p)

def wav_dur(p):
    with wave.open(p, "rb") as w:
        return w.getnframes() / float(w.getframerate())

def frame(text, cover, accent):
    img = vgrad((W, H), BG, (4, 7, 9)).convert("RGBA")
    img.alpha_composite(constellation((W, H), seed=len(text) % 30))
    img = img.convert("RGB"); d = ImageDraw.Draw(img)
    d.text((60, 90), "COMPUTATIONAL SOVEREIGNTY", font=font(F_MONO, 30), fill=TEAL)
    cv = None
    if cover:
        cv = book_cover(620); img.paste(cv, ((W-cv.size[0])//2, H-760))
    cap_h = (H-760-260) if cover else (H-300)
    f, lines = fit(d, text, F_BLACK, W-160, 92)
    y = 300
    for l in lines:
        wl = d.textlength(l, font=f)
        d.text(((W-wl)/2, y), l, font=f, fill=WHITE); y += int(f.size*1.18)
    rule(d, W//2-70, y+30, 140, accent, 5)
    return img

def drone(total):
    import numpy as np
    sr = 44100; n = int(sr*total)
    t = np.linspace(0, total, n, endpoint=False)
    sig = 0.5*np.sin(2*np.pi*55*t) + 0.3*np.sin(2*np.pi*110*t) + 0.15*np.sin(2*np.pi*165*t)
    env = np.linspace(0.6, 1.0, n)
    data = (sig*env*9000).astype(np.int16)
    p = f"{WORK}/drone.wav"
    import wave as _w
    with _w.open(p, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(data.tobytes())
    return p

def build():
    for vid, spec in VIDEOS.items():
        clips = []
        for i, (text, cov) in enumerate(spec["beats"]):
            accent = RED if cov == "cloud" else (GREEN if cov == "local" else TEAL)
            ap, dur = get_narr(vid, i, text)
            cdur = dur + 1.0
            fp = f"{FR}/{vid}_{i:02d}.png"; cp = f"{CL}/{vid}_{i:02d}.mp4"
            if not os.path.exists(fp):
                save(frame(text, cov is True, accent), fp)
            # pad audio to cdur
            pad = f"{CL}/{vid}_{i:02d}_pad.wav"
            os.system(f'{FF} -y -i "{ap}" -af "apad=whole_dur={cdur:.3f}" -ar 44100 -ac 1 "{pad}" 2>/dev/null')
            if not os.path.exists(cp):
                os.system(f'{FF} -y -loop 1 -t {cdur:.3f} -i "{fp}" -i "{pad}" -c:v libx264 -pix_fmt yuv420p -r 24 -c:a aac -b:a 160k -t {cdur:.3f} "{cp}" 2>/dev/null')
            clips.append(cp)
        # concat
        outp = None
        for sub in ("short-form", "explainers", "advertisements"):
            if spec["kind"] in ("ad",) and sub == "advertisements": outp = f"{OUT}/advertisements/{vid}.mp4"
            elif spec["kind"] == "edu" and sub == "explainers": outp = f"{OUT}/explainers/{vid}.mp4"
            elif spec["kind"] in ("book", "split", "drama") and sub == "short-form": outp = f"{OUT}/short-form/{vid}.mp4"
        if outp and not os.path.exists(outp):
            inp = []
            for c in clips: inp += ["-i", c]
            streams = "".join(f"[{i}:v][{i}:a]" for i in range(len(clips)))
            os.system(f'{FF} -y ' + " ".join(inp) + f' -filter_complex "{streams}concat=n={len(clips)}:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "{outp}" 2>/dev/null')
        print("BUILT", vid, "->", outp)

if __name__ == "__main__":
    build()