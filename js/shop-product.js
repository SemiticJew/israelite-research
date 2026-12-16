// Product detail pages (/shop/*.html): color swatches swap the photo, price and storefront link.
// Without JavaScript the page still shows the first color and a working purchase link.
(() => {
  'use strict';
  const root = document.querySelector('[data-product-detail]');
  if (!root) return;
  const img = document.getElementById('pd-image');
  const price = document.getElementById('pd-price');
  const label = document.getElementById('pd-color');
  const cta = document.getElementById('pd-cta');
  const name = root.dataset.itemName;
  const buttons = [...root.querySelectorAll('.pd-swatch')];

  const select = button => {
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    const { color, image, url, price: range, low } = button.dataset;
    if (image) { img.src = image; img.alt = `${name} in ${color}`; }
    price.textContent = range;
    label.textContent = color;
    cta.href = url;
    cta.setAttribute('aria-label', `Choose size and buy ${name} in ${color} on our storefront`);
    root.dataset.itemVariant = color;
    root.dataset.itemPrice = low;
    // Listing ids differ per colorway for Tribe Gear; keep analytics pointed at the real listing.
    const id = /\/product\/(\d+)/.exec(url);
    if (id) root.dataset.itemId = id[1];
  };

  buttons.forEach(button => {
    button.addEventListener('click', () => select(button));
    const warm = () => { const i = new Image(); i.src = button.dataset.image; };
    button.addEventListener('pointerenter', warm, { once: true });
    button.addEventListener('focus', warm, { once: true });
  });
  const current = buttons.find(b => b.getAttribute('aria-pressed') === 'true');
  if (current) cta.setAttribute('aria-label', `Choose size and buy ${name} in ${current.dataset.color} on our storefront`);
})();
