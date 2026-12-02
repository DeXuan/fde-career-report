# FDE 职业研究报告

[![build-and-test](https://github.com/DeXuan/fde-career-report/actions/workflows/ci.yml/badge.svg)](https://github.com/DeXuan/fde-career-report/actions/workflows/ci.yml)

一套可离线打开、可部署上线的静态研究报告，围绕 **FDE（Forward Deployed Engineer，前沿部署工程师）** 岗位，覆盖市场研究、城市专题、个人匹配诊断、面试题库与学习计划。

- **在线地址**：https://恭喜发财888.cn:9006/web/fde/
- **形态**：4 个自包含 HTML 页面（无后端、无外部依赖、双击即可打开）
- **数据**：2026 年 12 月实时抓取 BOSS 直聘 / 猎聘，共 118 道面试题、39 个岗位样本、30 条薪资

---

## 四篇结构

| 篇 | 页面 | 回答的问题 |
|---|---|---|
| 01 | `index.html` | FDE 是什么？四城（郑州/北京/上海/深圳）市场如何？我该补什么？ |
| 02 | `shanghai-fde.html` | 上海有哪些岗、给多少钱、谁在招？ |
| 03 | `shanghai-fde-match.html` | 这些岗里哪个真的适合我？逐条打分 |
| 04 | `fde-learning.html` | 怎么准备？118 道题、6 个动手项目、双版本学习计划 |

四篇通过页内「系列导航」互相串联，任意一页进入都能走完全部内容。

---

## 功能特性

### 内容
- **能力模型五层结构**：业务诊断 100%、Agent/RAG 83%、客户管理 67%、私有化部署 50%、评测运营 42%
- **薪资分布**：四城区间对比、主力区间标注、13–16 薪结构说明
- **岗位清单**：可筛选、可排序，标注来源（BOSS / 猎聘）
- **JD 逐条拆解**：含「高匹配」「要警惕」两类反例
- **匹配度诊断**：16 份 JD 拆成 80+ 条需求，按能力 × 经验加权打分
- **面试题库 118 道**：10 个分类，含难度标注、答题框架、**面试官追问**
- **实战题型**：故障排查、客户现场决策、代码审查
- **笔试题**：10 选择 + 5 多选 + 5 简答 + 3 排序 + 3 系统设计
- **选择题速测**：选项可点击、统一判分、错项红色标注
- **错题本导出**：不熟与到期题目导出 Markdown（含答题框架与追问），可打印复习
- **学习资源 64 条**：课程、社区、书籍、工具链、论文
- **双版本学习计划**：8 周标准版 / 4 周冲刺版，每周带验收物与对应题号

### 交互
- **跨页全局搜索**：`Ctrl/⌘ + K` 唤起，175 条索引，支持键盘上下选择
- **多词 AND 搜索**：空格分词需同时命中，结果带命中摘要与 `<mark>` 高亮
- **搜索深链**：`?q=MCP` 打开页面即自动搜索，一键复制搜索链接
- **题目深链**：搜索结果直达 `#q-12` 并自动展开，每题可复制链接
- **焦点管理**：弹窗内 Tab 循环、Esc 关闭后焦点还原到触发按钮
- **掌握闭环**：☆ 未学 / ★ 不熟 / ✓ 已掌握三态切换，本地持久化
- **复习队列**：已掌握题按 1/2/4/7/15 天间隔到期，首页「今日待复习」一键筛出
- **进度看板**：已掌握 / 不熟 / 今日到期 / 未学四项统计与覆盖率进度条
- **复习提醒导出**：今日待复习一键导出 `.ics` 日历，可导入系统日历
- **进度备份**：掌握状态导出 / 导入 JSON，换设备不丢
- **模拟面试**：抽 5/10/15 题、30/60/90 秒计时、快捷键答题、按「会/不会」计分并写回状态
- **TOC 跟随**：滚动时地址栏自动同步当前章节锚点，可直接分享到某一段
- **随机抽题**：自测用
- **进度保存**：学习计划勾选按版本分别存入 localStorage

### 质量
- **可访问性**：跳转链接、`role=button` / `tabindex` / `aria-expanded`、键盘 Enter/Space 操作
- **SEO**：每页 `description` + JSON-LD `WebPage` 结构化数据
- **响应式**：390px 与 1440px 均无横向溢出
- **打印**：内置打印样式，可直接存 PDF

---

## 技术架构

```
src/                      源码（唯一事实来源）
├── pages/                4 个页面模板（含占位符）
├── data/
│   ├── learning.json     题库 / 项目 / 工具链 / 计划（118 题）
│   ├── jobs-shanghai.json 上海岗位数据（38 条）
│   └── resources-extra.json 扩展资源（64 条）
├── partials/
│   ├── base.css          四页共享样式（系列导航/进度条/入场动画）
│   ├── search.css        搜索浮层与无障碍样式
│   ├── search.js         跨页搜索（零依赖）
│   ├── a11y.js           键盘与 ARIA 增强
│   └── toc.js            TOC 锚点跟随（轮询实现）
└── build.py              构建 + 校验

.github/workflows/ci.yml    GitHub Actions：构建 + 97 条测试

deploy/                   构建产物（部署用，勿手改）
tests/test_pages.py       自动化测试（76 条断言）
refresh_fde.py            岗位数据周刷新
```

### 为什么是「构建 + 自包含产物」

- 源码层：数据与模板分离，改题库不用碰 HTML
- 产物层：每个页面仍把 CSS/JS/数据全部内联，保持**单文件可离线打开**
- 构建期校验：内部链接、必需标记、JSON 合法性、占位符残留、`h1` 唯一性

---

## 快速开始

```bash
# 构建（输出到 deploy/）
python src/build.py

# 自动化测试（需先 pip install playwright && python -m playwright install chromium）
python tests/test_pages.py

# 更新岗位数据（会重建页面）
python refresh_fde.py scraped.json

# 只更新数据日期（抓取失败兜底）
python refresh_fde.py --date-only 2026-12-08
```

构建成功输出示例：

```
构建完成：4 页 → deploy
  index.html                     132.8 KB
  shanghai-fde.html              101.5 KB
  shanghai-fde-match.html         95.8 KB
  fde-learning.html              228.9 KB
搜索索引：175 条，32.2 KB
题库：118 题 · 项目 6 · 计划 2 套
校验通过 ✓
```

---

## 自动化测试

`tests/test_pages.py` 用 Playwright + 内置 HTTP 服务跑 **98 条断言**，覆盖：

| 类别 | 内容 |
|---|---|
| 基础 | HTTP 200、title、唯一 h1、无横向溢出、无 JS 报错 |
| 结构 | 系列导航 4 个链接、日期格式、本地链接全部存在 |
| 题库 | 题量、分类数、状态筛选、搜索、三态标记、复习队列、进度看板、导出/导入、模拟面试、速测、排序题、分批渲染、深链 |
| 计划 | 8 周 / 4 周切换、任务数、进度独立保存 |
| 无障碍 | 跳转链接、`role/tabindex/aria-expanded`、键盘 Enter 展开 |
| 搜索 | 浮层开关、多词 AND、摘要高亮、`?q=` 深链、复制按钮 |

```bash
python tests/test_pages.py
# TOTAL 98 PASS 98 FAIL 0
```

---

## 部署

静态文件，无需构建服务器。nginx 配置要点：

```nginx
location /web/ {
    alias /var/www/aihot-v2/;
    index index.html;
    try_files $uri $uri/ =404;
}
```

部署脚本（rsync）：

```bash
rsync -av --delete deploy/ root@<host>:/var/www/aihot-v2/fde/
```

页面已针对站点全局注入做了兼容处理：锁定 light 主题、隐藏自动悬浮目录、恢复配色。

---

## 每周数据刷新

岗位数据支持周更，流程：

1. 抓取 BOSS / 猎聘上海 FDE 岗位
2. 写入 `scraped.json`
3. `python refresh_fde.py scraped.json` → 更新 `src/data/jobs-shanghai.json` + 日期 → 自动重建
4. 部署 `deploy/`

**已知限制**：招聘站对服务器 IP 有反爬拦截，抓取需在本地浏览器完成。

---

## 参考的开源项目

完整调研（含星标量级、源码实现细节、优先级与工时评估）见 [`docs/oss-references.md`](docs/oss-references.md)。

| 项目 | 借鉴点 | 本项目落地 |
|---|---|---|
| [docsify](https://github.com/docsifyjs/docsify) | 按标题层级切搜索索引 | `build.py` 按 `<section><h2>` 生成章节条目 |
| [just-the-docs](https://github.com/just-the-docs/just-the-docs) | 多词 AND 查询、结果摘要 | `search.js` 分词全命中 + 命中位置截取上下文 |
| [mkdocs-material](https://github.com/squidfunk/mkdocs-material) | `?q=` 搜索深链 | 打开页面自动搜索，可复制链接 |
| [VitePress](https://github.com/vuejs/vitepress) | 搜索弹窗焦点管理 | Tab 循环 + Esc 焦点还原 |
| [Pagefind](https://github.com/Pagefind/pagefind) | 构建期索引、分类过滤思路 | 构建期内联索引，7 类语义标签 |
| [A11Y Project](https://github.com/a11yproject/a11yproject.com) | 折叠项进度持久化 | 题目「不熟」标记 + 计划勾选 localStorage |
| [WAI-ARIA APG](https://www.w3.org/WAI/ARIA/apg/patterns/accordion/) | Accordion 角色与键盘约定 | `role=button` + `aria-expanded` + Enter/Space |

**未采用**：Pagefind / MiniSearch / Fuse.js 的运行时（索引仅 175 条，线性扫描足够；且会破坏 `file://` 离线能力），详见调研报告第 5 节。

---

## 目录约定

- `src/` 是唯一事实来源，**不要直接改 `deploy/`**
- `deploy/` 由 `build.py` 生成，可随时重建
- `docs/` 存放调研与设计记录

---

## License

MIT