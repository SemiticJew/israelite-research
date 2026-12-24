#!/usr/bin/env node
// Build the shop's product detail pages, their sitemap entries and the Google Merchant Center feed
// from data/shop-catalog.json (the verified storefront snapshot written by tools/refresh-shop-catalog.py).
//
//   node tools/build-shop-pages.mjs
//
// Writes shop/<slug>.html, marketing/merchant-center/google-merchant-feed.tsv and updates sitemap.xml.
// Prices, variants, stock and images come only from the snapshot; nothing here invents inventory,
// shipping, ratings or reviews.
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const SITE = 'https://semiticjew.org';
const data = JSON.parse(readFileSync(join(ROOT, 'data/shop-catalog.json'), 'utf8'));

// Shopper-facing copy. Every fact below is taken from the product's own storefront description.
// `photo` is the site's own product photograph (images/good-tree), used for sharing cards and thumbnails.
const COPY = {
  'good-tree-vintage-hoodie': {
    photo: '/images/good-tree/vintage-hoodie-black-folded.jpg',
    name: 'Good Tree Vintage Hoodie', brand: 'Good Tree', categoryLabel: 'Hoodies',
    title: 'Good Tree “Known by the Fruit” Vintage Hoodie',
    searchTitle: 'Vintage Christian Hoodie, Olive Branch, Known by the Fruit',
    meta: 'Mineral-washed 100% ring-spun cotton hoodie with the Good Tree olive-branch emblem and “Known by the Fruit,” inspired by Matthew 7:16–20. Four vintage colors, XS–3XL.',
    lede: 'The Good Tree olive-branch emblem and the words “Known by the Fruit” on a soft, mineral-washed hoodie. A quiet reminder that our actions reveal our character.',
    features: ['100% ring-spun cotton (8.3 oz/yd²) with a mineral-washed vintage finish', 'Regular fit with raglan sleeves', 'Adjustable hood with matching drawcord', 'Front kangaroo pocket; ribbed cuffs and waistband', 'Double-needle stitching; tear-away label'],
    care: 'Machine wash cold (max 30°C / 90°F). Do not bleach. Tumble dry low. Do not iron or dry clean.',
    verse: { ref: 'Matthew 7:16–20', href: '/newtestament/chapter.html?book=matthew&ch=7' },
    feedTitle: "Good Tree Vintage Hoodie, Unisex Mineral-Washed Cotton, Known by the Fruit", material: "Cotton",
    highlights: ["100% ring-spun cotton (8.3 oz/yd²)", "Mineral-washed finish for a vintage look", "Regular fit with raglan sleeves", "Adjustable hood with matching drawcord", "Front kangaroo pocket", "Ribbed cuffs and waistband"],
    feedCategory: 'Apparel & Accessories > Clothing > Activewear > Sweatshirts', gender: 'unisex', ageGroup: 'adult'
  },
  'good-tree-vintage-t-shirt': {
    photo: '/images/good-tree/vintage-t-shirt.webp',
    name: 'Good Tree Vintage T-Shirt', brand: 'Good Tree', categoryLabel: 'T-Shirts',
    title: 'Good Tree “Known by the Fruit” Vintage T-Shirt',
    searchTitle: 'Vintage Christian T-Shirt, Olive Branch, Known by the Fruit',
    meta: 'Vintage-washed unisex cotton T-shirt with the Good Tree olive-branch emblem and “Known by the Fruit,” inspired by Matthew 7:16–20. Five colors, XS–3XL.',
    lede: 'The signature Good Tree emblem and “Known by the Fruit” on a soft, vintage-washed tee. Character is shown by what we produce, not merely by what we say.',
    features: ['Soft cotton with a vintage-washed, worn-in finish', 'Classic unisex fit, crew neckline, short sleeves', '“Known by the Fruit” front graphic with the Good Tree olive-branch design', 'Five vintage-inspired colors'],
    care: 'Machine wash cold, inside out, with similar colors. Tumble dry low. Do not iron over the design. Do not dry clean.',
    verse: { ref: 'Matthew 7:16–20', href: '/newtestament/chapter.html?book=matthew&ch=7' },
    feedTitle: "Good Tree Vintage T-Shirt, Unisex Washed Cotton, Known by the Fruit", material: "Cotton",
    highlights: ["100% cotton with a vintage-washed finish", "Classic unisex fit", "Crew neckline and short sleeves", "Olive-branch and “Known by the Fruit” front graphic"],
    feedCategory: 'Apparel & Accessories > Clothing > Shirts & Tops', gender: 'unisex', ageGroup: 'adult'
  },
  'good-tree-crewneck-sweatshirt': {
    photo: '/images/good-tree/crewneck-sweatshirt.webp',
    name: 'Good Tree Crewneck Sweatshirt', brand: 'Good Tree', categoryLabel: 'Sweatshirts',
    title: 'Good Tree “Known by the Fruit” Crewneck Sweatshirt',
    searchTitle: 'Christian Crewneck Sweatshirt, Known by the Fruit',
    meta: 'Medium-heavy cotton-poly crewneck sweatshirt with the Good Tree botanical emblem and “Known by the Fruit,” inspired by Matthew 7:16–20. Five colors, S–5XL.',
    lede: 'A minimalist crewneck carrying the Good Tree botanical emblem and “Known by the Fruit.” A message of accountability and intentional living, made for everyday wear.',
    features: ['Medium-heavy 8 oz cotton-polyester blend', 'Classic unisex fit with crew neckline', 'Ribbed collar, cuffs and waistband', 'Double-needle stitching; tear-away label', 'Sizes S through 5XL'],
    care: 'Machine wash cold. Tumble dry low. Non-chlorine bleach only when necessary. Do not iron over the design. Do not dry clean.',
    verse: { ref: 'Matthew 7:16–20', href: '/newtestament/chapter.html?book=matthew&ch=7' },
    feedTitle: "Good Tree Crewneck Sweatshirt, Unisex Cotton Blend, Known by the Fruit", material: "Cotton/Polyester",
    highlights: ["Medium-heavy 8 oz cotton-polyester blend", "Classic unisex fit with crew neckline", "Ribbed collar and cuffs and waistband", "Double-needle stitching", "Tear-away label"],
    feedCategory: 'Apparel & Accessories > Clothing > Activewear > Sweatshirts', gender: 'unisex', ageGroup: 'adult'
  },
  'good-tree-embroidered-snapback': {
    photo: '/images/good-tree/embroidered-snapback.webp',
    name: 'Good Tree Embroidered Snapback', brand: 'Good Tree', categoryLabel: 'Hats',
    title: 'Good Tree Signature Embroidered Two-Tone Snapback',
    searchTitle: 'Embroidered Olive Branch Hat, Two-Tone Cotton Snapback',
    meta: 'Two-tone 100% cotton snapback with the Good Tree olive-branch emblem embroidered on the front. Unstructured five-panel, one size, three colorways.',
    lede: 'The Good Tree olive-branch emblem, embroidered on a two-tone cotton cap with a contrasting crown and brim.',
    features: ['Embroidered Good Tree olive-branch emblem', '100% cotton, unstructured five-panel, mid-profile', 'Two-tone crown and brim; flat peak', 'Adjustable plastic snapback, one size fits most', 'Tonal embroidered eyelets'],
    care: 'Spot clean with a damp cloth and mild detergent. Air dry. Do not bleach, machine wash or tumble dry.',
    verse: { ref: 'Matthew 7:16–20', href: '/newtestament/chapter.html?book=matthew&ch=7' },
    feedTitle: "Good Tree Snapback Cap, Embroidered Olive Branch, Two-Tone Cotton", material: "Cotton",
    highlights: ["Embroidered olive-branch emblem", "100% cotton", "Unstructured five-panel mid-profile shape", "Flat peak", "Adjustable plastic snapback", "One size fits most"],
    feedCategory: 'Apparel & Accessories > Clothing Accessories > Hats', gender: 'unisex', ageGroup: 'adult'
  },
  'tribe-12-embroidered-snapback': {
    photo: '/images/good-tree/tribe-12-snapback.jpg',
    name: 'TRIBE. | 12. Embroidered Snapback', brand: 'Semitic Jew', categoryLabel: 'Hats',
    title: 'TRIBE. | 12. Embroidered Two-Tone Snapback, Tribal Collection',
    searchTitle: 'TRIBE. Hat, Embroidered Twelve Tribes of Israel Snapback',
    meta: 'Structured snapback from the Heaven’s Tribe collection, inspired by the twelve tribes of Israel: TRIBE. embroidered on the front, 12. on the side. Four colorways.',
    lede: 'Inspired by the twelve tribes of Israel. TRIBE. in bold collegiate lettering on the front, with a subtle 12. on the side, in coordinated embroidery colors.',
    features: ['Embroidered TRIBE. front and coordinating 12. side design', '65% polyester / 35% cotton', 'Structured five-panel, mid-profile, buckram-supported seamless front', 'Premium plastic snap closure', 'Matching undervisor and cotton twill sweatband; six sewn eyelets'],
    care: null,
    verse: { ref: 'Genesis 49', href: '/tanakh/chapter.html?book=genesis&ch=49' },
    feedTitle: "TRIBE. 12. Embroidered Snapback Cap, Five-Panel, Tribal Collection", material: "Polyester/Cotton",
    highlights: ["Embroidered TRIBE. front and 12. side", "65% polyester and 35% cotton", "Structured five-panel mid-profile shape", "Adjustable plastic snap closure", "Cotton twill sweatband"],
    feedCategory: 'Apparel & Accessories > Clothing Accessories > Hats', gender: 'unisex', ageGroup: 'adult'
  },
  '12-tribe-embroidered-snapback': {
    photo: '/images/good-tree/12-tribe-snapback.jpg',
    name: '12. | TRIBE. Embroidered Snapback', brand: 'Semitic Jew', categoryLabel: 'Hats',
    title: '12. | TRIBE. Embroidered Two-Tone Snapback, Tribal Collection',
    searchTitle: '12. Hat, Embroidered Twelve Tribes of Israel Snapback',
    meta: 'Structured snapback from the Heaven’s Tribe collection, inspired by the twelve tribes of Israel: 12. embroidered on the front, TRIBE. on the sides. Four colorways.',
    lede: 'Inspired by the twelve tribes of Israel. A bold 12. on the front, 1 and 2 split across the back seam, and TRIBE. on the sides in coordinated colors.',
    features: ['Embroidered 12. front design with TRIBE. on the sides', '65% polyester / 35% cotton', 'Structured five-panel, mid-profile, buckram-supported seamless front', 'Premium plastic snap closure', 'Matching undervisor and cotton twill sweatband; six sewn eyelets'],
    care: null,
    verse: { ref: 'Genesis 49', href: '/tanakh/chapter.html?book=genesis&ch=49' },
    feedTitle: "12. TRIBE. Embroidered Snapback Cap, Five-Panel, Tribal Collection", material: "Polyester/Cotton",
    highlights: ["Embroidered 12. front with TRIBE. on the sides", "65% polyester and 35% cotton", "Structured five-panel mid-profile shape", "Adjustable plastic snap closure", "Cotton twill sweatband"],
    feedCategory: 'Apparel & Accessories > Clothing Accessories > Hats', gender: 'unisex', ageGroup: 'adult'
  }
};

