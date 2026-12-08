#!/usr/bin/env python3
"""Cycle 01 media: 3 PIL graphics (cs_design) + 1 comprehensive narrated video (Vox).
Resumable per-beat. Verification is separate (ffprobe + frame vision by operator/agent)."""
import sys, os, json, time, wave, urllib.request, glob, subprocess
ROOT = "/Users/danielkliewer/Projects/computational-sovereignty-campaign"
sys.path.insert(0, f"{ROOT}/tools")
from cs_design import *
AUTO = f"{ROOT}/autonomous"
for d in ("images","video","frames","audio","clips"):
    os.makedirs(f"{AUTO}/{d}", exist_ok=True)
W,H = 1080,1920

def synth(text):
    data = json.dumps({"text": text, "voice_file": "Me.wav", "speed": 1.0}).encode()
    req = urllib.request.Request("http://127.0.0.1:7860/api/generate", data=data, headers={"Content-Type":"application/json"})
    for a in range(8):
        try:
            with urllib.request.urlopen(req, timeout=300) as r: return json.loads(r.read().decode())
        except Exception as e:
            print("vox retry", a, e); time.sleep(3)
    raise RuntimeError("vox unavailable")

def wav_dur(p):
    with wave.open(p,"rb") as w: return w.getnframes()/float(w.getframerate())

def get_narr(i, text):
    p = f"{AUTO}/audio/cycle01_{i:02d}.wav"
    if os.path.exists(p) and wav_dur(p) > 0.4: return p, wav_dur(p)
    res = synth(text); src = res.get("path")
    if not src or not os.path.exists(src):
        fid = res.get("file_id","")
        # try audio endpoint first
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:7860/api/audio/{fid}", timeout=120) as r:
                open(p,"wb").write(r.read()); return p, wav_dur(p)
        except Exception as e: print("audio fetch fail", e)
        cand = sorted(glob.glob(f"/Users/danielkliewer/Documents/Projects/vox/outputs/{fid}*.wav")) or sorted(glob.glob(f"{os.path.expanduser('~/Documents')}/**/{fid}*.wav", recursive=True))
        if not cand: raise RuntimeError(f"no wav for beat {i}: {res}")
        src = cand[0]
    subprocess.run(["ffmpeg","-y","-v","error","-i",src,"-ar","44100","-ac","1",p], check=True)
    d = wav_dur(p)
    if d > 25: raise RuntimeError(f"beat {i} suspicious duration {d:.1f}s")
    return p, d

