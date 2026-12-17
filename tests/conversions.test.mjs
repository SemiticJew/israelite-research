// Google Ads / GA4 conversions count completed actions only, once each.
// Run: node --test tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const root = new URL('../', import.meta.url);
const read = f => readFileSync(new URL(f, root), 'utf8');
const include = read('js/include.js');

// The newsletter block, cut out of include.js so it can run alone.
const start = include.indexOf('// Zeffy newsletter registrations.');
const end = include.indexOf('// Genesis 1 study guide call-to-action');
const block = include.slice(start, end);

function run({ page, search = '', store = {}, embed = false, now = 1_800_000_000_000 }) {
  const events = [];
  const ls = { getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; } };
  const ctx = {
    Date: { now: () => now }, Number, String, URLSearchParams,
    localStorage: ls, location: { search },
    document: {
      readyState: 'complete',
      body: { getAttribute: n => (n === 'data-zeffy-conversion' ? page : null) },
      querySelector: () => (embed ? {} : null),
    },
  };
  ctx.window = { gtag: (...a) => events.push(a), addEventListener() {} };
  vm.runInNewContext(block, ctx);
  return { events, store };
}

test('newsletter block is present and uses the existing Ads newsletter action', () => {
  assert.ok(start > 0 && end > start);
  assert.match(block, /AW-18308821309\/tMPXCKSp6sYdEL3iqZpE/);
});

test('newsletter conversion counts once after a real embed visit and Zeffy redirect', () => {
  const now = 1_800_000_000_000;
  const store = { 'sj-zeffy-newsletter-intent': String(now - 60_000) };
  const first = run({ page: 'newsletter', search: '?confirmed=1', store, now });
  assert.equal(first.events.filter(e => e[1] === 'conversion').length, 1);
  assert.equal(first.events.filter(e => e[1] === 'sign_up').length, 1);
  // Reload, or a second subscription within 30 days: no second count.
  store['sj-zeffy-newsletter-intent'] = String(now);
  const again = run({ page: 'newsletter', search: '?confirmed=1', store, now: now + 1000 });
  assert.equal(again.events.length, 0);
});

test('newsletter conversion does not count without the redirect flag, without intent, or when intent is stale', () => {
  const now = 1_800_000_000_000;
  assert.equal(run({ page: 'newsletter', search: '', store: { 'sj-zeffy-newsletter-intent': String(now) }, now }).events.length, 0);
  assert.equal(run({ page: 'newsletter', search: '?confirmed=1', store: {}, now }).events.length, 0);
  assert.equal(run({ page: 'newsletter', search: '?confirmed=1', store: { 'sj-zeffy-newsletter-intent': String(now - 4 * 3600e3) }, now }).events.length, 0);
});

test('newsletter block never fires on other pages, including the donation thank-you page', () => {
  const now = 1_800_000_000_000;
  for (const page of [null, 'donation']) {
    const r = run({ page, search: '?confirmed=1', store: { 'sj-zeffy-newsletter-intent': String(now) }, now });
    assert.equal(r.events.length, 0);
  }
});

test('a page showing the newsletter embed records intent but counts nothing', () => {
  const r = run({ page: null, embed: true, store: {} });
  assert.ok(r.store['sj-zeffy-newsletter-intent']);
  assert.equal(r.events.length, 0);
});

test('donation counts only on the confirmed thank-you page; purchase only after server verification with a transaction id', () => {
  assert.match(include, /data-zeffy-conversion"\) !== "donation"\) return;/);
  assert.match(include, /get\("confirmed"\) !== "1"\) return;/);
  const order = read('js/study-guides-order.js');
  assert.match(order, /transaction_id: sessionId/);
  assert.match(order, /sj_purchase_/);
  // No Google Ads purchase tag on the site: the purchase is imported from GA4 only.
  assert.doesNotMatch(order, /send_to/);
});

test('confirmation pages stay out of search results', () => {
  for (const f of ['newsletter-confirmed.html', 'donation-thank-you.html']) assert.match(read(f), /noindex, nofollow/);
});
