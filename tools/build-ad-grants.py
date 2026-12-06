#!/usr/bin/env python3
"""Write Google Ads Editor import files for mission-based Google Ad Grants search campaigns.

    python3 -I tools/build-ad-grants.py

Outputs marketing/google-ads/ad-grants-campaigns.csv (campaigns, ad groups, keywords, negatives,
responsive search ads) and marketing/google-ads/ad-grants-sitelinks.csv. Every campaign and ad group
is written PAUSED: importing changes nothing that serves until someone enables it in Google Ads.

Built to the Ad Grants rules (support.google.com/nonprofits answers 117827, 4410314, 1657899, 7587473):
mission-related keywords only; no single-word keywords except the brand; at least 2 ad groups per
campaign and 2 ads per ad group; at least 2 sitelinks; geo-targeted; Maximize conversions bidding.
No audience, interest, religion or ethnicity targeting is included. Merchandise is deliberately absent.
"""
import csv, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "marketing" / "google-ads"
SITE = "https://semiticjew.org"
LOCATION = "United States"
DAILY_BUDGET = "100"  # Grant budget, not cash. Paused on import; adjust before enabling.
UTM = "utm_source=google&utm_medium=cpc&utm_campaign={campaign}&utm_content={adgroup}"
BRAND_WORDS = {"semiticjew"}

# Exception words Google allows as single-word keywords, plus owned brand terms.
NEGATIVES = [
    "jobs", "job", "career", "salary", "hiring", "porn", "meme", "memes", "jokes", "joke", "costume",
    "decorations", "christmas tree", "christmas lights", "gift ideas", "movie", "movies", "netflix",
    "tickets", "coloring pages", "clip art", "wallpaper", "tattoo", "deli", "restaurant", "torrent",
]