def frame(text, cover, accent, idx):
    img = vgrad((W,H), BG, (4,7,9)).convert("RGBA")
    img.alpha_composite(constellation((W,H), seed=idx*3+1))
    img = img.convert("RGB"); d = ImageDraw.Draw(img)
    d.text((60,90), "COMPUTATIONAL SOVEREIGNTY", font=font(F_MONO,30), fill=TEAL)
    if cover:
        cv = book_cover(620); img.paste(cv, ((W-cv.size[0])//2, H-760))
    f, lines = fit(d, text, F_BLACK, W-160, 88)
    y = 300
    for l in lines:
        wl = d.textlength(l, font=f); d.text(((W-wl)/2,y), l, font=f, fill=WHITE); y += int(f.size*1.18)
    rule(d, W//2-70, y+30, 140, accent, 5)
    d.text((60, H-90), "CYCLE 01 · DANIELKLIEWER.COM/SAMPLE", font=font(F_MONO,24), fill=MUTED)
    return img

BEATS = [
 ("Your AI runs on someone else's computer.", False),
 ("The model changes without a changelog. The terms change without you.", False),
 ("There is another way: build it on hardware you own.", False),
 ("The model proposes. The machine decides.", False),
 ("Every action logged. Every claim checked against its evidence.", False),
 ("Open weights. Local inference. Knowledge you can audit.", False),
 ("Computational Sovereignty: Building Local-First AI Systems.", True),
 ("By Daniel Kliewer. Free chapter: danielkliewer.com/sample", True),
]

def build_video():
    clips = []
    for i,(text,cov) in enumerate(BEATS):
        ap, dur = get_narr(i, text); cdur = round(dur + 0.9, 3)
        print(f"beat {i} dur={dur:.2f} clip={cdur:.2f} :: {text[:60]}")
        fp = f"{AUTO}/frames/cycle01_{i:02d}.png"; cp = f"{AUTO}/clips/cycle01_{i:02d}.mp4"
        if not os.path.exists(fp): save(frame(text, cov, TEAL if not cov else AMBER, i), fp)
        pad = f"{AUTO}/clips/cycle01_{i:02d}_pad.wav"
        subprocess.run(["ffmpeg","-y","-v","error","-i",ap,"-af",f"apad=whole_dur={cdur:.3f}","-ar","44100","-ac","1",pad], check=True)
        if not os.path.exists(cp):
            subprocess.run(["ffmpeg","-y","-v","error","-loop","1","-t",str(cdur),"-i",fp,"-i",pad,"-c:v","libx264","-pix_fmt","yuv420p","-r","24","-c:a","aac","-b:a","160k","-t",str(cdur),cp], check=True)
        clips.append(cp)
    out = f"{AUTO}/video/computational-sovereignty-cycle01.mp4"
    args = ["ffmpeg","-y","-v","error"]
    for c in clips: args += ["-i", c]
    streams = "".join(f"[{i}:v][{i}:a]" for i in range(len(clips)))
    args += ["-filter_complex", f"{streams}concat=n={len(clips)}:v=1:a=1[v][a]", "-map","[v]","-map","[a]","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart", out]
    subprocess.run(args, check=True)
    print("BUILT", out)

def poster():
    img = vgrad((1200,1500), BG, (5,9,11)).convert("RGBA"); img.alpha_composite(constellation((1200,1500), seed=11))
    img = img.convert("RGB"); d = ImageDraw.Draw(img)
    d.text((70,80), "COMPUTATIONAL SOVEREIGNTY", font=font(F_MONO,32), fill=TEAL)
    f, lines = fit(d, "The model proposes. The machine decides.", F_BLACK, 1060, 84)
    y=170
    for l in lines: d.text((70,y), l, font=f, fill=WHITE); y += int(f.size*1.15)
    cv = book_cover(620); img.paste(cv, (70, y+40))
    tx = 70+cv.size[0]+50
    for j, t in enumerate(["BUILDING LOCAL-FIRST AI SYSTEMS","214 pages · 24 chapters","Working code throughout","$88 hardcover"]):
        d.text((tx, y+90+j*86), t, font=font(F_SANS,34), fill=AMBER if j==0 else WHITE)
    rule(d, 70, 1380, 1060, TEAL, 4)
    d.text((70,1410), "FREE CHAPTER: DANIELKLIEWER.COM/SAMPLE", font=font(F_MONO,28), fill=MUTED)
    save(img, f"{AUTO}/images/poster-cycle01.png"); print("poster ok")

def quote():
    img = vgrad((1200,1200), BG2, BG).convert("RGBA"); img.alpha_composite(constellation((1200,1200), seed=4))
    img = img.convert("RGB"); d = ImageDraw.Draw(img)
    f, lines = fit(d, "“Owning your execution environment is a precondition for trusting what it produces.”", F_SERIF, 1000, 62)
    y=320
    for l in lines: wl=d.textlength(l,font=f); d.text(((1200-wl)/2,y), l, font=f, fill=WHITE); y+=int(f.size*1.3)
    rule(d, 530, y+40, 140, AMBER, 5)
    d.text((330,y+90), "— DANIELKLIEWER.COM", font=font(F_MONO,28), fill=TEAL)
    footer(img, "COMPUTATIONAL SOVEREIGNTY · FREE CHAPTER: DANIELKLIEWER.COM/SAMPLE")
    save(img, f"{AUTO}/images/quote-cycle01.png"); print("quote ok")

def infographic():
    img = Image.new("RGB",(1600,1000), BG); d = ImageDraw.Draw(img)
    d.text((60,50), "THE EXECUTION BOUNDARY", font=font(F_BLACK,54), fill=WHITE)
    boxes = [("MODEL","proposes"),("GATE","decides"),("SYSTEM","executes"),("AUDIT LOG","hash-chained")]
    x=60
    for title, sub in boxes:
        d.rounded_rectangle([x,300,x+320,560], radius=24, outline=TEAL, width=4); d.rectangle([x,300,x+320,380], fill=PANEL2)
        for txt, size, col, yy in [(title,34,WHITE,318),(sub,26,MUTED,430)]:
            f=font(F_SANS,size); wl=d.textlength(txt,font=f); d.text((x+(320-wl)/2,yy), txt, font=f, fill=col)
        if x+320 < 1500: d.polygon([(x+332,415),(x+368,430),(x+332,445)], fill=AMBER)
        x += 360
    d.text((60,565), "allowlist · fail-closed · unknown or malformed => DENY", font=font(F_MONO,24), fill=AMBER)
    f, lines = fit(d, "Every decision is logged where the proposer cannot rewrite it.", F_SANS, 1480, 36)
    y=640
    for l in lines: d.text((60,y), l, font=f, fill=WHITE); y+=52
    d.text((60,880), "DEMO: autonomous/demos/demo1_gate.py · DANIELKLIEWER.COM/SAMPLE", font=font(F_MONO,26), fill=TEAL)
    save(img, f"{AUTO}/images/infographic-boundary-cycle01.png"); print("infographic ok")

if __name__ == "__main__":
    poster(); quote(); infographic(); build_video()
