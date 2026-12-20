// Genesis 1 study guide call-to-action.
// Where it shows (creative_slot in GA4):
//   genesis_top      - top of the Genesis 1 and 2 reader chapters, worded for Genesis readers
//   scripture_mid    - about a third of the way into every other Scripture reader chapter
//   scripture_end    - end of Scripture book pages that don't use the chapter reader
//   article_end      - end of article pages
//   home / book_page - one card on the home page and one on the Christian Marxism page
// Funnel measured in GA4 with standard ecommerce events, no UTM tags on internal links
// (those would overwrite the visitor's real traffic source):
//   view_promotion -> select_promotion -> view_study_guide_sample -> begin_checkout -> purchase (verified)
// Opt a page out with <body data-no-guide-cta>.
(function(){
  var PROMO = { promotion_id: "genesis1-guide-cta", promotion_name: "Genesis 1 study guide" };
  var SAMPLE_URL = "/study-guides/genesis-1-preview.html";
  var READER_RE = /^\/(tanakh|newtestament|apocrypha)\/chapter\.html$/;

  function path(){ return location.pathname.replace(/\/index\.html$/, "/"); }

  function send(name, creativeSlot){
    if (typeof window.gtag !== "function") return;
    window.gtag("event", name, Object.assign({ creative_slot: creativeSlot }, PROMO));
  }

  function style(){
    if (document.getElementById("sj-guide-cta-style")) return;
    var s = document.createElement("style"); s.id = "sj-guide-cta-style";
    s.textContent =
      ".sj-guide-cta{max-width:760px;margin:40px auto 24px;padding:22px 24px;border:1px solid #d9d2c3;border-left:5px solid var(--accent,#F17300);border-radius:8px;background:#fbf8f1;color:#0B2340;font-family:inherit;box-sizing:border-box}" +
      ".sj-guide-cta h2{margin:0 0 6px;font-size:1.25rem;line-height:1.3;color:inherit}" +
      ".sj-guide-cta p{margin:0 0 14px;line-height:1.55}" +
      ".sj-guide-cta a.sj-guide-cta-btn{display:inline-block;padding:10px 18px;border-radius:6px;background:#B85400;color:#fff !important;font-weight:700;text-decoration:none !important}" +
      ".sj-guide-cta a.sj-guide-cta-btn:hover,.sj-guide-cta a.sj-guide-cta-btn:focus-visible{background:#9A4600;color:#fff !important;outline:2px solid #0B2340;outline-offset:2px}" +
      ".sj-guide-cta .sj-guide-cta-price{margin-left:12px;font-size:.95rem;opacity:.85;white-space:nowrap;display:inline-block}" +
      // Inside the reader the box sits in the text column: no side margins, smaller type.
      ".rd-page .sj-guide-cta{margin:18px 0 22px;padding:16px 18px;font-family:system-ui,-apple-system,'Segoe UI',sans-serif}" +
      ".rd-page .sj-guide-cta h2{font-size:1.05rem}" +
      ".rd-page .sj-guide-cta p{font-size:.95rem;margin-bottom:12px}" +
      "html[data-theme='dark'] .sj-guide-cta{background:#13263f;border-color:#2c4566;color:#f3efe6}" +
      "@media (max-width:820px){.sj-guide-cta{margin:32px 16px 20px}.rd-page .sj-guide-cta{margin:16px 0 20px}}" +
      "@media (max-width:480px){.sj-guide-cta .sj-guide-cta-price{display:block;margin:10px 0 0}}" +
      "@media print{.sj-guide-cta{display:none}}";
    document.head.appendChild(s);
  }

  var COPY = {
    standard: {
      title: "Study Genesis 1 closely",
      body: "A 76-page Scripture-first study guide: nine lessons, Hebrew word studies, cross-references and a course in biblical reasoning. Read the free sample first."
    },
    genesis: {
      title: "Studying Genesis 1?",
      body: "Go deeper with the Genesis 1 study guide: nine lessons that take the chapter in order, with Hebrew word studies and cross-references. Read the free sample first."
    }
  };

  function build(creativeSlot, copy){
    var box = document.createElement("aside");
    box.className = "sj-guide-cta";
    box.setAttribute("data-slot", creativeSlot);
    var id = "sj-guide-cta-title-" + creativeSlot;
    box.setAttribute("aria-labelledby", id);
    box.innerHTML =
      '<h2 id="' + id + '"></h2><p></p>' +
      '<a class="sj-guide-cta-btn" href="' + SAMPLE_URL + '">Read the free sample</a>' +
      '<span class="sj-guide-cta-price">Full guide $9.99</span>';
    box.querySelector("h2").textContent = copy.title;
    box.querySelector("p").textContent = copy.body;
    box.querySelector("a").addEventListener("click", function(){ send("select_promotion", creativeSlot); });
    return box;
  }

  function watch(box, creativeSlot){
    if (!("IntersectionObserver" in window)) return;
    var io = new IntersectionObserver(function(entries){
      if (entries.some(function(e){ return e.isIntersecting; })) { send("view_promotion", creativeSlot); io.disconnect(); }
    }, { threshold: 0.5 });
    io.observe(box);
  }

  function show(creativeSlot, copy, place){
    style();
    var box = build(creativeSlot, copy);
    if (place(box) === false) return;
    watch(box, creativeSlot);
  }

  function beforeFooter(box){
    var footer = document.getElementById("site-footer");
    if (footer && footer.parentNode) footer.parentNode.insertBefore(box, footer);
    else (document.querySelector("main") || document.body).appendChild(box);
  }

  // Reader chapters are drawn by reader-core.js, which fires sj:reader-rendered after each chapter
  // and redraws #verses. The box is placed again after every render.
  function onReaderRendered(e){
    var d = (e && e.detail) || {};
    Array.prototype.forEach.call(document.querySelectorAll(".rd-page .sj-guide-cta"), function(n){ n.remove(); });
    var verses = document.getElementById("verses");
    if (!verses) return;

    var ch = Number(d.chapter);
    if (String(d.book || "").toLowerCase() === "genesis" && (ch === 1 || ch === 2)) {
      show("genesis_top", COPY.genesis, function(box){ verses.parentNode.insertBefore(box, verses); });
      return;
    }

    var list = verses.querySelectorAll(".verse");
    var split = list.length >= 12 ? list[Math.floor(list.length / 3)] : null;
    var para = split && split.parentNode;
    if (!split || !para || para.parentNode !== verses || para.tagName !== "P") {
      // Short chapter or an unexpected layout: place it after the chapter text instead.
      show("scripture_mid", COPY.standard, function(box){
        var after = verses.nextElementSibling && verses.nextElementSibling.classList.contains("rd-copyright") ? verses.nextElementSibling : verses;
        after.parentNode.insertBefore(box, after.nextSibling);
      });
      return;
    }
    show("scripture_mid", COPY.standard, function(box){
      // Split the paragraph at that verse so the box sits between two paragraphs, not inside one.
      var rest = document.createElement("p");
      var n = split;
      while (n) { var next = n.nextSibling; rest.appendChild(n); n = next; }
      para.after(box, rest);
    });
  }

  function placeBefore(selector){
    return function(box){
      var anchor = document.querySelector(selector);
      if (!anchor) return false;
      anchor.parentNode.insertBefore(box, anchor);
    };
  }

  function init(){
    var p = path();
    if (/^\/study-guides\//.test(p) || document.body.hasAttribute("data-no-guide-cta")) return;
    if (READER_RE.test(p)) {
      document.addEventListener("sj:reader-rendered", onReaderRendered);
      var verses = document.getElementById("verses");
      if (verses && verses.querySelector(".verse")) {
        var q = new URLSearchParams(location.search);
        onReaderRendered({ detail: { book: q.get("book"), chapter: q.get("ch") || 1 } });
      }
      return;
    }
    if (document.querySelector(".sj-guide-cta")) return;
    if (p === "/") return show("home", COPY.standard, placeBefore("section.sj-app"));
    if (p === "/christian-marxism.html") return show("book_page", COPY.standard, placeBefore("section.book-closing"));
    if (typeof window.isArticlePage === "function" && window.isArticlePage()) return show("article_end", COPY.standard, beforeFooter);
    if (/^\/(tanakh|newtestament|apocrypha)\/[^\/]+\.html$/.test(p)) return show("scripture_end", COPY.standard, beforeFooter);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
