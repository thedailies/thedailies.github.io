// Dan Clark Stories: reading progress, arrow-key paging, and "pick up where you left off".
(function () {
  var KEY = "danclarkstories:v1";
  function load() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
  function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }

  var body = document.body;
  var state = load();
  state.read = state.read || {};

  if (body.classList.contains("page-tale")) {
    var slug = body.getAttribute("data-slug");
    state.last = { slug: slug, num: body.getAttribute("data-num"), title: body.getAttribute("data-title") };
    save(state);

    // Reading progress bar; a tale counts as read once you reach its end.
    var bar = document.querySelector(".progress span");
    var end = document.querySelector(".tale-end");
    var ticking = false;
    function update() {
      ticking = false;
      var doc = document.documentElement;
      var max = doc.scrollHeight - window.innerHeight;
      var p = max > 0 ? Math.min(1, window.scrollY / max) : 1;
      if (bar) bar.style.transform = "scaleX(" + p + ")";
      if (end && !state.read[slug] && end.getBoundingClientRect().top < window.innerHeight) {
        state.read[slug] = 1;
        save(state);
      }
    }
    window.addEventListener("scroll", function () {
      if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }, { passive: true });
    update();

    // Left / right arrow keys turn the page.
    document.addEventListener("keydown", function (e) {
      if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      var t = e.target;
      if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
      var link = null;
      if (e.key === "ArrowRight") link = document.querySelector(".pager .next");
      if (e.key === "ArrowLeft") link = document.querySelector(".pager .prev");
      if (link) { window.location.href = link.href; }
    });
  }

  if (body.classList.contains("page-home")) {
    // Mark tales already read and offer a way back in.
    document.querySelectorAll(".toc a[data-slug]").forEach(function (a) {
      if (state.read[a.getAttribute("data-slug")]) a.classList.add("read");
    });
    var last = state.last;
    var resume = document.querySelector(".resume");
    if (resume && last && last.slug) {
      var a = resume.querySelector("a");
      a.href = last.slug + "/";
      resume.querySelector(".t").textContent = last.num + " · " + last.title;
      resume.hidden = false;
    }
  }
})();
