#!/usr/bin/env python3
from pathlib import Path
from html.parser import HTMLParser
import argparse
import json
import sys
import re
from datetime import datetime

ROOT = Path(".")
OUT = ROOT / "search-index.json"

EXCLUDE_FILES = {
    "404.html",
    "search.html",
    "article-template.html",
}

EXCLUDE_PARTS = {
    "/partials/",
    "/assets/",
}

STATIC_PAGES = [
    "index.html",
    "articles.html",
    "authors.html",
    "biblia.html",
    "apologetics.html",
    "dietary-laws.html",
    "donate.html",
    "events.html",
    "media.html",
    "publications.html",
    "books.html",
    "shop.html",
    "the-case-against-christmas.html",
    "christian-marxism.html",
    "tanakh.html",
    "newtestament.html",
    "apocrypha.html",
    "ologies.html",
    "black-history-biblical-identity.html",
    "encyclopedia.html",
    "biblical_references.html",
    "israelite-catechism.html",
    "extra-biblical-sources.html",
    "bible-summaries.html",
    "study-guides.html",
    "study-guides/genesis-1.html",
]

# Research-library record types (shown as filters on /search.html).
RESOURCE_PAGES = {
    "biblical_references.html",
    "dietary-laws.html",
    "israelite-catechism.html",
    "extra-biblical-sources.html",
    "bible-summaries.html",
    "black-history-biblical-identity.html",
}
# Book landing pages: indexed as "Book" records whose title and cover come from the page's
# schema.org Book JSON-LD, so search shows the full title and the cover thumbnail.
BOOK_PAGES = {
    "the-case-against-christmas.html",
    "christian-marxism.html",
}
ENCYCLOPEDIA_JSON = "data/encyclopedia.json"

TAG_WORDS = {
    "logic": "logic",
    "truth": "truth",
    "creation": "creation",
    "gentile": "gentiles",
    "gentiles": "gentiles",
    "ham": "hamites",
    "hamites": "hamites",
    "rage": "rage",
    "white supremacy": "white supremacy",
    "christianity": "christianity",
    "justice": "justice",
    "biblical": "biblical identity",
    "identity": "biblical identity",
    "law": "law",
    "dietary": "dietary laws",
    "prophecy": "prophecy",
    "karmelo": "karmelo anthony",
    "austin": "austin metcalf",
}

class MetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.in_title = False
        self.h1 = ""
        self.in_h1 = False
        self.meta = {}
        self.times = []
        self.images = []
        self.text_chunks = []
        self.jsonld = []
        self.in_jsonld = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "script" and (attrs.get("type") or "").strip() == "application/ld+json":
            self.in_jsonld = True
            self.jsonld.append("")

        if tag == "title":
            self.in_title = True

        # The first h1 names the page; later ones (e.g. a hidden shop category heading) do not.
        if tag == "h1" and not self.h1:
            self.in_h1 = True

        if tag == "meta":
            key = attrs.get("name") or attrs.get("property") or attrs.get("itemprop")
            val = attrs.get("content")
            if key and val:
                self.meta[key.strip()] = val.strip()

        if tag == "time":
            dt = attrs.get("datetime")
            if dt:
                self.times.append(dt.strip())

        if tag == "img":
            src = attrs.get("src")
            if src:
                self.images.append(src.strip())

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_jsonld = False
        if tag == "title":
            self.in_title = False
        if tag == "h1":
            self.in_h1 = False

    def handle_data(self, data):
        if self.in_jsonld:
            self.jsonld[-1] += data
            return
        s = " ".join(data.split())
        if not s:
            return
        if self.in_title:
            self.title += s + " "
        if self.in_h1:
            self.h1 += s + " "
        if len(s) > 20:
            self.text_chunks.append(s)