# Each campaign: name, note, ad groups. Each ad group: landing path, keywords (phrase match unless
# [exact]), headlines (<=30 chars), descriptions (<=90 chars), display paths (<=15 chars).
CAMPAIGNS = [
    {"name": "AG | Scripture Reading & Study", "slug": "scripture-study", "groups": [
        {"name": "Tanakh Reader", "path": "/tanakh.html", "paths": ("Tanakh", "Read"),
         "keywords": ["read the tanakh online", "tanakh online", "books of the tanakh", "hebrew bible online", "tanakh books in order"],
         "headlines": ["Read the Tanakh Online", "Every Book of the Tanakh", "Torah, Prophets & Writings", "Scripture. Logic. Truth.",
                       "Chapter-by-Chapter Reader", "Study the Hebrew Scriptures", "Semitic Jew Inc. Nonprofit", "Cross-References Included",
                       "Genesis Through Chronicles", "Free to Read Online"],
         "descriptions": ["Read every book of the Tanakh chapter by chapter, with cross-references for deeper study.",
                          "A 501(c)(3) Scripture education project. Study the Torah, Prophets and Writings.",
                          "Open any book and chapter in seconds. Built for careful, Scripture-first study.",
                          "Read on the web or in the Semitic Jew Institute app. No account required to read."]},
        {"name": "New Testament Reader", "path": "/newtestament.html", "paths": ("New-Testament", "Read"),
         "keywords": ["read the new testament online", "new testament books", "books of the new testament", "new testament reader", "kjv new testament online"],
         "headlines": ["Read the New Testament", "All 27 Books, Every Chapter", "Scripture. Logic. Truth.", "Gospels, Letters & Revelation",
                       "Study With Cross-References", "Semitic Jew Inc. Nonprofit", "Free to Read Online", "Read Matthew to Revelation",
                       "Scripture-First Bible Study", "Open Any Chapter Instantly"],
         "descriptions": ["Read every New Testament book chapter by chapter, linked back to the Hebrew Scriptures.",
                          "A nonprofit Scripture study project. Read, compare passages and follow cross-references.",
                          "Matthew through Revelation, with study tools built for careful reading.",
                          "Read on the web or in the Semitic Jew Institute app. No account required to read."]},
        {"name": "Apocrypha Reader", "path": "/apocrypha.html", "paths": ("Apocrypha", "Read"),
         "keywords": ["read the apocrypha online", "books of the apocrypha", "apocrypha books list", "1 maccabees online", "book of tobit online"],
         "headlines": ["Read the Apocrypha Online", "Books of the Apocrypha", "Maccabees, Tobit & Sirach", "Scripture. Logic. Truth.",
                       "Chapter-by-Chapter Reader", "Semitic Jew Inc. Nonprofit", "Study the Apocryphal Books", "Free to Read Online",
                       "Read Esdras, Judith & Wisdom", "Compare With the Tanakh"],
         "descriptions": ["Read the books of the Apocrypha chapter by chapter, from 1 Maccabees to Sirach.",
                          "A nonprofit research project. Study the Apocrypha alongside the Tanakh and New Testament.",
                          "Open any apocryphal book and chapter, and compare it with the Tanakh.",
                          "Read on the web or in the Semitic Jew Institute app. No account required to read."]},
        {"name": "Bible Study Guides", "path": "/study-guides.html", "paths": ("Study-Guides", "Bible"),
         "keywords": ["bible study guide", "genesis 1 study guide", "scripture study guide", "bible book summaries", "genesis bible study"],
         "headlines": ["Scripture Study Guides", "Genesis 1 Study Guide", "Study the Bible Book by Book", "Scripture. Logic. Truth.",
                       "Guided Bible Study", "Semitic Jew Inc. Nonprofit", "Questions, Notes & Context", "Bible Book Summaries",
                       "For Personal or Group Study", "Scripture-First Study Tools"],
         "descriptions": ["Guided Scripture study with questions, notes and context, starting with Genesis 1.",
                          "Study guides and book summaries from a nonprofit Scripture education project.",
                          "Work through Scripture carefully, on your own or with a study group.",
                          "Built on Scripture first, with logic and historical evidence alongside."]},
    ]},
    {"name": "AG | Biblical Research & Israelite History", "slug": "biblical-research", "groups": [
        {"name": "Biblical Identity & History", "path": "/black-history-biblical-identity.html", "paths": ("Research", "History"),
         "keywords": ["ancient israelites history", "who were the ancient israelites", "black history in the bible", "israelites in the bible", "biblical identity history"],
         "headlines": ["Who Were the Israelites?", "Biblical Identity & History", "Research From Scripture", "Scripture. Logic. Truth.",
                       "Black History in the Bible", "Evidence-Based Research", "Semitic Jew Inc. Nonprofit", "Read the Research Free",
                       "History Through Scripture", "Sources Cited Throughout"],
         "descriptions": ["Explore biblical identity and history through Scripture, logic and historical sources.",
                          "Free research from a 501(c)(3) Scripture education project. Sources cited throughout.",
                          "Study what Scripture says about the Israelites, the nations and their history.",
                          "Research articles, an encyclopedia and a Scripture reader, all in one place."]},
        {"name": "Israelite Encyclopedia", "path": "/encyclopedia.html", "paths": ("Encyclopedia", ""),
         "keywords": ["israelite encyclopedia", "biblical encyclopedia online", "bible names and places", "biblical dictionary online", "bible people and places"],
         "headlines": ["Israelite Encyclopedia", "Biblical People & Places", "Search Biblical Terms", "Scripture. Logic. Truth.",
                       "Online Biblical Reference", "Semitic Jew Inc. Nonprofit", "Scripture References Included", "Free Biblical Encyclopedia",
                       "Names, Places & Terms", "Research Biblical History"],
         "descriptions": ["Look up biblical people, places and terms, each linked to the Scriptures behind it.",
                          "A free reference from a nonprofit Scripture education project.",
                          "Search entries on biblical history, geography and language.",
                          "Built for students, teachers and anyone researching the Bible."]},
        {"name": "Biblical Dietary Laws", "path": "/dietary-laws.html", "paths": ("Dietary-Laws", "Scripture"),
         "keywords": ["biblical dietary laws", "clean and unclean animals bible", "leviticus 11 food laws", "bible food laws", "clean meats in the bible"],
         "headlines": ["Biblical Dietary Laws", "Clean & Unclean in Scripture", "Leviticus 11 Explained", "Scripture. Logic. Truth.",
                       "What Scripture Says on Food", "Semitic Jew Inc. Nonprofit", "Deuteronomy 14 Study", "Read the Study Free",
                       "Food Laws, Verse by Verse", "Scripture-First Research"],
         "descriptions": ["Study the biblical dietary laws in Leviticus 11 and Deuteronomy 14, verse by verse.",
                          "Free research from a nonprofit Scripture education project.",
                          "What does Scripture say about clean and unclean food? Read the evidence.",
                          "Scripture first, with logic and historical context alongside."]},
        {"name": "Table of Nations", "path": "/articles/hamites-historicity.html", "paths": ("Research", "Hamites"),
         "keywords": ["sons of ham in the bible", "table of nations genesis 10", "hamites in the bible", "descendants of ham", "genesis 10 nations"],
         "headlines": ["The Hamites in Scripture", "Genesis 10: Table of Nations", "The Sons of Ham", "Scripture. Logic. Truth.",
                       "Historical Evidence Examined", "Semitic Jew Inc. Nonprofit", "Research Article, Free", "Sources Cited Throughout",
                       "Cush, Mizraim, Phut & Canaan", "Study Biblical History"],
         "descriptions": ["A research article on the Hamites, the Table of Nations and the historical evidence.",
                          "Free research from a nonprofit Scripture education project. Sources cited.",
                          "Follow Cush, Mizraim, Phut and Canaan from Genesis 10 through history.",
                          "Scripture first, with logic and historical evidence alongside."]},
    ]},
    {"name": "AG | Scripture and Logic", "slug": "scripture-logic", "groups": [
        {"name": "Scripture & Logic", "path": "/articles/is-scripture-and-logic-compatible.html", "paths": ("Articles", "Logic"),
         "keywords": ["is the bible logical", "scripture and logic", "faith and reason in the bible", "logic in the bible", "is christianity logical"],
         "headlines": ["Is Scripture Logical?", "Scripture & Logic, Not Foes", "Faith and Reason Examined", "Scripture. Logic. Truth.",
                       "Read the Article Free", "Semitic Jew Inc. Nonprofit", "Clear Thinking About Scripture", "Logic Meets the Bible",
                       "Arguments Examined Carefully", "Biblical Apologetics"],
         "descriptions": ["Are Scripture and logic compatible? An article that works through the arguments.",
                          "Free research from a nonprofit Scripture education project.",
                          "Clear reasoning about faith, evidence and the Bible, without fallacies.",
                          "Scripture first, with the laws of logic applied carefully."]},
        {"name": "Laws of Logic", "path": "/articles/three-laws-of-logic.html", "paths": ("Articles", "Logic"),
         "keywords": ["three laws of logic", "law of non contradiction", "law of identity logic", "law of excluded middle", "laws of thought"],
         "headlines": ["The Three Laws of Logic", "Identity, Non-Contradiction", "Law of Excluded Middle", "Scripture. Logic. Truth.",
                       "Logic Explained Simply", "Semitic Jew Inc. Nonprofit", "Read the Article Free", "Clear Thinking Starts Here",
                       "Logic and Scripture", "Examples You Can Use"],
         "descriptions": ["The laws of identity, non-contradiction and excluded middle, explained with examples.",
                          "Free education from a nonprofit Scripture and logic project.",
                          "Learn the foundations of clear thinking and how they apply to Scripture.",
                          "Short, clear and sourced. Read it in a few minutes."]},
        {"name": "Creation & Logic", "path": "/articles/is-creation-logical.html", "paths": ("Articles", "Creation"),
         "keywords": ["is creation logical", "genesis creation account", "creation and logic", "genesis 1 explained", "order in creation genesis"],
         "headlines": ["Is Creation Logical?", "Genesis 1 Examined", "Order in the Creation Account", "Scripture. Logic. Truth.",
                       "Read the Article Free", "Semitic Jew Inc. Nonprofit", "Faith and Reason in Genesis", "Creation, Step by Step",
                       "Clear Thinking on Genesis", "Study the Creation Account"],
         "descriptions": ["Does the creation account hold up logically? An article that works through Genesis 1.",
                          "Free research from a nonprofit Scripture education project.",
                          "Study the order, structure and reasoning of the creation account.",
                          "Scripture first, with logic and evidence alongside."]},
    ]},
    {"name": "AG | Brand – Semitic Jew", "slug": "brand", "groups": [
        {"name": "Brand", "path": "/", "paths": ("", ""),
         "keywords": ["semitic jew", "semitic jew inc", "[semiticjew]", "semiticjew org", "semitic jew website"],
         "headlines": ["Semitic Jew Inc.", "Scripture. Logic. Truth.", "Official Semitic Jew Site", "Bible Reader & Research",
                       "Articles, Books & Podcast", "501(c)(3) Nonprofit", "Read Scripture Online", "Biblical Research Articles",
                       "Israelite Encyclopedia", "Join the Newsletter"],
         "descriptions": ["Read Scripture, explore biblical research and discover study resources from Semitic Jew.",
                          "A 501(c)(3) nonprofit for Scripture education, research and publishing.",
                          "Tanakh, New Testament and Apocrypha readers, research articles and study guides.",
                          "Follow new research and teaching through the free Semitic Jew newsletter."]},
        {"name": "App", "path": "/app.html", "paths": ("App", ""),
         "keywords": ["semitic jew app", "semitic jew institute", "semitic jew institute app", "semitic jew bible app"],
         "headlines": ["Semitic Jew Institute App", "Scripture in Your Pocket", "iPhone and Android", "Scripture. Logic. Truth.",
                       "Read the Bible in the App", "Semitic Jew Inc. Nonprofit", "Research on the Go", "Download the App",
                       "Tanakh, NT & Apocrypha", "Study Anywhere"],
         "descriptions": ["Read Scripture and research from Semitic Jew in the Semitic Jew Institute app.",
                          "Available for iPhone and Android. From a 501(c)(3) Scripture education nonprofit.",
                          "Tanakh, New Testament and Apocrypha readers, plus articles and study tools.",
                          "Take your Scripture study with you, wherever you read."]},
    ]},
    # HOLD: book landing pages carry Amazon purchase links. Enable only after the site discloses how
    # publication proceeds support the nonprofit's programs (Ad Grants website policy).
    {"name": "AG | Educational Publications (HOLD)", "slug": "publications", "groups": [
        {"name": "Origins of Christmas", "path": "/the-case-against-christmas.html", "paths": ("Books", "Christmas"),
         "keywords": ["is christmas in the bible", "origin of christmas traditions", "history of christmas traditions", "christmas biblical origins", "was jesus born on december 25"],
         "headlines": ["Is Christmas in the Bible?", "Where Christmas Came From", "The Case Against Christmas", "Scripture. Logic. Truth.",
                       "History of Christmas Customs", "Semitic Jew Inc. Nonprofit", "What Scripture Says", "Read the Research",
                       "Traditions vs. Scripture", "Ask Where It Came From"],
         "descriptions": ["Where did Christmas traditions come from? Scripture and history, examined carefully.",
                          "Research from a nonprofit Scripture education project, published as a book.",
                          "A Savior was born. But who gave us Christmas? Study the history and the texts.",
                          "Biblical authority, holiday history and commercialization, from Scripture first."]},
        {"name": "Christian Marxism", "path": "/christian-marxism.html", "paths": ("Books", "Research"),
         "keywords": ["christian marxism book", "christianity and marxism", "marxism and the church", "fallacies that shaped a nation"],
         "headlines": ["Christian Marxism", "Fallacies That Shaped a Nation", "Scripture. Logic. Truth.", "Faith, Politics & Fallacies",
                       "Semitic Jew Inc. Nonprofit", "Read the Research", "Logic Applied to History", "Arguments Examined",
                       "A Book by Semitic Jew", "Scripture-First Analysis"],
         "descriptions": ["Christian Marxism: The Fallacies That Shaped a Nation, examined through Scripture.",
                          "Research from a nonprofit Scripture education project, published as a book.",
                          "Faith, politics and history, examined with logic and Scripture.",
                          "Explore the arguments, the sources and the fallacies behind them."]},
    ]},
]

