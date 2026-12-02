#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FDE 报告站构建脚本。

职责：
  1. 把 src/data/learning.json 注入 src/pages/fde-learning.html
  2. 为四个页面注入共享的搜索索引、搜索界面、无障碍脚本
  3. 产出到 deploy/（保持每页自包含，可离线打开）
  4. 构建期校验：内部链接、必需标记、占位符残留、JSON 合法性

用法：python src/build.py [--out deploy]
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
PAGES = os.path.join(SRC, "pages")
DATA = os.path.join(SRC, "data")
PARTIALS = os.path.join(SRC, "partials")

PAGE_FILES = ["index.html", "shanghai-fde.html", "shanghai-fde-match.html", "fde-learning.html"]
PAGE_SHORT = {
    "index.html": "四城全景",
    "shanghai-fde.html": "上海地图",
    "shanghai-fde-match.html": "匹配诊断",
    "fde-learning.html": "题库资源",
}
LEARN = "fde-learning.html"


# ---------- 工具 ----------
def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


TAG_RE = re.compile(r"<[^>]+>")


def strip_html(s):
    s = re.sub(r"<pre[\s\S]*?</pre>", " [代码] ", s or "")
    s = TAG_RE.sub("", s)
    s = (s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
         .replace("&quot;", '"').replace("&#39;", "'").replace("&nbsp;", " "))
    return re.sub(r"\s+", " ", s).strip()


# ---------- 搜索索引 ----------
def build_index(pages_html, learning):
    idx = []

    for name, html in pages_html.items():
        for m in re.finditer(r'<section id="([^"]+)"', html):
            sid = m.group(1)
            tail = html[m.end():m.end() + 3000]
            h2 = re.search(r"<h2[^>]*>(.*?)</h2>", tail, re.S)
            if not h2:
                continue
            title = strip_html(h2.group(1))
            if not title:
                continue
            idx.append([
                title[:48],
                "%s#%s" % (name, sid),
                "章节 · " + PAGE_SHORT.get(name, name),
                "",
            ])

    cat_name = {
        "basics": "基础原理", "rag": "RAG 工程", "agent": "Agent/MCP", "infra": "推理部署",
        "deliver": "私有化交付", "code": "编码数据", "behavior": "行为与项目",
        "incident": "故障排查", "scenario": "场景判断", "codereview": "代码审查",
    }
    for i, q in enumerate(learning.get("questions", [])):
        idx.append([
            strip_html(q.get("q", ""))[:48],
            "%s#q-%d" % (LEARN, i),
            "面试题 · " + cat_name.get(q.get("cat"), ""),
            (q.get("k", "") + " " + strip_html(q.get("a", ""))[:40]).strip(),
        ])

    for pj in learning.get("projects", []):
        idx.append([
            ("%s %s" % (pj.get("no", ""), pj.get("t", "")))[:64],
            "%s#projects" % LEARN,
            "动手项目",
            strip_html(pj.get("goal", ""))[:40],
        ])

    for name, html in pages_html.items():
        for m in re.finditer(r'<a class="res" href="([^"]+)"[\s\S]{0,400}?<div class="res-t">([^<]+)</div>', html):
            idx.append([
                m.group(2).strip()[:64],
                "%s#sites" % name,
                "学习资源",
                m.group(1)[:40],
            ])

    # 去重（同标题同链接）
    seen, out = set(), []
    for it in idx:
        key = (it[0], it[1])
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out



PAGE_META = {
    "index.html": ("FDE 岗位市场分析：郑州 / 北京 / 上海 / 深圳四城对比与转岗路线",
                   "基于 BOSS 直聘与猎聘实时抓取的 39 个 FDE 岗位与 30 条薪资，拆解能力模型、经验年限、薪资结构与 90 天学习路线。"),
    "shanghai-fde.html": ("上海 FDE 岗位深度地图：40 条薪资样本与 37 个在招岗位",
                          "上海专项：四类雇主地图、薪资分布、在招岗位清单与四份 JD 逐条拆解，标注哪些是伪 FDE。"),
    "shanghai-fde-match.html": ("FDE 岗位匹配度诊断：16 份 JD 逐条对照能力画像",
                                "把 16 份上海 FDE 岗位 JD 拆成 80+ 条需求，按 10 年经验校准，输出匹配度排序与投递计划。"),
    "fde-learning.html": ("FDE 面试题库与学习资源：118 道题、75 条资源与双版本学习计划",
                          "118 道 FDE 面试题（含故障排查、场景判断、代码审查）、18 道笔试题、6 个动手项目、75 条学习资源与 8 周/4 周学习计划。"),
}