def clean(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    text = text.replace(" — Semitic Jew", "").replace(" | Semitic Jew", "").strip()
    return text

def url_for(path):
    s = "/" + str(path).replace("\\", "/")
    if s.endswith("/index.html"):
        return s[:-10] or "/"
    return s

def type_for(path):
    p = str(path).replace("\\", "/")
    if p.startswith("articles/"):
        return "Article"
    if p == "ologies.html" or p.startswith("ologies/"):
        return "Ology"
    if p == "encyclopedia.html":
        return "Encyclopedia"
    if p == "study-guides.html" or p.startswith("study-guides/"):
        return "Study Guide"
    if p in RESOURCE_PAGES:
        return "Resource"
    if p in BOOK_PAGES:
        return "Book"
    if p.startswith("authors/"):
        return "Page"
    if "map" in p or "region" in p:
        return "Region"
    return "Page"

def keyword_tags(parser):
    raw = parser.meta.get("keywords") or parser.meta.get("article:tag") or ""
    tags = []
    for part in raw.split(","):
        t = clean(part).lower()
        if t:
            tags.append(t)
    return tags

def tags_for(title, excerpt, path):
    hay = f"{title} {excerpt} {path}".lower()
    tags = set()

    for needle, tag in TAG_WORDS.items():
        if needle in hay:
            tags.add(tag)

    if str(path).startswith("articles/"):
        tags.add("articles")
    if "biblia" in hay or "scripture" in hay:
        tags.add("scripture")
    if "black" in hay or "hebrew" in hay or "israelite" in hay:
        tags.add("black hebrews")

    return sorted(tags)

def date_for(parser, path):
    for key in [
        "article:published_time",
        "datePublished",
        "date",
    ]:
        if parser.meta.get(key):
            return parser.meta[key][:10]

    for t in parser.times:
        if re.match(r"\d{4}-\d{2}-\d{2}", t):
            return t[:10]

    return ""

# Search shows small thumbnails, so prefer an article's 700x394 card image over its 1200x630 social
# card (often 0.5-1 MB), and skip the generic site preview, which says nothing about the result.
GENERIC_IMAGES = {"/images/social-preview.png"}


def thumbnail_for(val):
    if val in GENERIC_IMAGES:
        return ""
    m = re.match(r"^(/images/articles/.+?)-social(?:-1200x630)?\.(png|jpe?g)$", val)
    if m:
        for ext in ("png", "jpg", "jpeg"):
            card = f"{m.group(1)}-700x394.{ext}"
            if (ROOT / card.lstrip("/")).exists():
                return card
    return val


def book_ld(parser):
    """The page's schema.org Book object, or {}."""
    for raw in parser.jsonld:
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        for item in data if isinstance(data, list) else [data]:
            if isinstance(item, dict) and item.get("@type") == "Book":
                return item
    return {}

def image_for(parser):
    for key in ["og:image", "twitter:image", "image"]:
        val = parser.meta.get(key)
        if val:
            val = thumbnail_for(val.replace("https://semiticjew.org", ""))
            if val:
                return val

    for img in parser.images:
        if "/images/" in img or img.startswith("/images/"):
            return img

    return ""

def excerpt_for(parser):
    for key in ["description", "og:description", "twitter:description"]:
        if parser.meta.get(key):
            return clean(parser.meta[key])

    text = clean(" ".join(parser.text_chunks))
    return text[:220] + ("…" if len(text) > 220 else "")

def encyclopedia_entries():
    path = ROOT / ENCYCLOPEDIA_JSON
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    # The source file may hold more than one entry with the same id (the Encyclopedia page keeps
    # them all). They share one destination, /encyclopedia.html#<id>, so they become one search
    # record: the first entry's headword and definition, with every entry's references and variants.
    groups = {}
    for e in data if isinstance(data, list) else []:
        if not isinstance(e, dict):
            continue
        entry_id = str(e.get("id") or "").strip()
        head = clean(str(e.get("headword") or ""))
        if not (head and re.fullmatch(r"[a-z0-9][a-z0-9-]*", entry_id)):
            continue
        groups.setdefault(entry_id, []).append((head, e))
    out = []
    for entry_id, entries in groups.items():
        head, first = entries[0]
        definition = clean(str(first.get("definition") or ""))
        refs, variants = [], set()
        for _, e in entries:
            for r in e.get("bible_refs") or []:
                label = r.get("label") if isinstance(r, dict) else None
                if label and label not in refs:
                    refs.append(label)
            variants.update(clean(str(v)).lower() for v in e.get("variants") or [] if str(v).strip())
        excerpt = definition[:220] + ("…" if len(definition) > 220 else "")
        if refs:
            excerpt = f"{excerpt} ({'; '.join(refs[:3])})" if excerpt else "; ".join(refs[:3])
        out.append({
            "type": "Encyclopedia",
            "title": head,
            "url": f"/encyclopedia.html#{entry_id}",
            "image": "",
            "date": "",
            "excerpt": excerpt,
            "tags": sorted(set(["encyclopedia"]) | variants),
        })
    return out

def should_include(path):
    name = path.name
    s = str(path).replace("\\", "/")

    if name in EXCLUDE_FILES:
        return False

    if any(part in s for part in EXCLUDE_PARTS):
        return False

    if path.suffix.lower() != ".html":
        return False

    if s.startswith("."):
        return False

    if s.startswith("articles/") and name == "article-template.html":
        return False

    # Drafts and private pages opt out of search engines with robots noindex; keep them out of site search too.
    try:
        if re.search(r'<meta[^>]+name=["\']robots["\'][^>]*noindex', path.read_text(encoding="utf-8", errors="ignore")[:6000], re.I):
            return False
    except OSError:
        return False

    return True

def load_curated_tags(path):
    """Return {url: tags} from an existing index so hand-curated tags survive a rebuild.

    A missing index is fine (first build). An unreadable one is an error: rebuilding
    over it would silently discard every curated tag.
    """
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Refusing to rebuild: existing index {path} is unreadable ({exc}).")
    if not isinstance(data, list):
        raise SystemExit(f"Refusing to rebuild: existing index {path} is not a list.")
    curated = {}
    for item in data:
        if isinstance(item, dict) and item.get("url") and isinstance(item.get("tags"), list):
            curated[item["url"]] = list(item["tags"])
    return curated

def build(curated_tags=None):
    curated_tags = curated_tags or {}
    files = []

    for page in STATIC_PAGES:
        p = ROOT / page
        if p.exists() and should_include(p):
            files.append(p)

    article_files = sorted((ROOT / "articles").glob("*.html")) if (ROOT / "articles").exists() else []
    author_files = sorted((ROOT / "authors").glob("*.html")) if (ROOT / "authors").exists() else []
    ology_files = sorted((ROOT / "ologies").glob("*.html")) if (ROOT / "ologies").exists() else []
    shop_files = sorted((ROOT / "shop").glob("*.html")) if (ROOT / "shop").exists() else []

    for p in article_files + author_files + ology_files + shop_files:
        if should_include(p) and p not in files:
            files.append(p)

    items = []
    seen = set()

    for path in files:
        rel = path.relative_to(ROOT)
        html = path.read_text(errors="ignore")

        parser = MetaParser()
        parser.feed(html)

        title = clean(parser.h1) or clean(parser.title) or clean(rel.stem.replace("-", " ").title())
        excerpt = excerpt_for(parser)
        url = url_for(rel)
        image = image_for(parser)

        is_book = str(rel).replace("\\", "/") in BOOK_PAGES
        book_date = ""
        if is_book:
            book = book_ld(parser)
            title = clean(book.get("name")) or title
            cover = str(book.get("image") or "").replace("https://semiticjew.org", "")
            if cover.startswith("/") and (ROOT / cover.lstrip("/")).exists():
                image = cover
            # Only a publication date stated in the Book data; other <time> tags (rankings, events) don't apply.
            editions = [e for e in book.get("workExample", []) if isinstance(e, dict)]
            published = [book.get("datePublished")] + [e.get("datePublished") for e in editions]
            book_date = next((d[:10] for d in published if isinstance(d, str) and re.match(r"\d{4}-\d{2}-\d{2}", d)), "")

        if url in seen:
            continue
        seen.add(url)

        items.append({
            "type": type_for(rel),
            "title": title,
            "url": url,
            "image": image,
            "date": book_date if is_book else date_for(parser, rel),
            "excerpt": excerpt,
            # Existing records keep their tags exactly as curated; only new pages get generated tags.
            "tags": curated_tags[url] if url in curated_tags else sorted(set(tags_for(title, excerpt, rel) + keyword_tags(parser))),
        })

    # Each Israelite Encyclopedia entry is its own record; /encyclopedia.html#<id> opens it.
    for entry in encyclopedia_entries():
        if entry["url"] in seen:
            continue
        seen.add(entry["url"])
        if entry["url"] in curated_tags:
            entry["tags"] = curated_tags[entry["url"]]
        items.append(entry)

    def sort_key(item):
        d = item.get("date") or "0000-00-00"
        return (d, item.get("title", ""))

    items.sort(key=sort_key, reverse=True)
    return items

def main(argv=None):
    global ROOT, OUT
    ap = argparse.ArgumentParser(description="Rebuild search-index.json, preserving curated tags.")
    ap.add_argument("--root", default=".", help="site root (default: .)")
    ap.add_argument("--out", default=None, help="output file (default: <root>/search-index.json)")
    ap.add_argument("--existing", default=None,
                    help="index whose tags are preserved (default: the --out file)")
    args = ap.parse_args(argv)

    ROOT = Path(args.root)
    OUT = Path(args.out) if args.out else ROOT / "search-index.json"
    existing = Path(args.existing) if args.existing else OUT

    curated = load_curated_tags(existing)
    items = build(curated)

    # Safety: never replace a populated index with an empty or much smaller one.
    if not items:
        raise SystemExit("Refusing to write an empty search index.")
    if curated and len(items) < len(curated) * 0.8:
        raise SystemExit(f"Refusing to write: {len(items)} records vs {len(curated)} before (over 20% drop).")

    lost = sorted(u for u in curated if u not in {i["url"] for i in items})
    OUT.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    kept = sum(1 for i in items if i["url"] in curated)
    print(f"Wrote {OUT} with {len(items)} records ({kept} kept curated tags, {len(items) - kept} new)")
    if lost:
        print("Pages no longer present (removed from index): " + ", ".join(lost))

if __name__ == "__main__":
    main()
