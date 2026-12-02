# -*- coding: utf-8 -*-
"""第二轮页面改造：新分类、动手项目、工具链、双版本计划。"""
import io

p = 'deploy/fde-learning.html'
s = io.open(p, encoding='utf-8').read()


def rep(old, new, label, count=1):
    global s
    if old in s:
        s = s.replace(old, new, count)
        print("OK   ", label)
    else:
        print("MISS ", label)


# ---------------- 1. CSS ----------------
CSS = '''
  /* 动手项目 */
  .proj-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
  .proj{border:1px solid var(--line);border-radius:11px;background:var(--card);padding:18px 20px;transition:.2s}
  .proj:hover{border-color:var(--pri-b);box-shadow:0 8px 24px rgba(111,78,161,.08)}
  .proj-h{display:flex;align-items:center;gap:8px;margin-bottom:7px;flex-wrap:wrap}
  .proj-no{font-family:var(--mono);font-size:9px;font-weight:700;color:#fff;background:var(--pri);padding:2px 6px;border-radius:4px}
  .proj-h h4{font-size:13.5px;font-weight:700;flex:1;min-width:0}
  .proj-dur{font-family:var(--mono);font-size:9.5px;color:var(--muted2)}
  .proj-goal{font-size:11.5px;color:var(--muted);line-height:1.75;margin-bottom:9px}
  .proj-out{margin:0 0 10px 15px;font-size:11.5px;color:var(--ink2);line-height:1.8}
  .proj-out li{margin-bottom:2px}
  .proj-stack{font-family:var(--mono);font-size:9.5px;color:var(--pri);background:var(--pri-l);padding:4px 8px;border-radius:5px;display:inline-block}

  /* 工具链 */
  .tool-wrap{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
  .tool{border:1px solid var(--line);border-radius:9px;padding:13px 15px;background:#faf9f6}
  .tool h5{font-size:11.5px;font-weight:700;margin-bottom:7px;color:var(--pri)}
  .tool-items{display:flex;flex-wrap:wrap;gap:5px}
  .tool-items span{font-size:10.5px;color:var(--ink2);background:#fff;border:1px solid var(--line);padding:2px 7px;border-radius:4px}

  /* 计划切换 */
  .ptabs{display:flex;gap:8px;margin-bottom:12px;flex-wrap:wrap}
  .ptab{font-family:var(--sans);font-size:12.5px;font-weight:600;padding:9px 18px;border-radius:9px;border:1px solid var(--line2);background:transparent;color:var(--muted);cursor:pointer;transition:.18s;display:flex;align-items:center;gap:8px}
  .ptab span{font-family:var(--mono);font-size:9.5px;font-weight:400;opacity:.7}
  .ptab:hover{border-color:var(--pri);color:var(--pri)}
  .ptab.on{background:var(--pri);border-color:var(--pri);color:#fff}
  .ptab.on span{opacity:.85}
  .pv{font-size:12px;color:var(--muted);line-height:1.8;padding:12px 16px;background:var(--pri-l);border-radius:9px;margin-bottom:18px}
  .pv b{color:#4d3577}

  /* 计划周条目补充 */
  .wk-meta{margin-top:9px;padding-top:8px;border-top:1px dashed var(--line);font-size:11px;color:var(--muted);line-height:1.75}
  .wk-meta b{color:var(--pri);font-weight:600;margin-right:3px}
  .wk-out{display:block;margin-bottom:3px}
  .wk-ref{display:block;color:var(--muted2);font-size:10.5px}
  .wk-ref b{color:var(--muted)}
'''
rep('  /* 服务器启动与样式注入顺序一致，先放通用 */', '', 'css-anchor-probe')  # 探针，不存在则忽略
rep('  /* 笔试题 */', CSS + '\n  /* 笔试题 */', 'css-insert')

# ---------------- 2. 筛选按钮 ----------------
rep('''        <button class="fl" data-cat="code">编码与数据</button>
        <button class="fl" data-cat="behavior">行为与项目</button>''',
    '''        <button class="fl" data-cat="code">编码数据</button>
        <button class="fl" data-cat="behavior">行为</button>
        <button class="fl" data-cat="incident">故障排查</button>
        <button class="fl" data-cat="scenario">场景判断</button>
        <button class="fl" data-cat="codereview">代码审查</button>''', 'filters')

# ---------------- 3. 导航 ----------------
rep('''    <a href="#cert">认证路径</a>
    <a href="#plan">6 周计划</a>''',
    '''    <a href="#projects">动手项目</a>
    <a href="#cert">认证路径</a>
    <a href="#plan">学习计划</a>''', 'nav')

