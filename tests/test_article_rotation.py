"""Publishing an article must cascade: Featured 1 -> Featured 2 -> first Recent card -> ... (temporary copies only)."""
import re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "rotate-featured-article.py"
CARD = re.compile(r'<article class="(featured-left|featured-right|article-card) boxed">(.*?)</article>', re.S)


def run(root, *args):
    return subprocess.run([sys.executable, str(TOOL), "--root", str(root), *args], capture_output=True, text=True)


def listing(root):
    return [(slot, re.search(r'href="([^"]+)"', c)[1], c) for slot, c in CARD.findall((root / "articles.html").read_text(encoding="utf-8"))]


class ArticleRotation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for f in ("articles.html", "authors.html"):
            shutil.copy(ROOT / f, self.root / f)
        shutil.copytree(ROOT / "articles", self.root / "articles")
        (self.root / "authors").mkdir()
        shutil.copy(ROOT / "authors/semitic-jew.html", self.root / "authors/semitic-jew.html")

    def publish(self, slug, day, robots="index,follow"):
        (self.root / "articles" / f"{slug}.html").write_text(f'''<html><head><meta name="description" content="About &amp; {slug}"/>
<meta name="robots" content="{robots}"/><meta property="article:published_time" content="{day}"/></head><body>
<h1 class="article-title">Title “{slug}”</h1><figure class="hero-image"><img alt="Alt {slug}" src="/images/{slug}.jpg"/></figure>
<span class="byline-name">Semitic Jew</span></body></html>''', encoding="utf-8")
        r = run(self.root)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_site_is_in_order(self):
        r = run(ROOT, "--check")
        self.assertEqual(r.returncode, 0, r.stderr)
        dates = [re.search(r'datetime="([^"]+)"', c)[1] for _, _, c in listing(ROOT)]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_two_publications_cascade_every_card(self):
        before = listing(self.root)
        self.publish("future-one", "2099-01-01")
        self.publish("future-two", "2099-01-02")
        after = listing(self.root)
        urls = [u for _, u, _ in after]
        self.assertEqual(urls, ["/articles/future-two.html", "/articles/future-one.html"] + [u for _, u, _ in before])
        self.assertEqual([s for s, _, _ in after], ["featured-left", "featured-right"] + ["article-card"] * (len(after) - 2))
        self.assertEqual(len(urls), len(set(urls)))
        for part in ("Title “future-two”", 'src="/images/future-two.jpg"', 'alt="Alt future-two"', "Jan 2, 2099", "About &amp; future-two", ">Semitic Jew<", ">Article<"):
            self.assertIn(part, after[0][2])
        strip = lambda c: re.sub(r' (?:loading|decoding)="[a-z]+"', "", c)
        self.assertEqual([strip(c) for _, _, c in after[2:]], [strip(c) for _, _, c in before], "existing cards move unchanged")
        for f in ("authors.html", "authors/semitic-jew.html"):
            counts = re.findall(r"data-article-count[^>]*>(\d+)", (self.root / f).read_text(encoding="utf-8"))
            self.assertEqual(set(counts), {str(len(after))})
        once = (self.root / "articles.html").read_text(encoding="utf-8")
        run(self.root)
        self.assertEqual(once, (self.root / "articles.html").read_text(encoding="utf-8"), "a second run changes nothing")

    def test_drafts_and_duplicates(self):
        before = [u for _, u, _ in listing(self.root)]
        self.publish("draft", "2099-01-01", robots="noindex")
        self.assertEqual([u for _, u, _ in listing(self.root)], before)
        p = self.root / "articles.html"
        s = p.read_text(encoding="utf-8")
        dup = next(m[0] for m in CARD.finditer(s) if m[1] == "article-card")
        p.write_text(s.replace('<div class="recent-grid">', '<div class="recent-grid">\n' + dup, 1), encoding="utf-8")
        self.assertEqual(run(self.root, "--check").returncode, 1)
        run(self.root)
        self.assertEqual([u for _, u, _ in listing(self.root)], before)

    def test_incomplete_page_stops_without_writing(self):
        before = (self.root / "articles.html").read_bytes()
        (self.root / "articles/broken.html").write_text("<h1>No date</h1>", encoding="utf-8")
        r = run(self.root)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("missing", r.stderr)
        self.assertEqual(before, (self.root / "articles.html").read_bytes())


if __name__ == "__main__":
    unittest.main()
