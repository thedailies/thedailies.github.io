#!/usr/bin/env python3
"""Build the Dan Clark Stories pages from _source/stories.md.

Run from anywhere:  python3 danclarkstories/_source/build.py
Standard library only. Writes index.html and one folder per tale.
"""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # danclarkstories/
SRC = ROOT / "_source" / "stories.md"
BASE_URL = "https://thedailies.github.io/danclarkstories/"
SITE = "Dan Clark Stories"
ILLUSTRATOR = "Paul Rogers"
IMG_SIZES = {}  # name -> (w, h) of the 1200px jpg, filled in from the files

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII",
         "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII",
         "XXIII", "XXIV", "XXV"]

ORNAMENT = ('<svg class="orn" viewBox="0 0 120 16" aria-hidden="true" focusable="false">'
            '<path d="M8 8h34M78 8h34" />'
            '<circle cx="48" cy="8" r="2" /><circle cx="72" cy="8" r="2" />'
            '<path d="M60 1.5 66.5 8 60 14.5 53.5 8Z" /></svg>')


# ---------- text helpers ----------

def jpeg_size(path):
    data = path.read_bytes()
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        length = int.from_bytes(data[i + 2:i + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2):
            h = int.from_bytes(data[i + 5:i + 7], "big")
            w = int.from_bytes(data[i + 7:i + 9], "big")
            return w, h
        i += 2 + length
    raise ValueError(f"no size in {path}")


def smart(text):
    """Escape HTML, curl quotes, ellipses, and *italics*."""
    t = html.escape(text, quote=False)
    t = t.replace("...", "…")
    t = t.replace("'", "’")
    t = re.sub(r'(^|[\s(\[—–])"', r"\1“", t)
    t = t.replace('"', "”")
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    return t


def plain(text):
    t = text.replace("*", "")
    return smart(t).replace("<em>", "").replace("</em>", "")


def slugify(title):
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s or "tale"


def words(blocks):
    n = 0
    for kind, val in blocks:
        if kind in ("p", "chant"):
            n += len(" ".join(val if isinstance(val, list) else [val]).split())
    return n


# ---------- parsing ----------

def parse(md):
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    sections = []  # dicts: kind ('intro'|'tale'), title, blocks
    cur = None
    for chunk in re.split(r"\n\s*\n", md.strip()):
        lines = [l.rstrip() for l in chunk.strip().split("\n") if l.strip()]
        if not lines:
            continue
        first = lines[0]
        if first.startswith("# ") or first.startswith("## "):
            kind = "intro" if first.startswith("# ") else "tale"
            cur = {"kind": kind, "title": first.split(" ", 1)[1].strip(), "blocks": []}
            sections.append(cur)
            lines = lines[1:]
            if not lines:
                continue
        if cur is None:
            raise SystemExit("Text found before the first heading.")
        if all(l.startswith(">") for l in lines):
            cur["blocks"].append(("chant", [l.lstrip("> ").strip() for l in lines]))
        elif lines == ["* * *"]:
            cur["blocks"].append(("break", None))
        elif len(lines) == 1 and re.match(r"!\[.*\]\(.+\)$", first):
            alt, name = re.match(r"!\[(.*)\]\((.+)\)$", first).groups()
            cur["blocks"].append(("img", (alt, name.strip())))
        else:
            cur["blocks"].append(("p", " ".join(lines)))
    return sections


# ---------- rendering ----------

def render_blocks(blocks, prefix, first_img_eager=False):
    out = []
    seen_img = False
    for kind, val in blocks:
        if kind == "p":
            out.append(f"<p>{smart(val)}</p>")
        elif kind == "chant":
            inner = "".join(f"<span>{smart(l)}</span>" for l in val)
            out.append(f'<p class="chant">{inner}</p>')
        elif kind == "break":
            out.append(f'<div class="break" role="separator">{ORNAMENT}</div>')
        elif kind == "img":
            alt, name = val
            w, h = IMG_SIZES[name]
            lazy = "eager" if (first_img_eager and not seen_img) else "lazy"
            seen_img = True
            out.append(
                f'<figure class="cartoon"><picture>'
                f'<source type="image/webp" srcset="{prefix}assets/img/{name}-900.webp 900w, '
                f'{prefix}assets/img/{name}-1600.webp 1600w" '
                f'sizes="(min-width: 54em) 44rem, calc(100vw - 2.5rem)">'
                f'<img src="{prefix}assets/img/{name}-1200.jpg" width="{w}" height="{h}" '
                f'alt="Cartoon: {html.escape(alt)}" loading="{lazy}" decoding="async">'
                f"</picture></figure>")
    return "\n".join(out)


def head(title, desc, prefix, url, image):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#f6f0e4" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1c1915" media="(prefers-color-scheme: dark)">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{SITE}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{prefix}assets/fonts/vollkorn-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{prefix}assets/style.css">
<script src="{prefix}assets/site.js" defer></script>
</head>"""


def masthead(prefix, here=""):
    return f"""<a class="skip" href="#main">Skip to the story</a>
<div class="progress" aria-hidden="true"><span></span></div>
<header class="masthead">
  <a class="masthead-home" href="{prefix}">{SITE}</a>
  <nav aria-label="Site"><a href="{prefix}#contents">{here or "All tales"}</a></nav>
</header>"""


def footer(prefix):
    return f"""<footer class="colophon">
  {ORNAMENT}
  <p>Told by Ty Clark, for family and friends. Illustrations by {ILLUSTRATOR}.</p>
  <p class="small">Set in Vollkorn. <a href="{prefix}">Back to the beginning</a></p>
</footer>"""


def snippet(blocks, n=28):
    for kind, val in blocks:
        if kind == "p":
            w = val.replace("*", "").split()
            return plain(" ".join(w[:n]) + ("…" if len(w) > n else ""))
    return ""


def build():
    for jpg in (ROOT / "assets" / "img").glob("*-1200.jpg"):
        IMG_SIZES[jpg.name[:-len("-1200.jpg")]] = jpeg_size(jpg)

    sections = parse(SRC.read_text(encoding="utf-8"))
    intro = next(s for s in sections if s["kind"] == "intro")
    tales = [s for s in sections if s["kind"] == "tale"]
    for i, t in enumerate(tales):
        t["num"] = ROMAN[i]
        t["slug"] = slugify(t["title"])
        t["minutes"] = max(1, round(words(t["blocks"]) / 230))
        imgs = [v[1] for k, v in t["blocks"] if k == "img"]
        t["image"] = f"{BASE_URL}assets/img/{imgs[0]}-1200.jpg" if imgs else None
    cover_img = next(t["image"] for t in tales if t["image"])
    total = len(tales)

    # ----- tale pages -----
    for i, t in enumerate(tales):
        prev_t = tales[i - 1] if i > 0 else None
        next_t = tales[i + 1] if i + 1 < total else None
        p = "../"
        if prev_t:
            prev_link = (f'<a class="prev" rel="prev" href="../{prev_t["slug"]}/">'
                         f'<span class="dir">Previous tale</span>'
                         f'<span class="t"><span class="n">{prev_t["num"]}</span> {plain(prev_t["title"])}</span></a>')
        else:
            prev_link = ('<a class="prev" rel="prev" href="../">'
                         '<span class="dir">Before the tales</span><span class="t">The Introduction</span></a>')
        if next_t:
            next_link = (f'<a class="next" rel="next" href="../{next_t["slug"]}/">'
                         f'<span class="dir">Next tale</span>'
                         f'<span class="t"><span class="n">{next_t["num"]}</span> {plain(next_t["title"])}</span></a>')
        else:
            next_link = ('<a class="next" href="../">'
                         '<span class="dir">The end</span><span class="t">Back to the beginning</span></a>')
        title = f'{plain(t["title"])} · {SITE}'
        here = f"Tale {t['num']} of {ROMAN[total - 1]}"
        page = f"""{head(title, snippet(t["blocks"]), p, BASE_URL + t["slug"] + "/", t["image"] or cover_img)}
<body class="page-tale" data-slug="{t["slug"]}" data-num="{t["num"]}" data-title="{plain(t["title"])}">
{masthead(p, here)}
<main id="main">
<article class="tale">
  <header class="tale-head">
    <p class="numeral"><span class="visually-hidden">Tale </span>{t["num"]}</p>
    <h1>{smart(t["title"])}</h1>
    <p class="meta">About {t["minutes"]} minute{"s" if t["minutes"] != 1 else ""} to read</p>
  </header>
  <div class="prose">
{render_blocks(t["blocks"], p)}
  </div>
  <div class="tale-end">{ORNAMENT}</div>
</article>
<nav class="pager" aria-label="More tales">
  {prev_link}
  {next_link}
</nav>
</main>
{footer(p)}
</body>
</html>
"""
        out = ROOT / t["slug"] / "index.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(page, encoding="utf-8")

    # ----- home page -----
    blocks = list(intro["blocks"])
    begin = None
    if blocks and blocks[-1][0] == "p" and blocks[-1][1].startswith("Shall we go"):
        begin = blocks.pop()[1]
    ill = ' <span class="ill" title="Illustrated">✎</span>'
    toc = "\n".join(
        f'<li><a href="{t["slug"]}/" data-slug="{t["slug"]}">'
        f'<span class="n">{t["num"]}</span>'
        f'<span class="t">{smart(t["title"])}{ill if t["image"] else ""}</span>'
        f'<span class="leader" aria-hidden="true"></span>'
        f'<span class="m">{t["minutes"]} min</span></a></li>'
        for t in tales)
    first = tales[0]
    if begin:
        q, _, rest = smart(begin).partition("? ")
        begin_html = (f'<p class="begin"><a href="{first["slug"]}/">'
                      f'<span class="q">{q}?</span> <span class="go">{rest}</span></a></p>')
    else:
        begin_html = ""
    home = f"""{head(SITE, "Family stories of Dan Clark, told by his son.", "", BASE_URL, cover_img)}
<body class="page-home">
{masthead("", "The tales")}
<main id="main">
<header class="cover">
  <p class="kicker">The stories of</p>
  <h1>Dan Clark</h1>
  <p class="sub">a quietly adventurous man</p>
  {ORNAMENT}
  <p class="byline">As told by his son, Ty</p>
</header>
<section class="intro" aria-labelledby="intro-h">
  <h2 id="intro-h" class="label">{smart(intro["title"])}</h2>
  <div class="prose">
{render_blocks(blocks, "")}
{begin_html}
  </div>
</section>
<p class="resume" hidden><a href="#"><span class="dir">Pick up where you left off</span> <span class="t"></span></a></p>
<section class="contents" id="contents" aria-labelledby="toc-h">
  <h2 id="toc-h" class="label">The Tales</h2>
  <ol class="toc">
{toc}
  </ol>
  <p class="toc-note"><span class="ill" aria-hidden="true">✎</span> illustrated</p>
</section>
</main>
{footer("")}
</body>
</html>
"""
    (ROOT / "index.html").write_text(home, encoding="utf-8")
    print(f"Built home + {total} tales.")


if __name__ == "__main__":
    build()