# ---------------- 4. 新增「动手项目与工具链」章节 ----------------
PROJ_SECTION = '''
<!-- 05 动手项目 -->
<section id="projects">
  <div class="wrap">
    <div class="sh rv"><div class="sn">05</div>
      <div><h2>动手项目：六个能拿出去讲的作品</h2>
      <p class="sd">面试官不看「学过什么」，看「做过什么」。这六个项目按难度递进，每个都有<b>可验收的产出</b>——做完再写进简历，比任何证书都有说服力。</p></div>
      <div class="stag">Hands-on Projects</div>
    </div>

    <div class="proj-grid" id="projList"></div>

    <div class="card cp rv" style="margin-top:18px">
      <div style="font-size:13px;font-weight:700;margin-bottom:14px;color:var(--pri)">本地环境清单：一套能跑通全部项目的工具链</div>
      <div class="tool-wrap" id="toolList"></div>
      <div class="note" style="margin-top:14px">
        <b>建议</b>　先把 P1 和 P3 做完——一个证明你会做 RAG，一个证明你会部署，这两项覆盖了 83% 的 FDE 岗位要求。P4 评测体系是差异化加分项，P5 离线交付是私有化项目的门槛。
      </div>
    </div>
  </div>
</section>
'''

rep('<!-- 05 认证 -->', PROJ_SECTION.strip() + '\n\n<!-- 06 认证 -->', 'projects-section')

# ---------------- 5. 章节编号后移 ----------------
rep('<div class="sh rv"><div class="sn">05</div>\n      <div><h2>认证路径：哪些值得考</h2>',
    '<div class="sh rv"><div class="sn">06</div>\n      <div><h2>认证路径：哪些值得考</h2>', 'cert-num')

# ---------------- 6. 重写计划章节 ----------------
OLD_PLAN_START = '<section id="plan">'
i = s.find(OLD_PLAN_START)
j = s.find('</section>', i) + len('</section>')
NEW_PLAN = '''<section id="plan">
  <div class="wrap">
    <div class="sh rv"><div class="sn">07</div>
      <div><h2>学习计划：两个版本，按你的时间选</h2>
      <p class="sd">标准版适合在职、每周 10–12 小时；冲刺版适合脱产或急投，每周 20–24 小时。每周都有<b>验收物</b>，做不出来不要进入下一周。勾选进度按版本分别保存。</p></div>
      <div class="stag">Study Plan</div>
    </div>

    <div class="ptabs rv">
      <button class="ptab on" data-track="std">8 周标准版 <span>每周 10–12 小时</span></button>
      <button class="ptab" data-track="sprint">4 周冲刺版 <span>每周 20–24 小时</span></button>
    </div>
    <div class="pv rv" id="planNote"></div>

    <div class="rp rv"><span class="rp-l">完成进度</span><div class="rp-t"><div class="rp-f" id="rpF"></div></div><span class="rp-n" id="rpN">0 / 0</span></div>

    <div class="card cp rv">
      <div class="plan" id="planList"></div>
    </div>

    <div class="note rv">
      <b>针对你的情况</b>　你有 10 年交付与云背景，<b>W5（推理部署）和 W6（私有化）可以压缩一半时间</b>——K8s、信创、离线交付本来就是你的强项。把省下的时间全部投到 W2（RAG 工程化）和 W3（评测体系），这两块是面试官追问最多、也是你目前最薄弱的地方。
    </div>
  </div>
</section>'''
s = s[:i] + NEW_PLAN + s[j:]
print("OK    plan-section")

# ---------------- 7. 计数更新 ----------------
for a, b, lab in [
    ('72 道面试题（含答题框架与「可能追问」）', '88 道面试题（含难度、答题框架与面试官追问）', 'hero-sub'),
    ('<h2>面试题库：72 道，按考点分类</h2>', '<h2>面试题库：88 道，按考点分类</h2>', 'h2'),
    ('<span class="chip">面试题 <b>72</b> 道</span>', '<span class="chip">面试题 <b>88</b> 道</span>', 'chip'),
    ('报告系列第 4 篇。72 道面试题（含难度标注与追问）、18 道笔试题、20+ 学习资源、书单论文与 6 周复习计划。',
     '报告系列第 4 篇。88 道面试题（含实战题型与追问）、18 道笔试题、6 个动手项目、20+ 学习资源与双版本学习计划。', 'footer'),
]:
    rep(a, b, lab)

io.open(p, 'w', encoding='utf-8').write(s)
print("done")