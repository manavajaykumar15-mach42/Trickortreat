#!/usr/bin/env python3
"""Build every edition of a Dead Mailer issue from one markdown file.

Usage:  python3 newsletter/build.py newsletter/issues/000.md

Writes to newsletter/out/NNN/:
  email.html          Gmail-safe edition (tables, inline styles, no scripts, no web fonts needed)
  email.txt           plain-text alternative for the same email
  web.html            animated web edition (Three.js + GSAP), from templates/web.html
  paste.html          clean page to open in a browser, select all, copy, paste into Substack or a LinkedIn article
  linkedin-post.txt   short feed post that links to the issue
  newsletter.pdf      the email edition as one continuous PDF page
  social.png          1200x630 share image (Substack, LinkedIn, directories, WhatsApp previews)
  meta.json           title, subject, preheader, sizes

Issue format: front matter (issue, date, title, subject, preheader; optional edition = public number, cover = img/file.png share image), then sections
  ## Heading {Desk name}
Blocks inside a section: paragraphs, - lists, 1. lists, > **Lead:** callouts,
and [[stamp VALUE | small line | small line]] for a postage-stamp number,
![alt text](img/file.png "caption") on its own line for an image (files live in out/NNN/img/),
and [[watch Label | https://link | source]] for a "watch the ad" card.
Front matter may set img_base: https://.../ so images load in email (default: img/, relative).
Desk names "Dead Funny" and "Sign-off" get their own treatment.
"""
import html, json, re, sys, textwrap
from pathlib import Path
import markdown

ROOT = Path(__file__).resolve().parent
# Notebook-graveyard palette (WCAG): ink on paper 16.3:1, pen links 8.5:1, pencil 8.3:1, red 6.2:1, ink on highlighter 13.5:1
C = dict(ground="#E6EAE3", sheet="#FCFCF8", ink="#1A1D29", muted="#474D59",
         rule="#C5D3E8", red="#B8232F", blue="#1F43A3", takebg="#FFE766", margin="#E7A3A8")
DARK_CSS = """@media (prefers-color-scheme: dark){
.dm-body,.dm-bg{background:#12141A!important}
.dm-card{background:#1B1E26!important;border-color:#3A4152!important}
.dm-ink,.dm-ink p,.dm-ink li,.dm-ink strong,.dm-h{color:#ECEEF2!important}
.dm-muted{color:#A9B0BD!important}
.dm-ink a{color:#8FB0FF!important}
.dm-take{background:#4A4220!important}
.dm-red{color:#FF8A93!important;border-color:#FF8A93!important}
.dm-margin{background:#5A2E33!important}
.dm-panel{opacity:.92}
}"""
SERIF = "Georgia,'Times New Roman',serif"
DISPLAY = "Impact,'Arial Narrow Bold','Arial Black',Arial,sans-serif"
TYPE = "'Courier New',Courier,monospace"


# ---------- parsing ----------
def parse(path):
    raw = Path(path).read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if not m:
        sys.exit("Issue file needs front matter between --- lines")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    sections = []
    for chunk in re.split(r"\n(?=## )", "\n" + m.group(2).strip()):
        chunk = chunk.strip()
        if not chunk.startswith("## "):
            continue
        head, _, body = chunk.partition("\n")
        hm = re.match(r"## (.*?)\s*\{(.*?)\}\s*$", head)
        title, desk = (hm.group(1), hm.group(2)) if hm else (head[3:], "")
        sections.append(dict(title=title.strip(), desk=desk.strip(), body=body.strip()))
    return meta, sections


def blocks(body):
    """Split a section body into ('stamp'|'take'|'md', payload) blocks."""
    out, buf = [], []
    def flush():
        if buf:
            out.append(("md", "\n".join(buf).strip()))
            buf.clear()
    for para in re.split(r"\n\s*\n", body):
        p = para.strip()
        if not p:
            continue
        im_ = re.match(r'!\[(.*?)\]\((\S+?)(?:\s+"(.*?)")?\)$', p)
        wm = re.match(r"\[\[watch (.*?)\]\]$", p)
        sm = re.match(r"\[\[stamp (.*?)\]\]$", p)
        pm = re.match(r"\[\[panel (.*?)\]\]$", p)
        if pm:
            flush(); out.append(("panel", [x.strip() for x in pm.group(1).split("|")] + [""]))
        elif im_:
            flush(); out.append(("img", [im_.group(1), im_.group(2), im_.group(3) or ""]))
        elif wm:
            flush(); out.append(("watch", [x.strip() for x in wm.group(1).split("|")] + ["", ""]))
        elif sm:
            flush(); out.append(("stamp", [x.strip() for x in sm.group(1).split("|")]))
        elif p.startswith("> "):
            flush(); out.append(("take", re.sub(r"^> ?", "", p, flags=re.M)))
        else:
            buf.append(p); buf.append("")
    flush()
    return out


