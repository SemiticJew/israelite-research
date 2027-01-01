# App Content Publishing

Build 5 uses `data/app/content-feed.json` as the mobile app's live content manifest. The app can read a remote copy from `https://semiticjew.org/data/app/content-feed.json`, cache it, and fall back to the bundled manifest when offline.

Regenerate the manifest manually with:

```bash
python3 tools/update_app_content_feed.py
```

## Publishing A New Article

The steps are in `CLAUDE.md` at the top of the repository. The command is:

```bash
python3 tools/publish_articles.py
```

It first checks every article page and changes nothing if one has a problem. Then it updates:

| What | Where it comes from |
|---|---|
| Featured 1, Featured 2, Recent (`articles.html`) | the article pages, newest first by original publication date |
| Homepage, author popup, "Keep reading" | read live from `articles.html` |
| All Articles (`articles-all.html`), `data/articles.json` | `articles.html` |
| Author profile, backup lists and counts | `articles.html`, by the author on each card |
| `sitemap.xml` | `articles.html` |
| "Continue your research" links | `sj-related` tags in articles, and `data/research-related.json` |
| App feed, search index | the article pages |
| Missing SEO and sharing tags | the article's own title, description, date and picture |

Existing entries keep their wording. `--refresh SLUG` rebuilds one article's entries after a correction. `--check` changes
nothing and lists problems: missing or duplicate entries, broken pictures or links, malformed titles, missing tags and
wrong authors. Links to other websites are checked for form only, not visited.

Editing a published article never moves it. If its publication date changes, the command stops and asks for the original
date, or for `--refresh SLUG` when the original was wrong.

On GitHub, `update-app-content-feed.yml` runs the command after every push to `main` that touches an article, and
`search-index.yml` rebuilds the search index. If an article has a problem the run fails and the listings stay as they
were.

`pages.yml` runs the same command before it deploys. If an article has a problem nothing is deployed and the last good
version of the whole site stays live until it is fixed. This requires the repository setting
**Settings > Pages > Build and deployment > Source: GitHub Actions**. With "Deploy from a branch", GitHub publishes `main`
directly and skips every check.

A new author needs a page in `authors/` with a `data-author-articles="Name"` list, and an entry on `authors.html`.

The generator reads `articles.html`, opens the linked article files, extracts title, excerpt, author, publication date, image, and canonical URL metadata, then updates `data/app/content-feed.json`.

## Publishing A New Podcast

Publish the episode through the normal Acast podcast host. The official RSS feed is:

```text
https://feeds.acast.com/public/shows/semitic-jew
```

The scheduled GitHub Actions workflow checks that RSS feed every six hours and imports the latest valid episodes into `data/app/content-feed.json`. If RSS is unavailable, the generator preserves the existing podcast entries instead of erasing them.

The workflow becomes active after Build 5 is merged into the deployment branch because scheduled GitHub Actions run from the repository default branch.

## Publishing A Line Upon Line Lesson

Use the helper command so media and metadata stay synchronized:

```bash
python3 tools/add_line_upon_line_lesson.py add \
  --id "004-example-lesson" \
  --reference "Genesis 1:1" \
  --title "Example Lesson" \
  --description "Example description." \
  --published-at "2026-07-23" \
  --duration "4 min" \
  --video "/path/to/source-video.mp4" \
  --poster "/path/to/source-poster.jpg"
```

The command validates the ID, rejects duplicate IDs, validates the MP4 and poster file, copies the video into `media/scripture-explained/`, copies the poster into `images/app/scripture-explained/`, appends metadata to `data/app/line-upon-line.json`, and regenerates `data/app/content-feed.json`.

List current lessons with:

```bash
python3 tools/add_line_upon_line_lesson.py list
```
