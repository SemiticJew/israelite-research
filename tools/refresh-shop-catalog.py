#!/usr/bin/env python3
"""Refresh data/shop-catalog.json from the live Good Tree storefront (Printify Pop-Up Store).

Every price, variant, stock flag and image in the snapshot is read from the published product
pages, so structured data and the Merchant Center feed never carry hand-typed values.

    python3 -I tools/refresh-shop-catalog.py            # fetch and write data/shop-catalog.json
    python3 -I tools/refresh-shop-catalog.py --check    # fetch and fail if the snapshot is stale

Then rebuild the product pages and feed:  node tools/build-shop-pages.mjs
"""
import datetime, html, json, pathlib, re, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "shop-catalog.json"
STORE = "https://goodtree.semiticjew.org"

# Each site product groups one or more storefront listings (Tribe Gear lists every colorway separately).
PRODUCTS = [
    {"slug": "good-tree-vintage-hoodie", "collection": "good-tree", "category": "hoodies", "listings": [34633853]},
    {"slug": "good-tree-vintage-t-shirt", "collection": "good-tree", "category": "t-shirts", "listings": [34620821]},
    {"slug": "good-tree-crewneck-sweatshirt", "collection": "good-tree", "category": "sweatshirts", "listings": [34626752]},
    {"slug": "good-tree-embroidered-snapback", "collection": "good-tree", "category": "hats", "listings": [34638213]},
    {"slug": "tribe-12-embroidered-snapback", "collection": "tribe", "category": "hats",
     "listings": [34784540, 34780278, 34784114, 34784181]},
    {"slug": "12-tribe-embroidered-snapback", "collection": "tribe", "category": "hats",
     "listings": [34781634, 34783603, 34783339, 34783949]},
]

# The storefront's default photo for these colors is the plain back of the hoodie. Use the front photo instead.
# Values are the mockup file IDs in the storefront's image URLs.
FRONT_PHOTOS = {
    (34633853, "Vintage Zinc"): "1f1e4edb-3f07-6336-98a4-8e6df2c701c9",
    (34633853, "Vintage Denim"): "1f1e4edb-4089-67a4-b878-ba0fe31e2c90",
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (SemiticJew catalog refresh)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.geturl(), r.read().decode("utf-8")


def balanced(s, i):
    depth, in_str, esc = 0, False, False
    for j in range(i, len(s)):
        c = s[j]
        if in_str:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': in_str = False
        elif c == '"': in_str = True
        elif c in "{[": depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return s[i:j + 1]
    raise ValueError("unbalanced payload")


def payload(raw):
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', raw)
    return "".join(json.loads('"' + c + '"') for c in chunks)


def text_ref(s, value):
    """Resolve a "$<ref>" text reference in the page payload to its HTML."""
    if not (isinstance(value, str) and value.startswith("$")):
        return value or ""
    m = re.search(r"(?:^|\n)" + re.escape(value[1:]) + r":T([0-9a-f]+),", s)
    if not m:
        return ""
    # The length prefix counts UTF-8 bytes, not characters.
    return s[m.end():].encode("utf-8")[:int(m.group(1), 16)].decode("utf-8", "ignore")


def plain(desc_html):
    """Storefront description as one line of readable sentences (headings and bullets keep a separator)."""
    s = re.sub(r"</(h[1-6])>", ": ", desc_html)
    s = re.sub(r"</(li|p|div)>|<br\s*/?>", "\x00", s)
    parts = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in s.split("\x00")]
    parts = [x if x[-1] in ".!?:;—" else x + "." for x in parts if x]
    return re.sub(r"\s+([.,:;])", r"\1", " ".join(parts))


def listing(pid):
    url, raw = fetch(f"{STORE}/product/{pid}")
    s = payload(raw)
    k = s.find('"activeProduct":')
    if k < 0:
        raise SystemExit(f"product {pid}: no product data on {url}")
    p = json.loads(balanced(s, k + len('"activeProduct":')))
    labels = {}
    for opt in p["options"]:
        for item in opt["items"]:
            labels[int(item["externalId"])] = (opt["type"], item["label"])
    variants, photos = [], {}
    for v in p["variants"]:
        o = dict(labels.get(x, ("?", str(x))) for x in v["options"])
        mock = sorted(v.get("mockups") or [], key=lambda m: (not m.get("_default"), m.get("order", 99)))
        front = FRONT_PHOTOS.get((pid, o.get("color")))
        if front:
            match = [m for m in mock if front in m["url"]]
            if not match:
                print(f'warning: {pid} {o.get("color")} {o.get("size")}: front photo {front} is gone, using the default', file=sys.stderr)
            mock = match + [m for m in mock if m not in match]
        photos.setdefault(o.get("color"), [m["url"] for m in mock])
        variants.append({
            "sku": v["sku"], "color": o.get("color"), "size": o.get("size"),
            "price": round(v["retailPrice"] / 100, 2), "inStock": not v.get("outOfStock"),
            "image": mock[0]["url"] if mock else None,
        })
    desc_html = text_ref(s, p.get("description"))
    desc = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", desc_html))).strip()
    return {"id": p["id"], "title": p["title"], "url": url.split("?")[0], "description": desc,
            "descriptionText": plain(desc_html), "photos": photos, "variants": variants}


def build():
    products = []
    for spec in PRODUCTS:
        listings = [listing(pid) for pid in spec["listings"]]
        prices = [v["price"] for l in listings for v in l["variants"]]
        products.append({**spec, "title": listings[0]["title"], "lowPrice": min(prices), "highPrice": max(prices),
                         "currency": "USD", "listings": listings})
    return {"source": STORE, "verified": datetime.date.today().isoformat(),
            "notes": "Generated by tools/refresh-shop-catalog.py from the live storefront. Shipping is calculated at Printify checkout; no shipping or review data is published here.",
            "products": products}


def comparable(data):
    return json.dumps([{k: v for k, v in p.items()} for p in data["products"]], sort_keys=True)


if __name__ == "__main__":
    fresh = build()
    if "--check" in sys.argv:
        old = json.loads(OUT.read_text()) if OUT.exists() else {"products": []}
        if comparable(old) != comparable(fresh):
            raise SystemExit("data/shop-catalog.json is stale: run tools/refresh-shop-catalog.py, then node tools/build-shop-pages.mjs")
        print("shop catalog snapshot matches the live storefront")
    else:
        OUT.write_text(json.dumps(fresh, indent=1, ensure_ascii=False) + "\n")
        for p in fresh["products"]:
            n = sum(len(l["variants"]) for l in p["listings"])
            oos = [f'{v["color"]} {v["size"]}' for l in p["listings"] for v in l["variants"] if not v["inStock"]]
            print(f'{p["slug"]}: ${p["lowPrice"]:.2f}-${p["highPrice"]:.2f}, {n} variants, out of stock: {oos or "none"}')