md = lambda t: markdown.markdown(t, extensions=["sane_lists"])


# ---------- email (Gmail-safe) ----------
def inline_email(h, size=17):
    st = {
        "p": f"margin:0 0 16px 0;font-family:{SERIF};font-size:{size}px;line-height:1.6;color:{C['ink']};",
        "ul": f"margin:0 0 16px 0;padding:0 0 0 22px;font-family:{SERIF};font-size:{size}px;line-height:1.6;color:{C['ink']};",
        "ol": f"margin:0 0 16px 0;padding:0 0 0 22px;font-family:{SERIF};font-size:{size}px;line-height:1.6;color:{C['ink']};",
        "li": "margin:0 0 10px 0;",
        "a": f"color:{C['blue']};text-decoration:underline;",
        "strong": f"font-weight:bold;color:{C['ink']};",
    }
    for tag, s in st.items():
        h = re.sub(rf"<{tag}(\s[^>]*)?>", lambda m, t=tag, s=s: f"<{t}{m.group(1) or ''} style=\"{s}\">", h)
    h = h.replace("<a href", "<a target=\"_blank\" href")
    # nested p inside li: drop margins
    h = re.sub(r"(<li[^>]*>)\s*<p style=\"margin:0 0 16px 0;", r"\1<p style=\"margin:0;", h)
    return h


def stripe_email():
    cells = "".join(
        f'<td width="8%" height="8" style="background:{c};font-size:0;line-height:0;">&nbsp;</td>'
        for c in ([C["red"], C["sheet"], C["blue"], C["sheet"]] * 3))
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;"><tr>{cells}</tr></table>'