SITELINKS = [
    ("Read the Tanakh", "/tanakh.html", "Every book, chapter by chapter", "Torah, Prophets and Writings"),
    ("New Testament", "/newtestament.html", "All 27 books with cross-refs", "Matthew through Revelation"),
    ("Research Articles", "/articles.html", "Scripture, logic and history", "Sources cited throughout"),
    ("Study Guides", "/study-guides.html", "Guided Scripture study", "Start with Genesis 1"),
    ("Newsletter", "/newsletter.html", "New research, every week", "Free email updates"),
    ("Our Mission", "/mission.html", "A 501(c)(3) nonprofit", "Scripture. Logic. Truth."),
]


def landing(path):
    return ROOT / ("index.html" if path == "/" else path.lstrip("/"))


def check():
    errors = []
    for c in CAMPAIGNS:
        if len(c["groups"]) < 2:
            errors.append(f'{c["name"]}: needs at least 2 ad groups')
        for g in c["groups"]:
            where = f'{c["name"]} / {g["name"]}'
            if not landing(g["path"]).exists():
                errors.append(f"{where}: landing page {g['path']} does not exist")
            for h in g["headlines"]:
                if len(h) > 30: errors.append(f"{where}: headline over 30 chars: {h!r} ({len(h)})")
            if len(set(g["headlines"])) < 10: errors.append(f"{where}: needs 10 unique headlines")
            for d in g["descriptions"]:
                if len(d) > 90: errors.append(f"{where}: description over 90 chars: {d!r} ({len(d)})")
            for p in g["paths"]:
                if len(p) > 15: errors.append(f"{where}: display path over 15 chars: {p!r}")
            for k in g["keywords"]:
                words = k.strip("[]").split()
                if len(words) == 1 and words[0] not in BRAND_WORDS:
                    errors.append(f"{where}: single-word keyword not allowed: {k!r}")
    if len(SITELINKS) < 2: errors.append("need at least 2 sitelinks")
    for text, path, d1, d2 in SITELINKS:
        if len(text) > 25 or len(d1) > 35 or len(d2) > 35: errors.append(f"sitelink too long: {text}")
        if not landing(path).exists(): errors.append(f"sitelink page missing: {path}")
    return errors


