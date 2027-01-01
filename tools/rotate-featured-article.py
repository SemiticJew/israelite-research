#!/usr/bin/env python3
"""Keep the article cards on articles.html in newest-first order, including the two Featured slots.

    python3 tools/rotate-featured-article.py           update the pages
    python3 tools/rotate-featured-article.py --check   change nothing; exit 1 if an update is needed

Order: newest article = Featured 1 (large card), second newest = Featured 2 (small card), everything
else follows in "Recent Articles". Publishing an article therefore moves every card down one place:
Featured 1 -> Featured 2 -> first Recent card -> second Recent card, and so on.

- A page in articles/ that has no card yet gets one built from the page's own title, description,
  date, author and main image. Pages marked noindex (drafts) and the template are left out.
- An existing card moves as a whole, so its image, title, excerpt, date, author and link stay together.
- Each article is listed once. Nothing is ever dropped: the tool stops if an article would be lost.
- Dates compare as written (the rule js/article-catalog.js uses for the homepage and author lists).
  Articles with equal dates keep their current order, and a new one goes ahead of them. If two
  articles come out on one day, give both a full time (2027-01-01T09:00:00-05:00).
- The static article counts on the Authors pages are updated to match.
- Editing a published article never moves it: its card keeps the original publication date.

This is the listing step of tools/publish_articles.py, the one command that publishes an article.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from html import escape, unescape
from pathlib import Path

CARD = re.compile(r'<article class="(?:featured-left|featured-right|article-card) boxed">.*?</article>', re.S)
SLOTS = re.compile(
    r'(?P<a><!-- Left Featured -->\s*)(?P<left><article class="featured-left boxed">.*?</article>)'
    r'(?P<b>\s*<!-- Right Featured -->\s*)(?P<right><article class="featured-right boxed">.*?</article>)'
    r'(?P<c>.*?<div class="recent-grid">\s*)(?P<recent>.*</article>)', re.S)
COUNT = re.compile(r'(data-article-count(?:="(?P<format>[^"]*)")?(?: data-article-author="(?P<author>[^"]*)")?[^>]*>)[^<]*')
EAGER_IMAGES = 6  # card picture + avatar for the first three cards; later images load lazily


def find(pattern: str, text: str) -> str:
    m = re.search(pattern, text, re.S)
    return unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else ''


def fields(card: str) -> dict[str, str]:
    return {
        'url': find(r'<a href="([^"]+)"', card),
        'date': find(r'<time[^>]*\bdatetime="([^"]*)"', card),
        'title': find(r'<h3>(.*?)</h3>', card),
        'excerpt': find(r'<p class="muted">(.*?)</p>', card),
        'author': find(r'class="author">(.*?)</span>', card),
        'image': find(r'class="image-block">\s*<img[^>]*\bsrc="([^"]+)"', card),
        'alt': find(r'class="image-block">\s*<img[^>]*\balt="([^"]*)"', card),
    }


def page_fields(path: Path) -> dict[str, str] | None:
    """Card details from an article page, or None for a page that is not published."""
    s = path.read_text(encoding='utf-8')
    if path.name == 'article-template.html' or re.search(r'<meta[^>]+name="robots"[^>]*noindex', s[:8000], re.I):
        return None
    hero = re.search(r'<figure class="hero-image".*?(<img[^>]*>)', s, re.S)
    img = hero.group(1) if hero else ''
    f = {
        'url': f'/articles/{path.name}',
        'date': find(r'property="article:published_time" content="([^"]+)"', s)
                or find(r'<time[^>]*\bdatetime="([^"]+)"', s),
        'title': find(r'<h1[^>]*>(.*?)</h1>', s),
        'excerpt': find(r'<meta name="description" content="([^"]*)"', s)
                   or find(r'property="og:description" content="([^"]*)"', s),
        'author': find(r'class="byline-name"[^>]*>(.*?)</', s) or 'Semitic Jew',
        'image': find(r'\bsrc="([^"]+)"', img),
        'alt': find(r'\balt="([^"]*)"', img),
        'avatar': find(r'<img\b(?=[^>]*\bclass="author-avatar")[^>]*\bsrc="([^"]+)"', s) or '/images/authors/semitic-jew.jpg',
    }
    missing = [k for k in ('date', 'title', 'excerpt', 'image') if not f[k]]
    if missing:
        raise SystemExit(f'{path}: cannot build its card, missing {", ".join(missing)}. '
                         'Complete the page, or mark it noindex while it is a draft.')
    return f


def render(f: dict[str, str]) -> str:
    try:
        d = date.fromisoformat(f['date'][:10])
    except ValueError:
        raise SystemExit(f"{f['url']}: publication date {f['date']!r} must start YYYY-MM-DD.")
    e = {k: escape(v) for k, v in f.items()}
    return f'''<article class="article-card boxed">
  <a href="{e['url']}">
    <div class="image-block"><img alt="{e['alt'] or e['title']}" src="{e['image']}"/></div>
    <div class="card-body"><span class="resource-label resource-in-excerpt">Article</span><h3>{e['title']}</h3><time class="meta-date" datetime="{e['date']}">{d:%b} {d.day}, {d.year}</time><p class="muted">{e['excerpt']}</p><div class="card-footer"><img alt="Author avatar" class="avatar" src="{e['avatar']}"/><span class="author">{e['author']}</span></div></div>
  </a>
</article>'''


def place(card: str, slot: str) -> str:
    # The Featured slots need the card layout with the label and author inside the text block.
    if slot != 'article-card' and 'resource-in-excerpt' not in card:
        avatar = find(r'<img\b(?=[^>]*\bclass="avatar")[^>]*\bsrc="([^"]+)"', card) or '/images/authors/semitic-jew.jpg'
        card = render({**fields(card), 'avatar': avatar})
    return re.sub(r'^<article class="[a-z-]+ boxed">', f'<article class="{slot} boxed">', card)


def update_counts(text: str, cards: list[dict[str, str]]) -> str:
    """The Authors pages' static numbers, per author where the page names one."""
    def sub(m: re.Match) -> str:
        who = unescape(m['author'] or '').lower()
        n = sum(1 for c in cards if not who or c['author'].lower() == who)
        label = (m['format'] or '{n}').replace('{n}', str(n)).replace('{s}', '' if n == 1 else 's')
        return m.group(1) + label
    return COUNT.sub(sub, text)


