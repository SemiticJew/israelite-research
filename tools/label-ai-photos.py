#!/usr/bin/env python3
"""Give Google labeled copies of product photos whose AI-generated tag was lost when they were exported.

Google requires AI-generated product images to carry IPTC DigitalSourceType metadata. Most storefront
photos still do. For the ones that do not, this writes a JPEG copy with the tag to
images/good-tree/labeled/<photo id>.jpg, and tools/build-shop-pages.mjs uses that copy in the feed.

    python3 tools/label-ai-photos.py        (needs Pillow 11+; run after tools/refresh-shop-catalog.py)
"""
import io, json, pathlib, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "images" / "good-tree" / "labeled"
# Outfit scenes with other brands' shoes: never used in the feed (see NOT_IN_FEED in build-shop-pages.mjs).
SKIP = ("1f1e315b-5c7c-617a", "1f1e315b-5b41-69ea", "1f1e315b-5dc7-6f48")
TAG = b"trainedAlgorithmicMedia"
XMP = (b'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
       b'<rdf:Description rdf:about="" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/" '
       b'Iptc4xmpExt:DigitalSourceType="http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"/>'
       b'</rdf:RDF></x:xmpmeta>')


def label(url):
    out = OUT / (re.search(r"(1f1e[0-9a-f-]+)\.png", url).group(1) + ".jpg")
    if out.exists():
        return None
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=30).read()
    if TAG in raw:
        return None
    Image.open(io.BytesIO(raw)).convert("RGB").save(out, "JPEG", quality=90, xmp=XMP)
    return out.name


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT / "data" / "shop-catalog.json").read_text())
    urls = sorted({u for p in data["products"] for l in p["listings"] for us in l["photos"].values() for u in us
                   if not any(s in u for s in SKIP)})
    made = [n for n in ThreadPoolExecutor(6).map(label, urls) if n]
    print(f"checked {len(urls)} photos, wrote {len(made)} labeled copies")
