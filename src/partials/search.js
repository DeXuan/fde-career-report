/* 跨页全局搜索：零依赖，索引由构建期注入 */
(function () {
  var raw = document.getElementById("fde-search-index");
  if (!raw) return;
  var IDX;
  try { IDX = JSON.parse(raw.textContent); } catch (e) { return; }

  var OPEN_KEY = "k";
  var overlay, input, list, hint, active = -1, results = [];

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function build() {
    overlay = document.createElement("div");
    overlay.className = "fde-sr";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", "站内搜索");
    overlay.innerHTML =
      '<div class="fde-sr-panel">' +
      '<div class="fde-sr-head">' +
      '<input class="fde-sr-input" type="search" placeholder="搜索题目、章节、项目…（Esc 关闭）" aria-label="搜索内容" autocomplete="off">' +
      '<button class="fde-sr-close" type="button" aria-label="关闭搜索">Esc</button>' +
      '</div>' +
      '<div class="fde-sr-list" role="listbox" aria-label="搜索结果"></div>' +
      '<div class="fde-sr-hint">↑↓ 选择 · Enter 打开 · 快捷键 Ctrl/⌘ + K</div>' +
      '</div>';
    document.body.appendChild(overlay);

    input = overlay.querySelector(".fde-sr-input");
    list = overlay.querySelector(".fde-sr-list");

    input.addEventListener("input", function () { run(this.value); });
    input.addEventListener("keydown", onKey);
    overlay.querySelector(".fde-sr-close").addEventListener("click", close);
    overlay.addEventListener("click", function (e) {
      if (e.target === overlay) close();
    });

    var launcher = document.createElement("button");
    launcher.type = "button";
    launcher.className = "fde-sr-btn";
    launcher.innerHTML = '<span aria-hidden="true">⌕</span> 搜索';
    launcher.setAttribute("aria-label", "打开站内搜索");
    launcher.addEventListener("click", open);
    var bar = document.querySelector(".series-inner");
    if (bar) bar.appendChild(launcher);
  }

  function norm(s) { return String(s || "").toLowerCase(); }

  function run(q) {
    q = q.trim();
    active = -1;
    if (!q) { list.innerHTML = '<div class="fde-sr-empty">输入关键词开始搜索，例如「召回」「MCP」「验收」</div>'; results = []; return; }
    var nq = norm(q);
    var items = (IDX && IDX.i) || IDX || [];
    var hits = [];
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      var t = norm(it[0]), k = norm(it[3]), c = norm(it[2]);
      var score = -1;
      if (t.indexOf(nq) === 0) score = 100;
      else if (t.indexOf(nq) >= 0) score = 60;
      else if (c.indexOf(nq) >= 0) score = 30;
      else if (k.indexOf(nq) >= 0) score = 20;
      if (score >= 0) hits.push({ it: it, s: score + (it[0].length < 40 ? 5 : 0) });
    }
    hits.sort(function (a, b) { return b.s - a.s; });
    results = hits.slice(0, 40).map(function (h) { return h.it; });

    if (!results.length) {
      list.innerHTML = '<div class="fde-sr-empty">没有找到「' + esc(q) + '」，换个关键词试试</div>';
      return;
    }
    list.innerHTML = results.map(function (it, i) {
      return '<a class="fde-sr-item" role="option" data-i="' + i + '" href="' + esc(it[1]) + '">' +
        '<span class="fde-sr-c">' + esc(it[2]) + '</span>' +
        '<span class="fde-sr-t">' + esc(it[0]) + '</span></a>';
    }).join("");
    list.querySelectorAll(".fde-sr-item").forEach(function (el) {
      el.addEventListener("mouseenter", function () { setActive(Number(el.dataset.i)); });
    });
  }

  function setActive(i) {
    active = i;
    list.querySelectorAll(".fde-sr-item").forEach(function (el, j) {
      el.classList.toggle("on", j === i);
      el.setAttribute("aria-selected", j === i ? "true" : "false");
    });
    var cur = list.querySelector(".fde-sr-item.on");
    if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest" });
  }

  function onKey(e) {
    if (e.key === "Escape") { close(); return; }
    if (e.key === "ArrowDown") { e.preventDefault(); if (results.length) setActive((active + 1) % results.length); }
    else if (e.key === "ArrowUp") { e.preventDefault(); if (results.length) setActive((active - 1 + results.length) % results.length); }
    else if (e.key === "Enter") {
      e.preventDefault();
      var pick = results[active >= 0 ? active : 0];
      if (pick) window.location.href = pick[1];
    }
  }

  function open() {
    if (!overlay) build();
    overlay.classList.add("on");
    document.body.style.overflow = "hidden";
    setTimeout(function () { input.focus(); input.select(); }, 20);
    if (!input.value) run("");
  }

  function close() {
    if (!overlay) return;
    overlay.classList.remove("on");
    document.body.style.overflow = "";
  }

  document.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")) {
      e.preventDefault();
      if (overlay && overlay.classList.contains("on")) close(); else open();
    } else if (e.key === "Escape" && overlay && overlay.classList.contains("on")) {
      close();
    }
  });

  // 页面加载后创建入口按钮
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", build);
  } else {
    build();
  }
})();