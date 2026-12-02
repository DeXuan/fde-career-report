/* 滚动时把当前章节写入地址栏（借鉴 mkdocs-material / VitePress 的 TOC 跟随）
 * 实现说明：不依赖 scroll 事件（部分内嵌浏览器/降频场景下不可靠），
 * 改用轻量轮询比较 scrollY，变化时才计算并 replaceState，开销可忽略。
 */
(function () {
  var secs = Array.prototype.slice.call(document.querySelectorAll("section[id]"));
  if (!secs.length) return;

  var lastY = -1;
  var enabled = false;   // 首次滚动后才启用，避免把未浏览的页面写成 #section
  var paused = false;    // 外部可暂停（如题目深链期间）

  function current() {
    var y = window.scrollY + 130;
    var cur = "";
    for (var i = 0; i < secs.length; i++) {
      if (secs[i].offsetTop <= y) cur = secs[i].id;
    }
    return cur;
  }

  function sync(force) {
    if (paused) return;
    if (/^#q-\d+$/.test(location.hash)) return;   // 题目深链优先
    var cur = current();
    if (!cur) return;
    if (!force && location.hash === "#" + cur) return;
    try { history.replaceState(null, "", "#" + cur); } catch (e) {}
  }

  function tick() {
    var y = window.scrollY;
    if (y === lastY) return;
    lastY = y;
    if (!enabled) { enabled = true; }
    sync(false);
  }

  // 主路径：轮询（200ms，仅比较一个数字）
  setInterval(tick, 200);

  // 辅助路径：真实滚动事件（若可用则更即时）
  window.addEventListener("scroll", tick, { passive: true });

  // 初始定位：如果 URL 已带 section 锚点，保持一致
  function initFromHash() {
    var h = location.hash;
    if (!h || h === "#" || /^#q-\d+$/.test(h)) return;
    var el = document.getElementById(h.slice(1));
    if (el) { lastY = -1; }
  }
  initFromHash();
  window.addEventListener("hashchange", initFromHash);

  window.__fdeToc = {
    pause: function () { paused = true; },
    resume: function () { paused = false; },
    sync: function () { sync(true); }
  };
})();