def email_section(s):
    if s["desk"] == "Sign-off":
        bl = blocks(s["body"])
        pn = "".join(f'<img src="{html.escape(IMG_BASE + v[0].split("/")[-1])}" width="560" alt="{html.escape(v[1])}" style="display:block;width:100%;height:auto;border:2px solid {C["ink"]};border-radius:4px;margin:0 0 18px 0;">' for k, v in bl if k == "panel")
        txt = "".join(inline_email(md(v)) for k, v in bl if k == "md")
        return f'<tr><td class="dm-sec dm-ink" style="padding:8px 20px 28px 20px;">{pn}{txt}</td></tr>'
    funny = s["desk"] == "Dead Funny"
    parts, panel = [], ""
    for kind, val in blocks(s["body"]):
        if kind == "panel":
            f, alt = val[0], val[1]
            panel = (f'<tr><td colspan="3" style="padding:0;font-size:0;line-height:0;border-bottom:2px solid {C["ink"]};">'
                     f'<img class="dm-panel" src="{html.escape(IMG_BASE + f.split("/")[-1])}" width="552" alt="{html.escape(alt)}" '
                     f'style="display:block;width:100%;max-width:100%;height:auto;border:0;font-family:{TYPE};font-size:14px;line-height:1.4;color:{C["muted"]};"></td></tr>')
        elif kind == "md":
            parts.append(inline_email(md(val), 16 if funny else 17))
        elif kind == "take":
            parts.append(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:4px 0 18px 0;"><tr>'
                         f'<td class="dm-take" style="background:{C["takebg"]};padding:14px 16px 2px 16px;border-radius:3px 12px 4px 10px;">{inline_email(md(val))}</td></tr></table>')
        elif kind == "img":
            alt, src, cap = val
            parts.append(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:4px 0 18px 0;"><tr><td>'
                         f'<img src="{html.escape(IMG_BASE + src.split("/")[-1])}" width="500" alt="{html.escape(alt)}" '
                         f'style="display:block;width:100%;max-width:100%;height:auto;border:0;border-radius:8px;font-family:{TYPE};font-size:14px;color:{C["muted"]};">'
                         + (f'<div style="font-family:{TYPE};font-size:13px;line-height:1.4;color:{C["muted"]};padding-top:8px;">{html.escape(cap)}</div>' if cap else "")
                         + '</td></tr></table>')
        elif kind == "watch":
            label, url, src = val[:3]
            parts.append(f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 18px 0;"><tr>'
                         f'<td style="background:{C["red"]};padding:12px 14px;font-family:{DISPLAY};font-size:20px;line-height:1;color:#FFFFFF;">&#9654;</td>'
                         f'<td style="background:{C["ink"]};padding:12px 16px;"><a href="{html.escape(url)}" target="_blank" '
                         f'style="font-family:{SERIF};font-size:16px;font-weight:bold;color:#FFFFFF;text-decoration:none;">{html.escape(label)}</a>'
                         + (f'<div style="font-family:{TYPE};font-size:12px;color:#C9D2DC;padding-top:3px;">{html.escape(src)}</div>' if src else "")
                         + '</td></tr></table>')
        elif kind == "stamp":
            big, *small = val + ["", ""]
            parts.append(f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 18px 0;"><tr>'
                         f'<td style="background:{C["red"]};padding:14px 18px;border:3px dotted {C["sheet"]};outline:3px solid {C["red"]};">'
                         f'<div style="font-family:{TYPE};font-size:12px;line-height:1.2;color:#FFFFFF;">{html.escape(small[1] or "")}</div>'
                         f'<div style="font-family:{DISPLAY};font-size:46px;line-height:1.05;color:#FFFFFF;">{html.escape(big)}</div>'
                         f'<div style="font-family:{TYPE};font-size:12px;line-height:1.2;color:#FFFFFF;">{html.escape(small[0] or "")}</div>'
                         f'</td></tr></table>')
    body = "".join(parts)
    mark = "" if funny else (f'<span class="dm-red" style="display:inline-block;border:2px solid {C["red"]};border-radius:14px;padding:3px 10px;'
            f'font-family:{TYPE};font-size:12px;line-height:1.2;color:{C["red"]};">{html.escape(s["desk"])}</span>')
    head = (f'<div class="{"dm-red" if funny else "dm-h"}" style="font-family:{DISPLAY};font-size:30px;line-height:1.1;color:{C["red"] if funny else C["ink"]};'
            f'text-transform:uppercase;margin:12px 0 14px 0;">{html.escape(s["title"])}</div>')
    box = f"border:2px dashed {C['ink']};" if funny else f"border:2px solid {C['ink']};"
    return (f'<tr><td class="dm-sec" style="padding:0 20px 22px 20px;">'
            f'<table class="dm-card" role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{C["sheet"]};{box}border-radius:4px;">'
            f'{panel}<tr><td width="14" style="width:14px;font-size:0;">&nbsp;</td>'
            f'<td class="dm-margin" width="2" style="width:2px;background:{C["margin"]};font-size:0;">&nbsp;</td>'
            f'<td class="dm-pad dm-ink" style="padding:22px 22px 8px 18px;">{mark}{head}{body}</td></tr></table></td></tr>')


def shown(meta):
    """Public issue number: front matter 'edition' if set (the public count restarted at the 22 Nov 2026 launch), else 'issue'."""
    return meta.get("edition") or meta.get("issue")


def build_email(meta, sections):
    n = shown(meta)
    pre = html.escape(meta.get("preheader", ""))
    rows = "".join(email_section(s) for s in sections)
    issue_line = f"Issue {n} &middot; {html.escape(meta.get('date',''))}"
    words = sum(len(re.sub(r"[^\w\s]", " ", s["body"]).split()) for s in sections)
    read_min = max(1, round(words / 230))
    picks = [s["title"] for s in sections if s["desk"] not in ("Cold open", "Sign-off", "Forwarded reading", "Dead Funny")][:4]
    contents = " / ".join(html.escape(t) for t in picks) + " / and the monstera gets promoted"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark">