def inject_seo(html, name):
    title, desc = PAGE_META.get(name, ("FDE 报告", "FDE 岗位研究"))
    extra = []
    if 'name="description"' not in html:
        extra.append('<meta name="description" content="%s">' % esc_html(desc))
    if 'application/ld+json' not in html:
        import json as _json
        ld = {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": title,
            "description": desc,
            "inLanguage": "zh-CN",
            "isPartOf": {"@type": "WebSite", "name": "FDE 职业研究报告"},
        }
        extra.append('<script type="application/ld+json">%s</script>'
                     % _json.dumps(ld, ensure_ascii=False))
    if 'name="robots"' not in html:
        extra.append('<meta name="robots" content="index,follow">')
    if extra:
        block = "\n".join(extra) + "\n"
        html = html.replace("</head>", block + "</head>", 1)
    return html


# ---------- 注入 ----------
SEARCH_CSS_MARK = '<style id="fde-search-css">'
A11Y_JS_MARK = "/* 无障碍增强"


def inject_base(html, base_css):
    if "fde-base" in html:
        return html
    block = '<style id="fde-base">\n' + base_css + "\n</style>"
    if "<head>" in html:
        return html.replace("<head>", "<head>" + block, 1)
    return html


def inject(html, index_json, search_css, search_js, a11y_js, toc_js):
    if "fde-search-css" not in html:
        block = (
            '<style id="fde-search-css">\n' + search_css + "\n</style>\n"
            '<script type="application/json" id="fde-search-index">' + index_json + "</script>\n"
            "<script>/* fde-search */\n" + search_js + "\n</script>\n"
            "<script>/* fde-a11y */\n" + a11y_js + "\n</script>\n"
            "<script>/* fde-toc */\n" + toc_js + "\n</script>\n"
        )
        html = html.replace("</body>", block + "</body>")
    return html


# ---------- 校验 ----------
def validate(out_dir, pages_html, learning):
    errors, warns = [], []
    files = set(os.listdir(out_dir))

    if len(learning.get("questions", [])) < 50:
        errors.append("题库数量异常：%d" % len(learning.get("questions", [])))

    for name, html in pages_html.items():
        # 内部链接
        for href in re.findall(r'href="([^"#?]+\.html)(?:[#?][^"]*)?"', html):
            if href.startswith(("http://", "https://")):
                continue
            if href not in files:
                errors.append("%s 引用了不存在的文件：%s" % (name, href))
        # 必需标记
        for token in ("series-bar", "data-updated"):
            if token not in html:
                errors.append("%s 缺少必需标记：%s" % (name, token))
        # 站点注入防冲突
        if ".v2-toc{display:none" not in html:
            warns.append("%s 缺少悬浮目录隐藏规则" % name)
        # 占位符残留
        if "@@" in html:
            errors.append("%s 存在未替换的占位符" % name)
        # 搜索注入
        if "fde-search-index" not in html:
            errors.append("%s 未注入搜索索引" % name)
        # h1 唯一
        if len(re.findall(r"<h1", html)) != 1:
            errors.append("%s 的 h1 数量不为 1" % name)

    # 学习页数据可解析
    m = re.search(r'id="fde-study-data">(.*?)</script>', pages_html[LEARN], re.S)
    if not m:
        errors.append("学习页缺少数据块")
    else:
        try:
            json.loads(m.group(1))
        except Exception as e:
            errors.append("学习页数据 JSON 解析失败：%s" % e)

    return errors, warns


# ---------- 扩展资源渲染 ----------
RES_GROUPS = [
    ("courses", "课程", "系统补齐理论", "01"),
    ("communities", "社区与资讯", "中文技术社区，保持信息更新", "02"),
    ("books", "书籍", "建立体系，不必读完", "03"),
    ("tools", "工具链", "按用途分类，按需选用", "04"),
    ("papers", "论文", "理解原理，优先看检索与 Agent", "05"),
]


