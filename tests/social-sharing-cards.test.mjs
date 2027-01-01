import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';

const pages = ['black-history-biblical-identity', 'study-guides', 'study-guides/genesis-1', 'study-guides/genesis-1-preview',
  'biblical_references', 'israelite-catechism', 'study-resources/israelite-catechism-study-edition', 'encyclopedia',
  'little-hebrews', 'semitic-institute-app', 'institute', 'app', 'christian-marxism', 'the-case-against-christmas',
  'the-case-against-christmas-study', 'newsletter', 'articles/credibility-is-not-proof', 'articles/even-the-trees-know-better'];

function size(path) {
  const b = readFileSync(path);
  if (b[0] === 0x89) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  for (let i = 2; i < b.length;) {
    const m = b[i + 1];
    if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
    i += 2 + b.readUInt16BE(i + 2);
  }
  throw new Error(`no size in ${path}`);
}

for (const page of pages) test(`${page} has its own 1200x630 sharing card`, () => {
  const html = readFileSync(`${page}.html`, 'utf8');
  const all = (key) => [...html.matchAll(new RegExp(`(?:property|name)="${key}" content="([^"]*)"`, 'g'))].map((m) => m[1]);
  for (const key of ['og:title', 'og:description', 'og:image', 'twitter:card', 'twitter:image']) assert.equal(all(key).length, 1, key);
  assert.equal(all('twitter:card')[0], 'summary_large_image');
  assert.equal(all('og:image')[0], all('twitter:image')[0]);
  const file = all('og:image')[0].replace('https://semiticjew.org/', '').split('?')[0];
  assert.notEqual(file, 'images/social-preview.png');
  assert.ok(existsSync(file), file);
  assert.deepEqual(size(file), [1200, 630]);
});
