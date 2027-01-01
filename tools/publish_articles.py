#!/usr/bin/env python3
"""Publish articles: one command that brings every listing in step with the pages in articles/.

    python3 tools/publish_articles.py                   update everything, then check it
    python3 tools/publish_articles.py --check           change nothing; exit 1 if anything is wrong or out of date
    python3 tools/publish_articles.py --refresh SLUG    rebuild that article's entries after correcting its title,
                                                        description, image, author or publication date
    --listings-only    leave out the app feed and the search index (GitHub builds those in their own steps)

The article page is the source of truth, and articles.html is the catalog the live site reads (homepage,
author popup, author profile, "Keep reading"). In order, this:

  1. checks every article page and stops, before writing anything, if one has a problem
  2. fills in missing search and sharing tags          (tools/apply_page_meta.py)
  3. rotates the cards on articles.html by date        (tools/rotate-featured-article.py)
  4. updates articles-all.html, data/articles.json, the author pages and counts, the author popup, sitemap.xml
  5. updates related links on research pages           (tools/apply_research_shell.py)
  6. rebuilds the app feed and the search index        (tools/update_app_content_feed.py, build_search_index.py)
  7. checks all of it again

Existing entries keep their wording; only missing ones are added, and everything is ordered by original
publication date. Pages marked noindex are drafts and are left alone.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from datetime import date, datetime
from html import escape, unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://semiticjew.org'


def load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), ROOT / 'tools' / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cards_tool = load('rotate-featured-article')
meta_tool = load('apply_page_meta')
fields, find = cards_tool.fields, cards_tool.find

ARCHIVE = re.compile(r'(<section class="archive-grid"[^>]*>\s*)(.*?)(\s*</section>)', re.S)
ARCHIVE_CARD = re.compile(r'<a class="archive-card".*?</a>', re.S)
PROFILE = re.compile(r'(<div class="author-articles" data-author-articles="([^"]+)">\s*)(.*?)(\s*</div>\s*</section>)', re.S)
PROFILE_CARD = re.compile(r'<article class="author-article-card">.*?</article>', re.S)
POPUP = re.compile(r'(<h3>Recent Articles</h3>\s*)(.*?)(\s*</section>)', re.S)
# Faults in the approved text of older articles, waiting for the owner's decision. Do not add new articles here.
KNOWN = {('/articles/is-creation-logical.html', f'#fn{n}') for n in (2, 3, 4, 5)}
KNOWN |= {('/articles/fallacies-of-charlie-kirk.html', f'#ref-fn{n}') for n in (1, 2)}
POPUP_SIZE = 5  # as many as js/author-recent.js shows
# Words that put an article under each theme of the All Articles filter (and its search).
THEMES = {
    'logic': r'\blogic|fallac|\breason', 'truth': r'truth|evidence|proof|decei|decept', 'creation': r'\bcreat|\badam\b',
    'identity': r'identit|israelite|hebrew|black people', 'nations': r'\bnation|gentile|hamite|\bcoloni',
    'history': r'histor|ancest|lineage|captivity|tradition', 'scripture': r'scriptur|biblic|bible', 'justice': r'justice|racis|suprem|oppress',
}


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding='utf-8')


def day(value: str) -> str:
    d = date.fromisoformat(value[:10])
    return f'{d:%b} {d.day}, {d.year}'


def meta(head: str, key: str) -> list[str]:
    found = re.findall(rf'<meta\b(?=[^>]*\b(?:property|name)="{re.escape(key)}")[^>]*\bcontent="([^"]*)"', head)
    return [unescape(v).strip() for v in found]


def published_pages() -> dict[str, str]:
    """{url: html} for every published article, with any missing tags filled in (in memory)."""
    out = {}
    for p in sorted((ROOT / 'articles').glob('*.html')):
        s = p.read_text(encoding='utf-8')
        if p.name == 'article-template.html' or any('noindex' in v.lower() for v in meta(s.split('</head>')[0], 'robots')):
            continue
        out[f'/articles/{p.name}'] = meta_tool.apply(f'articles/{p.name}', s)
    return out


def authors() -> set[str]:
    return {unescape(m[2]) for p in (ROOT / 'authors').glob('*.html') if (m := PROFILE.search(p.read_text(encoding='utf-8')))}


# ---------------------------------------------------------------- checks

def title_problem(raw: str) -> str | None:
    """What is wrong with a title or description as written in the HTML, if anything."""
    text = unescape(re.sub(r'<[^>]+>', '', raw)).strip()
    if not text:
        return 'is empty'
    if re.search(r'&(?:#\d+|#x[0-9a-f]+|[a-z]+\d*);', text, re.I):
        return f'shows HTML code to readers: {text!r}'
    if re.search(r'ARTICLE_[A-Z]+|\$\{|�|</?[a-z]+>', text):
        return f'has leftover template or HTML text: {text!r}'
    return None


def local_file(link: str) -> Path | None:
    """The file a link on this site opens, or None for an external link."""
    parts = urlsplit(link.replace(SITE, '', 1) if link.startswith(SITE) else link)
    if parts.scheme or parts.netloc:
        return None
    path = ROOT / unquote(parts.path).lstrip('/')
    return path / 'index.html' if path.is_dir() else path


def check_page(url: str, s: str, known_authors: set[str]) -> list[str]:
    out = []
    head, _, body = s.partition('</head>')
    markup = re.sub(r'<(script|style)\b.*?</\1>|<!--.*?-->', '', body, flags=re.S)
    if not re.fullmatch(r'/articles/[a-z0-9-]+\.html', url):
        out.append('file name may use only lowercase letters, numbers and hyphens')
    if 'Write your content here.' in markup or 'Reference here.' in markup:
        out.append('still has sample text from the template')
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    texts = {'title': h1[1] if h1 else ''}
    for key in ('description', 'og:title', 'og:description', 'og:image', 'og:url', 'og:type', 'twitter:card',
                'twitter:image', 'article:published_time'):
        values = meta(head, key)
        if len(values) != 1:
            out.append(f'needs exactly one {key} tag, has {len(values)}')
        elif key in ('description', 'og:title', 'og:description'):
            texts[key] = re.search(rf'<meta\b(?=[^>]*"{key}")[^>]*\bcontent="([^"]*)"', head)[1]
    out += [f'{name} {p}' for name, raw in texts.items() if (p := title_problem(raw))]
    canonical = re.findall(r'<link\b(?=[^>]*rel="canonical")[^>]*href="([^"]+)"', head)
    if canonical != [SITE + url] or meta(head, 'og:url') not in ([], [SITE + url]):
        out.append(f'canonical address and og:url must both be {SITE + url}')
    for key in ('og:image', 'twitter:image'):
        for image in meta(head, key):
            if not image.startswith(SITE + '/') or not local_file(image).is_file():
                out.append(f'{key} must be an existing picture with its full {SITE}/ address: {image}')
    for published in meta(head, 'article:published_time')[:1]:
        try:
            datetime.fromisoformat(published.replace('Z', '+00:00'))
        except ValueError:
            out.append(f'publication date {published!r} is not a date (use YYYY-MM-DD)')
    author = find(r'class="byline-name"[^>]*>(.*?)</', s)
    if author not in known_authors:
        out.append(f'byline author {author!r} has no page in authors/ (known: {", ".join(sorted(known_authors))})')
    for src in sorted(set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', markup))):
        file = None if src.startswith('data:') else local_file(unescape(src))
        if file and not file.is_file():
            out.append(f'picture not found: {src}')
    ids = set(re.findall(r'\bid="([^"]+)"', body)) | {'pub-date'}
    # js/biblio.js gives each citation its "ref-fn" id in the browser, and repoints old "#pub-date" back links to it.
    ids |= {f'ref-{fn}' for fn in re.findall(r'href="#(fn\d+)"', body)}
    for href in sorted(set(re.findall(r'<a\b[^>]*\bhref="([^"]*)"', markup))):
        link = unescape(href).strip()
        if link.startswith('#'):
            if len(link) > 1 and link[1:] not in ids and (url, link) not in KNOWN:
                out.append(f'link to a missing note or section: {link}')
        elif not link or re.match(r'https?:/*$|https?://[^/]*\s', link) or link.startswith('javascript:'):
            out.append(f'invalid link: {href!r}')
        elif (file := local_file(link)) and not link.startswith(('mailto:', 'tel:')) and not file.is_file():
            out.append(f'link to a missing page: {link}')
    return out


def check_sources(pages: dict[str, str], refresh: set[str]) -> list[str]:
    """Problems in the article pages themselves, before anything is listed."""
    known = authors()
    errors = [f'{url}: {p}' for url, s in pages.items() for p in check_page(url, s, known)]
    current = {c['url']: c for c in map(fields, cards_tool.CARD.findall(read('articles.html')))}
    for url, s in pages.items():
        was = current.get(url)
        now = (meta(s.split('</head>')[0], 'article:published_time') or [''])[0]
        if was and url not in refresh and now[:10] != was['date'][:10]:
            errors.append(f'{url}: publication date changed from {was["date"]} to {now}. Editing an article must not move it: '
                          f'restore the original date, or run --refresh {url[10:-5]} if the original was wrong')
    errors += [f'{url}: listed on articles.html but the page is missing or marked noindex' for url in current if url not in pages]
    titles: dict[str, str] = {}
    for url, s in pages.items():
        t = find(r'<h1[^>]*>(.*?)</h1>', s).lower()
        if t in titles:
            errors.append(f'{url}: same title as {titles[t]}')
        titles[t] = url
    return errors


def check_listings(pages: dict[str, str], listings_only: bool) -> list[str]:
    """Every listing has every article exactly once, in order, with working pictures."""
    errors = []
    cards = [fields(c) for c in cards_tool.CARD.findall(read('articles.html'))]
    order = [c['url'] for c in cards]
    dates = [c['date'] for c in cards]
    if dates != sorted(dates, reverse=True):
        errors.append('articles.html: cards are not in publication order')
    for c in cards:
        if c['url'] in pages and c['author'] != find(r'class="byline-name"[^>]*>(.*?)</', pages[c['url']]):
            errors.append(f"articles.html: {c['url']} is listed under {c['author']!r}, not the author on its page")

    def same(name: str, urls: list[str], want: list[str], ordered: bool = True) -> None:
        errors.extend(f'{name}: {u} is listed {urls.count(u)} times' for u in sorted({u for u in urls if urls.count(u) > 1}))
        errors.extend(f'{name}: {u} is missing' for u in want if u not in urls)
        errors.extend(f'{name}: {u} should not be listed' for u in sorted(set(urls) - set(want)))
        if ordered and sorted(urls) == sorted(want) and urls != want:
            errors.append(f'{name}: articles are out of order')

    links = lambda items: [find(r'href="([^"]+)"', i) for i in items]
    same('articles.html', order, list(pages), ordered=False)
    archive = ARCHIVE_CARD.findall(read('articles-all.html'))
    same('articles-all.html', links(archive), order)
    registry = json.loads(read('data/articles.json'))
    same('data/articles.json', [f"/articles/{a['slug']}.html" for a in registry], order)
    locs = re.findall(r'<loc>([^<]+)</loc>', read('sitemap.xml'))
    same('sitemap.xml', [u[len(SITE):] for u in locs if u.startswith(SITE + '/articles/')], order, ordered=False)
    lists = [('articles.html', cards_tool.CARD.findall(read('articles.html'))), ('articles-all.html', archive)]
    for p in sorted((ROOT / 'authors').glob('*.html')):
        if m := PROFILE.search(p.read_text(encoding='utf-8')):
            name, mine = f'authors/{p.name}', [c['url'] for c in cards if c['author'] == unescape(m[2])]
            items = PROFILE_CARD.findall(m[3])
            same(name, links(items), mine)
            lists.append((name, items))
    same('partials/author-modal.html', links(re.findall(r'<article>.*?</article>', read('partials/author-modal.html'), re.S)),
         [c['url'] for c in cards if c['author'] == 'Semitic Jew'][:POPUP_SIZE])
    for name, items in lists:
        for item in items:
            url, title = find(r'href="([^"]+)"', item), re.search(r'<h[23]>(.*?)</h[23]>', item, re.S)
            if p := title_problem(title[1] if title else ''):
                errors.append(f'{name}: title of {url} {p}')
            for src in re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', item):
                if not local_file(unescape(src)).is_file():
                    errors.append(f'{name}: picture not found for {url}: {src}')
    for a in registry:
        if not local_file(a['image']).is_file():
            errors.append(f"data/articles.json: picture not found for {a['slug']}: {a['image']}")
    if not listings_only:
        feed = json.loads(read('data/app/content-feed.json'))['articles']
        same('data/app/content-feed.json', [a['articleUrl'][len(SITE):] for a in feed], order, ordered=False)
        index = [a['url'] for a in json.loads(read('search-index.json')) if a['url'].startswith('/articles/')]
        same('search-index.json', index, order, ordered=False)
    return errors


# ---------------------------------------------------------------- listings

def themes(c: dict[str, str], page: str) -> str:
    head = page.split('</head>')[0]
    named = [t.strip().lower() for v in meta(head, 'article:section') for t in v.split(',') if t.strip()]
    text = ' '.join([c['title'], c['excerpt'], *meta(head, 'keywords')]).lower()
    return ' '.join(dict.fromkeys(named + [t for t, words in THEMES.items() if re.search(words, text)]))


def archive_card(c: dict[str, str], theme: str) -> str:
    e = {k: escape(v) for k, v in c.items()}
    return f'''<a class="archive-card" href="{e['url']}" data-theme="{escape(theme)}" data-title="{e['title']}">
      <div class="archive-thumb"><img src="{e['image']}" alt="{e['alt']}" loading="lazy"/></div>
      <div class="archive-body"><div class="archive-label">Article</div><h2>{e['title']}</h2><p>{e['excerpt']}</p><div class="archive-meta">{e['author']} · {day(c['date'])}</div></div>
    </a>'''


def profile_card(c: dict[str, str]) -> str:
    e = {k: escape(v) for k, v in c.items()}
    return f'''<article class="author-article-card">
          <a class="author-article-image" tabindex="-1" aria-hidden="true" href="{e['url']}"><img src="{e['image']}" alt="{e['alt']}"/></a>
          <div class="author-article-body"><p class="article-date"><time datetime="{c['date'][:10]}">{day(c['date'])}</time></p><h2><a href="{e['url']}">{e['title']}</a></h2><p>{e['excerpt']}</p></div>
        </article>'''


def popup_item(c: dict[str, str]) -> str:
    return f'''<article>
            <a href="{c['url']}">{escape(c['title'])}</a>
            <p>{escape(c['author'])} <span>•</span> <time datetime="{c['date'][:10]}">{day(c['date'])}</time></p>
          </article>'''


def splice(pattern: re.Pattern, text: str, group: int, new: str, name: str) -> str:
    m = pattern.search(text)
    if not m:
        raise SystemExit(f'{name}: the article list was not found.')
    return text[:m.start(group)] + new + text[m.end(group):]


def build_listings(pages: dict[str, str], refresh: set[str]) -> dict[str, str]:
    """{file: new text} for every listing that comes straight from the pages and articles.html."""
    out = {url.lstrip('/'): s for url, s in pages.items()}
    out['articles.html'], cards = cards_tool.rotate(read('articles.html'), ROOT / 'articles', frozenset(refresh))

    s = read('articles-all.html')
    old = {find(r'href="([^"]+)"', c): c for c in ARCHIVE_CARD.findall(s)}
    keep = lambda url: url in old and url not in refresh
    grid = [old[c['url']] if keep(c['url']) else
            archive_card(c, find(r'data-theme="([^"]*)"', old.get(c['url'], '')) or themes(c, pages[c['url']])) for c in cards]
    out['articles-all.html'] = splice(ARCHIVE, s, 2, '\n    '.join(grid), 'articles-all.html')

    for p in sorted((ROOT / 'authors').glob('*.html')):
        s = cards_tool.update_counts(p.read_text(encoding='utf-8'), cards)
        if m := PROFILE.search(s):
            had = {find(r'href="([^"]+)"', c): c for c in PROFILE_CARD.findall(m[3])}
            mine = [had[c['url']] if c['url'] in had and c['url'] not in refresh else profile_card(c)
                    for c in cards if c['author'] == unescape(m[2])]
            s = splice(PROFILE, s, 3, '\n        '.join(mine), p.name)
        out[f'authors/{p.name}'] = s
    out['authors.html'] = cards_tool.update_counts(read('authors.html'), cards)

    recent = [popup_item(c) for c in cards if c['author'] == 'Semitic Jew'][:POPUP_SIZE]
    out['partials/author-modal.html'] = splice(POPUP, read('partials/author-modal.html'), 2, '\n\n          '.join(recent), 'author-modal')

    out['data/articles.json'] = json.dumps(
        [{'title': c['title'], 'slug': c['url'][10:-5], 'date': c['date'][:10], 'image': c['image'],
          'excerpt': c['excerpt'], 'author': c['author']} for c in cards], ensure_ascii=False, indent=2) + '\n'

    s = read('sitemap.xml')
    new = ''.join(f"  <url><loc>{SITE}{c['url']}</loc><lastmod>{c['date'][:10]}</lastmod></url>\n"
                  for c in reversed(cards) if f"<loc>{SITE}{c['url']}</loc>" not in s)
    out['sitemap.xml'] = s.replace('</urlset>', new + '</urlset>')
    return out


def tool(name: str, *args: str) -> None:
    r = subprocess.run([sys.executable, str(ROOT / 'tools' / name), *args], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'{name} failed:\n{(r.stderr or r.stdout).strip()}')
    print((r.stdout.strip().splitlines() or [name])[-1])


def report(errors: list[str], lead: str) -> int:
    if errors:
        print(lead, *(f'  - {e}' for e in errors), sep='\n', file=sys.stderr)
    return 1 if errors else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--listings-only', action='store_true')
    ap.add_argument('--refresh', action='append', default=[], metavar='SLUG')
    args = ap.parse_args()

    pages = published_pages()
    refresh = {f"/articles/{Path(r).stem}.html" for r in args.refresh}
    if unknown := refresh - set(pages):
        return report([f'{u}: no such published article' for u in sorted(unknown)], 'Nothing was changed:')
    if errors := check_sources(pages, refresh):
        return report(errors, 'Nothing was changed. Fix these article problems first:')

    # Write completed tags first: the card builder reads the page files.
    if not args.check:
        for url, s in pages.items():
            if read(url.lstrip('/')) != s:
                (ROOT / url.lstrip('/')).write_text(s, encoding='utf-8')
                print(f'Added missing search and sharing tags to {url}')
    elif stale := [u for u, s in pages.items() if read(u.lstrip('/')) != s]:
        return report([f'{u}: search or sharing tags are missing' for u in stale], 'Run python3 tools/publish_articles.py:')

    changed = [f for f, s in build_listings(pages, refresh).items() if read(f) != s] if args.check else []
    if not args.check:
        for f, s in build_listings(pages, refresh).items():
            if read(f) != s:
                (ROOT / f).write_text(s, encoding='utf-8')
                print(f'Updated {f}')
        tool('apply_research_shell.py')
        if not args.listings_only:
            tool('update_app_content_feed.py')
            tool('build_search_index.py', '--root', '.', '--out', 'search-index.json')
    errors = check_listings(pages, args.listings_only) + [f'{f} is out of date' for f in changed]
    if report(errors, 'Problems found' + (' (python3 tools/publish_articles.py updates the listings):' if args.check else ':')):
        return 1
    top = [fields(c)['title'] for c in cards_tool.CARD.findall(read('articles.html'))[:3]]
    print(f'OK: {len(pages)} articles, every listing in step.\n'
          f'Featured 1: {top[0]}\nFeatured 2: {top[1]}\nFirst recent: {top[2]}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