const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const money = n => '$' + n.toFixed(2);
const SIZE_ORDER = ['XS', 'S', 'M', 'L', 'XL', '2XL', '3XL', '4XL', '5XL', 'One size'];
const COLLECTION = { 'good-tree': { label: 'Good Tree', href: '/shop.html#good-tree' }, tribe: { label: 'Heaven’s Tribe · Tribe Gear', href: '/shop.html#tribe-gear' } };

// Group a product's variants by color: one swatch per color, each with its storefront listing.
function colorsOf(product) {
  const byColor = new Map();
  for (const listing of product.listings) {
    for (const v of listing.variants) {
      if (!byColor.has(v.color)) byColor.set(v.color, { color: v.color, url: listing.url, image: v.image, variants: [] });
      const c = byColor.get(v.color);
      if (!c.image && v.image) c.image = v.image;
      c.variants.push(v);
    }
  }
  for (const c of byColor.values()) {
    c.variants.sort((a, b) => SIZE_ORDER.indexOf(a.size) - SIZE_ORDER.indexOf(b.size));
    c.low = Math.min(...c.variants.map(v => v.price));
    c.high = Math.max(...c.variants.map(v => v.price));
  }
  return [...byColor.values()];
}
const range = (lo, hi) => lo === hi ? money(lo) : `${money(lo)} – ${money(hi)}`;

