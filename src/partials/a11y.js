/* 无障碍增强：给折叠面板补键盘支持与 ARIA 状态 */
(function () {
  "use strict";

  // 1) 跳转链接
  function addSkip() {
    if (document.querySelector(".fde-skip")) return;
    var a = document.createElement("a");
    a.className = "fde-skip";
    a.href = "#main-content";
    a.textContent = "跳到主要内容";
    document.body.insertBefore(a, document.body.firstChild);
    var main = document.querySelector("main") || document.querySelector("section");
    if (main && !main.id) main.id = "main-content";
  }

  // 2) 可折叠元素的键盘与 ARIA
  var SELECTORS = ".q-h,.jd-h,.rk-h,.q-card,.task";

  function sync(el) {
    var card = el.closest(".q,.jd,.rk-item,.q-card");
    var expanded;
    if (card) expanded = card.classList.contains("open");
    else expanded = false;
    if (el.hasAttribute("aria-expanded")) {
      el.setAttribute("aria-expanded", expanded ? "true" : "false");
    }
  }

  function enhance(el) {
    if (el.dataset.acc === "1") return;
    el.dataset.acc = "1";
    el.setAttribute("role", "button");
    el.setAttribute("tabindex", "0");
    el.setAttribute("aria-expanded", "false");
    el.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " " || e.key === "Spacebar") {
        e.preventDefault();
        el.click();
        sync(el);
      }
    });
    el.addEventListener("click", function () {
      setTimeout(function () { sync(el); }, 0);
    });
  }

  function scan() {
    document.querySelectorAll(SELECTORS).forEach(enhance);
  }

  // 3) 动态渲染的内容（题库筛选、计划切换）需要重新扫描
  function observe() {
    var mo = new MutationObserver(function (muts) {
      for (var i = 0; i < muts.length; i++) {
        if (muts[i].addedNodes && muts[i].addedNodes.length) { scan(); return; }
      }
    });
    mo.observe(document.body, { childList: true, subtree: true });
  }

  function init() {
    addSkip();
    scan();
    observe();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();