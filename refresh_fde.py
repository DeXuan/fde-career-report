#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FDE 报告周刷新工具（v2：基于 src/data + 构建）。

用法：
    python refresh_fde.py scraped.json          # 更新岗位数据 + 日期，并重新构建
    python refresh_fde.py --date-only 2026-12-08  # 只更新日期（抓取失败时兜底）

scraped.json 结构：
{
  "updated": "2026-12-08",
  "jobs": [
    {"company": "...", "title": "...", "salary": "25-50k·15薪" | null,
     "exp": "3-5年", "edu": "本科", "area": "浦东新区", "kw": "关键词", "src": "boss" | "lp"}
  ]
}

设计原则：任何异常都以非 0 退出且不写文件，避免把线上页面写坏。
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, 'src', 'data')
PAGES = os.path.join(ROOT, 'src', 'pages')

# 已知公司的匹配星级（人工维护；新公司默认 2 星）
KNOWN_FIT = {
    "振瀚信息": 5, "鼎捷数智": 5, "成都精灵云": 5, "字节跳动": 5,
    "科大讯飞": 4, "上海展湾信息科技": 4, "孚典智能": 4,
    "某上海大型人工智能公司": 4, "蔚来 NIO": 4,
    "商汤科技": 3, "云从科技": 2, "美团": 1, "埃林哲": 2,
}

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
    if not s:
        return "未公开", 0
    text = str(s).strip().replace("–", "-").replace("—", "-")
    m = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*[kK]", text)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        return text, round((lo + hi) / 2, 1)
    m = re.search(r"(\d+(?:\.\d+)?)\s*[kK]", text)
    if m:
        return text, round(float(m.group(1)), 1)
    return text, 0


def to_site_schema(jobs):
    out = []
    for j in jobs:
        company = (j.get("company") or "").strip()
        title = (j.get("title") or "").strip()
        if not company or not title:
            continue
        sal_text, sal_num = parse_salary(j.get("salary"))
        out.append({
            "f": KNOWN_FIT.get(company, 2),
            "c": company,
            "cat": j.get("cat") or CATEGORY.get(company, "行业"),
            "t": title,
            "s": sal_text,
            "n": sal_num,
            "e": (j.get("exp") or "经验不限").strip(),
            "d": (j.get("edu") or "本科").strip(),
            "k": (j.get("kw") or "").strip()[:60],
            "src": "lp" if (j.get("src") or "").lower() in ("lp", "liepin", "猎聘") else "boss",
        })
    return out


def update_dates(updated):
    n = 0
    for name in ("index.html", "shanghai-fde.html", "shanghai-fde-match.html"):
        p = os.path.join(PAGES, name)
        s = io.open(p, encoding="utf-8").read()
        new = re.sub(r'(<b id="data-updated"[^>]*>)[^<]*(</b>)',
                     lambda m: m.group(1) + updated + m.group(2), s)
        if new != s:
            io.open(p, "w", encoding="utf-8").write(new)
            n += 1
    return n


def build():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "src", "build.py")],
                       cwd=ROOT, capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
    return r.returncode


def main():
    args = sys.argv[1:]

    # 兜底：只更新日期
    if args and args[0] == "--date-only":
        if len(args) < 2 or not re.match(r"^\d{4}-\d{2}-\d{2}$", args[1]):
            print("[refresh] --date-only 需要 YYYY-MM-DD 日期", file=sys.stderr)
            return 2
        updated = args[1]
        n = update_dates(updated)
        print("[refresh] 仅更新日期 -> %s（%d 个页面）" % (updated, n))
        return build()

    if not args:
        print("usage: python refresh_fde.py scraped.json | --date-only YYYY-MM-DD", file=sys.stderr)
        return 2

    with io.open(args[0], encoding="utf-8") as f:
        data = json.load(f)
    jobs = data.get("jobs") or []
    if len(jobs) < 5:
        print("[refresh] 岗位数过少（%d），疑似抓取失败，终止" % len(jobs), file=sys.stderr)
        return 1
    updated = data.get("updated") or ""
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", updated):
        print("[refresh] updated 日期格式错误", file=sys.stderr)
        return 1

    site_jobs = to_site_schema(jobs)
    if len(site_jobs) < 5:
        print("[refresh] 有效岗位过少（%d），终止" % len(site_jobs), file=sys.stderr)
        return 1

    os.makedirs(DATA, exist_ok=True)
    tmp = os.path.join(DATA, "jobs-shanghai.json.tmp")
    with io.open(tmp, "w", encoding="utf-8") as f:
        json.dump(site_jobs, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(DATA, "jobs-shanghai.json"))

    update_dates(updated)
    print("[refresh] 写入 %d 个岗位，日期 %s" % (len(site_jobs), updated))
    return build()


if __name__ == "__main__":
    sys.exit(main())