// "XS–XL $49.99 · 2XL $54.99", or '' when every size costs the same or colors differ in price.
function priceBySize(colors, sizes) {
  const priced = sizes.map(size => [size, [...new Set(colors.flatMap(c => c.variants.filter(v => v.size === size).map(v => v.price)))]]);
  if (priced.some(([, p]) => p.length !== 1)) return '';
  const groups = [];
  for (const [size, [price]] of priced) {
    const last = groups.at(-1);
    if (last && last.price === price) last.to = size; else groups.push({ from: size, to: size, price });
  }
  return groups.length < 2 ? '' : groups.map(g => `${g.from === g.to ? g.from : g.from + '–' + g.to} ${money(g.price)}`).join(' · ');
}

function jsonLd(product, copy, colors, pageUrl) {
  const sizes = new Set(colors.flatMap(c => c.variants.map(v => v.size)));
  const group = {
    '@context': 'https://schema.org',
    '@type': 'ProductGroup',
    name: copy.title,
    description: copy.meta,
    url: pageUrl,
    brand: { '@type': 'Brand', name: copy.brand },
    productGroupID: product.slug,
    image: [SITE + copy.photo, ...colors.map(c => c.image).filter(Boolean).slice(0, 5)],
    variesBy: sizes.size > 1 ? ['https://schema.org/color', 'https://schema.org/size'] : ['https://schema.org/color'],
    hasVariant: colors.flatMap(c => c.variants.map(v => ({
      '@type': 'Product',
      sku: v.sku,
      name: `${copy.name}, ${c.color}${sizes.size > 1 ? ' / ' + v.size : ''}`,
      color: c.color,
      ...(sizes.size > 1 ? { size: v.size } : {}),
      image: v.image || c.image,
      offers: {
        '@type': 'Offer',
        url: c.url,
        priceCurrency: 'USD',
        price: v.price.toFixed(2),
        availability: v.inStock ? 'https://schema.org/InStock' : 'https://schema.org/OutOfStock',
        itemCondition: 'https://schema.org/NewCondition'
      }
    })))
  };
  const crumbs = {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      ['Home', SITE + '/'], ['Shop', SITE + '/shop.html'],
      [copy.categoryLabel, `${SITE}/shop.html?category=${product.category}`], [copy.name, pageUrl]
    ].map(([name, item], i) => ({ '@type': 'ListItem', position: i + 1, name, item }))
  };
  const safe = o => JSON.stringify(o, null, 1).replace(/</g, '\\u003c');
  return `<script type="application/ld+json">${safe(group)}</script>\n  <script type="application/ld+json" id="breadcrumb-schema-jsonld">${safe(crumbs)}</script>`;
}

