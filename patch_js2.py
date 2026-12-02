# -*- coding: utf-8 -*-
"""JS: 新分类名、项目/工具链渲染、双版本计划。"""
import io

p = 'deploy/fde-learning.html'
s = io.open(p, encoding='utf-8').read()


def rep(old, new, label):
    global s
    if old in s:
        s = s.replace(old, new, 1)
        print("OK   ", label)
    else:
        print("MISS ", label)


# 1. 分类名补充
rep('var CAT_NAME = { basics:"基础原理", rag:"RAG 工程", agent:"Agent / MCP", infra:"推理部署", deliver:"私有化交付", code:"编码与数据", behavior:"行为与项目" };',
    'var CAT_NAME = { basics:"基础原理", rag:"RAG 工程", agent:"Agent / MCP", infra:"推理部署", deliver:"私有化交付", code:"编码与数据", behavior:"行为与项目", incident:"故障排查", scenario:"场景判断", codereview:"代码审查" };',
    'cat-name')

# 2. 替换计划渲染块
OLD_PLAN_JS_START = '  /* ---------- 计划 ---------- */'
i = s.find(OLD_PLAN_JS_START)
j = s.find('  /* ---------- 滚动与入场 ---------- */')
assert i > 0 and j > i, "plan js anchor missing"

NEW_JS = r'''  /* ---------- 动手项目 ---------- */
  var projList = document.getElementById("projList");
  var DIFF2 = { "基础":"d-basic", "进阶":"d-mid", "高阶":"d-high" };
  projList.innerHTML = DATA.projects.map(function(pj){
    return '<div class="proj">' +
      '<div class="proj-h"><span class="proj-no">' + pj.no + '</span><h4>' + pj.t + '</h4>' +
      '<span class="q-diff ' + (DIFF2[pj.d] || 'd-mid') + '" style="margin:0">' + pj.d + '</span>' +
      '<span class="proj-dur">' + pj.dur + '</span></div>' +
      '<p class="proj-goal">' + pj.goal + '</p>' +
      '<ul class="proj-out">' + pj.out.map(function(o){ return "<li>" + o + "</li>"; }).join("") + '</ul>' +
      '<span class="proj-stack">' + pj.stack + '</span>' +
      '</div>';
  }).join("");

  /* ---------- 工具链 ---------- */
  document.getElementById("toolList").innerHTML = DATA.toolchain.map(function(t){
    return '<div class="tool"><h5>' + t.c + '</h5><div class="tool-items">' +
      t.items.map(function(x){ return "<span>" + x + "</span>"; }).join("") + '</div></div>';
  }).join("");

  /* ---------- 学习计划（双版本） ---------- */
  var planList = document.getElementById("planList");
  var planNote = document.getElementById("planNote");
  var rpF = document.getElementById("rpF");
  var rpN = document.getElementById("rpN");
  var track = "std";
  var boxes = [];
  var KEY_BASE = "fde-plan-v2-";

  function planKey(){ return KEY_BASE + track; }

  function loadTrack(){
    var saved = {};
    try { saved = JSON.parse(localStorage.getItem(planKey()) || "{}") || {}; } catch(e){}
    boxes.forEach(function(b, i){ b.checked = !!saved[i]; });
  }

  function saveTrack(){
    var o = {};
    boxes.forEach(function(b, i){ if (b.checked) o[i] = 1; });
    try { localStorage.setItem(planKey(), JSON.stringify(o)); } catch(e){}
  }

  function updPlan(){
    if (!boxes.length) return;
    var d = boxes.filter(function(b){ return b.checked; }).length;
    rpF.style.width = (d / boxes.length * 100) + "%";
    rpN.textContent = d + " / " + boxes.length;
    document.querySelectorAll(".wk").forEach(function(w){
      var bs = Array.prototype.slice.call(w.querySelectorAll("input"));
      w.classList.toggle("done", bs.length > 0 && bs.every(function(b){ return b.checked; }));
    });
    saveTrack();
  }

  function renderPlan(){
    var P = DATA.plans[track];
    planNote.innerHTML = "<b>" + P.name + "</b>　" + P.note;
    planList.innerHTML = P.weeks.map(function(w, i){
      var ticks = w.t.map(function(t, ti){
        return '<label class="tick"><input type="checkbox" data-k="' + i + '-' + ti + '"><span class="tbox"></span><span class="tx">' + t + '</span></label>';
      }).join("");
      return '<div class="wk"><div class="wk-rail"><div class="wk-dot">' + w.w + '</div></div>' +
        '<div class="wk-body"><div class="wk-head"><h4>' + w.h + '</h4><span class="wk-tag">' + w.w + '</span></div>' +
        '<p class="wk-p">' + w.p + '</p>' + ticks +
        '<div class="wk-meta"><span class="wk-out"><b>验收</b>' + w.out + '</span>' +
        '<span class="wk-ref"><b>对应题</b>' + w.q + '　<b>资源</b>' + w.res + '</span></div>' +
        '</div></div>';
    }).join("");
    boxes = Array.prototype.slice.call(planList.querySelectorAll("input"));
    loadTrack();
    updPlan();
    boxes.forEach(function(b){ b.addEventListener("change", updPlan); });
  }

  renderPlan();

  document.querySelectorAll(".ptab").forEach(function(btn){
    btn.addEventListener("click", function(){
      document.querySelectorAll(".ptab").forEach(function(x){ x.classList.remove("on"); });
      btn.classList.add("on");
      track = btn.dataset.track;
      renderPlan();
    });
  });

'''

s = s[:i] + NEW_JS + s[j:]
print("OK    plan-js")

io.open(p, 'w', encoding='utf-8').write(s)
print("done")