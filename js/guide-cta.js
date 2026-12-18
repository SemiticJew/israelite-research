// Genesis 1 study guide call-to-action, shown at the end of article and Scripture book pages.
// Funnel measured in GA4 with standard ecommerce events, no UTM tags on internal links
// (those would overwrite the visitor's real traffic source):
//   view_promotion -> select_promotion -> view_study_guide_sample -> begin_checkout -> purchase (verified)
// Opt a page out with <body data-no-guide-cta>.
(function(){
  var PROMO = { promotion_id: "genesis1-guide-cta", promotion_name: "Genesis 1 study guide" };
  var SAMPLE_URL = "/study-guides/genesis-1-preview.html";

  function slot(){
    var p = location.pathname;
    if (/^\/study-guides\//.test(p) || document.body.hasAttribute("data-no-guide-cta")) return null;
    if (typeof window.isArticlePage === "function" && window.isArticlePage()) return "article_end";
    if (/^\/(tanakh|newtestament|apocrypha)\/[^\/]+\.html$/.test(p)) return "scripture_end";
    return null;
  }

  function send(name, creativeSlot){
    if (typeof window.gtag !== "function") return;
    window.gtag("event", name, Object.assign({ creative_slot: creativeSlot }, PROMO));
  }

  function style(){
    if (document.getElementById("sj-guide-cta-style")) return;
    var s = document.createElement("style"); s.id = "sj-guide-cta-style";
    s.textContent =
      ".sj-guide-cta{max-width:760px;margin:40px auto 24px;padding:22px 24px;border:1px solid #d9d2c3;border-left:5px solid var(--accent,#F17300);border-radius:8px;background:#fbf8f1;color:#0B2340;font-family:inherit}" +
      ".sj-guide-cta h2{margin:0 0 6px;font-size:1.25rem;line-height:1.3;color:inherit}" +
      ".sj-guide-cta p{margin:0 0 14px;line-height:1.55}" +
      ".sj-guide-cta a.sj-guide-cta-btn{display:inline-block;padding:10px 18px;border-radius:6px;background:#B85400;color:#fff;font-weight:700;text-decoration:none}" +
      ".sj-guide-cta a.sj-guide-cta-btn:hover,.sj-guide-cta a.sj-guide-cta-btn:focus-visible{background:#9A4600;outline:2px solid #0B2340;outline-offset:2px}" +
      ".sj-guide-cta .sj-guide-cta-price{margin-left:12px;font-size:.95rem;opacity:.85;white-space:nowrap;display:inline-block}" +
      "html[data-theme='dark'] .sj-guide-cta{background:#13263f;border-color:#2c4566;color:#f3efe6}" +
      "@media (max-width:820px){.sj-guide-cta{margin:32px 16px 20px}}" +
      "@media (max-width:480px){.sj-guide-cta .sj-guide-cta-price{display:block;margin:10px 0 0}}" +
      "@media print{.sj-guide-cta{display:none}}";
    document.head.appendChild(s);
  }

  function build(creativeSlot){
    var box = document.createElement("aside");
    box.className = "sj-guide-cta"; box.setAttribute("aria-labelledby", "sj-guide-cta-title");
    box.innerHTML =
      '<h2 id="sj-guide-cta-title">Study Genesis 1 closely</h2>' +
      '<p>A 76-page Scripture-first study guide: nine lessons, Hebrew word studies, cross-references and a course in biblical reasoning. Read the free sample first.</p>' +
      '<a class="sj-guide-cta-btn" href="' + SAMPLE_URL + '">Read the free sample</a>' +
      '<span class="sj-guide-cta-price">Full guide $9.99</span>';
    box.querySelector("a").addEventListener("click", function(){ send("select_promotion", creativeSlot); });
    return box;
  }

  function place(box){
    var footer = document.getElementById("site-footer");
    if (footer && footer.parentNode) footer.parentNode.insertBefore(box, footer);
    else (document.querySelector("main") || document.body).appendChild(box);
  }

  function init(){
    if (document.querySelector(".sj-guide-cta")) return;
    var s = slot(); if (!s) return;
    style(); var box = build(s); place(box);
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function(entries){
        if (entries.some(function(e){ return e.isIntersecting; })) { send("view_promotion", s); io.disconnect(); }
      }, { threshold: 0.5 });
      io.observe(box);
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
