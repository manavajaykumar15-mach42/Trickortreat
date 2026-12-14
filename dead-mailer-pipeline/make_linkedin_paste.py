#!/usr/bin/env python3
"""LinkedIn's article editor drops pasted images and turns their alt text into heading-sized lines.
This makes a LinkedIn-safe version: clean text with [IMAGE NN] markers, plus numbered image files to upload.
Usage: python3 newsletter/make_linkedin_paste.py newsletter/out/NNN
Writes linkedin-paste.html and linkedin-images/NN-name.png (+ linkedin-images.zip)."""
import base64, html, re, sys, zipfile
from pathlib import Path
from bs4 import BeautifulSoup

out = Path(sys.argv[1])
soup = BeautifulSoup((out / "copy-paste.html").read_text(encoding="utf-8"), "html.parser")
art = soup.find(id="article")
for el in art.select(".ui, button, script"):
    el.decompose()

imgdir = out / "linkedin-images"; imgdir.mkdir(exist_ok=True)
for f in imgdir.glob("*.png"): f.unlink()
files = []
for n, fig in enumerate(art.find_all("figure"), 1):
    img = fig.find("img"); alt = (img.get("alt") or "").strip()
    slug = re.sub(r"[^a-z0-9]+", "-", alt.lower())[:40].strip("-") or "image"
    name = f"{n:02d}-{slug}.png"
    (imgdir / name).write_bytes(base64.b64decode(img["src"].split(",", 1)[1]))
    files.append((name, img["src"], alt))
    marker = soup.new_tag("p"); b = soup.new_tag("strong"); b.string = f"[IMAGE {n:02d}]"; marker.append(b)
    fig.replace_with(marker)

# desk labels ("Cold open" etc.) sit right under each heading; LinkedIn styles them as headings too, so drop them
for p in art.find_all("p"):
    kids = [c for c in p.contents if str(c).strip()]
    if len(kids) == 1 and getattr(kids[0], "name", None) == "strong" and not kids[0].get_text().startswith("[IMAGE"):
        prev = p.find_previous_sibling()
        if prev is not None and prev.name in ("h2", "h3"):
            p.decompose()
# LinkedIn only has one heading size it keeps well: use h2 for section heads, plain bold for sub-heads
for h3 in art.find_all("h3"):
    h3.name = "p"; inner = soup.new_tag("strong"); inner.string = h3.get_text(); h3.clear(); h3.append(inner)

body = art.decode_contents()
with zipfile.ZipFile(out / "linkedin-images.zip", "w") as z:
    for name, _, _ in files:
        z.write(imgdir / name, f"linkedin-images/{name}")

cards = "".join(
    f'<div class="im"><img src="{src}" alt=""><div><b>[IMAGE {i:02d}]</b> <a download="{name}" href="{src}">Download {name}</a>'
    f'<br><button data-i="{i}">Copy image {i:02d}</button></div></div>' for i, (name, src, alt) in enumerate(files, 1))
page = f"""<!doctype html><html><head><meta charset="utf-8"><title>LinkedIn paste: Dead Mailer</title>
<style>body{{font:16px/1.5 -apple-system,Segoe UI,sans-serif;max-width:760px;margin:24px auto;padding:0 16px;color:#1A1D29;background:#FCFCF8}}
.box{{background:#FFF6C9;border:2px solid #1A1D29;border-radius:8px;padding:14px 18px;margin:0 0 18px}}
.go{{background:#B8232F;color:#fff;border:0;border-radius:6px;padding:12px 18px;font-size:17px;font-weight:700;cursor:pointer}}
#art{{border:1px dashed #999;padding:8px 18px;background:#fff}} .im{{display:flex;gap:12px;align-items:center;margin:10px 0}} .im img{{width:160px;border:1px solid #ccc}}
button{{cursor:pointer}}</style></head><body>
<div class="box"><b>LinkedIn article, step by step</b><ol>
<li>In the LinkedIn editor, click into the body, press Cmd+A, then Delete, to clear the broken paste.</li>
<li>Click <b>Copy article text</b> below, click into the empty body, and paste with Cmd+V.</li>
<li>Find each bold <b>[IMAGE 01]</b>, <b>[IMAGE 02]</b> line. Click the line, select its text and delete it, then click the picture icon in LinkedIn's toolbar and upload that number's file from <b>linkedin-images.zip</b>. You can also use Download below.</li>
<li>Cover image (the big box at the top): upload <b>social.png</b>.</li>
</ol></div>
<p><button class="go" id="copy">Copy article text</button> <span id="ok"></span></p>
<div id="art">{body}</div>
<h2>Images to upload ({len(files)})</h2>{cards}
<script>
document.getElementById('copy').onclick=async()=>{{const a=document.getElementById('art');
 try{{await navigator.clipboard.write([new ClipboardItem({{'text/html':new Blob([a.innerHTML],{{type:'text/html'}}),'text/plain':new Blob([a.innerText],{{type:'text/plain'}})}})]);}}
 catch(e){{const r=document.createRange();r.selectNodeContents(a);const s=getSelection();s.removeAllRanges();s.addRange(r);document.execCommand('copy');s.removeAllRanges();}}
 document.getElementById('ok').textContent='Copied. Now paste into LinkedIn.';}};
document.querySelectorAll('button[data-i]').forEach(b=>b.onclick=async()=>{{const img=b.closest('.im').querySelector('img');
 const blob=await (await fetch(img.src)).blob();await navigator.clipboard.write([new ClipboardItem({{'image/png':blob}})]);b.textContent='Copied';}});
</script></body></html>"""
(out / "linkedin-paste.html").write_text(page, encoding="utf-8")
print("linkedin-paste.html,", len(files), "images")
