"""The publishing command, run on a temporary copy of the site with simulated articles. The real site is only checked."""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPY = {"articles", "authors", "partials", "tools", "ologies"}
ENV = {**os.environ, "SJ_PODCAST_RSS_URL": "http://127.0.0.1:9/none"}  # never fetch the podcast feed in tests


def run(root, *args):
    return subprocess.run([sys.executable, str(root / "tools/publish_articles.py"), *args], capture_output=True, text=True, env=ENV)


def snapshot(root):
    skip = lambda p: p.is_symlink() or "__pycache__" in p.parts
    return {p.relative_to(root).as_posix(): p.read_bytes() for d in (root, *(root / c for c in COPY), root / "data", root / "data/app")
            for p in d.glob("*") if p.is_file() and not skip(p)}


class PublishArticles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for p in ROOT.iterdir():
            if p.name in COPY:
                shutil.copytree(p, self.root / p.name)
            elif p.name == "data":
                (self.root / "data/app").mkdir(parents=True)
                for d in p.iterdir():
                    if d.name == "app":
                        for a in d.iterdir():
                            (shutil.copytree if a.is_dir() else shutil.copy)(a, self.root / "data/app" / a.name)
                    elif d.name in ("articles.json", "research-related.json"):
                        shutil.copy(d, self.root / "data" / d.name)
                    else:
                        (self.root / "data" / d.name).symlink_to(d)
            elif p.suffix in (".html", ".xml", ".json") and p.is_file():
                shutil.copy(p, self.root / p.name)
            elif not p.name.startswith("."):
                (self.root / p.name).symlink_to(p)

    def text(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def order(self, rel="articles.html", pattern=r'<article class="[a-z-]+ boxed">\s*<a href="/articles/([^"]+)\.html"'):
        return re.findall(pattern, self.text(rel))

    def draft(self, slug, day, title, extra="", body=""):
        """A bare page with no sharing tags, as an author might hand it over."""
        (self.root / f"articles/{slug}.html").write_text(f'''<!DOCTYPE html><html><head><title>{title} — Semitic Jew</title>
<meta name="description" content="About &quot;{slug}&quot; and the nations."/>{extra}</head><body><article class="article-shell">
<time datetime="{day}" itemprop="datePublished">x</time><h1 class="article-title">{title}</h1>
<figure class="hero-image"><img alt="Alt {slug}" src="/images/articles/even-the-trees-know-better-700x394.jpg"/></figure>
<img class="author-avatar" src="/images/authors/semitic-jew.jpg"/><span class="byline-name">Semitic Jew</span>{body}</article></body></html>''', encoding="utf-8")

    def publish(self, *args):
        r = run(self.root, *args)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_real_site_passes(self):
        r = run(ROOT, "--check")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_new_articles_reach_every_listing(self):
        before = self.order()
        self.draft("sim-one", "2099-01-01", "The &quot;Simulated&quot; One", '<meta name="sj-related" content="/ologies/israelology.html, /dietary-laws.html"/>')
        self.publish()
        self.draft("sim-two", "2099-01-02", "Simulated Two")
        self.publish()
        want = ["sim-two", "sim-one"] + before
        self.assertEqual(self.order(), want)
        self.assertEqual(self.order("articles-all.html", r'class="archive-card" href="/articles/([^"]+)\.html"'), want)
        self.assertEqual(self.order("authors/semitic-jew.html", r'<h2><a href="/articles/([^"]+)\.html"'), want)
        self.assertEqual(self.order("partials/author-modal.html", r'<a href="/articles/([^"]+)\.html"'), want[:5])
        self.assertEqual([a["slug"] for a in json.loads(self.text("data/articles.json"))], want)
        self.assertEqual([a["id"] for a in json.loads(self.text("data/app/content-feed.json"))["articles"]][:2], want[:2])
        index = {a["url"]: a for a in json.loads(self.text("search-index.json"))}
        self.assertEqual(index["/articles/sim-one.html"]["title"], 'The "Simulated" One')
        for slug in want[:2]:
            self.assertEqual(self.text("sitemap.xml").count(f"https://semiticjew.org/articles/{slug}.html"), 1)
        for page in ("ologies/israelology.html", "dietary-laws.html"):
            self.assertEqual(self.text(page).count("/articles/sim-one.html"), 1)
        counts = re.findall(r"data-article-count[^>]*>(\d+)", self.text("authors.html") + self.text("authors/semitic-jew.html"))
        self.assertEqual(set(counts), {str(len(want))})
        self.assertIn('data-theme="nations"', self.text("articles-all.html"))
        page = self.text("articles/sim-one.html")
        for tag in ('rel="canonical" href="https://semiticjew.org/articles/sim-one.html"', 'og:title" content="The &quot;Simulated&quot; One"',
                    'og:type" content="article"', 'article:published_time" content="2099-01-01"', 'twitter:card" content="summary_large_image"',
                    'og:image" content="https://semiticjew.org/images/articles/even-the-trees-know-better-social-1200x630.jpg"'):
            self.assertEqual(page.count(tag), 1, tag)
        self.assertNotIn("&amp;quot;", self.text("articles.html") + self.text("articles-all.html"))
        once = snapshot(self.root)
        self.publish()
        again = snapshot(self.root)
        for s in (once, again):
            s.pop("data/app/content-feed.json")  # carries the time it was made
        self.assertEqual(once, again, "a second run changes nothing")

    def test_editing_an_article_does_not_move_it(self):
        before, p = self.order(), self.root / "articles/rage.html"
        original = p.read_text(encoding="utf-8")
        p.write_text(original.replace("</head>", '<meta property="article:modified_time" content="2099-05-05"/></head>')
                     .replace("</h1>", " Revised</h1>", 1), encoding="utf-8")
        self.publish()
        self.assertEqual(self.order(), before)
        self.publish("--refresh", "rage")
        self.assertEqual(self.order(), before)
        for f in ("articles.html", "articles-all.html", "authors/semitic-jew.html", "data/articles.json"):
            self.assertRegex(self.text(f), r"Rage\s+Revised", f)
        p.write_text(original.replace("2026-06-15", "2099-05-05"), encoding="utf-8")
        state = snapshot(self.root)
        r = run(self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("publication date changed", r.stderr)
        self.assertEqual(state, snapshot(self.root))

    def test_drafts_are_not_listed(self):
        self.draft("sim-draft", "2099-01-01", "ARTICLE_TITLE", '<meta name="robots" content="noindex"/>')
        self.publish()
        self.assertNotIn("sim-draft", self.order())

    def test_problem_pages_stop_everything(self):
        good = '<a href="/articles/rage.html">ok</a>'
        cases = {
            "shows HTML code": dict(title="The &amp;quot;Middle East&amp;quot;"),
            "leftover template": dict(title="ARTICLE_TITLE"),
            "same title as": dict(title="Rage"),
            "picture not found": dict(body='<img src="/images/none.jpg"/>'),
            "link to a missing page": dict(body='<a href="/articles/none.html">x</a>'),
            "link to a missing note": dict(body='<a href="#fn9">9</a>'),
            "invalid link": dict(body='<a href="https://">x</a>'),
            "og:image must be": dict(extra='<meta property="og:image" content="/images/x.jpg"/>'),
            "is not a date": dict(day="soon"),
        }
        for message, c in cases.items():
            with self.subTest(message):
                self.draft("sim-bad", c.get("day", "2099-01-01"), c.get("title", "Simulated Bad"), c.get("extra", ""), c.get("body", good))
                state = snapshot(self.root)
                r = run(self.root)
                self.assertEqual(r.returncode, 1)
                self.assertIn(message, r.stderr)
                self.assertEqual(state, snapshot(self.root), "nothing may be written")
        p = self.root / "articles/sim-bad.html"
        for message, old, new in (("no page in authors/", '"byline-name">Semitic Jew', '"byline-name">Someone Else'),
                                  ("exactly one article:published_time", "itemprop", "data-x")):
            self.draft("sim-bad", "2099-01-01", "Simulated Bad")
            p.write_text(p.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
            r = run(self.root)
            self.assertEqual(r.returncode, 1)
            self.assertIn(message, r.stderr)

    def test_check_finds_missing_and_duplicate_entries(self):
        p = self.root / "articles-all.html"
        s = p.read_text(encoding="utf-8")
        cards = re.findall(r'<a class="archive-card".*?</a>', s, re.S)
        for broken, message in ((s.replace(cards[3], "", 1), "is missing"), (s.replace(cards[3], cards[3] * 2, 1), "listed 2 times")):
            p.write_text(broken, encoding="utf-8")
            r = run(self.root, "--check")
            self.assertEqual(r.returncode, 1)
            self.assertIn(message, r.stderr)
            self.publish()

    def test_scaffold_makes_a_publishable_draft(self):
        r = subprocess.run(["bash", str(self.root / "tools/new-article.sh"), 'The "Quoted" & Simulated', "sim-new", "A short description.",
                            "images/articles/even-the-trees-know-better-700x394.jpg", "2099-01-01"], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        p = self.root / "articles/sim-new.html"
        s = p.read_text(encoding="utf-8")
        self.assertIn('og:title" content="The &quot;Quoted&quot; &amp; Simulated', s)
        s = re.sub(r'<meta name="robots".*\n', "", s)
        p.write_text(s, encoding="utf-8")
        self.assertIn("still has sample text", run(self.root).stderr)
        s = s.replace("Write your content here.", 'Text.<span class="footnote-ref"><a href="#fn1">1</a></span>').replace("Reference here.", "Source.")
        p.write_text(s, encoding="utf-8")
        self.publish()
        self.assertEqual(self.order()[0], "sim-new")


if __name__ == "__main__":
    unittest.main()
