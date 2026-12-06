// GA4 e-commerce measurement for the Semitic Jew Shop (shop.html and /shop/*.html).
//
// Uses the single Google tag loaded by /js/include.js; it never loads a second tag.
// Events sent here describe what happens on semiticjew.org only:
//   view_item_list  a product grid is shown          select_item  a product card opens its detail page
//   view_item       a product detail page is viewed  outbound_product_click  a "Shop" link to the storefront
// Checkout and purchase happen on goodtree.semiticjew.org (Printify). A click out to the storefront is
// NOT a begin_checkout, add_to_cart or purchase, and is never reported as one. Those events can only come
// from the storefront's own Google Analytics integration (see marketing/README.md).
(() => {
  'use strict';

  const STORE_HOST = 'goodtree.semiticjew.org';
  const send = (name, params) => {
    if (typeof window.gtag !== 'function') return;
    window.gtag('event', name, Object.assign({ transport_type: 'beacon' }, params));
  };

  const priceOf = text => {
    const m = /\$([0-9]+(?:\.[0-9]{2})?)/.exec(text || '');
    return m ? Number(m[1]) : undefined;
  };
  const listingId = href => { const m = /\/product\/(\d+)/.exec(href || ''); return m ? m[1] : undefined; };

  // A product card or detail page describes itself with data-* attributes or its visible text.
  const itemFrom = (root, index) => {
    const cta = root.querySelector('a[href*="' + STORE_HOST + '"]');
    const name = root.dataset.itemName || (root.querySelector('.catalog-title, h1, h3') || {}).textContent || '';
    const color = root.dataset.itemVariant || (root.querySelector('.selected-color strong') || {}).textContent || undefined;
    const item = {
      item_id: root.dataset.itemId || listingId(cta && cta.href) || name.trim(),
      item_name: name.trim(),
      item_brand: root.dataset.itemBrand || (root.dataset.collection === 'tribe' ? 'Semitic Jew' : 'Good Tree'),
      item_category: root.dataset.itemCategory || undefined,
      item_list_name: root.dataset.collection === 'tribe' ? 'Tribe Gear' : undefined,
      item_variant: color && color.trim(),
      price: root.dataset.itemPrice ? Number(root.dataset.itemPrice) : priceOf((root.querySelector('.catalog-price, .spot-price, .pd-price') || {}).textContent)
    };
    if (typeof index === 'number') item.index = index;
    Object.keys(item).forEach(k => item[k] === undefined && delete item[k]);
    return item;
  };

  const listName = () => {
    const slug = new URLSearchParams(location.search).get('category');
    return slug ? 'Shop: ' + slug : 'Shop All';
  };

  // view_item_list: once per list as it scrolls into view (category grids render later, so observe).
  const seen = new WeakSet();
  const reportList = grid => {
    if (seen.has(grid) || grid.closest('[hidden]')) return;
    const cards = [...grid.querySelectorAll('.catalog-card')];
    if (!cards.length) return;
    seen.add(grid);
    const name = grid.id === 'category-grid' ? listName() : (grid.dataset.listName || 'Good Tree');
    send('view_item_list', { item_list_id: grid.id, item_list_name: name, currency: 'USD', items: cards.map((c, i) => itemFrom(c, i)) });
  };
  const watchLists = () => {
    const grids = document.querySelectorAll('.product-grid');
    if (!('IntersectionObserver' in window)) { grids.forEach(reportList); return; }
    const io = new IntersectionObserver(entries => entries.forEach(e => {
      if (e.isIntersecting) { reportList(e.target); if (seen.has(e.target)) io.unobserve(e.target); }
    }), { threshold: 0.2 });
    grids.forEach(g => io.observe(g));
    // Category grids are refilled in place; re-arm them when their cards change.
    grids.forEach(g => new MutationObserver(() => { seen.delete(g); io.observe(g); }).observe(g, { childList: true }));
  };

  // view_item on a product detail page.
  const detail = document.querySelector('[data-product-detail]');
  if (detail) {
    send('view_item', { currency: 'USD', value: Number(detail.dataset.itemPrice) || undefined, items: [itemFrom(detail)] });
  }

  document.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (!link) return;
    const url = new URL(link.href, location.href);
    const holder = link.closest('.catalog-card, .spot, [data-product-detail]');

    // select_item: a card's title opens the product's detail page.
    if (holder && holder.classList.contains('catalog-card') && url.origin === location.origin && url.pathname.startsWith('/shop/')) {
      const grid = holder.closest('.product-grid');
      send('select_item', { item_list_id: grid && grid.id, item_list_name: grid && grid.id === 'category-grid' ? listName() : 'Good Tree', items: [itemFrom(holder)] });
      return;
    }

    // outbound_product_click: leaving for the storefront. Not a checkout or a purchase.
    if (url.hostname === STORE_HOST) {
      const item = holder ? itemFrom(holder) : { item_id: listingId(url.href) || url.pathname };
      send('outbound_product_click', {
        link_url: url.href,
        link_domain: url.hostname,
        item_id: item.item_id,
        item_name: item.item_name,
        item_variant: item.item_variant,
        value: item.price,
        currency: 'USD',
        click_location: holder ? (holder.matches('[data-product-detail]') ? 'product_page' : holder.classList.contains('spot') ? 'showcase' : 'product_card') : (link.closest('[id]') || {}).id || 'page'
      });
    }
  }, true);

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watchLists);
  else watchLists();
})();