def esc_html(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def render_resources(extra):
    if not extra:
        return ""
    parts = []
    for key, label, sub, no in RES_GROUPS:
        items = extra.get(key) or []
        if not items:
            continue
        cards = []
        for it in items:
            title = esc_html(it.get("t", ""))
            desc = esc_html(it.get("d", ""))
            url = it.get("u")
            meta = []
            for f in ("lv", "cat", "a", "y"):
                if it.get(f):
                    meta.append(esc_html(it[f]))
            meta_s = esc_html(" · ".join(str(x) for x in meta))
            if url:
                cards.append(
                    '<a class="res" href="%s" target="_blank" rel="noopener noreferrer">'
                    '<div class="res-t">%s</div><div class="res-d">%s</div>'
                    '<div class="res-u">%s</div></a>' % (esc_html(url), title, desc, meta_s or esc_html(url))
                )
            else:
                cards.append(
                    '<div class="res" style="cursor:default">'
                    '<div class="res-t" style="padding-right:0">%s</div>'
                    '<div class="res-d">%s</div><div class="res-u">%s</div></div>' % (title, desc, meta_s)
                )
        head = ('<div class="res-group"><h3><i>%s</i>%s'
                '<span style="font-weight:400;color:var(--muted2);font-size:11px;margin-left:6px">'
                '%s · %d 条</span></h3>' % (no, label, sub, len(items)))
        parts.append(head + '<div class="res-grid">' + "".join(cards) + '</div></div>')

    intro = ('<section id="extra">'
             '<div class="wrap">'
             '<div class="sh rv"><div class="sn">08</div>'
             '<div><h2>扩展资源库：64 条精选</h2>'
             '<p class="sd">在原有 20 个核心资源之外，'
             '补充课程、中文社区、书籍、'
             '工具链与论文。工具按检索 / '
             '编排 / 评测 / 部署 / 观测分类，'
             '可直接对应到动手项目。</p></div>'
             '<div class="stag">Extended Library</div></div>'
             '<div class="card cp rv">')
    return intro + "".join(parts) + '</div></div></section>'


def main():
    out_dir = os.path.join(ROOT, "deploy")
    if "--out" in sys.argv:
        out_dir = os.path.abspath(sys.argv[sys.argv.index("--out") + 1])

    learning = json.loads(read(os.path.join(DATA, "learning.json")))
    # 兼容旧字段：plan（6周）已被 plans 取代
    learning.pop("plan", None)

    jobs_path = os.path.join(DATA, "jobs-shanghai.json")
    jobs = json.loads(read(jobs_path)) if os.path.exists(jobs_path) else []
    jobs_json = json.dumps(jobs, ensure_ascii=False, separators=(",", ":"))

    extra_path = os.path.join(DATA, "resources-extra.json")
    extra = json.loads(read(extra_path)) if os.path.exists(extra_path) else None
    extra_html = render_resources(extra)

    search_css = read(os.path.join(PARTIALS, "search.css"))
    search_js = read(os.path.join(PARTIALS, "search.js"))
    a11y_js = read(os.path.join(PARTIALS, "a11y.js"))
    toc_js = read(os.path.join(PARTIALS, "toc.js"))
    base_css = read(os.path.join(PARTIALS, "base.css"))

    raw_pages = {}
    for name in PAGE_FILES:
        raw_pages[name] = read(os.path.join(PAGES, name))

    index = build_index(raw_pages, learning)
    index_json = json.dumps({"v": 1, "i": index}, ensure_ascii=False, separators=(",", ":"))

    out_pages = {}
    for name in PAGE_FILES:
        html = raw_pages[name]
        if name == LEARN:
            html = html.replace("@@LEARNING_DATA@@",
                                json.dumps(learning, ensure_ascii=False, separators=(",", ":")))
            html = html.replace("<!-- @@RESOURCES_EXTRA@@ -->", extra_html)
        if "@@JOBS_SHANGHAI@@" in html:
            html = html.replace("@@JOBS_SHANGHAI@@", jobs_json)
        html = inject_base(html, base_css)
        html = inject_seo(html, name)
        html = inject(html, index_json, search_css, search_js, a11y_js, toc_js)
        out_pages[name] = html
        write(os.path.join(out_dir, name), html)

    errors, warns = validate(out_dir, out_pages, learning)

    print("=" * 56)
    print("构建完成：%d 页 → %s" % (len(out_pages), out_dir))
    for name in PAGE_FILES:
        kb = len(out_pages[name].encode("utf-8")) / 1024
        print("  %-28s %7.1f KB" % (name, kb))
    print("搜索索引：%d 条，%.1f KB" % (len(index), len(index_json.encode("utf-8")) / 1024))
    print("题库：%d 题 · 项目 %d · 计划 %d 套" % (
        len(learning.get("questions", [])),
        len(learning.get("projects", [])),
        len(learning.get("plans", {})),
    ))
    if warns:
        print("\n警告 %d 条：" % len(warns))
        for w in warns:
            print("  ! " + w)
    if errors:
        print("\n错误 %d 条：" % len(errors))
        for e in errors:
            print("  x " + e)
        return 1
    print("\n校验通过 ✓")
    return 0


if __name__ == "__main__":
    sys.exit(main())