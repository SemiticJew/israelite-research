# Semitic Jew website: instructions for Claude

Static site, served from `main` at https://semiticjew.org. Pushing to `main` publishes, through
`.github/workflows/pages.yml`, which checks the articles first and deploys nothing if one has a problem. Keep the
repository's Pages source set to "GitHub Actions"; "Deploy from a branch" skips the checks.

## Publishing or editing an article (always follow this)

The article page in `articles/` is the source of truth. `articles.html` is the catalog the live site reads.
One command keeps everything else in step. Do not edit listings by hand and do not write another publishing script.

1. Create the page: `tools/new-article.sh "Title" slug "Description" images/articles/NAME-700x394.jpg YYYY-MM-DD`,
   or copy the structure of a recent article. It starts as a draft (`noindex`), which is never listed.
2. Write the article. Put the main picture at `images/articles/NAME-700x394.jpg` and, if possible, a sharing
   picture beside it named `NAME-social-1200x630.jpg`.
3. Optional tags in `<head>`:
   - `<meta name="keywords" content="…"/>` for site search
   - `<meta property="article:section" content="history, nations"/>` for the All Articles theme filter
     (logic, truth, creation, identity, nations, history); otherwise themes come from the title, description and keywords
   - `<meta name="sj-related" content="/ologies/israelology.html"/>` to appear under "Continue your research" there
4. Get the owner's approval of the text and the preview. Then remove the `noindex` line.
5. Run `python3 tools/publish_articles.py`. It stops without changing anything if the page has a problem.
6. Run `node --test tests/*.test.mjs` and `python3 -m unittest discover -s tests -p "test_*.py"`.
7. Commit and push to `main` only with the owner's authorization, then check the live pages.

The command handles: Featured 1, Featured 2 and Recent rotation; homepage; All Articles; `data/articles.json`; author
profile, popup and counts; search index; sitemap; related links; app feed; missing SEO and sharing tags.
GitHub runs the same command after each push that touches an article. Full details: `docs/app-content-publishing.md`.

Rules:

- **Editing a published article never moves it.** Keep `article:published_time` and the visible date as first published;
  record edits in `article:modified_time` if wanted. After changing a title, description, image or author, run
  `python3 tools/publish_articles.py --refresh SLUG`. Six older dates are under review: `docs/article-date-review.md`.
- If two articles come out on one day, give both a full time, such as `2027-01-01T09:00:00-05:00`.
- `python3 tools/publish_articles.py --check` reports missing or duplicate entries, broken pictures and links,
  malformed titles, missing tags and wrong authors. It must pass before pushing. Fix the cause; do not add to `KNOWN`.
- Do not change approved article text, and never post to social media, unless the owner asks for it.