<title>{html.escape(meta.get('title','The Dead Mailer'))}</title>
<style>@media only screen and (max-width:480px){{.dm-sec{{padding-left:8px!important;padding-right:8px!important}}.dm-pad{{padding:18px 14px 6px 14px!important}}}}
{DARK_CSS}</style></head>
<body class="dm-body" style="margin:0;padding:0;background:{C['ground']};">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all;">{pre}&#8199;&#65279;&#847;&#8199;&#65279;&#847;&#8199;&#65279;&#847;&#8199;&#65279;&#847;</div>
<table class="dm-bg" role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{C['ground']};">
<tr><td align="center" style="padding:16px 0;">
<!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"><tr><td><![endif]-->
<table class="dm-bg" role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;margin:0 auto;background:{C['ground']};">
<tr><td style="padding:0;font-size:0;line-height:0;"><img src="{html.escape(IMG_BASE)}khodu-masthead.png" width="600" alt="The Dead Mailer. Mailbox: the Internet&rsquo;s graveyard. Khodu Chand, a stick man in a red gamchha, digs a mailbox out of a grave marked R.I.P. Inbox and says: Holes dig me. It&rsquo;s mutual." style="display:block;width:100%;max-width:600px;height:auto;border:0;font-family:{SERIF};font-size:22px;line-height:1.3;color:{C['ink']};"></td></tr>
<tr><td class="dm-sec" style="padding:18px 24px 6px 24px;">
  <div class="dm-muted" style="font-family:{TYPE};font-size:13px;color:{C['muted']};">{issue_line} &middot; dug up by Khodu Chand</div>
  <div class="dm-ink" style="font-family:{TYPE};font-size:13px;line-height:1.6;color:{C['ink']};margin-top:8px;"><span class="dm-red" style="color:{C['red']};">In this issue ({read_min} min):</span> {contents}</div>
