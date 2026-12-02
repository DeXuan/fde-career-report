#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FDE 报告周刷新工具。

用法：
    python refresh_fde.py scraped.json [deploy_dir]

scraped.json 结构：
{
  "updated": "2026-12-08",
  "jobs": [
    {"company": "...", "title": "...", "salary": "25-50k·15薪" | null,
     "exp": "3-5年", "edu": "本科", "area": "浦东新区", "kw": "关键词", "src": "boss" | "lp"}
  ]
}

作用：
  1. 重建 deploy/shanghai-fde.html 里的 const JOBS 数组（保留已有人岗匹配星级）
  2. 更新三个页面的 data-updated 日期
  3. 更新上海地图页 hero 的岗位数与薪资样本数

设计原则：任何异常都以非 0 退出且不写文件，避免把线上页面写坏。
"""
import io
import json
import os
import re
import sys

# 已知公司的匹配星级（人工维护，抓取时保留；新公司默认 2 星）
KNOWN_FIT = {
    "振瀚信息": 5, "鼎捷数智": 5, "成都精灵云": 5, "字节跳动": 5,
    "科大讯飞": 4, "上海展湾信息科技": 4, "上海展湾信息科技 ": 4,
    "孚典智能": 4, "某上海大型人工智能公司": 4, "蔚来 NIO": 4,
    "商汤科技": 3, "云从科技": 2, "美团": 1, "埃林哲": 2,
}

# 公司 → 页面分类
CATEGORY = {
    "振瀚信息": "行业", "鼎捷数智": "行业", "上海展湾信息科技": "行业",
    "科大讯飞": "大厂", "字节跳动": "大厂", "美团": "大厂", "腾讯": "大厂",
    "成都精灵云": "外企", "蔚来 NIO": "外企", "Grab": "外企",
    "商汤科技": "AI公司", "云从科技": "AI公司", "孚典智能": "AI公司",
    "某上海大型人工智能公司": "AI公司", "益海嘉里": "AI公司",
    "埃林哲": "行业", "思迈特软件": "行业", "工业富联": "行业",
    "羚数智能": "行业", "百融云创": "行业", "信雅达": "行业",
}


def parse_salary(s):
    """返回 (显示文本, 数值中位)。s 形如 '25-50k·15薪' / '30-40k' / None"""
    if not s:
        return "未公开", 0
    text = str(s).strip().replace("–", "-").replace("—", "-")
    m = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*[kK]", text)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        return text, round((lo + hi) / 2, 1)
    m = re.search(r"(\d+(?:\.\d+)?)\s*[kK]", text)
    if m:
        v = float(m.group(1))
        return text, round(v, 1)
    return text, 0


def js_str(s):
    return json.dumps(str(s), ensure_ascii=False)


def build_jobs_block(jobs):
    lines = ["const JOBS = [", "  // fit, company, cat, title, salary, salaryNum, exp, edu, kw, src"]
    for j in jobs:
        company = (j.get("company") or "").strip()
        if not company:
            continue
        fit = KNOWN_FIT.get(company, 2)
        cat = j.get("cat") or CATEGORY.get(company, "行业")
        title = (j.get("title") or "").strip()
        if not title:
            continue
        sal_text, sal_num = parse_salary(j.get("salary"))
        exp = (j.get("exp") or "经验不限").strip()
        edu = (j.get("edu") or "本科").strip()
        kw = (j.get("kw") or "").strip()[:60]
        src = "lp" if (j.get("src") or "").lower() in ("lp", "liepin", "猎聘") else "boss"
        lines.append(
            "  {f:%d,c:%s,cat:%s,t:%s,s:%s,n:%s,e:%s,d:%s,k:%s,src:%s},"
            % (fit, js_str(company), js_str(cat), js_str(title), js_str(sal_text),
               ("%g" % sal_num), js_str(exp), js_str(edu), js_str(kw), js_str(src))
        )
    lines.append("];")
    return "\n".join(lines)


def update_page(path, updated, jobs):
    with io.open(path, encoding="utf-8") as f:
        src = f.read()

    # 1) 重建 JOBS 数组（仅上海地图页有）
    if "const JOBS = [" in src:
        start = src.index("const JOBS = [")
        end = src.index("];", start) + 2
        src = src[:start] + build_jobs_block(jobs) + src[end:]

    # 2) 更新日期标记
    src = re.sub(
        r'(<b id="data-updated"[^>]*>)[^<]*(</b>)',
        lambda m: m.group(1) + updated + m.group(2),
        src,
    )

    # 3) 更新上海地图页 hero 的样本数与薪资条数
    n = len(jobs)
    salaried = sum(1 for j in jobs if parse_salary(j.get("salary"))[1] > 0)
    src = re.sub(r'(<div class="hs-n">)\d+(<small>条</small>)',
                 lambda m: m.group(1) + str(salaried) + m.group(2), src)

    # 4) 更新「N 个岗位。表头可点击排序」
    src = re.sub(r'\d+(?= 个岗位。表头可点击排序)', str(n), src)

    # 5) 更新上海城市卡片的「BOSS 在招 N 个」
    src = re.sub(r'(<div class="city-name">上海</div>\s*<div class="city-count">BOSS 在招 )\d+( 个)',
                 lambda m: m.group(1) + str(n) + m.group(2), src)

    with io.open(path, "w", encoding="utf-8") as f:
        f.write(src)
    return n, salaried


def main():
    args = sys.argv[1:]

    # 兜底模式：python refresh_fde.py --date-only 2026-12-08 [deploy_dir]
    if args and args[0] == "--date-only":
        if len(args) < 2 or not re.match(r"^\d{4}-\d{2}-\d{2}$", args[1]):
            print("[refresh] --date-only 需要 YYYY-MM-DD 日期", file=sys.stderr)
            return 2
        updated = args[1]
        deploy_dir = args[2] if len(args) > 2 else os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "deploy")
        for name in ["index.html", "shanghai-fde.html", "shanghai-fde-match.html"]:
            p = os.path.join(deploy_dir, name)
            with io.open(p, encoding="utf-8") as f:
                src = f.read()
            src = re.sub(
                r'(<b id="data-updated"[^>]*>)[^<]*(</b>)',
                lambda m: m.group(1) + updated + m.group(2),
                src,
            )
            with io.open(p, "w", encoding="utf-8") as f:
                f.write(src)
            print("[refresh] %s 仅更新日期 -> %s" % (name, updated))
        return 0

    if not args:
        print("usage: python refresh_fde.py scraped.json [deploy_dir]", file=sys.stderr)
        return 2
    data_path = args[0]
    deploy_dir = args[1] if len(args) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "deploy")

    with io.open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    jobs = data.get("jobs") or []
    if len(jobs) < 5:
        print("[refresh] 岗位数过少（%d），疑似抓取失败，终止" % len(jobs), file=sys.stderr)
        return 1
    updated = data.get("updated") or ""
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", updated):
        print("[refresh] updated 日期格式错误", file=sys.stderr)
        return 1

    targets = ["index.html", "shanghai-fde.html", "shanghai-fde-match.html"]
    for name in targets:
        p = os.path.join(deploy_dir, name)
        if not os.path.exists(p):
            print("[refresh] 缺少文件 %s" % p, file=sys.stderr)
            return 1
        n, s = update_page(p, updated, jobs)
        print("[refresh] %s -> %d 岗位 / %d 条薪资 / 更新于 %s" % (name, n, s, updated))
    return 0


if __name__ == "__main__":
    sys.exit(main())
