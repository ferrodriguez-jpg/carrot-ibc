#!/usr/bin/env python3
"""Today's Harvest blog: builds the blog pages from Markdown files.

Posts live in content/blog/<slug>.md, one file per post:

    ---
    title: The 80/20 Rule of Marketing
    author: María Rodríguez
    date: 2026-03-27
    description: One or two sentences for Google and social previews.
    cover: assets/img/blog/the-80-20-rule-of-marketing/01.jpg
    ---

    Body in Markdown: ## headings, ### subheadings, - lists, 1. lists,
    **bold**, *italic*, [link text](https://...), ![caption](image-url), > quotes.

Commands (run from the project folder, Python 3 only, no installs needed):

    python3 tools/blog.py build          # writes post/<slug>/, todaysharvest/ and updates sitemap.xml
    python3 tools/blog.py fetch-images   # downloads any http(s) images in the posts into
                                         # assets/img/blog/<slug>/, points the posts at the local copies, then builds

The URL of each post stays /post/<slug>, the same as on Wix, so search rankings carry over.
"""
import datetime
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content", "blog")
SITE = "https://www.carrotibc.com"
BLOG_NAME = "Today’s Harvest"
BLOG_TAGLINE = "A 5-minute read for when you’re busy running the business but still want clarity on marketing."


# ---------- reading posts ----------

def read_post(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if not m:
        sys.exit(f"{path}: missing the --- front matter block at the top")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    meta["slug"] = os.path.splitext(os.path.basename(path))[0]
    meta["body"] = m.group(2).strip()
    meta["path"] = path
    for key in ("title", "date"):
        if not meta.get(key):
            sys.exit(f"{path}: '{key}' is required")
    return meta


def all_posts():
    posts = [read_post(p) for p in glob.glob(os.path.join(CONTENT, "*.md"))]
    return sorted(posts, key=lambda p: p["date"], reverse=True)


# ---------- Markdown to HTML (small subset, no dependencies) ----------

def src(url, prefix):
    return url if re.match(r"https?://", url) else prefix + url.lstrip("/")


def inline(text, prefix):
    out = html.escape(text, quote=False)

    def link(m):
        label, href = m.group(1), m.group(2)
        ext = bool(re.match(r"https?://", href)) and not href.startswith(SITE)
        attrs = ' target="_blank" rel="noopener"' if ext else ""
        if not ext and not href.startswith(("mailto:", "#", "http")):
            href = src(href, prefix)
        shown = re.sub(r"^https?://(www\.)?", "", label).split("?")[0].rstrip("/") if label == m.group(2) else label
        return f'<a href="{html.escape(href)}"{attrs}>{shown}</a>'

    out = re.sub(r"\[([^\]]*)\]\(([^)\s]+)\)", link, out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", out)
    return out


def md_to_html(md, prefix):
    blocks, out = re.split(r"\n\s*\n", md.strip()), []
    i = 0
    while i < len(blocks):
        b = blocks[i].strip()
        if not b:
            i += 1
            continue
        img = re.fullmatch(r"!\[(.*?)\]\((\S+?)\)", b)
        if img:
            cap = img.group(1).strip()
            fig = f'<figure><img src="{html.escape(src(img.group(2), prefix))}" alt="{html.escape(cap)}" loading="lazy">'
            out.append(fig + (f"<figcaption>{inline(cap, prefix)}</figcaption>" if cap else "") + "</figure>")
        elif b.startswith("### "):
            out.append(f"<h3>{inline(b[4:], prefix)}</h3>")
        elif b.startswith("## "):
            text = b[3:].strip()
            if text:
                out.append(f"<h2>{inline(text, prefix)}</h2>")
        elif b.startswith("> "):
            out.append(f"<blockquote><p>{inline(b[2:], prefix)}</p></blockquote>")
        elif b == "---":
            out.append("<hr>")
        elif re.match(r"(- |\d+\. )", b):
            ordered = bool(re.match(r"\d+\. ", b))
            items = []
            # consecutive list blocks (separated by blank lines) form one list
            while i < len(blocks) and re.match(r"\d+\. " if ordered else r"- ", blocks[i].strip()):
                for line in blocks[i].strip().splitlines():
                    items.append(re.sub(r"^(- |\d+\. )", "", line.strip()))
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x, prefix)}</li>" for x in items) + f"</{tag}>")
            continue
        else:
            out.append(f"<p>{inline(' '.join(b.splitlines()), prefix)}</p>")
        i += 1
    return "\n".join(out)