</td></tr>
<tr><td style="padding:14px 0 22px 0;">{stripe_email()}</td></tr>
{rows}
<tr><td>{stripe_email()}</td></tr>
<tr><td class="dm-muted" style="padding:18px 24px 30px 24px;font-family:{TYPE};font-size:12px;line-height:1.5;color:{C['muted']};">
The Dead Mailer. Mailbox: the Internet&rsquo;s graveyard. Dug up weekly by Khodu Chand.<br>You&rsquo;re getting this because you asked for it, or someone who likes you forwarded it.<br>No monsteras were harmed in the making of this issue. One was promoted.<br>[Unsubscribe link goes here when sent from a newsletter tool]
</td></tr>
</table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table></body></html>"""


def build_text(meta, sections):
    out = [f"THE DEAD MAILER, issue {shown(meta)} ({meta.get('date')})", "Mailbox: the Internet's graveyard.", ""]
    for s in sections:
        if s["desk"] != "Sign-off":
            out += [f"[{s['desk']}]", s["title"].upper(), ""]
        t = re.sub(r"\[\[stamp (.*?)\]\]", lambda m: m.group(1).split("|")[0].strip(), s["body"])
        t = re.sub(r'!\[(.*?)\]\((\S+?)(?:\s+"(.*?)")?\)', r"[Image: \1]", t)
        t = re.sub(r"\[\[panel (.*?)\]\]\n*", "", t)
        t = re.sub(r"\[\[watch (.*?)\]\]", lambda m: "Watch: " + " (".join(x.strip() for x in m.group(1).split("|")[:2]) + ")", t)
        t = t.replace("\\*", "*")
        t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", t)
        t = t.replace("**", "").replace("> ", "")
        t = re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"\1", t)
        out += [t, ""]
    return "\n".join(out)


# ---------- web ----------
def build_web(meta, sections):
    parts = []
    for s in sections:
        if s["desk"] == "Sign-off":
            parts.append(f'<div class="sign col">{md(s["body"])}</div>')
            continue
        if s["desk"] == "Dead Funny":
            bl = blocks(s["body"])
            pnl = "".join(f'<img src="{html.escape(v[0])}" alt="{html.escape(v[1])}" style="width:100%;height:auto;border-bottom:2px solid var(--ink);display:block">' for k, v in bl if k == "panel")
            intro = "".join(md(v) if k == "md" else (f'<img src="{html.escape(v[1])}" alt="{html.escape(v[0])}" style="width:100%;height:auto;border-radius:8px;margin:10px 0">' if k == "img" else "")
                            for k, v in bl if not (k == "md" and re.match(r"^\d+\. ", v)))
            prompts = "".join(md(v) for k, v in bl if k == "md" and re.match(r"^\d+\. ", v))
            parts.append(f'<section class="postcard" aria-labelledby="df" style="display:block">{pnl}<div class="left"><h2 id="df">{html.escape(s["title"])}</h2>'
                         f'<div class="blank">{intro}</div><p class="blank">Wish you were here,<br>— the graveyard</p></div>'
                         f'<div class="right"><p style="font-family:var(--type);font-size:15px;color:var(--muted)">Prompts if the page stays blank</p>{prompts}</div></section>')
            continue
        inner, pnl_html = [], ""
        for kind, val in blocks(s["body"]):
            if kind == "md":
                inner.append(md(val))
            elif kind == "take":
                inner.append(f'<div class="take">{md(val)}</div>')
            elif kind == "panel":
                pnl_html = f'<img class="panel" src="{html.escape(val[0])}" alt="{html.escape(val[1])}" loading="lazy">'
            elif kind == "img":
                inner.append(f'<figure class="pic"><img src="{html.escape(val[1])}" alt="{html.escape(val[0])}" loading="lazy">'
                             + (f'<figcaption>{html.escape(val[2])}</figcaption>' if val[2] else "") + '</figure>')
            elif kind == "watch":
                inner.append(f'<p><a class="watch" href="{html.escape(val[1])}" target="_blank" rel="noopener"><span>&#9654;</span>{html.escape(val[0])}'
                             + (f' <small>{html.escape(val[2])}</small>' if val[2] else "") + '</a></p>')
            elif kind == "stamp":
                big, *small = val + ["", ""]
                inner.append(f'<div class="stampwrap"><div class="bigstamp" aria-label="Postage stamp: {html.escape(big)}">'
                             f'<small>{html.escape(small[1])}</small><b>{html.escape(big)}</b><small>{html.escape(small[0])}</small></div></div>')
        body = "".join(inner).replace("<a href", '<a target="_blank" rel="noopener" href')
        parts.append(f'<article class="letter">{pnl_html}<p class="desk">{html.escape(s["desk"])}</p>'
                     f'<h2>{html.escape(s["title"])}</h2>{body}</article>')
    t = (ROOT / "templates/web.html").read_text(encoding="utf-8")
    line = f"Issue {shown(meta)}, {meta.get('date')}. Dug up by Khodu Chand"
    css_fix = ('<style>.letter>*+*{margin-top:16px}.take p,.sign p{margin:0}.take p+p,.sign p+p{margin-top:10px}.stampwrap{margin-bottom:6px}'
               '.pic{margin:18px 0}.pic img{display:block;width:100%;height:auto;border-radius:10px;border:2px solid var(--ink,#16213A)}'
               '.pic figcaption{font-family:var(--type,monospace);font-size:14px;color:var(--muted,#4F5B70);margin-top:8px}'
               '.watch{display:inline-flex;gap:12px;align-items:center;background:#16213A;color:#fff!important;text-decoration:none;padding:10px 16px;border-radius:6px;font-weight:700}'
               '.watch span{background:#C8243A;padding:4px 9px;border-radius:4px}.watch small{font-weight:400;opacity:.75}'
               '.desk{display:inline-block;font-family:var(--type);font-size:14px;color:var(--red);border:2px solid var(--red);border-radius:14px;padding:2px 12px;margin:0 0 12px}.letter h2{padding-right:0!important;margin-top:0!important}.rip-toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:#16213A;color:#fff;padding:12px 18px;border-radius:8px;font-family:var(--type,monospace);z-index:99}</style>'
               '<script>(()=>{let b="";addEventListener("keydown",e=>{b=(b+e.key.toLowerCase()).slice(-3);if(b==="rip"){const t=document.createElement("div");'
               't.className="rip-toast";t.textContent="You typed RIP. The monstera thanks you for your respects.";document.body.appendChild(t);setTimeout(()=>t.remove(),3500)}})})()</script>')
    picks = [s["title"] for s in sections if s["desk"] not in ("Cold open", "Sign-off", "Forwarded reading", "Dead Funny")][:4]
    contents = '<b>In this issue:</b> ' + " / ".join(html.escape(x) for x in picks) + " / and the monstera gets promoted"
    return (t.replace("{{CONTENT}}", "\n".join(parts) + css_fix).replace("{{ISSUE_LINE}}", html.escape(line))
             .replace("{{CONTENTS}}", contents))


# ---------- paste (Substack / LinkedIn article) ----------
def build_paste(meta, sections):
    parts = [f"<h1>{html.escape(meta.get('title',''))}</h1>",
             "<p><em>The Dead Mailer. Mailbox: the Internet&rsquo;s graveyard.</em></p>"]
    for s in sections:
        if s["desk"] != "Sign-off":
            parts.append(f"<h2>{html.escape(s['title'])}</h2><p><strong>{html.escape(s['desk'])}</strong></p>")
        for kind, val in blocks(s["body"]):
            if kind == "panel":
                parts.append(f'<p class="imgnote">[IMAGE: upload img/{html.escape(val[0].split("/")[-1])} here]</p><img src="{html.escape(val[0])}" alt="{html.escape(val[1])}" style="max-width:100%">')
            elif kind == "stamp":
                parts.append(f"<h3>{html.escape(val[0])}</h3>")
            elif kind == "img":
                parts.append(f'<p class="imgnote">[IMAGE: upload img/{html.escape(val[1].split("/")[-1])} here]</p><img src="{html.escape(val[1])}" alt="{html.escape(val[0])}" style="max-width:100%">'
                             + (f"<p><em>{html.escape(val[2])}</em></p>" if val[2] else ""))
            elif kind == "watch":
                parts.append(f'<p><a href="{html.escape(val[1])}">&#9654; {html.escape(val[0])}</a></p>')
            elif kind == "take":
                parts.append(f"<blockquote>{md(val)}</blockquote>")
            else:
                parts.append(md(val))
    page = "\n".join(parts)
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Paste into Substack or LinkedIn</title>
<style>body{{font-family:Georgia,serif;max-width:680px;margin:40px auto;padding:0 16px;line-height:1.6}}
.imgnote{{font-family:Arial,sans-serif;background:#FFF6D6;font-size:13px;padding:4px 8px}}.how{{font-family:Arial,sans-serif;background:#FFF6D6;border:1px solid #E5C76B;padding:12px 14px;font-size:14px}}</style></head><body>
<p class="how">How to use: open this file in a browser, press Ctrl/Cmd+A, copy, and paste into a new Substack post or LinkedIn article. Headings, bold, lists and links come across. Images: where you see a yellow [IMAGE] line, drag that file from the img folder into the editor (Substack and LinkedIn don't copy local images). Then upload social.png as the cover image. Delete the yellow notes after pasting.</p>
{page}</body></html>"""