def rotate(text: str, articles: Path, refresh: frozenset[str] = frozenset()) -> tuple[str, list[dict[str, str]]]:
    """articles.html with its cards in order, and the details on each card.

    `refresh` names article URLs whose existing card is rebuilt from the page (after a title, image or date correction).
    """
    m = SLOTS.search(text)
    if not m:
        raise SystemExit('articles.html: Featured and Recent card markers not found.')
    cards: dict[str, str] = {}
    for c in CARD.findall(text):
        url = fields(c)['url']
        if not fields(c)['date']:
            raise SystemExit(f'articles.html: the card for {url} has no date.')
        cards.setdefault(url, c)
    pages = [f for p in sorted(articles.glob('*.html')) if (f := page_fields(p))]
    new = {f['url']: render(f) for f in pages if f['url'] not in cards}
    cards.update({f['url']: render(f) for f in pages if f['url'] in cards and f['url'] in refresh})
    ordered = sorted({**new, **cards}.values(), key=lambda c: fields(c)['date'], reverse=True)
    if len(ordered) < 3:
        raise SystemExit('articles.html: fewer than three articles found.')

    recent = '\n'.join(place(c, 'article-card') for c in ordered[2:])
    out = (text[:m.start()] + m['a'] + place(ordered[0], 'featured-left') + m['b']
           + place(ordered[1], 'featured-right') + m['c'] + recent + text[m.end():])

    seen = -1

    def loading(tag: re.Match) -> str:
        nonlocal seen
        seen += 1
        plain = re.sub(r' (?:loading|decoding)="[a-z]+"', '', tag.group(0))
        return plain if seen < EAGER_IMAGES else plain[:-2] + ' loading="lazy" decoding="async"/>'

    out = re.sub(r'<img\b[^>]*/>', loading, out)
    done = [fields(c) for c in CARD.findall(out)]
    after = [c['url'] for c in done]
    if len(after) != len(set(after)) or set(after) != set(cards) | set(new):
        raise SystemExit('articles.html: refusing to write, an article would be lost or listed twice.')
    return out, done


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    listing = args.root / 'articles.html'
    out, cards = rotate(listing.read_text(encoding='utf-8'), args.root / 'articles')
    updates = {listing: out}
    for p in [args.root / 'authors.html', *sorted((args.root / 'authors').glob('*.html'))]:
        if p.exists():
            updates[p] = update_counts(p.read_text(encoding='utf-8'), cards)
    changed = [p for p, s in updates.items() if p.read_text(encoding='utf-8') != s]
    if args.check:
        for p in changed:
            print(f'{p.relative_to(args.root)} is out of date; run python3 tools/rotate-featured-article.py', file=sys.stderr)
        return 1 if changed else 0
    for p in changed:
        p.write_text(updates[p], encoding='utf-8')
    top = [c['title'] for c in cards[:3]]
    print(f'{len(cards)} articles. Featured 1: {top[0]} | Featured 2: {top[1]} | First recent: {top[2]}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
