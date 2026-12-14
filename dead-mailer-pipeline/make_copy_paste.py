#!/usr/bin/env python3
"""Make out/NNN/copy-paste.html: the whole issue with every image embedded, plus copy buttons for
title, subtitle, cover and the LinkedIn post. Open it in Chrome, click the red button, paste into a
LinkedIn article or a Substack post. Run after build.py:  python3 newsletter/make_copy_paste.py newsletter/out/NNN"""
import base64, html, json, re, sys
from pathlib import Path

out = Path(sys.argv[1]).resolve()
src = (out / "paste.html").read_text(encoding="utf-8")
body = src.split("</p>", 1)[1].rsplit("</body>", 1)[0]            # drop the yellow how-to note
body = re.sub(r'<p class="imgnote">.*?</p>', "", body)
body = re.sub(r"<h1>.*?</h1>\s*", "", body, count=1, flags=re.S)   # the editor has its own title box
body = re.sub(r"<p><em>The Dead Mailer\. Mailbox: the Internet&rsquo;s graveyard\.</em></p>\s*", "", body, count=1)
body = body.replace("<h2>Dead Funny</h2><p><strong>Dead Funny</strong></p>", "<h2>Dead Funny</h2>")
b64 = lambda p: "data:image/png;base64," + base64.b64encode(Path(p).read_bytes()).decode()
n = [0]
def img(m):
    n[0] += 1
    return (f'<figure class="fig"><img src="{b64(out / m.group(1))}" alt="{m.group(2)}" style="max-width:100%">'
            f'<button class="cp ui" data-img="{n[0]}">Copy image {n[0]}</button></figure>')
