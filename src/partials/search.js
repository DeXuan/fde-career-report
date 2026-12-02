/* 跨页全局搜索：零依赖，索引由构建期注入
 * 借鉴 docsify（按章节切索引）、just-the-docs（多词 AND + 命中摘要）、
 * mkdocs-material（?q= 深链）、VitePress（弹窗焦点管理）
 */
(function () {
  var raw = document.getElementById("fde-search-index");
  if (!raw) return;
  var IDX;
  try { IDX = JSON.parse(raw.textContent); } catch (e) { return; }
  var ITEMS = (IDX && IDX.i) || [];

  var overlay, input, list, hint, active = -1, results = [], lastFocus = null;

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function build() {
    if (overlay) return;
    overlay = document.createElement("div");
    overlay.className = "fde-sr";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", "站内搜索");
    overlay.innerHTML =
      '<div class="fde-sr-panel">' +
      '<div class="fde-sr-head">' +
      '<input class="fde-sr-input" type="search" placeholder="搜索题目、章节、项目…（Esc 关闭）" aria-label="搜索内容" autocomplete="off" aria-controls="fdeSrList">' +
      '<button class="fde-sr-close" type="button" aria-label="关闭搜索">Esc</button>' +
      '</div>' +
      '<div class="fde-sr-list" id="fdeSrList" role="listbox" aria-label="搜索结果"></div>' +
      '<div class="fde-sr-foot">' +
      '<span class="fde-sr-hint">↑↓ 选择 · Enter 打开 · Ctrl/⌘ + K</span>' +
      '<button class="fde-sr-copy" type="button" title="复制当前搜索链接">复制搜索链接</button>' +
      '</div>' +
      '</div>';
    document.body.appendChild(overlay);

    input = overlay.querySelector(".fde-sr-input");
    list = overlay.querySelector(".fde-sr-list");

    input.addEventListener("input", function () { run(this.value); });
    input.addEventListener("keydown", onKey);
    overlay.querySelector(".fde-sr-close").addEventListener("click", close);
    overlay.querySelector(".fde-sr-copy").addEventListener("click", copySearchLink);
    overlay.addEventListener("click", function (e) {
      if (e.target === overlay) close();
    });

    var bar = document.querySelector(".series-inner");
    if (bar) {
      var launcher = document.createElement("button");
      launcher.type = "button";
      launcher.className = "fde-sr-btn";
      launcher.innerHTML = '<span aria-hidden="true">⌕</span> 搜索';
      launcher.setAttribute("aria-label", "打开站内搜索");
      launcher.addEventListener("click", open);
      bar.appendChild(launcher);
    }
  }

  function norm(s) { return String(s || "").toLowerCase(); }

  function tokens(q) {
    return norm(q).split(/\s+/).filter(Boolean);
  }

  /* 多词 AND：所有词都要命中（借鉴 just-the-docs 的查询策略） */
  function run(q) {
    q = q.trim();
    active = -1;
    if (!q) {
      list.innerHTML = '<div class="fde-sr-empty">输入关键词开始搜索，例如「召回」「MCP 部署」「验收」<br><span style="opacity:.7">支持空格分隔的多个关键词，需同时命中</span></div>';
      results = [];
      return;
    }
    var ts = tokens(q);
    var hits = [];

    for (var i = 0; i < ITEMS.length; i++) {
      var it = ITEMS[i];
      var title = norm(it[0]), type = norm(it[2]), kw = norm(it[3]);
      var blob = title + " " + type + " " + kw;
      var ok = true;
      for (var j = 0; j < ts.length; j++) {
        if (blob.indexOf(ts[j]) < 0) { ok = false; break; }
      }
      if (!ok) continue;

      var score = 0;
      for (var k = 0; k < ts.length; k++) {
        if (title.indexOf(ts[k]) === 0) score += 100;
        else if (title.indexOf(ts[k]) >= 0) score += 60;
        else if (type.indexOf(ts[k]) >= 0) score += 30;
        else score += 20;
      }
      score += (title.length < 40 ? 5 : 0);
      hits.push({ it: it, s: score });
    }

    hits.sort(function (a, b) { return b.s - a.s; });
    results = hits.slice(0, 40).map(function (h) { return h.it; });

    if (!results.length) {
      list.innerHTML = '<div class="fde-sr-empty">没有找到「' + esc(q) + '」，试试更短的关键词</div>';
      return;
    }

    list.innerHTML = "";
    results.forEach(function (it, i) {
      var a = document.createElement("a");
      a.className = "fde-sr-item";
      a.setAttribute("role", "option");
      a.setAttribute("data-i", String(i));
      a.href = it[1];

      var c = document.createElement("span");
      c.className = "fde-sr-c";
      c.textContent = it[2];
      a.appendChild(c);

      var t = document.createElement("span");
      t.className = "fde-sr-t";
      highlightInto(t, it[0], ts);
      a.appendChild(t);

      var snip = snippet(it[3], ts);
      if (snip) {
        var s = document.createElement("span");
        s.className = "fde-sr-s";
        highlightInto(s, snip, ts);
        a.appendChild(s);
      }

      a.addEventListener("mouseenter", function () { setActive(i); });
      list.appendChild(a);
    });
  }

  /* 从关键词/正文里截取命中位置前后的上下文 */
  function snippet(text, ts) {
    if (!text) return "";
    var low = norm(text), pos = -1;
    for (var i = 0; i < ts.length; i++) {
      var p = low.indexOf(ts[i]);
      if (p >= 0 && (pos < 0 || p < pos)) pos = p;
    }
    if (pos < 0) return text.slice(0, 60);
    var start = Math.max(0, pos - 24);
    var end = Math.min(text.length, pos + 56);
    return (start > 0 ? "…" : "") + text.slice(start, end) + (end < text.length ? "…" : "");
  }

  /* 用 DOM API 生成高亮，避免 innerHTML 注入 */
  function highlightInto(el, text, ts) {
    var low = norm(text);
    var marks = [];
    ts.forEach(function (tk) {
      var from = 0, p;
      while ((p = low.indexOf(tk, from)) >= 0) {
        marks.push([p, p + tk.length]);
        from = p + tk.length;
        if (marks.length > 24) break;
      }
    });
    if (!marks.length) { el.textContent = text; return; }
    marks.sort(function (a, b) { return a[0] - b[0]; });
    var merged = [];
    marks.forEach(function (m) {
      var last = merged[merged.length - 1];
      if (last && m[0] <= last[1]) last[1] = Math.max(last[1], m[1]);
      else merged.push([m[0], m[1]]);
    });
    var cur = 0;
    merged.forEach(function (m) {
      if (m[0] > cur) el.appendChild(document.createTextNode(text.slice(cur, m[0])));
      var mk = document.createElement("mark");
      mk.textContent = text.slice(m[0], m[1]);
      el.appendChild(mk);
      cur = m[1];
    });
    if (cur < text.length) el.appendChild(document.createTextNode(text.slice(cur)));
  }

  function setActive(i) {
    active = i;
    var nodes = list.querySelectorAll(".fde-sr-item");
    for (var j = 0; j < nodes.length; j++) {
      var on = j === i;
      nodes[j].classList.toggle("on", on);
      nodes[j].setAttribute("aria-selected", on ? "true" : "false");
    }
    if (nodes[i] && nodes[i].scrollIntoView) nodes[i].scrollIntoView({ block: "nearest" });
  }

  function onKey(e) {
    if (e.key === "Escape") { close(); return; }
    if (e.key === "ArrowDown") { e.preventDefault(); if (results.length) setActive((active + 1) % results.length); }
    else if (e.key === "ArrowUp") { e.preventDefault(); if (results.length) setActive((active - 1 + results.length) % results.length); }
    else if (e.key === "Enter") {
      e.preventDefault();
      var pick = results[active >= 0 ? active : 0];
      if (pick) window.location.href = pick[1];
    } else if (e.key === "Tab") {
      // 焦点陷阱：只在弹窗内循环
      var focusables = overlay.querySelectorAll("input, button, a[href]");
      if (!focusables.length) return;
      var first = focusables[0], last = focusables[focusables.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  }

  function copySearchLink() {
    var q = input.value.trim();
    var base = location.href.split("#")[0].split("?")[0];
    var url = base + (q ? "?q=" + encodeURIComponent(q) : "");
    copyText(url, function (ok) {
      var btn = overlay.querySelector(".fde-sr-copy");
      var old = btn.textContent;
      btn.textContent = ok ? "已复制 ✓" : "复制失败";
      setTimeout(function () { btn.textContent = old; }, 1400);
    });
  }

  function copyText(text, cb) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { cb(true); }, function () { fallback(); });
    } else { fallback(); }
    function fallback() {
      try {
        var ta = document.createElement("textarea");
        ta.value = text;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand("copy");
        document.body.removeChild(ta);
        cb(ok);
      } catch (e) { cb(false); }
    }
  }

  function open(initial) {
    build();
    lastFocus = document.activeElement;
    overlay.classList.add("on");
    document.body.style.overflow = "hidden";
    if (typeof initial === "string" && initial) input.value = initial;
    run(input.value);
    setTimeout(function () { input.focus(); input.select(); }, 20);
  }

  function close() {
    if (!overlay) return;
    overlay.classList.remove("on");
    document.body.style.overflow = "";
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) {} }
  }

  document.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")) {
      e.preventDefault();
      if (overlay && overlay.classList.contains("on")) close(); else open();
    } else if (e.key === "Escape" && overlay && overlay.classList.contains("on")) {
      close();
    }
  });

  function fromQuery() {
    var m = /[?&]q=([^&#]*)/.exec(location.search || "");
    if (!m) return "";
    try { return decodeURIComponent(m[1].replace(/\+/g, " ")); } catch (e) { return ""; }
  }

  function init() {
    build();
    var q = fromQuery();
    if (q) open(q);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();