function page(product, all) {
  const copy = COPY[product.slug];
  if (!copy) throw new Error('No copy for ' + product.slug);
  const colors = colorsOf(product);
  const first = colors.find(c => c.variants.some(v => v.inStock)) || colors[0];
  const pageUrl = `${SITE}/shop/${product.slug}.html`;
  const unavailable = colors.flatMap(c => c.variants.filter(v => !v.inStock).map(v => `${c.color}${v.size && v.size !== 'One size' ? ' · ' + v.size : ''}`));
  const sizes = [...new Set(colors.flatMap(c => c.variants.map(v => v.size)))].sort((a, b) => SIZE_ORDER.indexOf(a) - SIZE_ORDER.indexOf(b));
  const bySize = priceBySize(colors, sizes);
  const related = all.filter(p => p.slug !== product.slug)
    .sort((a, b) => (b.category === product.category) - (a.category === product.category) || (b.collection === product.collection) - (a.collection === product.collection))
    .slice(0, 3);
  const col = COLLECTION[product.collection];
  const swatches = colors.map(c => `<li><button type="button" class="pd-swatch" aria-pressed="${c === first}" data-color="${esc(c.color)}" data-image="${esc(c.image)}" data-url="${esc(c.url)}" data-price="${esc(range(c.low, c.high))}" data-low="${c.low.toFixed(2)}">${esc(c.color)}</button></li>`).join('');

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${esc(copy.searchTitle)} | Semitic Jew Shop</title>
  <meta name="description" content="${esc(copy.meta)}">
  <link rel="canonical" href="${pageUrl}">
  <meta property="og:type" content="product">
  <meta property="og:site_name" content="Semitic Jew">
  <meta property="og:title" content="${esc(copy.title)}">
  <meta property="og:description" content="${esc(copy.meta)}">
  <meta property="og:url" content="${pageUrl}">
  <meta property="og:image" content="${SITE}${esc(copy.photo)}">
  <meta property="og:image:alt" content="${esc(copy.name)}">
  <meta property="product:price:amount" content="${product.lowPrice.toFixed(2)}">
  <meta property="product:price:currency" content="USD">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:site" content="@semitic_jew">
  <meta name="twitter:title" content="${esc(copy.title)}">
  <meta name="twitter:description" content="${esc(copy.meta)}">
  <meta name="twitter:image" content="${SITE}${esc(copy.photo)}">
  <meta name="theme-color" content="#243b2a">
  <link rel="icon" href="/favicon.ico?v=sj3">
  <link rel="icon" type="image/svg+xml" href="/favicon.svg?v=sj3">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="preconnect" href="https://d123s6f1z9g2wk.cloudfront.net" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&amp;family=Inter:wght@400;500;600&amp;display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/styles.css">
  <link rel="stylesheet" href="/css/good-tree.css?v=20261122">
  <link rel="stylesheet" href="/css/shop-nav.css?v=20261122">
  <link rel="stylesheet" href="/css/shop-product.css?v=20261206">
  ${jsonLd(product, copy, colors, pageUrl)}
</head>
<body class="shop-page">
  <!-- Generated by tools/build-shop-pages.mjs from data/shop-catalog.json (verified ${esc(data.verified)}). Edit the generator, not this file. -->
  <a class="shop-skip" href="#shop-main">Skip to product</a>
  <div id="site-header"></div>
  <main id="shop-main" class="shop">
    <nav class="shop-bar" aria-label="Shop navigation">
      <a class="shop-wordmark" href="/shop.html">SEMITIC JEW <span>SHOP</span></a>
      <div class="shop-nav-links"><a href="/shop.html#good-tree">Good Tree</a><a href="/collections.html">Collections</a><a href="/newsletter.html">Newsletter</a></div>
    </nav>
    <nav class="category-nav" aria-label="Shop by category">
      <ul>
        <li><a href="/shop.html">Shop All</a></li>
        ${[['hats', 'Hats'], ['hoodies', 'Hoodies'], ['t-shirts', 'T-Shirts'], ['sweatshirts', 'Sweatshirts']].map(([s, l]) => `<li><a href="/shop.html?category=${s}"${s === product.category ? ' aria-current="true"' : ''}>${l}</a></li>`).join('\n        ')}
        <li class="category-nav-split"><a href="/collections.html">All Collections</a></li>
      </ul>
    </nav>
    <nav class="breadcrumbs pd-crumbs" aria-label="Breadcrumb"><a href="/index.html">Home</a><span class="sep" aria-hidden="true">›</span><a href="/shop.html">Shop</a><span class="sep" aria-hidden="true">›</span><a href="/shop.html?category=${product.category}">${esc(copy.categoryLabel)}</a><span class="sep" aria-hidden="true">›</span><span class="current" aria-current="page">${esc(copy.name)}</span></nav>

    <article class="pd" data-product-detail data-item-id="${esc(first.url.match(/\/product\/(\d+)/)[1])}" data-item-name="${esc(copy.name)}" data-item-brand="${esc(copy.brand)}" data-item-category="${esc(copy.categoryLabel)}" data-item-variant="${esc(first.color)}" data-item-price="${first.low.toFixed(2)}" data-collection="${product.collection}">
      <figure class="pd-media">
        <img id="pd-image" src="${esc(first.image)}" alt="${esc(copy.name)} in ${esc(first.color)}" width="1024" height="1024" fetchpriority="high" decoding="async">
      </figure>
      <div class="pd-copy">
        <p class="shop-eyebrow"><a href="${col.href}">${esc(col.label.toUpperCase())}</a></p>
        <h1>${esc(copy.title)}</h1>
        <p class="pd-price" id="pd-price" aria-live="polite">${esc(range(first.low, first.high))}</p>
        <p class="pd-lede">${esc(copy.lede)}</p>
        <fieldset class="pd-colors">
          <legend>Color: <strong id="pd-color">${esc(first.color)}</strong></legend>
          <ul class="pd-swatches" role="list">${swatches}</ul>
        </fieldset>
        <p class="pd-sizes"><span>Sizes</span> ${esc(sizes.join(' · '))}</p>
        ${bySize ? `<p class="pd-sizes"><span>Price by size</span> ${esc(bySize)}</p>` : ''}
        ${unavailable.length ? `<p class="pd-note">Currently unavailable: ${esc(unavailable.join(', '))}.</p>` : ''}
        <a class="catalog-cta pd-cta" id="pd-cta" href="${esc(first.url)}" target="_blank" rel="noopener">Choose size &amp; buy on our storefront <span aria-hidden="true">↗</span></a>
        <ul class="pd-trust">
          <li>Secure checkout on <strong>goodtree.semiticjew.org</strong>, our storefront powered by Printify.</li>
          <li>Made to order. Shipping options and cost are shown at checkout after you enter your address.</li>
          <li>Damaged, defective or wrong item? Free replacement or refund if reported within 30 days of delivery. <a href="/shop-returns.html">Returns &amp; refunds</a>.</li>
          <li>Sold by Semitic Jew Inc., a 501(c)(3) nonprofit. Proceeds fund our mission of free Scripture research and education.</li>
          <li>Questions about an order? <a href="/contact.html">Contact us</a>.</li>
        </ul>
      </div>
    </article>

    <section class="pd-details" aria-labelledby="pd-details-title">
      <div>
        <h2 id="pd-details-title">Details</h2>
        <ul>${copy.features.map(f => `<li>${esc(f)}</li>`).join('')}</ul>
        ${copy.care ? `<h3>Care</h3><p>${esc(copy.care)}</p>` : ''}
      </div>
      <aside class="pd-verse">
        <p class="shop-eyebrow">THE MEANING</p>
        ${product.collection === 'tribe'
          ? `<p>The Tribal Collection draws on the twelve tribes of Israel. Read Jacob’s blessing of his twelve sons in <a href="${esc(copy.verse.href)}">${esc(copy.verse.ref)}</a>.</p>`
          : `<p>“A good tree is known by its fruit.” Good Tree is inspired by <a href="${esc(copy.verse.href)}">${esc(copy.verse.ref)}</a> and <a href="/newtestament/chapter.html?book=matthew&amp;ch=12">Matthew 12:33</a>.</p>`}
        <p><a href="/articles.html">Read our biblical research articles →</a></p>
      </aside>
    </section>

    <section class="product-section pd-related" aria-labelledby="pd-related-title">
      <header class="section-heading"><div><p class="shop-eyebrow">YOU MAY ALSO LIKE</p><h2 id="pd-related-title">More from the shop</h2></div></header>
      <ul class="pd-related-grid" role="list">
        ${related.map(r => { const rcopy = COPY[r.slug]; return `<li><a href="/shop/${r.slug}.html"><img src="${esc(rcopy.photo)}" alt="${esc(rcopy.name)}" width="600" height="600" loading="lazy" decoding="async"><span class="pd-r-name">${esc(rcopy.name)}</span><span class="pd-r-price">From ${money(r.lowPrice)}</span></a></li>`; }).join('\n        ')}
      </ul>
    </section>

    <footer class="shop-footer"><span>SEMITIC JEW SHOP</span><a href="#shop-main">Back to top ↑</a><a href="/shop.html">SHOP ALL →</a></footer>
  </main>
  <div id="site-footer"></div>
  <script src="/js/include.js"></script>
  <script src="/js/shop-product.js?v=20261206"></script>
  <script src="/js/shop-analytics.js?v=20261206"></script>
</body>
</html>
`;
}

// Storefront photos left out of the feed: outfit scenes with other brands' shoes and printed labels, and an
// Indigo Blue folded shot whose artwork differs from the printed design.
const NOT_IN_FEED = ['1f1e315b-5c7c-617a', '1f1e315b-5b41-69ea', '1f1e315b-5dc7-6f48', '1f1e49cb-80cf-629c'];
// Prefer our copy when tools/label-ai-photos.py had to restore the AI-generated tag Google requires.
function feedPhoto(url) {
  const id = /(1f1e[0-9a-f-]+)\.png/.exec(url || '');
  const local = id && `images/good-tree/labeled/${id[1]}.jpg`;
  return local && existsSync(join(ROOT, local)) ? `${SITE}/${local}` : url;
}
// The storefront's own description, features first; the list of other colors is dropped from each variant.
function feedDescription(text) {
  const t = text.replace(/Available Colors\. .*?(?=Care Instructions\.)/, '');
  const i = t.search(/Product (Features|Details)\. /);
  const j = t.indexOf('Care Instructions.');
  if (i < 0) return t;
  const end = j < 0 ? t.length : j;
  return `${t.slice(i, end).replace(/^Product (Features|Details)\. /, '')} ${t.slice(0, i)} ${j < 0 ? '' : t.slice(j).replace('Care Instructions.', 'Care:')}`.replace(/\s+/g, ' ').trim();
}

// Google Merchant Center feed (tab-separated). One row per purchasable variant.
function feed(products) {
  // Shipping: the storefront's own one-item checkout estimate (see shipping-observed.json); blank when not observed.
  const ship = JSON.parse(readFileSync(join(ROOT, 'marketing/merchant-center/shipping-observed.json'), 'utf8'));
  const cols = ['id', 'item_group_id', 'title', 'description', 'link', 'image_link', 'additional_image_link', 'availability', 'price', 'condition', 'brand', 'google_product_category', 'product_type', 'color', 'size', 'material', 'product_highlight', 'gender', 'age_group', 'identifier_exists', 'shipping'];
  const clean = s => String(s ?? '').replace(/[\t\r\n]+/g, ' ').trim();
  const rows = [cols.join('\t')];
  for (const p of products) {
    const copy = COPY[p.slug];
    const photosOf = c => p.listings.find(l => l.url === c.url).photos[c.color] || [];
    for (const c of colorsOf(p)) for (const v of c.variants) {
      const main = v.image || c.image;
      const more = photosOf(c).filter(u => u !== main && !NOT_IN_FEED.some(id => u.includes(id)));
      rows.push([
        v.sku, p.slug,
        `${copy.feedTitle} – ${c.color}${v.size && v.size !== 'One size' ? ' – ' + v.size : ''}`.slice(0, 150),
        feedDescription(p.listings.find(l => l.url === c.url).descriptionText).slice(0, 5000),
        c.url, feedPhoto(main), more.map(feedPhoto).join(','), v.inStock ? 'in_stock' : 'out_of_stock', `${v.price.toFixed(2)} USD`, 'new',
        copy.brand, copy.feedCategory, `Shop > ${copy.categoryLabel}`, c.color, v.size, copy.material, copy.highlights.join(','), copy.gender, copy.ageGroup, 'no',
        ship.firstItem[p.slug] == null ? '' : `${ship.country}:::${ship.firstItem[p.slug].toFixed(2)} ${ship.currency}`
      ].map(clean).join('\t'));
    }
  }
  return rows.join('\n') + '\n';
}

function sitemap(products) {
  const path = join(ROOT, 'sitemap.xml');
  let xml = readFileSync(path, 'utf8').replace(/\n?\s*<url><loc>https:\/\/semiticjew\.org\/shop\/[^<]+<\/loc>.*?<\/url>/g, '');
  const entries = products.map(p => `  <url><loc>${SITE}/shop/${p.slug}.html</loc><lastmod>${data.verified}</lastmod><priority>0.7</priority></url>`).join('\n');
  const anchor = /(\s*<url><loc>https:\/\/semiticjew\.org\/shop\.html<\/loc>.*?<\/url>)/;
  if (!anchor.test(xml)) throw new Error('sitemap.xml has no shop.html entry to anchor product pages');
  writeFileSync(path, xml.replace(anchor, `$1\n${entries}`));
}

mkdirSync(join(ROOT, 'shop'), { recursive: true });
for (const p of data.products) writeFileSync(join(ROOT, 'shop', p.slug + '.html'), page(p, data.products));
mkdirSync(join(ROOT, 'marketing/merchant-center'), { recursive: true });
writeFileSync(join(ROOT, 'marketing/merchant-center/google-merchant-feed.tsv'), feed(data.products));
// Public feed Merchant Center fetches daily: only rows with verified shipping.
{
  const lines = feed(data.products).split('\n');
  const col = lines[0].split('\t').indexOf('shipping');
  const kept = lines.filter((l, i) => i === 0 || (l && l.split('\t')[col]));
  mkdirSync(join(ROOT, 'feeds'), { recursive: true });
  writeFileSync(join(ROOT, 'feeds/google-merchant.tsv'), kept.join('\n') + '\n');
}
sitemap(data.products);
console.log(`Built ${data.products.length} product pages, ${feed(data.products).trim().split('\n').length - 1} feed rows, sitemap updated.`);
