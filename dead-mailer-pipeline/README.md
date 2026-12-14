# The Dead Mailer build pipeline

The Dead Mailer is a weekly newsletter on marketing, advertising, money and the world, with an India lens. This is the part that turns one issue, written once in markdown, into every edition it ships in.

```
python3 build.py issues/example.md
```

| Output | What it is |
| --- | --- |
| `email.html` | Gmail-safe edition: tables and inline styles, no scripts, checked against Gmail's clipping limit |
| `email.txt` | Plain-text version of the same email |
| `web.html` | Animated web edition, from `templates/web.html` |
| `paste.html` | A clean page to copy into Substack or a LinkedIn article |
| `linkedin-post.txt` | A short feed post that links to the issue |
| `newsletter.pdf` | The email as one continuous PDF page |
| `social.png` | A 1200×630 share image |
| `meta.json` | Title, subject, preheader, sizes and the Gmail check |

`make_copy_paste.py` builds a single page with every image embedded, for pasting into editors that drop images. `make_linkedin_paste.py` prepares the LinkedIn article version.

## Issue format
Front matter (issue, edition, date, title, subject, preheader, cover), then sections written as `## Heading {Desk name}`. Inside a section: paragraphs, lists, `> **Lead:**` callouts, images, and two custom blocks: `[[stamp VALUE | line | line]]` for a headline number and `[[watch Label | url | source]]` for an ad card. `issues/example.md` is a real published issue.

## Requirements
Python 3 with `markdown`, `Pillow` and `beautifulsoup4`; Playwright for the PDF and social image.

## Fonts
Anton, Newsreader and Special Elite, under their open font licences.

## How it's used
Every Sunday a scheduled AI workflow researches the week, checks every number against a source it opened, drafts the issue in Manav's voice and runs this build. Manav edits and publishes. The newsletter reached 250+ subscribers in its first three weeks.