def url(path, campaign, group):
    tag = UTM.format(campaign=campaign, adgroup=group.lower().replace(" & ", "-").replace(" ", "-"))
    return f"{SITE}{path}{'&' if '?' in path else '?'}{tag}"


def write():
    head = ["Campaign", "Campaign Type", "Campaign Status", "Budget", "Budget type", "Bid Strategy Type", "Networks",
            "Languages", "Location", "Ad Group", "Ad Group Status", "Keyword", "Criterion Type", "Status", "Ad type",
            *[f"Headline {i}" for i in range(1, 16)], *[f"Description {i}" for i in range(1, 5)],
            "Final URL", "Path 1", "Path 2"]
    rows = []
    blank = dict.fromkeys(head, "")
    for c in CAMPAIGNS:
        rows.append({**blank, "Campaign": c["name"], "Campaign Type": "Search", "Campaign Status": "Paused", "Budget": DAILY_BUDGET,
                     "Budget type": "Daily", "Bid Strategy Type": "Maximize conversions", "Networks": "Google search",
                     "Languages": "en", "Location": LOCATION})
        for n in NEGATIVES:
            rows.append({**blank, "Campaign": c["name"], "Keyword": n, "Criterion Type": "Negative Phrase", "Status": "Enabled"})
        for g in c["groups"]:
            rows.append({**blank, "Campaign": c["name"], "Ad Group": g["name"], "Ad Group Status": "Paused"})
            for k in g["keywords"]:
                exact = k.startswith("[")
                rows.append({**blank, "Campaign": c["name"], "Ad Group": g["name"], "Keyword": k.strip("[]"),
                             "Criterion Type": "Exact" if exact else "Phrase", "Status": "Enabled"})
            h, d = g["headlines"], g["descriptions"]
            for variant, (hs, ds) in enumerate([(h[:8], d[:2] + d[3:4]), (h[2:] + h[:2], d[1:])], 1):
                row = {**blank, "Campaign": c["name"], "Ad Group": g["name"], "Ad type": "Responsive search ad", "Status": "Enabled",
                       "Final URL": url(g["path"], c["slug"], g["name"]), "Path 1": g["paths"][0], "Path 2": g["paths"][1]}
                for i, text in enumerate(hs, 1): row[f"Headline {i}"] = text
                for i, text in enumerate(ds, 1): row[f"Description {i}"] = text
                rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "ad-grants-campaigns.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=head); w.writeheader(); w.writerows(rows)
    with open(OUT / "ad-grants-sitelinks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Campaign", "Link Text", "Description Line 1", "Description Line 2", "Final URL", "Status"])
        for c in CAMPAIGNS:
            for text, path, d1, d2 in SITELINKS:
                w.writerow([c["name"], text, d1, d2, url(path, c["slug"], "sitelink"), "Enabled"])
    return rows


if __name__ == "__main__":
    problems = check()
    if problems:
        print("\n".join(problems)); sys.exit(1)
    rows = write()
    groups = sum(len(c["groups"]) for c in CAMPAIGNS)
    kws = sum(len(g["keywords"]) for c in CAMPAIGNS for g in c["groups"])
    print(f"{len(CAMPAIGNS)} campaigns (all paused), {groups} ad groups, {kws} keywords, {groups * 2} responsive search ads, "
          f"{len(NEGATIVES)} negatives per campaign, {len(SITELINKS)} sitelinks per campaign -> marketing/google-ads/")