def build_linkedin(meta, sections):
    one = next((s for s in sections if s["desk"] == "The one thing"), sections[0])
    heads = [s["title"] for s in sections if s["desk"] not in ("Cold open", "Sign-off", "Dead Funny", "Forwarded reading")][:5]
    lines = [f"I read 9 of the ~800 newsletters in my inbox last month.", "",
             "So I started digging through the rest. The Dead Mailer, issue " + str(shown(meta)) + ", is what survived:", ""]
    lines += [f"→ {h}" for h in heads]
    lines += ["", f"The big one: {one['title']}.", "",
              "Marketing, ads, money and the world's plot twists, with an Indian lens. And a little comedy, because the graveyard needs some.", "",
              "Read it here: [link]", "", "#marketing #advertising #India #newsletter #brands"]
    return "\n".join(lines)


# ---------- share image ----------
def build_social(meta, path):
    """1200x630 share image: issue title on the left, Khodu's dig on the right."""
    from PIL import Image, ImageDraw, ImageFont
    F = ROOT / "brand/fonts"
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), C["ground"])
    mh = ROOT / "brand/out/khodu-masthead.png"
    if mh.exists():
        m = Image.open(mh).convert("RGB").crop((585, 16, 1200, 428))
        m = m.resize((int(m.width * 1.1), int(m.height * 1.1)))
        im.paste(m, (W - m.width, H - m.height - 22))
    d = ImageDraw.Draw(im)
    stripe(d, 0, W, 0, 22); stripe(d, 0, W, H - 22, H)
    anton = lambda s: ImageFont.truetype(str(F / "Anton-Regular.ttf"), s)
    typ = ImageFont.truetype(str(F / "SpecialElite-Regular.ttf"), 26)
    serif = ImageFont.truetype(str(F / "Newsreader.ttf"), 44)
    d.text((60, 56), f"THE DEAD MAILER  ·  ISSUE {shown(meta)}", font=anton(40), fill=C["red"])
    y = 130
    for line in textwrap.wrap(meta.get("title", ""), 24)[:5]:
        d.text((60, y), line, font=serif, fill=C["ink"]); y += 56
    d.text((60, y + 20), "Mailbox: the Internet's graveyard.", font=typ, fill=C["muted"])
    d.text((60, y + 56), "Dug up by Khodu Chand.", font=typ, fill=C["muted"])
    im.save(path, optimize=True)


