#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FDE 静态报告站 Playwright 冒烟测试。

用法:
    python tests/test_pages.py

流程:
    1. 用内置 http.server 在 127.0.0.1:8799 托管 ../deploy
    2. Playwright sync API + Chromium 逐页检查
    3. 纯 assert + 自统计, 不依赖 pytest
    4. 有 FAIL 时退出码为 1
"""

import json
import re
import sys
import threading
import urllib.parse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("ERROR: 未安装 playwright。请先执行: pip install playwright")
    print("       并安装浏览器: python -m playwright install chromium")
    sys.exit(2)

DEPLOY_DIR = Path(__file__).resolve().parent.parent / "deploy"
HOST = "127.0.0.1"
PORT = 8799
DATA_FILE = DEPLOY_DIR.parent / "src" / "data" / "learning.json"
try:
    LEARNING_DATA = json.loads(DATA_FILE.read_text(encoding="utf-8"))
except Exception:
    LEARNING_DATA = {"questions": []}
NQ = len(LEARNING_DATA.get("questions", [])) or 88
CAT_COUNT = {}
for _q in LEARNING_DATA.get("questions", []):
    CAT_COUNT[_q.get("cat")] = CAT_COUNT.get(_q.get("cat"), 0) + 1

BASE_URL = f"http://{HOST}:{PORT}"

PAGES = [
    "index.html",
    "shanghai-fde.html",
    "shanghai-fde-match.html",
    "fde-learning.html",
]

SERIES_HREFS = [
    "index.html",
    "shanghai-fde.html",
    "shanghai-fde-match.html",
    "fde-learning.html",
]


class QuietHandler(SimpleHTTPRequestHandler):
    """静态文件服务, 不向控制台刷访问日志。"""

    def log_message(self, fmt, *args):
        pass


class Runner:
    """逐条执行 assert, 统计 PASS/FAIL。"""

    def __init__(self):
        self.total = 0
        self.passed = 0
        self.failed = 0

    def check(self, desc, fn):
        self.total += 1
        try:
            fn()
        except AssertionError as exc:
            self.failed += 1
            print(f"FAIL {self.total:03d} {desc}")
            message = str(exc) or "断言失败"
            for line in message.splitlines():
                print(f"     {line}")
        except Exception as exc:  # 浏览器/选择器异常也计为 FAIL, 继续跑后续用例
            self.failed += 1
            print(f"FAIL {self.total:03d} {desc}")
            print(f"     异常 {type(exc).__name__}: {exc}")
        else:
            self.passed += 1
            print(f"PASS {self.total:03d} {desc}")

    def summary(self):
        print()
        print(f"TOTAL {self.total} PASS {self.passed} FAIL {self.failed}")
        return 1 if self.failed else 0


def eq(actual, expected, label):
    assert actual == expected, f"{label}: 期望={expected!r}, 实际={actual!r}"


def start_server():
    handler = partial(QuietHandler, directory=str(DEPLOY_DIR))
    try:
        httpd = ThreadingHTTPServer((HOST, PORT), handler)
    except OSError as exc:
        print(f"ERROR: 无法监听 {HOST}:{PORT}: {exc}")
        print("       请先关闭占用该端口的进程后重试。")
        raise SystemExit(2)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def click_center(page, selector):
    """滚动到视口中间再点击, 避免固定导航栏挡住元素。"""
    locator = page.locator(selector).first
    locator.evaluate("el => el.scrollIntoView({block:'center', inline:'nearest'})")
    locator.click()


def find_missing_html_links(html):
    """返回 <a href="*.html"> 中指向不存在本地文件的链接。"""
    missing = []
    root = DEPLOY_DIR.resolve()
    pattern = r'<a\b[^>]*?\bhref\s*=\s*["\']([^"\']+)["\']'
    for raw in re.findall(pattern, html, re.I):
        parsed = urllib.parse.urlparse(raw)
        if parsed.scheme or parsed.netloc:
            continue
        path = urllib.parse.unquote(parsed.path)
        if not path.lower().endswith(".html"):
            continue
        target = (DEPLOY_DIR / path.lstrip("/")).resolve()
        try:
            target.relative_to(root)
        except ValueError:
            missing.append(f"{raw} (超出 deploy 目录)")
            continue
        if not target.is_file():
            missing.append(raw)
    return missing


def collect_errors(page):
    """注册 pageerror / console.error 监听, 返回错误列表(过滤 favicon 404)。"""
    errors = []

    def on_pageerror(exc):
        errors.append(f"pageerror: {exc}")

    def on_console(msg):
        if msg.type != "error":
            return
        location = msg.location or {}
        url = location.get("url", "") if isinstance(location, dict) else ""
        blob = f"{msg.text} {url}".lower()
        if "favicon" in blob:
            return
        suffix = f" [{url}]" if url else ""
        errors.append(f"console.error: {msg.text}{suffix}")

    page.on("pageerror", on_pageerror)
    page.on("console", on_console)
    return errors


def run_learning_checks(page, runner):
    """fde-learning.html 的交互与内容检查。"""
    page_name = "fde-learning.html"

    def q_cards():
        eq(page.locator("#qList .q").count(), 30, "#qList .q 首屏卡片数量（分批渲染）")

    runner.check(f"{page_name} 题库首屏卡片数量 == 30", q_cards)

    def cat_buttons():
        eq(page.locator("#qFilters .fl").count(), 11, "#qFilters .fl 分类按钮数量")

    runner.check(f"{page_name} 分类按钮数量 == 11 (全部 + 10 类)", cat_buttons)

    def filter_incident():
        click_center(page, '#qFilters .fl[data-cat="incident"]')
        eq(page.locator("#qList .q").count(), CAT_COUNT.get("incident", 6), "故障排查分类卡片数量")

    runner.check(f"{page_name} 点击「故障排查」后卡片数 == 6", filter_incident)

    def search_mcp():
        click_center(page, '#qFilters .fl[data-cat="all"]')
        page.fill("#qSearch", "MCP")
        count = page.locator("#qList .q").count()
        assert 0 < count < 88, f"MCP 搜索结果卡片数量: 期望 0 < n < 88, 实际 n={count}"

    runner.check(f"{page_name} 搜索 MCP 后 0 < 卡片数 < 88", search_mcp)

    def toggle_open():
        click_center(page, "#qList .q-h")
        classes = page.locator("#qList .q").first.get_attribute("class") or ""
        assert "open" in classes.split(), (
            f"点击 .q-h 后卡片类名: 期望包含 open, 实际 class={classes!r}"
        )

    runner.check(f"{page_name} 点击第一张卡片 .q-h 后获得 open 类", toggle_open)

    def state_cycle():
        """三态循环：未学 → 不熟 → 已掌握 → 重置"""
        page.evaluate("localStorage.removeItem('fde-q-state-v1')")
        page.reload(wait_until="load")
        page.wait_for_timeout(300)

        click_center(page, "#q-0 .q-st")
        cls = page.locator("#q-0").get_attribute("class") or ""
        assert "is-weak" in cls.split(), f"第一次点击后期望 is-weak, 实际={cls!r}"
        eq(page.locator("#q-0 .q-st").inner_text().strip(), "★", "不熟图标")
        eq(page.locator("#stWeak").inner_text().strip(), "1", "不熟计数")

        click_center(page, "#q-0 .q-st")
        cls = page.locator("#q-0").get_attribute("class") or ""
        assert "is-mastered" in cls.split(), f"第二次点击后期望 is-mastered, 实际={cls!r}"
        eq(page.locator("#q-0 .q-st").inner_text().strip(), "✓", "已掌握图标")
        eq(page.locator("#qProgNum").inner_text().strip(), f"1 / {NQ}", "掌握进度")

        click_center(page, "#q-0 .q-st")
        cls = (page.locator("#q-0").get_attribute("class") or "").strip()
        eq(cls, "q", "重置后卡片类名")
        eq(page.locator("#qProgNum").inner_text().strip(), f"0 / {NQ}", "重置后进度")

    runner.check(f"{page_name} 掌握状态三态循环（未学→不熟→已掌握→重置）", state_cycle)

    def status_filters():
        click_center(page, "#q-0 .q-st")
        click_center(page, "#q-0 .q-st")  # 已掌握
        click_center(page, "#q-1 .q-st")  # 不熟
        click_center(page, '#qStatusBar .fl[data-st="weak"]')
        eq(page.locator("#qList .q").count(), 1, "不熟筛选结果数")
        click_center(page, '#qStatusBar .fl[data-st="mastered"]')
        eq(page.locator("#qList .q").count(), 1, "已掌握筛选结果数")
        click_center(page, '#qStatusBar .fl[data-st="due"]')
        assert page.locator("#qList .q").count() >= 1, "今日待复习应为空"
        click_center(page, '#qStatusBar .fl[data-st="all"]')
        # 分批渲染：先点「加载更多」直到全部显示
        for _ in range(10):
            more = page.locator("#qMore")
            if not more.count() or not more.is_visible():
                break
            more.click()
            page.wait_for_timeout(120)
        eq(page.locator("#qList .q").count(), NQ, "恢复全部后的卡片数")

    runner.check(f"{page_name} 状态筛选（不熟/已掌握/待复习/全部）", status_filters)

    def progress_dashboard():
        m = int(page.locator("#lgM").inner_text().strip())
        w = int(page.locator("#lgW").inner_text().strip())
        n = int(page.locator("#lgN").inner_text().strip())
        eq(m + w + n, NQ, "看板四项之和应等于总题数")
        pct = page.evaluate("() => document.getElementById('qProgFill').style.width")
        expect = f"{round(m / NQ * 100)}%"
        eq(pct, expect, "进度条宽度")

    runner.check(f"{page_name} 进度看板数值自洽", progress_dashboard)

    def state_persistence():
        page.reload(wait_until="load")
        page.wait_for_timeout(300)
        eq(page.locator("#q-0 .q-st").inner_text().strip(), "✓", "刷新后已掌握状态")
        eq(page.locator("#q-1 .q-st").inner_text().strip(), "★", "刷新后不熟状态")

    runner.check(f"{page_name} 掌握状态刷新后保留", state_persistence)

    def due_downgrade():
        page.evaluate(
            "() => localStorage.setItem('fde-q-state-v1', JSON.stringify("
            "{'0': {s: 2, box: 2, due: '2026-01-01'}}))"
        )
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        eq(page.locator("#q-0 .q-duechip").count(), 1, "到期徽标数量")
        eq(page.locator("#stDue").inner_text().strip(), "1", "今日待复习计数")
        click_center(page, "#q-0 .q-st")
        eq(page.locator("#q-0 .q-st").inner_text().strip(), "★", "到期后点击应降为不熟")
        eq(page.locator("#stMastered").inner_text().strip(), "0", "降级后已掌握计数")
        page.evaluate("localStorage.removeItem('fde-q-state-v1')")

    runner.check(f"{page_name} 到期项点击降级为不熟", due_downgrade)

    def random_one():
        page.reload(wait_until="load")
        click_center(page, "#qRandom")
        eq(page.locator("#qList .q.open").count(), 1, "随机抽题后 .q.open 卡片数量")

    runner.check(f"{page_name} 点击「随机抽一题」后有且仅有 1 个 .q.open", random_one)

    def plan_default_weeks():
        eq(page.locator("#planList .wk").count(), 8, "默认计划 .wk 周数")

    def plan_default_inputs():
        eq(page.locator("#planList input").count(), 30, "默认计划 input 勾选数")

    def plan_sprint_weeks():
        click_center(page, '.ptab[data-track="sprint"]')
        eq(page.locator("#planList .wk").count(), 4, "冲刺版 .wk 周数")

    def plan_sprint_inputs():
        eq(page.locator("#planList input").count(), 16, "冲刺版 input 勾选数")

    runner.check(f"{page_name} 默认计划为 8 周 (.wk == 8)", plan_default_weeks)
    runner.check(f"{page_name} 默认计划 input 数 == 30", plan_default_inputs)
    runner.check(f"{page_name} 切到冲刺版后 .wk == 4", plan_sprint_weeks)
    runner.check(f"{page_name} 切到冲刺版后 input 数 == 16", plan_sprint_inputs)

    def projects_count():
        eq(page.locator("#projList .proj").count(), 6, "#projList .proj 数量")

    runner.check(f"{page_name} 动手项目数量 == 6", projects_count)

    def tools_count():
        eq(page.locator("#toolList .tool").count(), 6, "#toolList .tool 数量")

    runner.check(f"{page_name} 工具链分组数量 == 6", tools_count)

    def mcq_count():
        eq(page.locator("#mcqList .ex-item").count(), 10, "#mcqList .ex-item 数量")

    runner.check(f"{page_name} 笔试题数量 == 10", mcq_count)

    def reveal_answer():
        click_center(page, "#mcqList .reveal")
        classes = page.locator("#ans-0").get_attribute("class") or ""
        assert "show" in classes.split(), (
            f"点击第一个 .reveal 后 #ans-0 类名: 期望包含 show, 实际 class={classes!r}"
        )

    runner.check(f"{page_name} 点击 .reveal 后 #ans-0 含 show 类", reveal_answer)

    def keyboard_enter():
        page.reload(wait_until="load")
        header = page.locator("#qList .q-h").first
        header.evaluate("el => el.scrollIntoView({block:'center', inline:'nearest'})")
        try:
            header.focus()
        except Exception as exc:
            raise AssertionError(
                f"期望 .q-h 可聚焦并响应 Enter, 实际 focus() 失败: {exc}; "
                "提示: .q-h 是 div, 缺少 tabindex/role=button 与 keydown 键盘处理"
            )
        focused = page.evaluate(
            "() => document.activeElement === document.querySelector('#qList .q-h')"
        )
        page.keyboard.press("Enter")
        page.wait_for_timeout(60)
        classes = page.locator("#qList .q").first.get_attribute("class") or ""
        opened = "open" in classes.split()
        active_tag = page.evaluate(
            "() => document.activeElement ? document.activeElement.tagName : 'null'"
        )
        assert focused and opened, (
            f"期望 .q-h 可聚焦且 Enter 后展开(open), 实际 focused={focused}, "
            f"opened={opened}, activeElement={active_tag}, class={classes!r}; "
            "提示: .q-h 是 div, 缺少 tabindex/role=button 与 keydown 键盘处理"
        )

    runner.check(f"{page_name} 键盘 Enter 可展开第一张卡片", keyboard_enter)


def run_page(browser, runner, name):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_default_timeout(5000)
    errors = collect_errors(page)

    response = None
    try:
        response = page.goto(f"{BASE_URL}/{name}", wait_until="load", timeout=15000)
    except Exception as exc:
        errors.append(f"goto 失败: {type(exc).__name__}: {exc}")

    try:
        def http_status():
            eq(response.status if response is not None else None, 200, "HTTP 状态码")

        runner.check(f"{name} 返回 HTTP 200", http_status)

        def title_not_empty():
            title = page.title().strip()
            assert title, f"<title> 期望非空, 实际={title!r}"

        runner.check(f"{name} <title> 非空", title_not_empty)

        def single_h1():
            eq(page.locator("h1").count(), 1, "<h1> 数量")

        runner.check(f"{name} 恰好 1 个 <h1>", single_h1)

        def series_bar_exists():
            count = page.locator(".series-bar").count()
            assert count >= 1, f".series-bar 数量: 期望>=1, 实际={count}"

        runner.check(f"{name} 存在 .series-bar", series_bar_exists)

        def series_step_count():
            eq(
                page.locator(".series-bar .series-step").count(),
                4,
                ".series-bar .series-step 数量",
            )

        runner.check(f"{name} .series-bar 包含 4 个 .series-step", series_step_count)

        def series_step_hrefs():
            hrefs = page.locator(".series-bar .series-step").evaluate_all(
                "els => els.map(e => e.getAttribute('href'))"
            )
            eq(hrefs, SERIES_HREFS, "series-step href 顺序")

        runner.check(f"{name} series-step href 指向四个报告文件", series_step_hrefs)

        def data_updated():
            count = page.locator("#data-updated").count()
            assert count == 1, f"#data-updated 数量: 期望=1, 实际={count}"
            text = page.locator("#data-updated").inner_text().strip()
            assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", text), (
                f"#data-updated 文本: 期望匹配 \\d{{4}}-\\d{{2}}-\\d{{2}}, 实际={text!r}"
            )

        runner.check(f"{name} #data-updated 日期格式为 YYYY-MM-DD", data_updated)

        def no_horizontal_overflow():
            metrics = page.evaluate(
                "() => ({sw: document.documentElement.scrollWidth, "
                "iw: window.innerWidth})"
            )
            limit = metrics["iw"] + 2
            assert metrics["sw"] <= limit, (
                f"横向溢出: 期望 scrollWidth <= innerWidth+2 = {limit}, "
                f"实际 scrollWidth={metrics['sw']}, innerWidth={metrics['iw']}"
            )

        runner.check(f"{name} 无横向溢出", no_horizontal_overflow)

        if name == "fde-learning.html":
            run_learning_checks(page, runner)
            run_learning_extra(page, runner)
            run_loop_checks(page, runner)
        if name == "index.html":
            run_toc_checks(page, runner)

        def has_search_ui():
            eq(page.locator(".fde-sr-btn").count(), 1, "搜索按钮数量")
            eq(page.locator("#fde-search-index").count(), 1, "搜索索引节点数量")

        runner.check(f"{name} 注入搜索入口与索引", has_search_ui)

        def has_skip_link():
            eq(page.locator("a.fde-skip").count(), 1, "跳转链接数量")
            href = page.locator("a.fde-skip").get_attribute("href")
            eq(href, "#main-content", "跳转链接 href")

        runner.check(f"{name} 存在跳到主内容的无障碍链接", has_skip_link)

        def accordions_have_aria():
            if name == "index.html":
                return
            total = page.locator("[data-acc='1']").count()
            assert total > 0, "期望至少 1 个可折叠元素被增强, 实际=0"
            bad = page.evaluate(
                "() => [...document.querySelectorAll(\"[data-acc='1']\")]"
                ".filter(e => e.getAttribute('role') !== 'button' "
                "|| e.getAttribute('tabindex') !== '0' "
                "|| !e.hasAttribute('aria-expanded')).length"
            )
            eq(bad, 0, "缺少 role/tabindex/aria-expanded 的折叠元素数")

        runner.check(f"{name} 折叠元素具备键盘语义", accordions_have_aria)

        def search_works():
            page.locator(".fde-sr-btn").click()
            page.wait_for_selector(".fde-sr.on", timeout=3000)
            page.locator(".fde-sr-input").fill("MCP")
            page.wait_for_timeout(150)
            n = page.locator(".fde-sr-item").count()
            assert n > 0, f"搜索 MCP 期望有结果, 实际={n}"
            href = page.locator(".fde-sr-item").first.get_attribute("href")
            assert href and href.endswith(".html") or "#" in (href or ""), f"结果链接异常: {href!r}"
            page.locator(".fde-sr-close").click()
            page.wait_for_timeout(100)
            eq(page.locator(".fde-sr.on").count(), 0, "关闭后浮层仍存在")

        runner.check(f"{name} 跨页搜索可用", search_works)

        def search_multiword_and_snippet():
            page.locator(".fde-sr-btn").click()
            page.wait_for_selector(".fde-sr.on", timeout=3000)
            page.locator(".fde-sr-input").fill("MCP 工具")
            page.wait_for_timeout(180)
            n = page.locator(".fde-sr-item").count()
            assert n > 0, f"多词查询期望有结果, 实际={n}"
            # 每条结果的标题+摘要里都应同时包含两个词
            bad = page.evaluate(
                "() => [...document.querySelectorAll('.fde-sr-item')].filter(a => {"
                "  const t = (a.textContent || '').toLowerCase();"
                "  return !(t.includes('mcp') && t.includes('工具'));"
                "}).length"
            )
            eq(bad, 0, "未同时命中两个关键词的结果数")
            assert page.locator(".fde-sr mark").count() > 0, "期望存在高亮 <mark>"
            page.locator(".fde-sr-close").click()
            page.wait_for_timeout(100)

        runner.check(f"{name} 多词 AND 搜索与命中高亮", search_multiword_and_snippet)

        def search_deeplink():
            page.goto(f"{BASE_URL}/{name}?q=MCP", wait_until="load", timeout=15000)
            page.wait_for_timeout(500)
            eq(page.locator(".fde-sr.on").count(), 1, "?q= 未自动打开搜索")
            val = page.locator(".fde-sr-input").input_value()
            eq(val, "MCP", "?q= 回填值")
            eq(page.locator(".fde-sr-copy").count(), 1, "复制搜索链接按钮数量")

        runner.check(f"{name} ?q= 搜索深链与复制按钮", search_deeplink)

        def no_js_errors():
            assert not errors, f"期望无 JS 运行时错误, 实际={errors}"

        runner.check(f"{name} 无 JS 运行时错误", no_js_errors)

        def local_links_exist():
            file_path = DEPLOY_DIR / name
            if not file_path.is_file():
                raise AssertionError(f"页面文件不存在: {file_path}")
            html = file_path.read_text(encoding="utf-8")
            missing = find_missing_html_links(html)
            assert not missing, f"以下本地 .html 链接指向的文件不存在: {missing}"

        runner.check(f"{name} 所有 <a href=\"*.html\"> 本地文件均存在", local_links_exist)
    finally:
        try:
            page.close()
        except Exception:
            pass


def run_learning_extra(page, runner):
    def extra_resources():
        eq(page.locator("#extra .res-group").count(), 5, "扩展资源分组数")
        total = page.locator("#extra .res").count()
        assert total >= 40, f"扩展资源条数: 期望>=40, 实际={total}"

    runner.check("fde-learning.html 扩展资源库含 5 组且条目>=40", extra_resources)

    def deep_link_opens():
        page.goto(f"{BASE_URL}/fde-learning.html#q-12", wait_until="load", timeout=15000)
        page.wait_for_timeout(600)
        target = page.locator("#q-12")
        eq(target.count(), 1, "深链目标 #q-12 数量")
        cls = target.get_attribute("class") or ""
        assert "open" in cls, f"深链目标未展开, class={cls!r}"

    runner.check("fde-learning.html 深链 #q-12 可定位并展开", deep_link_opens)

    def card_ids_stable():
        page.goto(f"{BASE_URL}/fde-learning.html", wait_until="load", timeout=15000)
        page.wait_for_timeout(400)
        for _ in range(10):
            more = page.locator("#qMore")
            if not more.count() or not more.is_visible():
                break
            more.click()
            page.wait_for_timeout(120)
        eq(page.locator("#q-0").count(), 1, "首题 id=q-0 数量")
        eq(page.locator("#q-%d" % (NQ - 1)).count(), 1, "末题 id=q-%d 数量" % (NQ - 1))

    runner.check("fde-learning.html 题目 id 稳定（q-0..q-87）", card_ids_stable)

    def copy_link_buttons():
        for _ in range(10):
            more = page.locator("#qMore")
            if not more.count() or not more.is_visible():
                break
            more.click()
            page.wait_for_timeout(120)
        eq(page.locator(".q-link").count(), NQ, "复制题目链接按钮数量（全部加载后）")

    runner.check("fde-learning.html 每道题都有复制链接按钮", copy_link_buttons)


def run_loop_checks(page, runner):
    """学习闭环增强：导出/导入、复习清单、模拟面试。"""

    def export_progress():
        page.evaluate("localStorage.setItem('fde-q-state-v1', JSON.stringify({'0':{s:2,box:1,due:'2099-01-01'},'1':{s:1,box:1,due:'2026-01-01'}}))")
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        with page.expect_download(timeout=8000) as info:
            page.click("#qExport")
        dl = info.value
        assert dl.suggested_filename.endswith(".json"), f"文件名异常: {dl.suggested_filename}"
        content = open(dl.path(), encoding="utf-8").read()
        assert '"state"' in content and '"exportedAt"' in content, "导出内容缺少字段"

    runner.check("fde-learning.html 导出进度为 JSON", export_progress)

    def import_progress():
        import json as _json, tempfile, os as _os
        payload = {"v": 1, "state": {"5": {"s": 2, "box": 1, "due": "2099-01-01"},
                                     "6": {"s": 1, "box": 1, "due": "2026-01-01"}}}
        fd, path = tempfile.mkstemp(suffix=".json")
        with _os.fdopen(fd, "w", encoding="utf-8") as f:
            _json.dump(payload, f, ensure_ascii=False)
        page.set_input_files("#qImportFile", path)
        page.wait_for_timeout(500)
        eq(page.locator("#q-5 .q-st").inner_text().strip(), "✓", "导入后 q-5 状态")
        eq(page.locator("#q-6 .q-st").inner_text().strip(), "★", "导入后 q-6 状态")
        _os.unlink(path)

    runner.check("fde-learning.html 导入 JSON 可恢复状态", import_progress)

    def export_review_ics():
        page.evaluate("localStorage.setItem('fde-q-state-v1', JSON.stringify({'7':{s:1,box:1,due:'2026-01-01'},'8':{s:1,box:1,due:'2026-01-02'}}))")
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        with page.expect_download(timeout=8000) as info:
            page.click("#qReview")
        dl = info.value
        assert dl.suggested_filename.endswith(".ics"), f"文件名异常: {dl.suggested_filename}"
        content = open(dl.path(), encoding="utf-8").read()
        assert "BEGIN:VCALENDAR" in content and "BEGIN:VEVENT" in content, "ICS 结构缺失"
        assert content.count("BEGIN:VEVENT") >= 2, "事件数量不足"

    runner.check("fde-learning.html 导出复习清单为 ICS", export_review_ics)

    def export_wrongbook_md():
        page.evaluate("localStorage.setItem('fde-q-state-v1', JSON.stringify({'9':{s:1,box:1,due:'2026-01-01'},'10':{s:2,box:2,due:'2026-01-02'}}))")
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        with page.expect_download(timeout=8000) as info:
            page.click("#qWrongbook")
        dl = info.value
        assert dl.suggested_filename.endswith(".md"), f"文件名异常: {dl.suggested_filename}"
        content = open(dl.path(), encoding="utf-8").read()
        assert "# FDE 错题本" in content, "缺少标题"
        assert "答题框架" in content, "缺少答题框架"
        assert content.count("## ") >= 2, "错题条目不足"

    runner.check("fde-learning.html 导出错题本为 Markdown", export_wrongbook_md)

    def mock_interview():
        page.evaluate("localStorage.removeItem('fde-q-state-v1')")
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        page.click("#qMock")
        page.wait_for_timeout(150)
        eq(page.locator("#mock").get_attribute("hidden"), None, "模拟面试应打开")
        page.click('.mock-opt[data-n="5"]')
        page.click('.mock-opt[data-sec="0"]')
        page.click("#mockStart")
        page.wait_for_timeout(150)
        assert page.locator(".mock-q").count() == 1, "题目未显示"
        # 5 题：会、不会、会、不会、会
        seq = ["#mockYes", "#mockNo", "#mockYes", "#mockNo", "#mockYes"]
        for sel in seq:
            page.click(sel)
            page.wait_for_timeout(80)
        page.wait_for_timeout(200)
        score = page.locator(".mock-score").inner_text().strip()
        eq(score, "3 / 5", "模拟面试得分")
        assert page.locator("#mockApply").count() == 1, "缺少应用按钮"
        page.click("#mockApply")
        page.wait_for_timeout(300)
        eq(page.locator("#stMastered").inner_text().strip(), "3", "应用后会题数")
        eq(page.locator("#stWeak").inner_text().strip(), "2", "应用后不会题数")
        assert page.locator("#mock").is_hidden(), "应用后应关闭"

    runner.check("fde-learning.html 模拟面试计分并写回状态", mock_interview)

    def mcq_quiz():
        page.evaluate("localStorage.removeItem('fde-q-state-v1')")
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        page.click("#mcqQuizBtn")
        page.wait_for_timeout(150)
        eq(page.locator("#mcqList .opt.clickable").count(), 40, "可点击选项数（10 题 × 4）")
        page.evaluate("() => document.querySelectorAll('.opt.clickable[data-j=\"0\"]').forEach(o => o.click())")
        eq(page.locator("#mcqList .opt.picked").count(), 10, "已选选项数")
        page.click("#mcqQuizBtn")
        page.wait_for_timeout(200)
        msg = page.locator("#mcqMsg").inner_text()
        assert "得分" in msg and "/ 10" in msg, f"判分文本异常: {msg!r}"
        eq(page.locator("#mcqList .opt.right").count(), 10, "正确选项高亮数")

    runner.check("fde-learning.html 选择题速测判分", mcq_quiz)

    def ordering_quiz():
        eq(page.locator("#orderList .ex-item").count(), 3, "排序题数量")
        total = page.evaluate("() => document.querySelectorAll('#orderList .order-item').length")
        assert total >= 12, f"排序项总数: 期望>=12, 实际={total}"
        # 记录首行文本，下移后应变化
        before = page.evaluate("() => document.querySelector('#orderList .order-item .order-txt').textContent")
        page.evaluate("() => { const b=document.querySelector('#orderList .order-item .order-btn[data-dir=\"down\"]'); if(b && !b.disabled) b.click(); }")
        page.wait_for_timeout(150)
        after = page.evaluate("() => document.querySelector('#orderList .order-item .order-txt').textContent")
        assert before != after, "下移后首行未变化"
        page.evaluate("() => document.querySelector('#orderList .order-check').click()")
        page.wait_for_timeout(150)
        eq(page.locator("#orderList .order-why.show").count(), 1, "检查后应显示解析")
        assert "顺序" in page.locator("#orderList .order-check").first.inner_text(), "检查按钮文案未更新"

    runner.check("fde-learning.html 排序题可调整并判定", ordering_quiz)

    def paging_load_more():
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        eq(page.locator("#qList .q").count(), 30, "首屏应渲染 30 题")
        page.click("#qMore")
        page.wait_for_timeout(200)
        eq(page.locator("#qList .q").count(), 60, "点击后 60 题")
        for _ in range(6):
            more = page.locator("#qMore")
            if not more.count() or not more.is_visible():
                break
            more.click()
            page.wait_for_timeout(120)
        eq(page.locator("#qList .q").count(), NQ, "全部加载后等于 NQ")
        assert page.locator("#qMore").count() == 0, "全部加载后不应再有加载按钮"

    runner.check("fde-learning.html 题库分批渲染（30 起步 + 加载更多）", paging_load_more)


def run_toc_checks(page, runner):
    """TOC 锚点同步。"""

    def hash_follows_scroll():
        page.evaluate("window.scrollTo(0, 0); history.replaceState(null,'',location.pathname)")
        page.wait_for_timeout(300)
        page.evaluate("window.scrollTo(0, 2000)")
        page.wait_for_timeout(500)
        h = page.evaluate("() => location.hash")
        assert h and h != "#", f"滚动后 hash 未更新: {h!r}"

    runner.check("index.html 滚动后地址栏同步章节锚点", hash_follows_scroll)

    def hash_changes_on_second_section():
        page.evaluate("window.scrollTo(0, 4300)")
        page.wait_for_timeout(500)
        h = page.evaluate("() => location.hash")
        assert h and h != "#", f"第二次滚动后 hash 未更新: {h!r}"
        # 应该是 model 或其后章节
        assert h in ("#model", "#jobs", "#fit", "#roadmap", "#interview", "#strategy", "#salary", "#profile"), f"锚点异常: {h!r}"

    runner.check("index.html 切换到新章节时锚点跟随", hash_changes_on_second_section)


def main():
    if not DEPLOY_DIR.is_dir():
        print(f"ERROR: deploy 目录不存在: {DEPLOY_DIR}")
        return 2

    httpd = start_server()
    runner = Runner()
    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(headless=True)
            except Exception as exc:
                print(f"ERROR: Chromium 启动失败: {exc}")
                print("       请执行: python -m playwright install chromium")
                return 2
            try:
                for name in PAGES:
                    run_page(browser, runner, name)
            finally:
                browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    return runner.summary()


if __name__ == "__main__":
    sys.exit(main())