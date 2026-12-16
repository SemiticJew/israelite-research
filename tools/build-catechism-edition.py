#!/usr/bin/env python3
"""Build the Israelite Catechism Study Edition (print HTML) from israelite-catechism.html.
Uses only the page's existing approved text: Israelites, Purpose Statement and
Doctrinal Statement panels. Render to PDF with headless Chrome (see README)."""
import re, html, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
src = (root / 'israelite-catechism.html').read_text()
panels = re.findall(r'<article[^>]*id="panel-([a-z-]+)"[^>]*>(.*?)</article>', src, re.S)
keep = [body for pid, body in panels if pid in ('israelites', 'purpose', 'doctrine', 'doctrinal', 'purpose-statement', 'doctrinal-statement')]
if len(keep) != 3:
    raise SystemExit('expected 3 panels, found ids: %s' % [p for p, _ in panels])
body = '\n'.join(keep)
body = re.sub(r'<div class="divider"></div>', '', body)
body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
refs = sorted(set(re.findall(r'<span class="cite">\[([^\]]+)\]</span>', body)))
out = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/>
<title>Israelite Catechism — Study Edition</title>
<style>
@page{{size:Letter;margin:0.8in 0.85in}}
body{{font:11.5pt/1.6 Georgia,serif;color:#111}}
.cover{{height:9in;display:flex;flex-direction:column;justify-content:center;border-left:10px solid #054A91;padding-left:28px;page-break-after:always}}
.cover small{{font:600 10pt/1 Helvetica,Arial,sans-serif;letter-spacing:.08em;color:#f17300;text-transform:uppercase}}
.cover h1{{font-size:38pt;line-height:1.05;margin:14px 0 10px;color:#0b2340}}
.cover p{{font-size:13pt;color:#333;max-width:5in}}
h2.title{{font:700 18pt/1.2 Helvetica,Arial,sans-serif;color:#054A91;margin:0 0 10px;page-break-before:always}}
h3{{font:700 12.5pt/1.3 Helvetica,Arial,sans-serif;color:#0b2340;margin:18px 0 4px}}
.cite{{color:#555;font-size:10pt}}
ul,ol{{padding-left:1.2em}}
.notes{{border-top:1px solid #bbb;margin-top:18px;padding-top:6px;color:#666;font:9.5pt Helvetica,Arial,sans-serif}}
.notes div{{border-bottom:1px solid #ddd;height:26px}}
.refs{{page-break-before:always}}
.foot{{font:9pt Helvetica,Arial,sans-serif;color:#666;margin-top:24px}}
</style></head><body>
<section class="cover"><small>Semitic Jew Institute · Free Study Edition</small>
<h1>Israelite Catechism</h1>
<p>Identity, purpose and doctrine, with every Scripture reference gathered for personal or group study.</p>
<p style="font-size:10pt;color:#666">Semitic Jew Inc., a 501(c)(3) nonprofit · semiticjew.org/israelite-catechism.html</p></section>
{body}
<section class="refs"><h2 class="title" style="page-break-before:avoid">Scripture references for study</h2>
<p>Every reference cited in this edition. Read each passage in context at semiticjew.org/tanakh.</p>
<ul>{''.join(f'<li>{html.escape(html.unescape(r))}</li>' for r in refs)}</ul>
<div class="notes">Study notes<div></div><div></div><div></div><div></div><div></div><div></div><div></div><div></div></div>
<p class="foot">© Semitic Jew Inc. Shared free for personal and group study under the site's Copyright Policy (semiticjew.org/israelite-catechism.html).</p></section>
</body></html>'''
(root / 'tmp').mkdir(exist_ok=True)
(root / 'tmp/catechism-study-edition.html').write_text(out)
print('panels ok; refs:', len(refs))
