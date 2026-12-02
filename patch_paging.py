# -*- coding: utf-8 -*-
"""多选题渲染 + 题库分批渲染（首屏压缩）。"""
import io

P = 'src/pages/fde-learning.html'
s = io.open(P, encoding='utf-8').read()


def rep(old, new, label):
    global s
    assert old in s, "anchor missing: " + label
    s = s.replace(old, new, 1)
    print("OK", label)


# ---------- 1. 多选题渲染 ----------
rep('''  /* 排序题 */''',
'''  /* ---------- 多选题 ---------- */
  var mcqMulti = document.getElementById("mcqMultiList");
  var multiPicks = {};

  function renderMulti(){
    mcqMulti.innerHTML = DATA.mcqMulti.map(function(m, i){
      var opts = m.o.map(function(t, j){
        var cls = "opt clickable" + (multiPicks[i] === j ? " picked" : "");
        return '<div class="' + cls + '" data-mi="' + i + '" data-j="' + j + '">' + "ABCD"[j] + '. ' + t + '</div>';
      }).join("");
      return '<div class="ex-item"><div class="ex-q"><span>M' + (i+1) + '</span>' + m.q + ' <span style="color:var(--pri);font-size:10px">（多选）</span></div>' +
        '<div class="opts">' + opts + '</div>' +
        '<button class="qact multi-check" data-mi="' + i + '">提交本题</button>' +
        '<div class="ans" id="mans-' + i + '" style="display:none"><b>正确答案：' + m.r.map(function(r){ return "ABCD"[r]; }).join("") + '</b>　' + m.a + '</div></div>';
    }).join("");
  }
  renderMulti();

  mcqMulti.addEventListener("click", function(e){
    var opt = e.target.closest(".opt.clickable");
    if (!opt) return;
    var mi = Number(opt.dataset.mi), j = Number(opt.dataset.j);
    multiPicks[mi] = j;
    mcqMulti.querySelectorAll('.opt[data-mi="' + mi + '"]').forEach(function(x){
      x.classList.toggle("picked", Number(x.dataset.j) === j);
    });
  });

  mcqMulti.addEventListener("click", function(e){
    var btn = e.target.closest(".multi-check");
    if (!btn) return;
    var mi = Number(btn.dataset.mi);
    var m = DATA.mcqMulti[mi];
    var picked = multiPicks[mi];
    var ok = picked !== undefined && picked === m.r;
    var box = document.getElementById("mans-" + mi);
    if (box) box.style.display = "block";
    btn.textContent = ok ? "正确 ✓" : "有误 ✗";
    btn.style.color = ok ? "var(--ok)" : "var(--bad)";
    mcqMulti.querySelectorAll('.opt[data-mi="' + mi + '"]').forEach(function(x){
      var j = Number(x.dataset.j);
      x.classList.toggle("right", j === m.r);
      x.classList.toggle("wrong", picked !== undefined && j === picked && j !== m.r);
    });
  });

  /* 排序题 */''', 'multi-js')

# ---------- 2. 首屏分批渲染 ----------
rep('''  var state = { cat: "all", kw: "", st: "all" };
  var openSet = {};''',
'''  var PAGE_SIZE = 30;
  var state = { cat: "all", kw: "", st: "all", limit: 30 };
  var openSet = {};''', 'pagesize-var')

rep('''    qList.innerHTML = items.map(function(q, i){''',
'''    var shown = items.slice(0, state.limit);
    var more = items.length > state.limit;
    qList.innerHTML = shown.map(function(q, i){''', 'slice')

# renderQ 结尾：在 `}).join("");` 与 `qStats` 之间插「加载更多」
rep('''        '</div></div></div>';
    }).join("");
  }

  renderQ();
  paintStats();''',
'''        '</div></div></div>';
    }).join("");

    if (more){
      qList.innerHTML += '<div style="text-align:center;padding:16px"><button id="qMore" class="qact" style="padding:8px 22px">加载更多（剩余 ' + (items.length - state.limit) + ' 题）</button></div>';
    }
  }

  renderQ();
  paintStats();

  qList.addEventListener("click", function(e){
    if (e.target.closest("#qMore")){
      state.limit += PAGE_SIZE;
      renderQ();
    }
  });''', 'more-button')

# 3) 深链时确保目标可见
rep('''    openSet[q.__id] = 1;
    renderQ();
    var el = qList.querySelector("#q-" + idx);''',
'''    openSet[q.__id] = 1;
    state.limit = DATA.questions.length;
    renderQ();
    var el = qList.querySelector("#q-" + idx);''', 'deeplink-limit')

# 4) 随机抽题同样放开
rep('''  document.getElementById("qRandom").addEventListener("click", function(){
    var items = filtered();
    if (!items.length) return;
    var q = items[Math.floor(Math.random() * items.length)];
    openSet[q.__id] = 1;
    renderQ();''',
'''  document.getElementById("qRandom").addEventListener("click", function(){
    var items = filtered();
    if (!items.length) return;
    var q = items[Math.floor(Math.random() * items.length)];
    openSet[q.__id] = 1;
    state.limit = DATA.questions.length;
    renderQ();''', 'random-limit')

# 5) 状态/分类切换时重置 limit
rep('''      state.cat = b.dataset.cat;
      renderQ();
    });
  });

  document.querySelectorAll("#qStatusBar .fl").forEach(function(b){
    b.addEventListener("click", function(){
      document.querySelectorAll("#qStatusBar .fl").forEach(function(x){ x.classList.remove("on"); });
      b.classList.add("on");
      state.st = b.dataset.st;
      renderQ();
    });
  });''',
'''      state.cat = b.dataset.cat;
      state.limit = 30;
      renderQ();
    });
  });

  document.querySelectorAll("#qStatusBar .fl").forEach(function(b){
    b.addEventListener("click", function(){
      document.querySelectorAll("#qStatusBar .fl").forEach(function(x){ x.classList.remove("on"); });
      b.classList.add("on");
      state.st = b.dataset.st;
      state.limit = 30;
      renderQ();
    });
  });''', 'limit-reset')

# 6) 搜索输入重置 limit
rep('''  qSearch.addEventListener("input", function(){
    state.kw = qSearch.value;
    renderQ();
  });''',
'''  qSearch.addEventListener("input", function(){
    state.kw = qSearch.value;
    state.limit = 30;
    renderQ();
  });''', 'search-limit')

io.open(P, 'w', encoding='utf-8').write(s)
print('done')