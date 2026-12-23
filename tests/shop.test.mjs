// Shop SEO, product data accuracy, honest analytics and Ad Grants campaign files.
// Run: node --test tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';

const root = new URL('../', import.meta.url);
const read = f => readFileSync(new URL(f, root), 'utf8');
const catalog = JSON.parse(read('data/shop-catalog.json'));
const pages = readdirSync(new URL('shop/', root)).filter(f => f.endsWith('.html'));
const ldOf = html => [...html.matchAll(/<script type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/g)].map(m => JSON.parse(m[1]));

test('product pages are generated from the verified snapshot and up to date', () => {
  const before = pages.map(f => read('shop/' + f)).join('\n') + read('sitemap.xml');
  execFileSync('node', [new URL('tools/build-shop-pages.mjs', root).pathname], { cwd: root.pathname });
  const after = pages.map(f => read('shop/' + f)).join('\n') + read('sitemap.xml');
  assert.equal(after, before, 'run node tools/build-shop-pages.mjs and commit the result');
  assert.deepEqual(pages.sort(), catalog.products.map(p => p.slug + '.html').sort());
});

test('product structured data matches storefront prices and stock exactly, with no invented reviews or shipping', () => {
  for (const product of catalog.products) {
    const html = read(`shop/${product.slug}.html`);
    const [group, crumbs] = ldOf(html);
    assert.equal(group['@type'], 'ProductGroup');
    assert.equal(crumbs['@type'], 'BreadcrumbList');
    assert.match(html, new RegExp(`<link rel="canonical" href="https://semiticjew.org/shop/${product.slug}.html">`));
    const truth = new Map(product.listings.flatMap(l => l.variants.map(v => [v.sku, { ...v, url: l.url }])));
    assert.equal(group.hasVariant.length, truth.size);
    for (const v of group.hasVariant) {
      const t = truth.get(v.sku);
      assert.ok(t, `unknown sku ${v.sku}`);
      assert.equal(v.offers.price, t.price.toFixed(2));
      assert.equal(v.offers.priceCurrency, 'USD');
      assert.equal(v.offers.url, t.url);
      assert.equal(v.offers.availability, t.inStock ? 'https://schema.org/InStock' : 'https://schema.org/OutOfStock');
    }
    assert.doesNotMatch(html, /aggregateRating|"review"|shippingDetails|hasMerchantReturnPolicy/);
  }
});

test('Merchant Center feed matches the storefront snapshot, one price per variant', () => {
  const [head, ...rows] = read('feeds/google-merchant.tsv').trim().split('\n').map(l => l.split('\t'));
  const truth = new Map(catalog.products.flatMap(p => p.listings.flatMap(l => l.variants.map(v => [v.sku, { ...v, url: l.url }]))));
  assert.ok(rows.length > 0);
  for (const row of rows) {
    assert.equal(row.length, head.length);
    const r = Object.fromEntries(head.map((h, i) => [h, row[i]]));
    const t = truth.get(r.id);
    assert.ok(t, `unknown sku ${r.id}`);
    assert.equal(r.price, `${t.price.toFixed(2)} USD`);
    assert.equal(r.availability, t.inStock ? 'in_stock' : 'out_of_stock');
    assert.equal(r.link, t.url);
    assert.match(r.shipping, /^US:::\d+\.\d{2} USD$/);
    assert.ok(r.title.length <= 150 && r.material && r.product_highlight.split(',').length >= 2);
    for (const u of [r.image_link, ...r.additional_image_link.split(',').filter(Boolean)]) {
      assert.match(u, /^https:\/\//);
      if (u.startsWith('https://semiticjew.org/')) assert.match(readFileSync(new URL(u.slice(23), root), 'latin1'), /trainedAlgorithmicMedia/);
    }
  }
});

test('shop cards show the true lowest price and link to real storefront listings and detail pages', () => {
  const js = read('js/shop-catalog.js');
  for (const product of catalog.products) {
    const entry = js.slice(js.indexOf(`slug: '${product.slug}'`) - 120, js.indexOf(`slug: '${product.slug}'`) + 400);
    assert.ok(entry.includes(`price: 'From $${product.lowPrice.toFixed(2)}'`), `${product.slug} card price should be From $${product.lowPrice.toFixed(2)}`);
  }
  const listed = new Set(catalog.products.flatMap(p => p.listings.map(l => String(l.id))));
  for (const [, id] of js.matchAll(/'(\d{8})\/[a-z0-9-]+'/g)) assert.ok(listed.has(id), `storefront listing ${id} is not in the verified snapshot`);
  assert.match(read('shop.html'), /<script src="\/js\/shop-analytics\.js/);
  assert.equal(ldOf(read('shop.html'))[0].mainEntity.itemListElement.length, catalog.products.length);
});

test('shop analytics never reports a storefront click as a cart, checkout or purchase', () => {
  const js = read('js/shop-analytics.js');
  const sent = [...js.matchAll(/send\('([a-z_]+)'/g)].map(m => m[1]);
  assert.deepEqual([...new Set(sent)].sort(), ['outbound_product_click', 'select_item', 'view_item', 'view_item_list']);
  assert.doesNotMatch(js, /googletagmanager|gtag\/js|G-[A-Z0-9]{8,}|AW-\d+/, 'must reuse the single tag from include.js');
});

test('Ad Grants import files are valid, paused, mission-only and free of merchandise', () => {
  const out = execFileSync('python3', [new URL('tools/build-ad-grants.py', root).pathname], { cwd: root.pathname }).toString();
  assert.match(out, /all paused/);
  const csv = read('marketing/google-ads/ad-grants-campaigns.csv');
  const rows = csv.trim().split('\n').slice(1);
  for (const row of rows.filter(r => /,Search,/.test(r))) assert.match(row, /,Search,Paused,/);
  assert.doesNotMatch(csv, /goodtree|\/shop|hoodie|snapback|t-shirt/i);
});

test('the AI and Scripture article draft is not deployed until it is approved', () => {
  // The draft lives in marketing/drafts/, which the Pages workflow excludes. Publishing it is a deliberate move.
  const html = read('marketing/drafts/ai-age-return-to-scripture.html');
  assert.match(html, /<meta name="robots" content="noindex"\/>/);
  assert.ok(!existsSync(new URL('articles/ai-age-return-to-scripture.html', root)), 'draft must not be in articles/');
  for (const f of ['sitemap.xml', 'articles.html', 'articles-all.html', 'data/articles.json', 'search-index.json']) {
    assert.ok(!read(f).includes('ai-age-return-to-scripture'), `${f} lists the draft`);
  }
  // Every footnote marker resolves to a source.
  for (const [, id] of html.matchAll(/href="#(fn\d+)"/g)) assert.match(html, new RegExp(`id="${id}"`));
});
