#!/usr/bin/env python3
"""Build posts.csv + assets.csv from LOCAL sources only (no crawling)."""
import os, re, csv, glob

SITE = os.path.expanduser("~/Projects/site-code")
CAMP = os.path.expanduser("~/Projects/computational-sovereignty-campaign")
OUT = os.path.join(CAMP, "sales-audit")

def fm(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return m.group(1) if m else ""

def field(fmtext, key):
    m = re.search(rf"^{key}:\s*(.+)$", fmtext, re.M)
    return m.group(1).strip().strip("'\"") if m else ""

def tags(fmtext):
    m = re.search(r"^tags:\s*\n((?:\s+-\s+.+\n?)+)", fmtext, re.M)
    if not m: return ""
    return ";".join(re.findall(r"-\s+(.+)", m.group(1)))

rows = []
banner_n = sample_n = book_n = amz_n = 0
for p in sorted(glob.glob(f"{SITE}/content/research/*.md")):
    t = open(p, encoding="utf-8", errors="ignore").read()
    f = fm(t)
    body = t
    title = field(f, "title") or os.path.basename(p)
    date = field(f, "date")
    slug = os.path.basename(p)[:-3]
    wc = len(re.findall(r"\S+", body))
    has_sample = "/sample" in body
    has_book = "/book" in body
    has_amz = "amazon.com" in body
    banner = ("Get the Book" in body) or ("From the Book" in body)
    banner_link = ""
    if banner:
        m = re.search(r"(?:Get the Book|From the Book)[^\n]*?(https?://[^\s\)\"]+)", body)
        banner_link = m.group(1) if m else ""
    rows.append(dict(url=f"/blog/{slug}", title=title, date=date, tags=tags(f),
                     words=wc, links_sample=int(has_sample), links_book=int(has_book),
                     links_amazon=int(has_amz), book_banner=int(banner), banner_link=banner_link))
    banner_n += banner; sample_n += has_sample; book_n += has_book; amz_n += has_amz

with open(f"{OUT}/posts.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# assets.csv from campaign dir
arows = []
for cat, typ in [("memes","meme"),("images","image"),("video","video")]:
    d = os.path.join(CAMP, cat)
    for root,_,fs in os.walk(d):
        for fn in sorted(fs):
            if fn.endswith((".png",".mp4")):
                arows.append(dict(file=os.path.relpath(os.path.join(root,fn),CAMP),
                                  type=typ, topic=cat, destination="https://www.amazon.com/dp/B0HMWFR6G7"))
with open(f"{OUT}/assets.csv","w",newline="") as fh:
    w=csv.DictWriter(fh,fieldnames=list(arows[0].keys())); w.writeheader(); w.writerows(arows)

print("posts:", len(rows), "assets:", len(arows))
print("banner:", banner_n, "sample:", sample_n, "book:", book_n, "amazon:", amz_n)