def plain(text):
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[*#>`]", "", text)


def clean_title(t):
    """Title without leading/trailing emoji, for <title> tags and previews."""
    return re.sub(r"^[^\w“\"¿¡]+|[^\w?!.”\")]+$", "", t).strip()


def nice_date(d):
    dt = datetime.date.fromisoformat(d)
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def read_time(body):
    return max(1, round(len(plain(body).split()) / 230))


# ---------- page shell, taken from the homepage so nav and footer stay in sync ----------

def shell(prefix):
    home = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    head_links = re.search(r'(<link rel="icon".*?)</head>', home, re.S).group(1)
    head_links = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', "", head_links, flags=re.S)
    header = re.search(r'<a class="skip".*?</header>', home, re.S).group(0)
    footer = re.search(r"<footer.*?</footer>\s*<script[^>]*></script>", home, re.S).group(0)

    def fix(s):
        return re.sub(r'(href|src)="\./', lambda m: f'{m.group(1)}="{prefix}', s)

    header = fix(header).replace(f'href="{prefix}todaysharvest/">Harvest',
                                 f'href="{prefix}todaysharvest/" aria-current=page>Harvest')
    return fix(head_links), header, fix(footer)


def page(prefix, title, description, canonical, body, image="", extra_head="", og_type="article"):
    head_links, header, footer = shell(prefix)
    if image.startswith("http"):
        og_image = image
    elif image:
        og_image = SITE + "/" + image.lstrip("/")
    else:
        og_image = SITE + "/assets/img/logo.png"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:type" content="{og_type}">
<meta property="og:image" content="{html.escape(og_image)}">
{head_links.strip()}
{extra_head}</head>
<body>
{header}
<main id="main">
{body}
</main>
{footer}
</body>
</html>
"""


def subscribe_box(prefix, heading="Get the next one in your inbox."):
    return f"""<section class="hv-sub" id="subscribe">
  <div>
    <p class="hv-sub-kicker">{BLOG_NAME}</p>
    <h2>{heading}</h2>
    <p>{BLOG_TAGLINE} Twice a month. No spam, ever.</p>
  </div>
  <form name="newsletter" method="POST" action="{prefix}todaysharvest/thanks/" data-netlify="true" netlify-honeypot="company" class="hv-form">
    <input type="hidden" name="form-name" value="newsletter">
    <p hidden><label>Company <input name="company"></label></p>
    <label class="sr-only" for="hv-email">Email</label>
    <input id="hv-email" type="email" name="email" placeholder="Your work email" required>
    <button class="btn btn-primary" type="submit">Subscribe</button>
  </form>
</section>"""


def card(p, prefix):
    cover = p.get("cover", "")
    img = f'<div class="hv-img"><img src="{html.escape(src(cover, prefix))}" alt="" loading="lazy"></div>' if cover else ""
    return f"""<li class="hv-card"><a href="{prefix}post/{p['slug']}/">{img}
  <p class="hv-meta">{nice_date(p['date'])} · {read_time(p['body'])} min read</p>
  <h3>{html.escape(p['title'])}</h3>
  <p class="hv-desc">{html.escape(p.get('description', ''))}</p>
</a></li>"""


# ---------- build ----------

def build():
    posts = all_posts()
    post_dir = os.path.join(ROOT, "post")
    if os.path.isdir(post_dir):  # clear old output so deleted posts disappear
        shutil.rmtree(post_dir)
    for p in posts:
        prefix = "../../"
        url = f"{SITE}/post/{p['slug']}"
        others = [o for o in posts if o["slug"] != p["slug"]][:3]
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": clean_title(p["title"]),
              "description": p.get("description", ""), "datePublished": p["date"],
              "author": {"@type": "Person", "name": p.get("author", "Carrot IBC")},
              "publisher": {"@type": "Organization", "name": "Carrot IBC",
                            "logo": {"@type": "ImageObject", "url": SITE + "/assets/img/logo.png"}},
              "mainEntityOfPage": url, "url": url}
        if p.get("cover"):
            c = p["cover"]
            ld["image"] = c if c.startswith("http") else SITE + "/" + c.lstrip("/")
        byline = ("By " + html.escape(p["author"]) + " · ") if p.get("author") else ""
        body = f"""<article class="post container">
  <header class="post-head">
    <p class="post-kicker"><a href="{prefix}todaysharvest/">{BLOG_NAME}</a></p>
    <h1>{html.escape(p['title'])}</h1>
    <p class="post-meta">{byline}{nice_date(p['date'])} · {read_time(p['body'])} min read</p>
  </header>
  <div class="prose">
{md_to_html(p['body'], prefix)}
  </div>
</article>
<div class="container post-sub">{subscribe_box(prefix)}</div>
<section class="section container hv-more">
  <div class="sec-head"><p>More from {BLOG_NAME}</p><p></p></div>
  <ul class="hv-grid">{''.join(card(o, prefix) for o in others)}</ul>
  <a class="btn btn-outline" href="{prefix}todaysharvest/">All editions</a>
</section>"""
        out = os.path.join(post_dir, p["slug"], "index.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(page(
            prefix, f"{clean_title(p['title'])} | {BLOG_NAME} by Carrot IBC", p.get("description", ""), url, body,
            image=p.get("cover", ""),
            extra_head=f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'))

    # blog index
    prefix = "../"
    latest, rest = (posts[0], posts[1:]) if posts else (None, [])
    feature = ""
    if latest:
        cover = latest.get("cover", "")
        img = f'<div class="hv-img"><img src="{html.escape(src(cover, prefix))}" alt=""></div>' if cover else ""
        feature = f"""<a class="hv-feature" href="{prefix}post/{latest['slug']}/">
    {img}
    <div><p class="hv-meta">Latest edition · {nice_date(latest['date'])}</p><h2>{html.escape(latest['title'])}</h2><p class="hv-desc">{html.escape(latest.get('description', ''))}</p><span class="link">Read it</span></div>
  </a>"""
    body = f"""<section class="page-hero container hv-hero">
  <p class="eyebrow">The Carrot IBC newsletter</p>
  <h1>{BLOG_NAME}</h1>
  <p class="lead">{BLOG_TAGLINE}</p>
  <div class="btn-row"><a class="btn btn-primary" href="#subscribe">Subscribe</a></div>
</section>
<section class="container">{feature}</section>
<section class="section container">
  <div class="sec-head"><p>Catch up on past editions.</p><p></p></div>
  <ul class="hv-grid">{''.join(card(p, prefix) for p in rest)}</ul>
</section>
<div class="container post-sub">{subscribe_box(prefix, "Get the next one.")}</div>"""
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": BLOG_NAME, "url": f"{SITE}/todaysharvest",
          "publisher": {"@type": "Organization", "name": "Carrot IBC"},
          "blogPost": [{"@type": "BlogPosting", "headline": clean_title(p["title"]),
                        "url": f"{SITE}/post/{p['slug']}", "datePublished": p["date"]} for p in posts]}
    os.makedirs(os.path.join(ROOT, "todaysharvest", "thanks"), exist_ok=True)
    open(os.path.join(ROOT, "todaysharvest", "index.html"), "w", encoding="utf-8").write(page(
        prefix, f"{BLOG_NAME} | B2B Marketing Newsletter by Carrot IBC",
        "Today’s Harvest is the Carrot IBC newsletter: a 5-minute read on brand, positioning, messaging and go-to-market for busy business leaders.",
        f"{SITE}/todaysharvest", body, og_type="website",
        extra_head=f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'))
    thanks = f"""<section class="page-hero container hv-hero">
  <p class="eyebrow">{BLOG_NAME}</p>
  <h1>You’re in.</h1>
  <p class="lead">The next edition will land in your inbox. Meanwhile, catch up on past editions.</p>
  <div class="btn-row"><a class="btn btn-primary" href="../">Read past editions</a></div>
</section>"""
    open(os.path.join(ROOT, "todaysharvest", "thanks", "index.html"), "w", encoding="utf-8").write(
        page("../../", f"Thanks for subscribing | {BLOG_NAME}", "You’re subscribed to Today’s Harvest.",
             f"{SITE}/todaysharvest/thanks", thanks, og_type="website",
             extra_head='<meta name="robots" content="noindex">\n'))

    # sitemap: everything between the blog markers is regenerated
    sm_path = os.path.join(ROOT, "sitemap.xml")
    sm = open(sm_path, encoding="utf-8").read()
    sm = re.sub(r"\s*<!-- blog:start -->.*?<!-- blog:end -->", "", sm, flags=re.S)
    urls = [f"  <url><loc>{SITE}/todaysharvest</loc></url>"] + [
        f"  <url><loc>{SITE}/post/{p['slug']}</loc><lastmod>{p['date']}</lastmod></url>" for p in posts]
    sm = sm.replace("</urlset>", "  <!-- blog:start -->\n" + "\n".join(urls) + "\n  <!-- blog:end -->\n</urlset>")
    open(sm_path, "w", encoding="utf-8").write(sm)
    print(f"Built {len(posts)} posts, the {BLOG_NAME} index and the sitemap.")


# ---------- move images off Wix (or any other host) ----------

def fetch_images():
    have_convert = shutil.which("convert") is not None
    for p in all_posts():
        raw = open(p["path"], encoding="utf-8").read()
        urls = list(dict.fromkeys(re.findall(r"!\[[^\]]*\]\((https?://[^)\s]+)\)", raw) +
                                  re.findall(r"^cover:\s*(https?://\S+)", raw, re.M)))
        if not urls:
            continue
        folder = f"assets/img/blog/{p['slug']}"
        os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
        for n, url in enumerate(urls, 1):
            ext = os.path.splitext(url.split("?")[0])[1].lower()
            if ext not in (".png", ".jpg", ".webp", ".gif"):
                ext = ".jpg"
            dst = f"{folder}/{n:02d}.jpg" if have_convert else f"{folder}/{n:02d}{ext}"
            full = os.path.join(ROOT, dst)
            if not os.path.exists(full):
                tmp = full + ".download"
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
                    f.write(r.read())
                if have_convert:
                    subprocess.run(["convert", tmp + "[0]", "-resize", "1600x1600>", "-background", "white",
                                    "-flatten", "-strip", "-quality", "82", full], check=True)
                    os.remove(tmp)
                else:
                    os.replace(tmp, full)
                print("saved", dst)
            raw = raw.replace(url, dst)
        open(p["path"], "w", encoding="utf-8").write(raw)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        build()
    elif cmd == "fetch-images":
        fetch_images()
        build()
    else:
        sys.exit(__doc__)
