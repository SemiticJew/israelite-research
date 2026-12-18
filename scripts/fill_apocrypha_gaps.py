"""Fill Apocrypha reader data gaps (data/apocrypha/<slug>/<ch>.json).
Sources: our own data/flat datasets where present; the Letter of Jeremiah
(Baruch 6) comes from the public-domain KJV 1769 + Apocrypha USFM published by
eBible.org / CrossWire (https://ebible.org/Scriptures/eng-kjv_usfm.zip).
Usage: python3 -I scripts/fill_apocrypha_gaps.py <path-to-47-BAReng-kjv.usfm>
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAT, APOC = os.path.join(ROOT, 'data/flat'), os.path.join(ROOT, 'data/apocrypha')

def write(slug, ch, verses, display):
    d = os.path.join(APOC, slug); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f'{ch}.json'), 'w') as f:
        json.dump({'total': len(verses), 'verses': [{'v': v, 't': t, 'c': '', 's': []} for v, t in verses]}, f, ensure_ascii=False, indent=2)

def meta(slug, n, display):
    with open(os.path.join(APOC, slug, '_meta.json'), 'w') as f:
        json.dump({'chapters': n, 'book': display}, f)

def from_flat(src, slug, display):
    chs = sorted(int(x[:-5]) for x in os.listdir(os.path.join(FLAT, src)) if x.endswith('.json'))
    for ch in chs:
        rows = json.load(open(os.path.join(FLAT, src, f'{ch}.json')))
        write(slug, ch, [(r['v'], r['t']) for r in rows], display)
    meta(slug, len(chs), display); return len(chs)

def usfm_chapter(path, chapter):
    out, cur = [], None
    for line in open(path, encoding='utf-8'):
        m = re.match(r'\\c (\d+)', line)
        if m: cur = int(m.group(1)); continue
        if cur != chapter: continue
        m = re.match(r'\\v (\d+) (.*)', line.strip())
        if not m: continue
        t = re.sub(r'\\f .*?\\f\*', '', m.group(2))
        t = re.sub(r'\\w ([^|\\]*)\|[^\\]*\\w\*', r'\1', t)
        t = re.sub(r'\\\+?[a-z0-9]+\*?', '', t)
        out.append((int(m.group(1)), re.sub(r'\s+', ' ', t).strip()))
    return out

if __name__ == '__main__':
    epj = usfm_chapter(sys.argv[1], 6)
    assert len(epj) == 73, len(epj)
    write('baruch', 6, epj, 'Baruch')
    write('letter-of-jeremiah', 1, epj, 'The Epistle of Jeremy')
    meta('letter-of-jeremiah', 1, 'The Epistle of Jeremy (Letter of Jeremiah)')
    rows = [{'v': v, 't': t, 'c': [], 's': [], 'note': ''} for v, t in epj]
    json.dump(rows, open(os.path.join(FLAT, 'baruch', '6.json'), 'w'), ensure_ascii=False, indent=2)
    n = {
        'judith': from_flat('judit', 'judith', 'Judith'),
        'additions-to-esther': from_flat('addesth', 'additions-to-esther', 'Additions to Esther'),
        'prayer-of-azariah': from_flat('adddan', 'prayer-of-azariah', 'Prayer of Azariah'),
        'prayer-of-manasseh': from_flat('manassse', 'prayer-of-manasseh', 'Prayer of Manasseh'),
    }
    books = json.load(open(os.path.join(APOC, 'books.json')))
    books.update({'baruch': 6, 'letter-of-jeremiah': 1, **n})
    json.dump(dict(sorted(books.items())), open(os.path.join(APOC, 'books.json'), 'w'), indent=2)
    print('filled', {'baruch/6': len(epj), **n})