def stripe(d, x0, x1, y0, y1, w=36):
    cols = [C["red"], C["sheet"], C["blue"], C["sheet"]]
    x, i = x0 - (y1 - y0), 0
    while x < x1:
        d.polygon([(x, y1), (x + w, y1), (x + w + (y1 - y0), y0), (x + (y1 - y0), y0)], fill=cols[i % 4])
        x += w; i += 1


def build_pdf(out):
    """newsletter.pdf: the email edition as one continuous page (reads like scrolling on a phone)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("PDF skipped: playwright not installed"); return
    W = 680
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": W, "height": 1000})
        pg.goto((out / "email.html").resolve().as_uri()); pg.wait_for_load_state("networkidle")
        pg.emulate_media(media="screen")
        F = (ROOT / "brand/fonts").resolve().as_uri()
        pg.add_style_tag(content=(
            f"@font-face{{font-family:'Anton';src:url('{F}/Anton-Regular.ttf')}}"
            f"@font-face{{font-family:'Newsreader';src:url('{F}/Newsreader.ttf')}}"
            f"@font-face{{font-family:'Special Elite';src:url('{F}/SpecialElite-Regular.ttf')}}"
            "[style*='Impact']{font-family:'Anton',Impact,sans-serif!important;letter-spacing:.01em}"
            "[style*='Georgia']{font-family:'Newsreader',Georgia,serif!important}"
            "[style*='Courier']{font-family:'Special Elite','Courier New',monospace!important}"))
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
        h = pg.evaluate("document.documentElement.scrollHeight")
        pg.pdf(path=str(out / "newsletter.pdf"), width=f"{W}px", height=f"{h + 2}px", print_background=True,
               margin={"top": "0", "bottom": "0", "left": "0", "right": "0"}, page_ranges="1")
        b.close()


IMG_BASE = "img/"


def main():
    global IMG_BASE
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    meta, sections = parse(sys.argv[1])
    IMG_BASE = meta.get("img_base", "img/").rstrip("/") + "/" if meta.get("img_base") else "img/"
    n = int(meta.get("issue", 0))
    out = ROOT / "out" / f"{n:03d}"
    out.mkdir(parents=True, exist_ok=True)
    import shutil
    (out / "img").mkdir(exist_ok=True)
    mh = ROOT / "brand/out/khodu-masthead.png"
    if mh.exists(): shutil.copy(mh, out / "img/khodu-masthead.png")
    email = build_email(meta, sections)
    (out / "email.html").write_text(email, encoding="utf-8")
    (out / "email.txt").write_text(build_text(meta, sections), encoding="utf-8")
    (out / "web.html").write_text(build_web(meta, sections), encoding="utf-8")
    (out / "paste.html").write_text(build_paste(meta, sections), encoding="utf-8")
    (out / "linkedin-post.txt").write_text(build_linkedin(meta, sections), encoding="utf-8")
    cover = meta.get("cover")  # optional hand-drawn cover in out/NNN/img/, used as the share image instead of the default
    if cover and (out / cover).exists():
        from PIL import Image as _I
        _I.open(out / cover).convert("RGB").resize((1200, 630)).save(out / "social.png", optimize=True)
    else:
        build_social(meta, out / "social.png")
    build_pdf(out)
    kb = len(email.encode("utf-8")) / 1024
    info = dict(meta, sections=[s["desk"] for s in sections], email_kb=round(kb, 1),
                gmail_clip_safe=kb < 100)
    (out / "meta.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=2))
    print("Built:", out)


if __name__ == "__main__":
    main()
