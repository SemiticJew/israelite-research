# Semitic Jew — Shop growth, analytics and Ad Grants

Working files for the e-commerce growth initiative (December 2026). This folder is **not deployed**:
`.github/workflows/pages.yml` excludes `/marketing/`, so nothing here is public.

| File | What it is |
| --- | --- |
| `merchant-center/google-merchant-feed.tsv` | Google Merchant Center product feed: 108 variants, generated from live storefront data |
| `google-ads/ad-grants-campaigns.csv` | Google Ads Editor import: 5 search campaigns, 15 ad groups, 30 responsive search ads, all **Paused** |
| `google-ads/ad-grants-sitelinks.csv` | 6 sitelinks per campaign (Ad Grants requires at least 2) |

Generators (in `tools/`, also not deployed):

```bash
python3 -I tools/refresh-shop-catalog.py          # re-read prices, variants, stock and images from goodtree.semiticjew.org
python3 -I tools/refresh-shop-catalog.py --check  # fail if the snapshot no longer matches the live store
node tools/build-shop-pages.mjs                   # rebuild shop/*.html, the Merchant feed and sitemap entries
python3 -I tools/build-ad-grants.py               # validate and rebuild the Ads Editor files
```

**Whenever a price, color or product changes in Printify:** run the first and third commands, then commit.
The tests (`npm test`) fail if the product pages drift from `data/shop-catalog.json`, if a shop card shows
the wrong "From" price, or if the analytics ever report a cart, checkout or purchase from this site.

---

## 1. Conversion tracking

### What this site measures (implemented, `js/shop-analytics.js`)

It reuses the one Google tag already loaded by `js/include.js` (GA4 `G-32TJCG51NH` + Ads `AW-18308821309`). No new tags.

| Event | When | Notes |
| --- | --- | --- |
| `view_item_list` | A product grid scrolls into view on `shop.html` | One per list; category grids report again when refilled |
| `select_item` | A product card's title opens its detail page | |
| `view_item` | A product page (`/shop/*.html`) loads | Value is the selected color's lowest price |
| `outbound_product_click` | Any "Shop" link to `goodtree.semiticjew.org` | Custom event. **Not** a checkout, cart or purchase |

**Not implemented, deliberately:**

- `add_to_cart`, `begin_checkout`, `purchase`. The cart and checkout live on the Printify storefront. This site can't see them, and a click out is not a purchase.
- `newsletter_signup`. The newsletter form is a Zeffy iframe on another domain, so the site can't see a submission. Firing on a click would be fabricated.

### Where checkout and purchase data must come from: the storefront

The storefront's own settings currently show `googleAnalyticsId: null` and `facebookPixelId: null`
(read from its page data on 2026-12-06). **No sales are being measured anywhere.**