body = re.sub(r'<img src="(img/[^"]+)" alt="([^"]*)"[^>]*>', img, body)
meta = json.loads((out / "meta.json").read_text())
li = (out / "linkedin-post.txt").read_text(encoding="utf-8")
num = meta.get("edition") or meta.get("issue")
page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dead Mailer issue {num}: copy and paste</title>
<style>
body{{font-family:Georgia,serif;max-width:720px;margin:0 auto;padding:24px 16px 80px;line-height:1.6;color:#1A1D29;background:#fff}}
.ui{{font-family:Arial,sans-serif}}
.panel{{background:#FFF6D6;border:1px solid #E5C76B;border-radius:10px;padding:16px 18px;margin:0 0 22px;font-size:15px}}
.panel h2{{font-family:Arial,sans-serif;font-size:18px;margin:0 0 8px}}
.panel ol{{margin:6px 0 0;padding-left:20px}} .panel li{{margin:4px 0}}
button{{font:600 14px Arial,sans-serif;background:#1A1D29;color:#fff;border:0;border-radius:8px;padding:9px 14px;cursor:pointer;margin:4px 6px 4px 0}}
button.big{{background:#B8232F;font-size:16px;padding:12px 18px}}
.field{{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:6px 0}}
.field code{{font-family:Georgia,serif;background:#fff;border:1px solid #E5C76B;border-radius:6px;padding:6px 8px;flex:1;min-width:220px}}
.fig{{margin:16px 0}} .fig button{{display:block;margin-top:6px;background:#474D59;font-size:12px;padding:6px 10px}}
#article{{border:3px dashed #E5C76B;border-radius:10px;padding:8px 20px 20px}}
.ok{{color:#1E4A31;font:600 13px Arial,sans-serif;margin-left:6px}}
textarea{{width:100%;height:160px;font:14px Arial,sans-serif;border:1px solid #E5C76B;border-radius:6px;padding:8px;box-sizing:border-box}}
img.cover{{max-width:100%;border-radius:8px;border:1px solid #ddd}}
</style></head><body>
<div class="panel ui"><h2>1. Copy the whole issue</h2>
<button class="big" id="copyAll">Copy the whole issue (text + images)</button><span class="ok" id="okAll"></span>
<ol><li><b>LinkedIn:</b> Write article (as The Dead Mailer), click into the body, paste. <b>Substack:</b> New post, Text post, click "Start writing", paste.</li>
<li>Scroll through. If an image didn't come across, click its grey <b>Copy image</b> button below and paste it into the same spot (or right-click the image, Copy image).</li></ol></div>
<div class="panel ui"><h2>2. Title, subtitle and cover</h2>
<div class="field"><code id="t">{html.escape(meta["title"])}</code><button data-copy="t">Copy title</button></div>
<div class="field"><code id="s">{html.escape(meta["preheader"])}</code><button data-copy="s">Copy subtitle</button></div>
<p style="margin:8px 0 4px">Cover (LinkedIn: Upload cover image. Substack: Settings, Social preview). Right-click and save, or:</p>
<img class="cover" id="coverImg" src="{b64(out / "social.png")}" alt="Issue {num} cover"><br><button class="cp" data-img="cover">Copy cover image</button>
<p style="margin:10px 0 0"><b>Substack:</b> Continue, audience Everyone, send by email, test email first. <b>LinkedIn:</b> Next, paste the share text, Publish.</p></div>
<div class="panel ui"><h2>3. Feed post text</h2><textarea id="li">{html.escape(li)}</textarea>
<button data-copy="li">Copy post text</button> Replace the link placeholder with your post link. Video: the teaser reel.</div>
<p class="ui" style="font-weight:600;margin:24px 0 8px">The issue, exactly as it will paste:</p>
<div id="article">{body}</div>
<script>
function flash(el,msg){{const s=document.createElement('span');s.className='ok';s.textContent=msg;el.after(s);setTimeout(()=>s.remove(),2500)}}
function selectCopy(node){{const r=document.createRange();r.selectNodeContents(node);const sel=getSelection();sel.removeAllRanges();sel.addRange(r);let ok=false;try{{ok=document.execCommand('copy')}}catch(e){{}};sel.removeAllRanges();return ok}}
document.getElementById('copyAll').onclick=async function(){{
  const art=document.getElementById('article').cloneNode(true);art.querySelectorAll('button').forEach(b=>b.remove());
  const holder=document.createElement('div');holder.style.position='fixed';holder.style.left='-9999px';holder.appendChild(art);document.body.appendChild(holder);
  let ok=selectCopy(art);
  if(!ok&&navigator.clipboard&&window.ClipboardItem){{try{{await navigator.clipboard.write([new ClipboardItem({{'text/html':new Blob([art.innerHTML],{{type:'text/html'}}),'text/plain':new Blob([art.innerText],{{type:'text/plain'}})}})]);ok=true}}catch(e){{}}}}
  holder.remove();
  document.getElementById('okAll').textContent=ok?'Copied. Now paste into LinkedIn or Substack.':'Select everything in the dashed box and copy instead.';
}};
document.querySelectorAll('[data-copy]').forEach(b=>b.onclick=()=>{{const el=document.getElementById(b.dataset.copy);let ok=false;
  if(el.tagName==='TEXTAREA'){{el.select();try{{ok=document.execCommand('copy')}}catch(e){{}}}}else ok=selectCopy(el);
  if(!ok&&navigator.clipboard){{navigator.clipboard.writeText(el.value||el.innerText).then(()=>flash(b,'Copied')).catch(()=>flash(b,'Select it and copy by hand'))}}else flash(b,ok?'Copied':'Select it and copy by hand')}});
async function copyImg(img,b){{try{{const c=document.createElement('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;c.getContext('2d').drawImage(img,0,0);
  const blob=await new Promise(r=>c.toBlob(r,'image/png'));await navigator.clipboard.write([new ClipboardItem({{'image/png':blob}})]);flash(b,'Image copied. Paste it in.')}}
  catch(e){{flash(b,'Right-click the image, then Copy image')}}}}
document.querySelectorAll('button.cp').forEach(b=>b.onclick=()=>{{const img=b.dataset.img==='cover'?document.getElementById('coverImg'):b.parentElement.querySelector('img');copyImg(img,b)}});
</script></body></html>'''
(out / "copy-paste.html").write_text(page, encoding="utf-8")
print("wrote", out / "copy-paste.html", n[0], "images")