1. In Printify: Pop-Up Store → **Marketing settings** → paste **`G-32TJCG51NH`** as the Google Analytics ID ([Printify help](https://help.printify.com/hc/en-us/articles/14813624741393-How-can-I-set-up-marketing-tools-for-my-Pop-Up-Store)). Add a Meta Pixel ID there too if you run Meta ads. (Printify suggests a separate web stream for the store URL; using the same ID as semiticjew.org is what keeps one visitor journey across both.)
2. In GA4 (Admin → Data streams → Web → Configure tag settings → **List unwanted referrals**): add `goodtree.semiticjew.org`, plus the payment domains that checkout redirects through (check *Reports → Acquisition → Traffic acquisition* after a test order; typical ones are `checkout.stripe.com` and `paypal.com`).
3. **Cross-domain:** `semiticjew.org` and `goodtree.semiticjew.org` share the registrable domain `semiticjew.org`. GA4's automatic cookie domain covers both, so **no linker setup is needed** once both use `G-32TJCG51NH`. Don't add UTM tags to links between the two; that would split sessions.
4. Place one real test order. In GA4 *DebugView* / *Realtime*, confirm which e-commerce events the storefront sends (`begin_checkout`, `purchase`, etc.). **Only after you see a real `purchase` arrive**, mark it as a key event.
5. Google Ads: import the GA4 `purchase` key event as a conversion **only in a regular (paid) Google Ads account** if you run commercial ads. Don't use it in the Ad Grants account unless merchandise is confirmed eligible (see section 4).

### ⚠️ Existing Ads conversion: donate button clicks

`js/include.js` reports the Ads conversion `AW-18308821309/ncTeCOnh4eIcEL3iqZpE` when someone **clicks** a link
marked `data-google-ads-conversion="donate"`. That counts the intent to donate, not a completed donation.
Ad Grants requires "valid conversion tracking", and Maximize-conversions bidding will optimize toward whatever is counted.
**Decide before enabling any campaign:**

- Change that conversion action in Google Ads to **Secondary**, or set its category to "Other" so it no longer counts as a primary conversion. Then
- add a completed action as primary: a donation confirmation from Zeffy (if Zeffy supports a thank-you redirect or GA integration on your account), or a newsletter confirmation page.

I haven't changed this code, because changing what counts as a conversion changes live Ads reporting.

---

## 2. UTM conventions

Lowercase, hyphens, no spaces. Tag only links **into** semiticjew.org or goodtree.semiticjew.org from outside, never internal links.

| Channel | `utm_source` | `utm_medium` |
| --- | --- | --- |
| Facebook (organic post / profile) | `facebook` | `social` |
| Facebook (paid) | `facebook` | `paid-social` |
| Instagram (post / story / bio) | `instagram` | `social` |
| TikTok | `tiktok` | `social` |
| X | `x` | `social` |
| YouTube (description / pinned comment) | `youtube` | `video` |
| Newsletter | `newsletter` | `email` |
| Google Ad Grants | `google` | `cpc` (already in the campaign file) |
| Google paid (non-grant) | `google` | `paid-search` |

- `utm_campaign`: `YYYY-MM-topic`, for example `2026-12-good-tree-hoodie`, `2026-12-christmas-book`, `2026-12-ai-scripture-article`.
- `utm_content`: the creative or placement, for example `reel-olive-hoodie`, `story-1`, `bio-link`, `header-button`.

Example:
`https://semiticjew.org/shop/good-tree-vintage-hoodie.html?utm_source=instagram&utm_medium=social&utm_campaign=2026-12-good-tree-hoodie&utm_content=reel-olive-hoodie`

Link social traffic to the **product pages on semiticjew.org** (`/shop/...`), not straight to Printify. The product page
records `view_item` and the outbound click, keeps the visitor on your domain, and still gets them to checkout in one click.

---

## 3. Google Merchant Center (free listings): readiness

| Requirement | Status |
| --- | --- |
| Product data feed with price, availability, images, color, size, age group, gender | ✅ `merchant-center/google-merchant-feed.tsv` |
| Landing pages that load and match feed price and stock | ✅ Feed links are the live storefront listings (verified 200) |
| Website claimed and verified | ⏳ Claim **semiticjew.org** as a Domain property in Search Console (DNS TXT). That covers `goodtree.` |
| **Return / refund policy published** | ❌ Every product page promises a "30 day return policy … in accordance with the Terms and Conditions and Returns Policy", but no Returns Policy page exists and the Terms page has **no** return or refund section. You must write and approve the policy text (Printify's defect/misprint terms are a reference), then publish it and enter it in Merchant Center → Settings → Return policies |
| Shipping settings | ⏳ Configure in Merchant Center from Printify's shipping rates (not invented here) |
| Contact information on the store | ❌ No contact page; the Terms refer to a "Contact Information" section that doesn't exist, and name the seller only as "Company" |
| Seller identity | ❌ **Who is the seller of record: Semitic Jew Inc. or another entity?** Must match the Merchant Center business name |
| `gender: unisex` for the hoodie | ⚠️ The hoodie description says "regular fit", not "unisex". Confirm in Printify before upload |

Upload the feed: Merchant Center → Products → Add products → *Add products from a file* → upload the TSV (or host it
and schedule a fetch). Re-run `node tools/build-shop-pages.mjs` after every refresh so prices stay exact.

---

## 4. Google Ad Grants

Built against the current policies (website policy 1657899, mission-based campaigns 4410314, account management
117827, single-keyword exceptions 7587473). Key rules applied:

- Every keyword and ad is about the mission: Scripture reading, biblical research, logic, the organization itself.
- No single-word keywords except the brand (`semiticjew`). Overly generic terms avoided.
- 2+ ad groups per campaign, 2 responsive search ads per ad group, 6 sitelinks, geo-targeted to the United States.
- Bidding: **Maximize conversions** (required). It only works once a valid primary conversion exists (section 1).
- **No audience, interest, religion or ethnicity targeting.** Keywords and location only.
- **No merchandise.** Google requires a site with commercial activity to "clearly disclose how those proceeds directly support your nonprofit programs". This site doesn't say who owns Good Tree or where its proceeds go.

Campaigns: *Scripture Reading & Study*, *Biblical Research & Israelite History*, *Scripture and Logic*, *Brand – Semitic Jew*,
and *Educational Publications (HOLD)*. The last one points to book pages with Amazon purchase links. Keep it paused
until book-proceeds disclosure is decided; Ad Grants also bars sites that "primarily function to send traffic to other
websites via affiliate links".

**Import:** Google Ads Editor → select the Ad Grants account → *Account → Import → From file* → `ad-grants-campaigns.csv`,
then `ad-grants-sitelinks.csv` → review → **Post**. Everything arrives paused. Before enabling: fix the conversion
action (section 1), then enable one campaign at a time and watch CTR (5% account minimum) for two weeks.

### Merchandise: separate plan (organic and non-grant)

Until ownership and proceeds are documented, promote Good Tree and Tribe Gear only through:
organic social linking to `/shop/*.html` (UTMs above), the newsletter, YouTube descriptions, Merchant Center free listings
(once section 3 is complete), and, if wanted, a **separate, self-funded** Google Ads account. Never the grant account.

---

## 5. Article draft: "In the Age of Artificial Intelligence, Why Are People Returning to Scripture?"

`marketing/drafts/ai-age-return-to-scripture.html` (with its two images) is complete but **not deployed**: `marketing/`
is excluded from the Pages build, and the page also carries `noindex`. Every statistic is footnoted to its source. Note: the December 2026 report claiming a
"tens of thousands of percent" rise in Christian book sales cites an unnamed platform and no data, so the article
treats it as unverified rather than as evidence.

To publish after approval: `git mv` the page to `articles/` and the two images to `images/articles/`, delete the `<!-- DRAFT … -->` comment and the `<meta name="robots" content="noindex"/>` line,
add a card to `articles.html`, `articles-all.html` and `authors/semitic-jew.html`, add an entry to `data/articles.json`,
add the URL to `sitemap.xml`, and remove the draft test at the end of `tests/shop.test.mjs`.

## 8. Verified on 2026-12-06 (live network traces, no orders placed)

**GA4 (`G-32TJCG51NH`)**
- semiticjew.org sends `page_view`, `view_item_list`, `select_item`, `view_item` and `outbound_product_click`, one tag per page, no duplicates.
- goodtree.semiticjew.org: the ID is saved, and Printify's container (`GTM-PL56QX2X`, tag 218) loads it with a bare `gtag('config')`. The store sends only `page_view` and enhanced-measurement events (scroll and so on) on product and `/checkout/<id>` pages. **Printify sends no `add_to_cart`, `begin_checkout` or `purchase` events, and no revenue.** The tag also fires only when Printify's bot check passes (headless test browsers get nothing), so don't use automated tests as proof that nothing is sent.
- Cross-domain: the same `_ga` client ID and session ID carry from the site into checkout; cookies are on `.semiticjew.org`.
- The GTM container you published "Version 2" of is not loaded on either domain. `GTM-PL56QX2X` (store) and `GTM-5KKWPQK` (a checkout vendor) belong to third parties. Don't add another GA tag to the store: it would double-count.
- Optional, honest proxy: in GA4 Admin → Events → Create event, add `begin_checkout` when `event_name = page_view` and `page_location contains /checkout/`. It carries no value. Revenue lives in Printify → Orders.

**Seller and policies:** under Printify's Pop-Up Store terms (https://printify.com/terms-storefront-merchant/, updated Oct 20, 2026), the merchant is "the seller and the merchant of record" and is responsible for refunds, returns and the return policy. Stripe processes payments. Printify offers no Merchant Center integration for Pop-Up Stores, so this feed is the path.

**Feed:** a `shipping` column now comes from the store's own one-item checkout estimates (`merchant-center/shipping-observed.json`). Confirm those against Printify's rates before you upload. The Good Tree snapback is a "Personalize & Order" listing with no observed shipping.

## 9. Done on 2026-12-06 (second pass)

- Google Ads 217-532-6291: the five "AG |" campaigns were imported **Paused** using `google-ads/ad-grants-campaigns-web-upload.csv`. The web uploader needs an "EU political ads" column and rejects negative-keyword rows, so the 26 negatives (`ad-grants-negatives.txt`) went into a shared list, "AG | Off-mission negatives", which is attached to all five campaigns. Sitelinks are not uploaded yet. "Donate button click" is set to Secondary.
- Open in Ads (needs the owner's decision): three pre-existing campaigns are **Enabled** (Bible Study & Israelite Research $329/day, Newsletter Growth $120/day, Christian Marxism | Book Launch $200/day), each with 0 impressions in 7 days. The only Primary conversion left is "Page view" (Misconfigured), which is not a meaningful Ad Grants conversion.
- Merchant Center: none exists for israeliteresearch@gmail.com. Sign-up was started (sells online: https://semiticjew.org; no physical store) and stopped at the "Enter your business info" screen, whose Continue button accepts the Merchant Center Terms of Service.
- contact@semiticjew.org: a test email sent from admin@semiticjew.org arrived in the Workspace inbox.
- Returns page draft: `drafts/shop-returns.html` (noindex, has seller-name and address placeholders). The Printify store menu supports an "External" navigation item for linking it once it is published.

## 10. Done on 2026-12-07

- Ads: the three legacy campaigns are **Paused** (not removed). Thirty sitelinks (6 × 5 AG campaigns) were applied from `google-ads/ad-grants-sitelinks-web-upload.csv`, which needs an "Asset action = Create new" column.
- New Primary conversions: "Newsletter signup (Zeffy confirmed)" `AW-18308821309/tMPXCKSp6sYdEL3iqZpE` and "Donation completed (Zeffy confirmed)" `AW-18308821309/5NYCCKep6sYdEL3iqZpE`. Each is counted once per click at a nominal $1 value. They fire from `/newsletter-confirmed.html` and `/donation-thank-you.html` (noindex), handled in `js/include.js`, and only when the referrer is zeffy.com. **They won't fire until Zeffy redirects to these pages**, which is set on request through Zeffy support. Page view stays Primary until the first real conversion is recorded.
- Merchant Center: business name entered, marketing opt-ins unchecked, waiting at the terms screen (owner clicks Continue).
- Feed for submission: `merchant-center/google-merchant-feed-submit.tsv` has 105 of 108 rows. The 3 Good Tree snapback rows are excluded because their shipping is unverified: reading it at checkout requires the storefront's Personalize step, whose Continue button accepts the store's terms.
- Returns policy is finalized in `drafts/shop-returns.html` (seller Semitic Jew Inc., proceeds statement) and awaits owner approval.
- Organic: Newsletter #1 is now full text; the proceeds line goes on every product caption. Weekly report template: `weekly-shop-report.md`.

## 11. Done on 2026-12-07 (third pass)

- Returns policy **published** at https://semiticjew.org/shop-returns.html and checked against Printify's reprint/refund terms: claims within 30 days of delivery with photos; lost parcels reprinted after a claim confirms loss in transit; address errors aren't covered. It's linked from the storefront menu ("Returns & Refunds"), from every /shop page and from shop.html. The proceeds disclosure is live on the storefront announcement bar, shop.html and every product page. The mailing address and phone are not published.
- Printify's built-in "30 day return policy" product block can't be edited in the store designer. Its text ("solution in cases of any defects if you contact us within 30 days of receiving your order") matches our policy.
- Zeffy redirect request sent from admin@semiticjew.org to contact@zeffy.com, asking for redirects to `?confirmed=1`. Conversions fire only when **both** `confirmed=1` and a zeffy.com referrer are present, once per session.
- Ads conversions: both Zeffy conversions are set to "Don't use a value" (the $1 is removed). Page view and Donate click are Secondary. Both Zeffy conversions are Primary and awaiting conversions.
- Good Tree Ad Grants evaluation: possible as one small, separate campaign landing on semiticjew.org/shop pages (nonprofit-owned domain, proceeds disclosure live, merch not the site's main purpose). Keywords must be mission/merch-specific (e.g. "twelve tribes hat", "scripture apparel"), never generic apparel terms. Not built; it should start only after the four educational campaigns show compliant CTR (5%+).

## 12. Done on 2026-12-07 (final execution pass)
- Merchant Center 5926082352: semiticjew.org is **Verified and Claimed**. The US return policy was corrected to match /shop-returns.html: defective items only, no exchanges, free, URL with no tracking parameters. Google shows it as **Verified**. 105 products are **under review**, 0 disapproved so far. The 3 Good Tree snapback variants stay out of the feed. No Performance Max or other paid campaign was created.
- Ads: **AG | Good Tree Apparel (nonprofit shop)** has been created **PAUSED** (`google-ads/ad-grants-good-tree-web-upload.csv`).
  - 2 ad groups (Tribal Collection Hats; Known by the Fruit Apparel), 12 mission-specific phrase keywords and 4 RSAs that state the 501(c)(3) proceeds.
  - Landing pages are semiticjew.org/shop/*.html with utm_campaign=good-tree.
  - 4 sitelinks: Tribal hats, Tees, Returns, Mission.
  - Shared list "AG | Off-mission negatives" is attached.
  - The $20/day budget is the Ad Grants allotment, not paid spend. All campaigns stay paused until a real Zeffy conversion is recorded.
- Zeffy reply (Dec 7, 12:26 AM):
  - The redirect is **self-service**: Campaign editor → Advanced settings → More options → "Redirect to your own thank-you page".
  - Zeffy found no Zeffy account linked to admin@semiticjew.org.
  - Inside the website embed, the thank-you page loads **inside the iframe**, and the page's own tag still fires there.
  - ACH donations redirect when the payment is started, before the funds clear.
  - Still open: someone signed in to Zeffy must set both redirects.
- Day 1 images and captions: `marketing/posts-ready/2026-12-07-day1/`. Newsletter #1 for review: `marketing/posts-ready/newsletter-1-2026-12-08.md`.
- 7-day dashboard (Dec 1–7): https://claude.ai/artifact/V25ctsVur7vDGNDm6FpAqt. Source data: `dashboard/7day-2026-12-01_07.csv`.
  - 0 impressions, 0 clicks, 0 customer orders, $0 revenue, $0 net proceeds.
  - Order #29787257.4 (Dec 4) was placed by the owner and is excluded.

## 13. Zeffy redirects (2026-12-07)
- **Donation campaign** "Expand Educational Media & Production Capacity": "Redirect to your own thank-you page" is **on**, set to `https://semiticjew.org/donation-thank-you.html?confirmed=1` and applied to this campaign only. Re-opening the editor shows the setting saved.
- **Newsletter sign-up form** (Contacts → Sign-up forms): Zeffy has **no redirect option** for sign-up forms; the editor offers only Form, Questions, Lists, Emails and Share. No change made. The "Zeffy newsletter signup" conversion cannot fire until Zeffy supports this or the form changes.
- Guard verified: opening `donation-thank-you.html?confirmed=1` directly (no zeffy.com referrer) sent only the normal tag config and GA4 page events. No Ads conversion and no `donation_complete` were sent.
- End-to-end proof needs one real donation through the form. No test donation was made. Campaigns stay paused until the owner authorizes activation.

## 14. Conversion architecture findings (2026-12-07)
- **Referrer blocker:** Zeffy serves `Referrer-Policy: same-origin`, on both its form and embed paths. Browsers therefore send **no referrer** when Zeffy redirects to semiticjew.org.
  - The `js/include.js` guard requires a zeffy.com referrer, so it will block **every real donation conversion**.
  - The guard has to change before activation; awaiting the owner's approval.
- **Zeffy API and webhooks:**
  - The API is read-only: Payments, Contacts, Campaigns.
  - The only documented webhook is `payment.completed`. No sign-up or contact webhook is documented, and the API reference page didn't load.
  - No gclid or referrer passthrough. UTMs are kept only on donation forms, as an answer-like field.
  - So there is no zero-cost way to attribute newsletter signups to Ads.
- **Own-site conversions:**
  - No quizzes exist.
  - The researcher application is a mailto form, which can't be tracked.
  - Community accounts live in the app, which is off-limits.
  - The book-launch reader signup (`js/book-readers.js`, Cloudflare Worker + Turnstile, server returns `ok:true`) is a genuine, server-confirmed signup on semiticjew.org. It is the best educational conversion candidate.

## 15. Conversion changes executed (2026-12-07)
- **Donations:** the referrer check is removed (commit 7c04fd6f).
  - A click on a zeffy.com donation link on semiticjew.org stores a timestamp. The thank-you page (`?confirmed=1`) counts once, only within 3 h of that click, then clears it.
  - The GA4 event is now `donation_submitted`.
  - The Ads action is renamed **"Donation submission (Zeffy redirect)"** (Primary, counts One).
  - It is a submission, not a completed donation: ACH redirects before clearing.
  - Completed donations = Zeffy Payments with status=succeeded, from the dashboard or `GET /api/v1/payments?status=succeeded`.
- **Zeffy `payment.completed` webhook:** authoritative for completion, but its payload carries no gclid/UTM passthrough that's documented, so it can't be credited to Ads clicks. Use it (or the Payments API) for reconciliation and reporting only. No receiver built: it would need a new endpoint and adds no ad attribution.
- **Newsletter:** the Ads action "Newsletter signup (Zeffy confirmed)" is now **Secondary**. Its unreachable tag was removed from include.js. Report subscribers from Zeffy → Contacts → Sign-up forms; there were 21 total on Dec 7.
- **Book reader signup: NOT implemented.**
  - The signup section was removed from christian-marxism.html on 2026-11-18 (commit cbf98a37), when the book was published.
  - The Worker still uses INSERT OR IGNORE, so it can report new vs repeat signups via `meta.changes`.
  - Re-adding a pre-launch "reader goal" for a published book needs an owner decision.

## 16. Study Edition registration: deployed (2026-12-07)
- **Live:** https://semiticjew.org/study-resources/israelite-catechism-study-edition.html (noindex), plus the PDF at /assets/study/israelite-catechism-study-edition.pdf (commit b94ceb79). Linked from israelite-catechism.html and study-guides.html. The Catechism stays free online.
- **Worker** `semitic-jew-book-readers` deployed (version 4c645a6b).
  - The D1 migration 0002 created `registrations` (PK email+resource).
  - Production probes reject: no token, no consent, a fake Turnstile token, a foreign origin. 0 rows after testing.
- **Conversion:** "Study resource registration (server-confirmed)", Primary, label xVhjCOPcqMcdEL3iqZpE.
  - Fires only on `created:true`, with transaction_id set to a random registration id.
  - Donation submission and Newsletter are Secondary.
- **Privacy:**
  - Account-level enhanced conversions and enhanced conversions for leads are both turned **off** (they were on, with the tag auto-detecting form data).
  - Site-wide `allow_ad_personalization_signals=false` and `allow_google_signals=false`; live hits show npa=1, ngs=1.
  - No email or user_data is sent. The GA4 `sign_up` event carries only method=study_resource.
- **Sitelink** "Free Study Edition" is on Brand, Biblical Research, Scripture and Logic, and Scripture Reading & Study (`google-ads/ad-grants-study-edition-sitelink-web-upload.csv`).
- **Activation needs both** the campaign and its ad groups enabled (all ad groups are paused).
  - Educational Publications (HOLD) and Good Tree stay paused.

## 17. Educational campaigns activated (2026-12-07)
- **Enabled:** AG | Brand - Semitic Jew; Biblical Research & Israelite History; Scripture and Logic; Scripture Reading & Study, plus all 13 of their ad groups. All ad groups show "Eligible".
- **Billing:** the billing page says "We don't bill you" (an Ad Grants account with no payment method).
- **Settings:** Search only (Google search network), United States, Maximize conversions, no target CPA. Budget $100/day each ($400/day combined). That is above the grant cap of about $329/day ($10,000/month); Google caps spending at the grant, so there is no charge risk.
- **Goals:** account defaults. "Study resource registration (server-confirmed)" is the only Primary conversion.
- **Still paused:** AG | Good Tree Apparel, AG | Educational Publications (HOLD), and the 3 legacy campaigns.
- **Follow-up:** each campaign must keep a click-through rate of at least 5% per month and have at least 1 conversion per month. Check after 2–4 weeks.
- **Status lag (checked 2:11 PM):** the campaigns still showed "Not eligible – All ad groups are paused". Change history records 13 ad groups enabled (1:43 and 1:44 PM), and all 13 ad groups and their ads show Eligible, so the campaign label is lagging. If it still shows after 24 hours, investigate further.

## 18. Initiative closeout (2026-12-07)
**Final state**
- **Ad Grants (217-532-6291):** 4 educational campaigns ENABLED (Brand; Biblical Research & Israelite History; Scripture and Logic; Scripture Reading & Study), with all 13 ad groups enabled. Budgets stay at $100/day each by owner decision. Maximize conversions; Google Search only; United States.
- **Paused:** AG | Good Tree Apparel, AG | Educational Publications (HOLD), and the legacy Newsletter Growth, Bible Study & Israelite Research, and Christian Marxism | Book Launch campaigns.
- **Conversions:** the Primary conversion is "Study resource registration (server-confirmed)". Donation submission, newsletter, Donate click and page view are Secondary. Enhanced conversions (both kinds) are off. Ad personalization and Google signals are off site-wide.
- **Deployed:** Study Edition page, PDF and privacy section (b94ceb79); Worker `semitic-jew-book-readers` with D1 `registrations`; donation click-intent tracking (7c04fd6f); shop pages, the returns policy and the proceeds disclosure (sections 10–12).
- **Merchant Center:** domain verified and claimed; return policy verified; 105 variants submitted and under review.
- **Spend:** $0 personal. Billing says "We don't bill you".

**Monitoring (no further work authorized)**
1. Campaign eligibility and impressions. The campaign labels lagged behind the ad groups at 2:11 PM on Dec 7; investigate if "Not eligible" persists after 24 hours. Ad Grants requires a CTR of at least 5% per month and at least 1 conversion per month.
2. Merchant Center approval of the 105 product variants.
3. The first genuine Study Edition registration conversion (none so far; no test conversions were made).
4. Merchandise sales and nonprofit proceeds (Printify Orders; exclude the owner's order #29787257.4).
