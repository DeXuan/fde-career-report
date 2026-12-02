# 开源项目借鉴清单：FDE 静态报告站

- 调研日期：2026-12-02
- 星标来源：GitHub API 实时值（`gh api repos/<owner>/<repo>`），以 k 为单位、不足 1k 保留原值
- 实现细节来源：逐条阅读仓库源码或官方文档，链接见每节「核验」
- 项目约束：4 个纯静态 HTML 页面；`src/build.py` 构建期注入；每页自包含、可离线打开（`file://`）；无后端

## 0. 结论先行

1. 最值得抄的不是文档框架，而是四个交互细节：**章节级搜索摘要 + 高亮**、**`?q=` 搜索深链**、**TOC 随滚动写 URL**、**`<details>` + hash 自动展开**。
2. 不建议引入任何搜索框架（Pagefind / MiniSearch / lunr）或图表库整包。当前规模是 4 页、200~300 条索引、118 道题，构建期内联 JSON + 原生 DOM 的线性扫描足够快；引入框架主要增加构建链和离线打开的风险。
3. 题库下一步的差异化不在 UI 框架，而在**复习闭环**：已掌握进度、错题队列、排序题、条件追问。这部分可借 A11Y Project、quizdown、ts-fsrs、SurveyJS 的**数据模型**，不必引入它们的运行时。

---

## 1. 项目总览

### 1.1 文档站与导航

| 项目 | 星标量级 | 解决的问题 | 最值得借鉴 |
|---|---|---|---|
| docsify | 31.6k | 零构建 Markdown 文档站，侧栏 TOC 与全文搜索 | 按 H2 切索引、记录 pageTitle、IndexedDB 缓存 + 版本失效 |
| mkdocs-material | 27.7k | 成熟文档站的搜索与导航体验 | `?q=` / `?h=` 深链、搜索建议、TOC 跟随滚动并同步 URL |
| just-the-docs | 9.2k | Jekyll 文档主题，构建期 lunr 索引 | 两段式查询（前缀 + 编辑距离兜底）、结果上下文摘要与高亮 |
| VitePress | 18.5k | Vue SSG，本地 MiniSearch 搜索 | `MiniSearch.loadJSON` 配置、`Intl.Segmenter` 中文分词、搜索弹窗焦点管理 |

### 1.2 搜索库

| 项目 | 星标量级 | 解决的问题 | 最值得借鉴 |
|---|---|---|---|
| Pagefind | 5.6k | 构建后静态全文搜索，分片索引与过滤 | `data-pagefind-filter` 过滤维度、索引边界标记、UI 主题变量 |
| Fuse.js | 20.5k | 浏览器端模糊搜索 | `keys` 权重、`threshold`、`includeMatches` 高亮；中文需额外分词 |
| MiniSearch | 6.2k | 轻量全文索引，前缀/模糊/自动建议 | 索引可序列化、`loadJSON`、`storeFields` 控制体积 |
| lunr.js | 9.2k | 预构建倒排索引 | `Index.load` 与尾通配符；无中文分词，不建议采用 |

### 1.3 题库、学习与可视化

| 项目 | 星标量级 | 解决的问题 | 最值得借鉴 |
|---|---|---|---|
| A11Y Project | 3.9k | 静态无障碍检查清单，可逐项勾选 | `<details>` + `summary` + 分享锚点、localStorage 逐项持久化 |
| GOV.UK Frontend | 1.5k | 政府级无障碍组件 | 手风琴的 `aria-expanded` / `aria-controls`、展开全部、会话级状态、`beforematch` |
| ts-fsrs | 898 | 浏览器端间隔重复调度 | 四档评分、`preview` 显示下次间隔、卡片与复习日志持久化 |
| quizdown | 123（已归档） | Markdown 写交互式测验 | 单选/多选/排序题模型、答案洗牌、即时反馈 |
| SurveyJS | 4.9k | JSON 驱动的表单/测验渲染 | 题目 schema、条件显示、客户端计分；运行时过重，只借模型 |
| ECharts | 67.9k | 交互式图表 | `aria.enabled` + `decal`、`dataset` + `encode`；整包约 1.0 MB，不建议引入 |

---

## 2. 分项目详解

### 2.1 docsify

- GitHub：https://github.com/docsifyjs/docsify
- 星标：约 31.6k
- 解决什么问题：把 Markdown 直接变成带侧栏和搜索的文档站。对本项目有价值的不是它的运行时，而是它如何把长文切成可检索的章节。
- 可借鉴的实现思路：
  1. **按标题层级切索引**。默认 `depth: 2`，索引记录是 `{slug, title, body, path, indexKey}`；每个 H2 一条，`body` 只装该标题到下一个同级标题之间的正文。本项目 `build.py` 已按 `<section>` 切，但记录只有 `[标题, 链接, 分类, 关键词]`，没有正文摘要，所以搜索结果无法展示上下文。可把第 4 个字段从「答案前 24 字」扩到「答案前 120 字」，并在渲染时截取命中位置前后各 40 字。
  2. **每条记录带 pageTitle**。docsify 在索引完成后统一写入 `item.pageTitle`，搜索结果才能显示「页面标题 + 章节标题」。本项目可把索引记录改成 6 元组 `[section, href, type, snippet, page, cat]`，结果行显示「四城全景 › 能力模型」而不是只显示「章节 · 四城全景」。
  3. **索引缓存带版本和过期**。docsify 把索引放进 IndexedDB 的 `search` 表，`expires` 表存 `Date.now() + maxAge`，`maxAge` 默认 `86400000`（1 天），并用 `indexKey` 区分版本。当前内联 JSON 在 4 页规模下没问题；如果索引超过约 300 KB，可改成首次访问写入 IndexedDB，key 用构建版本号，避免每次打开页面都解析大 JSON。
  4. **侧栏 TOC 自动生成**。`subMaxLevel: 2` 会把页面 H2/H3 自动挂到 `_sidebar.md` 的对应链接下；`auto2top: true` 在路由切换时回到顶部。本项目 TOC 已手写/生成，可借「层级只到 H2/H3、不手写锚点」这一条，减少新增章节时漏改 TOC。
- 落到本项目：`src/build.py` 的 `build_index()`、`src/partials/search.js`。
- 核验：
  - https://github.com/docsifyjs/docsify/blob/develop/src/plugins/search/index.js （`depth: 2`、`maxAge: 86400000`）
  - https://github.com/docsifyjs/docsify/blob/develop/src/plugins/search/search.js （IndexedDB `search` / `expires` 表、`pageTitle`）
  - https://docsify.js.org/#/configuration （`subMaxLevel`、`auto2top`）

### 2.2 mkdocs-material

- GitHub：https://github.com/squidfunk/mkdocs-material
- 星标：约 27.7k
- 解决什么问题：把文档搜索做成「可分享、可回访」的入口，而不是一个孤立的输入框。
- 可借鉴的实现思路：
  1. **搜索深链 `?q=` + 高亮参数 `?h=`**。Material 的分享链接把查询放在 `?q=`，把要高亮的词放在 `?h=`。实现步骤：页面加载时读 `new URLSearchParams(location.search)`，有 `q` 就自动打开搜索弹窗并填入；用户输入时用 `history.replaceState` 把 `q` 写回 URL（不要 `pushState`，否则每敲一个字多一条历史）；结果链接追加 `&h=`；目标页加载后解析 `h`，用 `TreeWalker` 遍历文本节点，跳过 `script/style/nav`，用 `Range.surroundContents` 包 `<mark>`，首个命中 `scrollIntoView({block:'center'})`。这样「把这道题的搜索链接发给别人」是可用的。
  2. **搜索建议 `search.suggest`**。构建期把章节标题、题目考点、资源名去重排序，内联成一个小数组；输入时做前缀匹配取前 5 条，Tab 或右方向键接受。比模糊搜索便宜，且不会把「RAG」纠成无关词。
  3. **`search.share`**。结果面板加一个「复制搜索链接」按钮，复制当前 `location.href`；配合上面的 `?q=`，成本约半小时。
  4. **`navigation.tracking` + `toc.follow`**。前者在滚动时把地址栏 hash 更新为当前 TOC 锚点，后者让 TOC 容器自动把当前项滚进可视区。实现用 `IntersectionObserver` 观察 H2，回调里 `history.replaceState(null,'','#'+id)`（不会触发滚动），并用 `requestAnimationFrame` 或 200ms 节流；TOC 当前项用 `scrollIntoView({block:'nearest'})`。本项目已有滚动计算 `cur` 并切 `.act` 的逻辑，只差写 URL 和让当前项可见。
- 落到本项目：`src/partials/search.js`（深链/建议/分享）、四页各自的 TOC 脚本（可顺手抽成 partial）。
- 核验：
  - https://squidfunk.github.io/mkdocs-material/setup/setting-up-site-search/ （`?q=`、`?h=`、`search.suggest`、`search.highlight`、`search.share`）
  - https://squidfunk.github.io/mkdocs-material/setup/setting-up-navigation/ （`navigation.tracking`、`toc.follow`、`navigation.top`）

### 2.3 just-the-docs

- GitHub：https://github.com/just-the-docs/just-the-docs
- 星标：约 9.2k
- 解决什么问题：在纯静态站上做「先精确、后容错」的搜索，并用低成本方式展示命中上下文。
- 可借鉴的实现思路：
  1. **两段式查询**。先 `query.term(tokens, {boost: 10})` 提高精确命中权重，再加 `wildcard: TRAILING` 做前缀匹配；只有结果为空且输入长度大于 2 时，才用 `editDistance: Math.round(Math.sqrt(input.length / 2 - 1))` 做模糊兜底。这个策略比「所有查询都上 Fuse」精确得多，也避免中文被模糊匹配搅乱。对本项目：第一段用现有 `indexOf` 前缀/包含；第二段只对**纯 ASCII 且长度 ≥ 4** 的 token 做编辑距离 ≤ 1 的兜底（例如 `MCp` → `MCP`），中文不参与模糊。
  2. **构建期 JSON + 客户端建索引**。`lib/tasks/search.rake` 生成 `zzzz-search-data.json`，每条是 `{doc, title, content}`，`content` 已把 HTML 转成带句读的纯文本；客户端再用 lunr 建索引。本项目可以在 `build.py` 里直接生成同样的 `content` 字段（`strip_html` 已有），不需要 lunr，但「构建期把 HTML 洗成可读文本」这一步要保留。
  3. **上下文摘要 + 高亮**。客户端在 `content` 里找命中位置，向前后各取一段，生成 `span.search-result-highlight`；源码用 `text.substring()` + `document.createElement('span')` 逐段拼接，不用 `innerHTML`。本项目照此实现即可避免 XSS，且能复用现有 `esc()`。
  4. **查询词全部命中**。lunr 的 `query.term(tokens)` 对多个 token 是 AND 语义。本项目当前是整串 `indexOf`，搜「RAG 召回」时如果两词不相邻就搜不到；改成按空白/中文标点切 token、要求所有 token 命中、按标题命中加权，是投入最小、体感最明显的搜索修复。
- 落到本项目：`src/build.py` 索引字段、`src/partials/search.js` 查询与结果渲染。
- 核验：
  - https://github.com/just-the-docs/just-the-docs/blob/main/lib/tasks/search.rake （`doc/title/content` JSON）
  - https://github.com/just-the-docs/just-the-docs/blob/main/assets/js/just-the-docs.js （`boost: 10`、`TRAILING` 通配、`editDistance` 兜底、`search-result-highlight`）

### 2.4 VitePress

- GitHub：https://github.com/vuejs/vitepress
- 星标：约 18.5k
- 解决什么问题：在浏览器里用 MiniSearch 做「输入即搜」的本地全文搜索，并处理中文/日文没有空格的分词问题。
- 可借鉴的实现思路：
  1. **MiniSearch 的可用配置**。VitePress 客户端加载预序列化索引时用：
     ```js
     MiniSearch.loadJSON(json, {
       fields: ['title', 'titles', 'text'],
       storeFields: ['title', 'titles'],
       tokenize: tokenizeSearchText,
       searchOptions: {
         fuzzy: 0.2,
         prefix: true,
         boost: { title: 4, text: 2, titles: 1 }
       }
     })
     ```
     如果将来题目量级涨到 1000+ 再考虑引入，直接抄这组参数即可；`storeFields` 只存展示字段，能明显压索引体积。
  2. **中文分词用 `Intl.Segmenter`**。VitePress 的 `tokenizeSearchText()` 先按空白/标点切，再对「没有空格的连续文本」跑 `new Intl.Segmenter(undefined, { granularity: 'word' })`，浏览器不支持时退回普通切分。这解决的是「中文查询被当成一个长 token」的问题。本项目如果只做中文子串匹配，可以不用分词；如果要上 MiniSearch/Fuse，必须把这一层补上，否则召回会明显变差。构建期也可用 Python `jieba` 预生成词项，但必须保证查询端与索引端分词规则一致。
  3. **搜索弹窗的焦点管理**。VitePress 用 `useFocusTrap(el, { clickOutsideDeactivates: true, escapeDeactivates: true })`，输入框带 `aria-activedescendant`、`aria-autocomplete="both"`、`aria-controls`，结果摘要有 `inert` 避免屏幕阅读器把高亮碎片读出来。本项目搜索弹窗目前没有 Tab 焦点陷阱，关闭后也没有把焦点还给触发按钮；这是低成本、高确定性的无障碍修复。
  4. **结果按页面聚合**。索引记录的 `titles` 是标题层级数组，结果项用 `[...p.titles, p.title].join(' > ')` 作为 `aria-label`。本项目可以显示「上海地图 › 薪资结构 › 40 条样本」这类面包屑，比单一分类更有定位感。
- 落到本项目：`src/partials/search.js`（焦点、面包屑）；是否引入 MiniSearch 见「不建议借鉴」。
- 核验：
  - https://github.com/vuejs/vitepress/blob/main/src/client/theme-default/support/local-search.ts （`loadJSON` 与默认参数）
  - https://github.com/vuejs/vitepress/blob/main/src/shared/shared.ts （`tokenizeSearchText` / `Intl.Segmenter`）
  - https://github.com/vuejs/vitepress/blob/main/src/client/theme-default/components/VPLocalSearchBox.vue （`useFocusTrap`、`aria-activedescendant`、`inert`）
  - https://vitepress.dev/reference/default-theme-search

### 2.5 Pagefind

- GitHub：https://github.com/Pagefind/pagefind
- 星标：约 5.6k
- 解决什么问题：构建后为大型静态站生成可分片加载的全文索引，并支持按维度过滤。它的「过滤」模型对本项目有用，「分片索引」模型在 4 页规模下没有必要。
- 可借鉴的实现思路：
  1. **过滤维度而不是字符串分类**。Pagefind 用 `data-pagefind-filter="author"` 把元素文本变成过滤值，查询时 `pagefind.search("static", { filters: { color: "Orange" } })`。本项目索引里的「面试题 · RAG」「章节 · 上海地图」是拼在字符串里的，前端要解析。可把索引记录扩成 `[title, href, type, snippet, page, cat]`，搜索弹窗加一排 chips：全部 / 章节 / 面试题 / 资源 / 项目；题库页再加 cat（RAG、Agent、推理部署等）。过滤在打分前做，代码量很小。
  2. **显式索引边界**。`data-pagefind-body` 指定只索引正文，`data-pagefind-ignore` 排除导航、页脚、重复的 TOC。本项目的 `build_index()` 是按 section/题目/资源手工挑的，已经比全页抓取干净；但题目答案里如果有重复的「考点：」前缀，仍会污染关键词。可加一个 `data-search-ignore` 约定，构建时跳过。
  3. **UI 主题变量**。Pagefind 默认 UI 用 `--pagefind-ui-primary`、`--pagefind-ui-text`、`--pagefind-ui-background`、`--pagefind-ui-border` 等变量换肤，并提供 `new PagefindUI({ element: '#search', showSubResults: true })`。本项目搜索面板已有自己的 CSS，不必引入组件，但可以把颜色抽成 `--sr-*` 变量，方便四页统一暗色/打印样式。
- 落到本项目：搜索分类 chips、索引字段设计。
- 核验：
  - https://pagefind.app/docs/filtering/ （`data-pagefind-filter` 三种写法、保留字）
  - https://pagefind.app/docs/indexing/ （`data-pagefind-body` 限定索引范围、`data-pagefind-ignore` 排除元素）
  - https://pagefind.app/docs/api/ （`pagefind.search(term, { filters, sort })`）
  - https://github.com/Pagefind/pagefind/blob/main/docs/content/docs/ui-usage.md （`PagefindUI` 初始化、CSS 变量）
  - https://pagefind.app/docs/multilingual/ （中文/日文/泰文需要 extended release 的分词）

### 2.6 Fuse.js

- GitHub：https://github.com/krisk/Fuse
- 星标：约 20.5k
- 解决什么问题：浏览器端容错搜索，适合英文拼写错误、缩写大小写不一致。它的 `includeMatches` 还能直接给高亮提供位置。
- 可借鉴的实现思路：
  1. **配置最小化**。典型用法是 `new Fuse(items, { keys: [{name:'t', weight:2}, {name:'k', weight:1}], threshold: 0.35, ignoreLocation: true, includeScore: true, includeMatches: true, minMatchCharLength: 2 })`。`includeMatches` 返回每个字段的 `[start, end]` 区间，渲染时按区间插 `<mark>`，不用自己写正则。
  2. **中文的坑**。Fuse 的默认 tokenizer 用 `/[\p{L}\p{M}\p{N}_]+/gu` 取「连续字母/数字段」作为一个 token，不识别中文词边界；一段中文题干会成为一个长 token，对长 token 做 Bitap 模糊匹配既慢又不准。若要用，必须先把题干用 `Intl.Segmenter` 或 bigram 切成短 token，或者只让 Fuse 处理 ASCII（MCP、RAG、vLLM、K8s），中文仍走子串。
  3. **替代方案**。本项目只需要「英文缩写大小写/单字符错拼」的容错，手写 30 行 Levenshtein（仅 ASCII、长度 ≥ 4、距离 ≤ 1）即可，省掉 min+gzip 约 8.6 KB 的库和中文分词风险。
- 落到本项目：可选，优先级低于 just-the-docs 的两段式查询。
- 核验：
  - https://github.com/krisk/Fuse （README：`keys` 权重、`includeMatches`、`threshold`；full build 约 8.6 kB min+gzip，basic 约 6.8 kB）

### 2.7 MiniSearch

- GitHub：https://github.com/lucaong/minisearch
- 星标：约 6.2k
- 解决什么问题：内存中的全文索引，支持前缀、模糊、字段加权、自动建议，索引可序列化，零依赖。
- 可借鉴的实现思路：
  1. **索引与展示分离**。`fields` 决定索引哪些字段，`storeFields` 只保留结果展示需要的字段；索引可以 `toJSON()` 后随构建产物发布，前端 `MiniSearch.loadJSON(json, options)` 还原。VitePress 就是这么用的（见 2.4）。
  2. **搜索参数**。`search(q, { prefix: true, fuzzy: 0.2, boost: { title: 3, body: 1 } })`；`autoSuggest(q)` 可直接做输入建议。
  3. **适用阈值**。当前索引 200~300 条，线性 `indexOf` 的单次耗时远低于 1 ms，MiniSearch 的收益主要是排序和前缀/模糊，不是速度。等到题目 + 资源超过 1000 条、或需要「相关度排序」时再引入；届时必须同时解决中文分词。
- 落到本项目：暂不引入，作为 1000 条以后的备选。
- 核验：
  - https://github.com/lucaong/minisearch （README：`fields` / `storeFields` / `addAll` / 前缀 / 模糊 / 自动建议 / 离线）
  - https://github.com/vuejs/vitepress/blob/main/src/client/theme-default/support/local-search.ts （`MiniSearch.loadJSON` 实例）

### 2.8 lunr.js

- GitHub：https://github.com/olivernn/lunr.js
- 星标：约 9.2k
- 解决什么问题：预构建倒排索引、字段加权、尾通配符查询；just-the-docs 和早期 mkdocs-material 都用它。
- 可借鉴的实现思路：
  1. `lunr.Index.load(serializedIndex)` 可以直接加载构建期序列化的索引，避免浏览器端重建。
  2. 查询时 `query.term(tokens, { wildcard: lunr.Query.wildcard.TRAILING })` 做前缀匹配，配合 `boost` 提高标题权重。
  3. 但 lunr 默认 tokenizer 面向空格分词语言，没有中文分词/词干；索引序列化体积也偏大。本项目不建议采用，只把它「预构建索引 + 尾通配」的思路并入现有实现。
- 落到本项目：不引入。
- 核验：
  - https://github.com/olivernn/lunr.js
  - https://github.com/just-the-docs/just-the-docs/blob/main/assets/js/just-the-docs.js

### 2.9 A11Y Project

- GitHub：https://github.com/a11yproject/a11yproject.com
- 星标：约 3.9k
- 解决什么问题：把一份很长的无障碍检查清单做成静态、可分享、可断点续做的页面。它的模式几乎可以原样搬到 118 道题上。
- 可借鉴的实现思路：
  1. **`<details>` + `<summary>` + 分享锚点**。每条检查项是：
     ```html
     <details class="c-checklist" data-checklist-item-id="slug">
       <summary id="slug">标题</summary>
       ...
       <a href="#slug">Share Link</a>
     </details>
     ```
     页面加载时 `openLinkedCheckListItem()` 读取 `location.hash`，找到对应 `data-checklist-item-id` 并 `setAttribute('open', true)`。本项目的题目卡现在是 `div.q` + 自定义 `.q-h`，靠 `a11y.js` 补 `role="button"`、`tabindex="0"`、`aria-expanded`；改成原生 `<details>` 可直接获得键盘（Enter/Space）和屏幕阅读器折叠语义，从而删掉折叠相关的 ARIA 补丁（跳转链接保留）。现有 `#q-N` 深链逻辑可保留：`toggle` 事件同步 `openSet`，`openFromHash()` 改为设置 `details.open = true`。
  2. **逐项 localStorage 持久化**。A11Y 的 `processChecklistClick()` 在 `change` 时 `localStorage.setItem(checkboxId, 'checked')`，加载时 `populateChecklistFromLocalStorage()` 逐项恢复。本项目可给每题加一个「已掌握」复选框，key 用 `fde:mastered:v1:<id>`，页头统计「已掌握 37 / 118」。当前只有「不熟」星标（`WEAK_KEY`），没有正向进度。
  3. **分享链接是最便宜的功能**。每题加一个复制按钮，复制 `location.origin + location.pathname + '#q-' + idx`；配合已有的 `openFromHash()`，别人打开就能直接看到这道题。
- 落到本项目：`src/pages/fde-learning.html` 的 `renderQ()`、`openFromHash()`、`src/partials/a11y.js`。
- 核验：
  - https://github.com/a11yproject/a11yproject.com/blob/main/src/_includes/checklist__task.njk （`details` / `summary` / Share Link）
  - https://github.com/a11yproject/a11yproject.com/blob/main/src/js/checklist.js （`openLinkedCheckListItem`、localStorage 存取）

### 2.10 GOV.UK Frontend

- GitHub：https://github.com/alphagov/govuk-frontend
- 星标：约 1.5k
- 解决什么问题：在政府级无障碍要求下实现手风琴、Tab、错误摘要等组件。它的手风琴**不是** `<details>`，而是 button + `aria-expanded` + `aria-controls` + `hidden` 的完整 ARIA 实现，适合在不能改标签结构时参考。
- 可借鉴的实现思路：
  1. **展开全部 / 收起全部**。GOV.UK 在组件顶部插入一个 `button`，带 `aria-expanded`，文案在「Show all sections / Hide all sections」之间切换；点击时遍历所有 section，同步每个 header 的 `aria-expanded` 和 content 的 `hidden`。本项目题库有 118 道题，逐题点开很累；加一个「展开全部答案 / 收起全部」按钮，配合筛选状态，只操作当前可见的题卡。
  2. **会话级状态**。GOV.UK 把每个 section 的开关状态写进 `sessionStorage`，刷新后恢复。本项目已有 `openSet` 内存状态和「不熟」的 localStorage；可以再加一个 `sessionStorage` 记住本次会话展开了哪些题，避免筛选重渲染后全收起。
  3. **`beforematch` 事件**。当浏览器「页内查找」命中一个 `hidden="until-found"` 的内容时，会触发 `beforematch`；GOV.UK 监听它并展开对应 section。对本项目：如果未来用 `hidden="until-found"` 折叠答案，可让 Ctrl+F 找到答案时自动展开；当前用 `<details>` 则不需要。
  4. **ARIA 结构可直接抄**。header 是 `button`，带 `aria-expanded`、`aria-controls="<id>-content-N"`；content 是 `div`，带 `id` 和 `hidden`；heading 层级可配置（`headingLevel`）。如果暂不迁移到 `<details>`，就按这个结构改现有 `.q-h`，比现在的 `role="button"` + `tabindex` 更规范。
- 落到本项目：题库「展开全部」、折叠状态保持、`a11y.js` 的替代方案。
- 核验：
  - https://github.com/alphagov/govuk-frontend/blob/main/packages/govuk-frontend/src/govuk/components/accordion/accordion.mjs （`initControls`、`aria-expanded`、`aria-controls`、`sessionStorage`、`beforematch`）
  - https://github.com/alphagov/govuk-frontend/blob/main/packages/govuk-frontend/src/govuk/components/accordion/template.njk

### 2.11 ts-fsrs

- GitHub：https://github.com/open-spaced-repetition/ts-fsrs
- 星标：约 898
- 解决什么问题：在浏览器里跑 FSRS 间隔重复算法，不需要后端。
- 可借鉴的实现思路：
  1. **最小调用链**：
     ```js
     import { DefaultScheduler, Rating } from 'ts-fsrs'
     const scheduler = await DefaultScheduler()
     const card = scheduler.newCard({ now: new Date() })
     const preview = scheduler.preview({ card, now: new Date() })
     // preview 里每个 grade 都带一张预览卡，可把「下次间隔」直接印在按钮上
     const result = scheduler.review({ card, grade: Rating.Good, now: new Date() })
     ```
     `preview` 返回四个评分档的预览卡，适合做「重来 / 困难 / 良好 / 简单」四个按钮，并在按钮上显示「3 天」「7 天」。
  2. **持久化**。把 `result.card` 和 `result.revlog` 序列化进 localStorage，按题目 id 建 map，并加 schema 版本号；加载时把 JSON 反序列化后直接作为 card 传入。README 明确要求两者都要保存；注意 `Date` 序列化后要还原。
  3. **先做轻量版**。FSRS 对 118 道题是重武器，且没有跨设备同步。建议先实现 Leitner 5 盒（间隔 1 / 2 / 4 / 7 / 15 天），约 40 行；验证「每天真的有题可复习」后，再换 ts-fsrs。
- 落到本项目：错题本 / 今日复习队列，优先级 P2（轻量 Leitner 为 P1）。
- 核验：
  - https://github.com/open-spaced-repetition/ts-fsrs （README：`DefaultScheduler`、`newCard`、`preview`、`review`、`Rating`；v6 默认 FSRS-7）

### 2.12 quizdown

- GitHub：https://github.com/bonartm/quizdown-js
- 星标：约 123（仓库已归档）
- 解决什么问题：用类 Markdown 语法在静态站里写交互式测验，支持单选、多选、排序，答案可洗牌，提交后即时反馈。
- 可借鉴的实现思路：
  1. **题型模型**。quizdown 的三种题型是 `single-choice`、`multiple-choice`、`sequence`；sequence 题让用户拖拽排序，答案顺序每次打乱。本项目题库目前只有「问答 + 追问」，可以补两类低成本题型：
     - **排序题**：把 RAG 流程（召回 → 重排 → 生成 → 校验）、故障排查步骤打乱，让用户排；判定用数组相等。
     - **单选/多选**：从现有题目的追问里抽出选项，做「先自测再看答案」。
  2. **洗牌**。练习模式每次进入随机打乱题目顺序和选项顺序；用 Fisher-Yates，种子可选（分享同一套题时用固定种子）。
  3. **即时反馈**。选中后立刻标正确/错误并给一句解释，而不是最后统一打分；对学习类题库，即时反馈的留存明显更好。
  4. **不要引入归档库**。quizdown 已归档，完整构建产物约 290 KB（CDN 实测 297,062 字节）；只借它的题型和交互，渲染用本项目现有 HTML/CSS，约 30 行 JS 即可。
- 落到本项目：`src/data/learning.json` 的 `questions` 数组增加 `type` / `options` / `answer` 字段，`fde-learning.html` 增加练习模式。
- 核验：
  - https://github.com/bonartm/quizdown-js （README：single-choice / multiple-choice / sequence）
  - https://github.com/bonartm/quizdown-js/blob/main/docs/syntax.md （sequence 题为拖拽排序，答案始终打乱）

### 2.13 SurveyJS

- GitHub：https://github.com/surveyjs/survey-library
- 星标：约 4.9k
- 解决什么问题：JSON 定义表单/测验，浏览器端渲染、校验、条件逻辑、计分，不需要 SurveyJS 后端。
- 可借鉴的实现思路：
  1. **题目 schema 与渲染分离**。一份 JSON 描述题型、选项、校验、显示条件；渲染器只负责把 schema 变成 DOM。本项目可以把 `learning.json` 的 `questions` 扩成带 `type`、`options`、`answer`、`explain`、`followUps` 的统一 schema，构建期校验，前端只写一个渲染函数。
  2. **条件显示**。SurveyJS 的表达式里有 `visibleIf`（源码中大量使用），可以做到「答错才显示追问」「选了某个技术栈才问相关题」。本项目每道题已有 `f`（追问数组），可以加一个 `showFollowUp: 'wrong' | 'always'`，做「模拟面试」模式：先答主题，答错或标记不熟才展开追问。
  3. **客户端计分**。按题目权重累计得分，最后给分档和建议；不需要后端。
  4. **不要引入运行时**。SurveyJS 的 `survey-core` 压缩包约 0.9 MB（CDN 实测 925,280 字节），且 Survey Creator 有商业授权分层；只借 schema 思想和 `visibleIf` 模式。
- 落到本项目：模拟面试模式、题目 schema 统一。
- 核验：
  - https://github.com/surveyjs/survey-library （README：JSON 定义、quizzes / scored surveys、浏览器运行、无需后端）
  - 源码检索 `visibleIf`：https://github.com/surveyjs/survey-library/search?q=visibleIf

### 2.14 ECharts

- GitHub：https://github.com/apache/echarts
- 星标：约 67.9k
- 解决什么问题：交互式图表。对本项目更有价值的是它的无障碍配置和数据/配置分离方式，而不是图表库本身。
- 可借鉴的实现思路：
  1. **无障碍配置**。`aria.enabled` 默认 `false`；打开后 ECharts 自动生成图表的 `aria-label`，并可用 `aria.label.description` 覆盖；`aria.decal.show` 打开花纹填充（黑白打印/色盲友好），但必须同时 `aria.enabled: true`。本项目如果加薪资分布图，至少要有 `role="img"` + 文字摘要；用 ECharts 的话直接：
     ```js
     aria: {
       enabled: true,
       decal: { show: true },
       label: { description: '上海 FDE 岗位薪资分布，按经验年限分组' }
     }
     ```
  2. **数据与配置分离**。`dataset: { dimensions: ['经验','薪资中位数','样本数'], source: rows }` + `series.encode: { x: '经验', y: '薪资中位数', tooltip: ['经验','样本数'], itemName: '经验' }`，构建期只产出一份数据表，前端不再为每个系列复制数组。
  3. **体积取舍**。ECharts 5 的 `echarts.min.js` 约 1,034,102 字节（约 1.0 MB，CDN 实测 Content-Length）。本项目要求每页自包含、可离线打开，引入整包会显著拖慢首屏，也破坏「零外链」；建议构建期用 Python 生成内联 SVG（柱状图/分布图），配 `<figure role="img" aria-label="...">` 和 `<details><summary>查看数据表</summary><table>…</table></details>`。只有确实需要 tooltip/缩放/联动时，才考虑 ECharts，并改用按需引入 + 本地打包。
- 落到本项目：薪资/经验分布图；优先静态 SVG，不引入整包。
- 核验：
  - https://github.com/apache/echarts-doc/blob/master/en/option/component/aria.md （`aria.enabled` 默认 false、`label.description`、`decal.show`、标题模板）
  - https://github.com/apache/echarts-doc/blob/master/en/tutorial/dataset.md （`dataset.dimensions/source`、`series.encode`）
  - `https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js` 的 `Content-Length: 1034102`

---

## 3. 本项目现状与差距

先说明现状，后面的优先级才有依据：

| 模块 | 现状 | 差距 |
|---|---|---|
| 搜索索引 | `build.py::build_index()` 生成 4 元组：`[标题, 链接, 分类, 关键词]`；题目只存答案前 24 字 | 没有正文摘要、没有页面/章节分层、没有显式类型字段 |
| 搜索交互 | `search.js`：Ctrl+K 打开、整串 `indexOf`、按标题/分类/关键词打分、上下键 + Enter | 多词查询必须连续；无摘要/高亮；无 `?q=`；无 Tab 焦点陷阱；无分类筛选；无最近搜索 |
| 深链 | `#q-N` 已能打开题目并滚动高亮 | 没有「复制本题链接」；答案展开依赖 `openSet` + 重渲染，不是浏览器原生行为 |
| 折叠 | 题目是 `div.q` + `.q-h`，`a11y.js` 补 `role/tabindex/aria-expanded` | 非原生语义；118 题没有「展开全部」；筛选重渲染后展开状态靠内存 map |
| 进度 | 「不熟」星标存 localStorage；学习计划 checkbox 有持久化 | 没有「已掌握」正向进度；没有复习队列/到期提醒 |
| TOC | 滚动计算 `cur` 并切 `.act`，有进度条 | 不写 URL hash；当前项可能滚出 TOC 可视区 |
| 题库 | 118 题，主要为 `q/k/a/f`，另有 `cat/d` | 只有问答型；无排序/选择/计分/洗牌；无模拟面试模式 |
| 图表 | 基本是表格/CSS 排版，页面自包含 | 若加图表，需要无障碍标签 + 数据表兜底 |

---

## 4. 优先级建议（按 ROI 排序）

ROI 口径：用户可感知收益 ÷（工时 × 风险）。P0 = 每天会用、风险低；P1 = 提升学习闭环或无障碍，风险中等；P2 = 探索性或当前负收益。

| # | 优先级 | 改动 | 借鉴来源 | 工时 | 主要风险 | 验收标准 |
|---|---|---|---|---|---|---|
| 1 | P0 | 搜索多词 AND + 命中摘要 + `<mark>` 高亮 | just-the-docs | 3h | 中低：索引每页约 +25~40 KB；摘要渲染若用 `innerHTML` 有 XSS 风险 | 搜「RAG 召回」能命中不相邻的两词；结果展示命中前后各 40 字；高亮用 DOM API 生成 |
| 2 | P0 | `?q=` 打开搜索、`?h=` 目标页高亮、复制搜索链接 | mkdocs-material | 2h | 低：URL 编码、正则转义、长 URL | 复制带 `?q=` 的链接新开页面，自动打开搜索并回填；`?h=` 能在目标页高亮首个命中 |
| 3 | P0 | TOC 当前锚点写入 URL，并让当前项滚入可视区 | mkdocs-material / VitePress | 1.5h | 低：滚动抖动；`replaceState` 频率过高 | 滚动到某 H2 后地址栏出现 `#anchor`；刷新后定位正确；TOC 当前项始终可见 |
| 4 | P0 | 搜索弹窗焦点陷阱、Esc 关闭后焦点还原、`aria-activedescendant` | VitePress | 1h | 低：焦点陷阱写错会把用户困住 | Tab 在弹窗内循环；Esc 关闭后焦点回到「搜索」按钮；输入框与当前选项关联 |
| 5 | P0 | 每题「复制链接」按钮（复用现有 `#q-N`） | A11Y Project | 0.5h | 低：Clipboard 权限失败需降级 | 复制 `...#q-12`，新开页面自动展开该题并滚动到位 |
| 6 | P1 | 搜索分类 chips：全部/章节/面试题/资源/项目 | Pagefind | 1.5h | 低：索引字段变更，需同步构建与前端 | 选「面试题」后结果只剩题目；与关键词组合过滤正确 |
| 7 | P1 | 英文缩写大小写/单字符错拼兜底（Levenshtein ≤1，仅 ASCII） | just-the-docs | 1.5h | 低：误纠错；限制长度 ≥4、距离 ≤1 | 搜 `MCp` 能命中 `MCP`；中文查询不受影响 |
| 8 | P1 | 每题「已掌握」复选框 + 页头进度统计 | A11Y Project | 2h | 低：localStorage key 冲突/配额 | 刷新后状态保留；统计显示「已掌握 N/118」；与「不熟」互不覆盖 |
| 9 | P1 | 「展开全部答案 / 收起全部」+ sessionStorage 记住本次展开 | GOV.UK Frontend | 1.5h | 低：与筛选/练习模式状态冲突 | 只展开当前筛选可见的题；刷新后本次会话的展开状态恢复 |
| 10 | P1 | 题目卡迁移到原生 `<details>/<summary>`，删除 `a11y.js` 中折叠相关的 ARIA 补丁 | A11Y Project | 3h | 中高：现有 `openSet`、CSS 动画、打印样式、筛选重渲染都依赖 `.q` 结构 | Enter/Space 可展开；屏幕阅读器读出「折叠/展开」；打印时答案全部可见；`#q-N` 仍可用 |
| 11 | P1 | 图表无障碍：`role="img"` + `aria-label` + 花纹/数据表兜底 | ECharts | 3h | 中：若改为内联 SVG，需要重画现有图表 | 每张图有文字摘要；`<details>` 里有数据表；灰度打印仍可区分系列 |
| 12 | P1 | 排序题 + 选项洗牌 + 即时反馈 | quizdown | 4h | 中：题目 schema 变更、判分逻辑 | 排序题可拖拽/键盘操作；答对/答错即时反馈；刷新后练习进度可选保留 |
| 13 | P1 | Leitner 5 盒错题复习队列（1/2/4/7/15 天） | ts-fsrs（轻量替代） | 4h | 中：跨天计算、设备间不同步 | 首页/题库页显示「今日到期 N 题」；评分后下次到期日正确 |
| 14 | P2 | 完整 FSRS 调度（四档评分 + 间隔预览） | ts-fsrs | 8h | 高：算法版本变化、无同步、复杂度 | 四个评分按钮显示下次间隔；card/revlog 可导出导入 |
| 15 | P2 | 模拟面试：答错才展开追问、按题计分 | SurveyJS | 5h | 中：追问链状态、计分权重设计 | 答错后出现追问；结束有分档与薄弱项建议 |
| 16 | P2 | 构建期 jieba/Segmenter 词项索引，提升中文召回 | VitePress | 4h | 中高：索引膨胀、查询端/索引端分词不一致 | 「召回率」能命中含「召回」的题；索引体积增长 <30% |
| 17 | P2 | 引入 Fuse.js 做主搜索 | Fuse.js | 3h | 中：中文分词、精确率下降、min+gzip 约 8.6 KB | 仅当 16 完成后评估；中文查询不出现无关结果 |
| 18 | P2 | 引入 MiniSearch 替换线性搜索 | MiniSearch | 8h | 高：构建链、分词、索引序列化 | 1000 条以上再评估；搜索延迟与排序明显优于现状 |
| 19 | P2 | 引入 Pagefind 构建后索引 | Pagefind | 4h | 高：额外 Node 构建步骤、分片 fetch、离线直开不确定 | 仅当站点扩到 50+ 页再评估 |

### 4.1 建议的落地批次

- **第一批（约 8 小时，P0）**：1 → 2 → 3 → 4 → 5。集中在 `search.js` 与四页共用的注入脚本，不改数据 schema，风险最低，完成后搜索从「能用」变成「可分享、可回访」。
- **第二批（约 6.5 小时，P1 前半）**：6 → 7 → 8 → 9。只改索引字段和题库页，能明显提升题库的使用频率。
- **第三批（约 14 小时，P1 后半）**：10 → 11 → 12 → 13。涉及 DOM 结构、图表、题型和复习调度，建议逐项灰度，每项完成后跑一次 `python src/build.py` 和 `tests/test_pages.py`。
- **P2 暂缓**：14-19 都属于「有更好、没有也不影响」的探索项；尤其 17-19 与当前「自包含、可离线」的约束冲突，除非站点规模发生数量级变化，否则不做。

### 4.2 按页面的落点

| 页面 | 优先加的借鉴 |
|---|---|
| 四城全景（index） | TOC URL 同步（#3）、图表无障碍（#11）、搜索深链（#2） |
| 上海地图（shanghai-fde） | 章节摘要与高亮（#1）、分类 chips（#6）、图表数据表（#11） |
| 匹配诊断（shanghai-fde-match） | 搜索深链（#2）、TOC 跟随（#3）；匹配结果可加「复制结论链接」 |
| 题库资源（fde-learning） | 多词搜索（#1）、复制题目链接（#5）、已掌握进度（#8）、展开全部（#9）、`<details>` 迁移（#10）、排序题（#12）、Leitner（#13） |

---

## 5. 不建议借鉴

| 方案 | 为什么不适合本项目 | 替代做法 |
|---|---|---|
| 用 docsify / MkDocs Material / VitePress 整体替换 | 三者都要求把内容改成 Markdown 或 Vue 组件，并引入 Node/Python SSG 构建链；本项目的四页是手工调过的自包含 HTML，有定制图表、打印样式和 `build.py` 注入逻辑，迁移成本远大于收益 | 只借交互模式（搜索深链、TOC 跟随、摘要高亮），保留现有构建方式 |
| Pagefind 全量替换搜索 | 需要构建后额外跑 Node CLI 生成 `pagefind/` 目录，运行时按分片 fetch 索引；本项目强调每页自包含、可 `file://` 直接打开，分片索引能否加载取决于浏览器对本地文件 fetch 的限制；4 页规模也用不上分片 | 保留内联 JSON 索引；只借 `data-pagefind-filter` 的过滤维度和 `data-pagefind-body/ignore` 的边界思想 |
| MiniSearch 替换现有线性搜索 | 当前 200~300 条记录，`indexOf` 单次远低于 1 ms；MiniSearch 的收益是排序/前缀/模糊，不是速度。引入后还要解决中文分词、索引序列化和每页内联体积 | 先做多词 AND + 两段式查询（#1、#7）；超过 1000 条再评估 |
| lunr.js | 默认 tokenizer 面向空格分词语言，无中文分词/词干；索引序列化体积偏大；生态已老 | 用 just-the-docs 的查询策略，不引入 lunr |
| Fuse.js 作为主搜索 | 默认分词不识别中文词边界，长中文 token 的 Bitap 匹配又慢又不准；全量模糊还会把「RAG」匹配到「RAGAS」等无关项；min+gzip 约 8.6 KB，内联到四页后每页仍有解析成本 | 中文用子串/多词 AND；英文缩写用 30 行 Levenshtein 兜底（#7）；只借 `includeMatches` 的高亮思路 |
| SurveyJS 运行时 | 完整渲染器几百 KB，Survey Creator 还有商业授权分层；本项目只需要「JSON 题目 + 条件显示 + 计分」这三个概念 | 自建 5 字段题目 schema（type/options/answer/explain/followUps），渲染用现有 HTML/CSS |
| ECharts 整包 | `echarts.min.js` 约 1.0 MB；本项目要求零外链、可离线、每页自包含，整包会显著拖慢首屏；当前图表是静态快照，不需要 tooltip/缩放 | 构建期用 Python 生成内联 SVG + `<figure>` 文字摘要 + `<details>` 数据表；确实要交互时再按需引入 |
| Observable Plot | 同样是运行时 JS 图表库，输出依赖浏览器执行；本项目的图表是报告快照，构建期生成 SVG 更简单、更小、可打印 | 构建期 SVG / 手写柱状图；不引入运行时 |
| 完整 Anki / FSRS 克隆 | 118 道题、单设备、无后端同步；FSRS 的算法复杂度和状态迁移成本高于收益，容易做成「上线即弃」的功能 | 先做 Leitner 5 盒（#13），验证每天真的有复习行为后再升级 ts-fsrs |
| Pagefind 自带 UI | Pagefind 的 Default UI / Component UI 会引入自己的 DOM 和 CSS，主题主要靠 CSS 变量，和现有搜索面板的样式/交互不一致；本项目已有 Ctrl+K 面板 | 保留现有面板，只借它的过滤字段和 CSS 变量命名 |
| `hidden="until-found"` + `beforematch` 作为唯一深链方案 | `beforematch` / `hidden="until-found"` 是较新的浏览器能力，不能假设所有目标浏览器都支持；仅靠它会让部分用户点深链看不到内容 | 保留现有 hash + `details.open` 的显式处理；`beforematch` 只作为渐进增强 |

---

## 6. 核验记录

| 结论 | 核验位置 |
|---|---|
| docsify 默认 `depth: 2`、`maxAge: 86400000`、IndexedDB 表结构 | `docsifyjs/docsify` → `src/plugins/search/index.js`、`src/plugins/search/search.js` |
| docsify `subMaxLevel` / `auto2top` | https://docsify.js.org/#/configuration |
| Material 的 `?q=` / `?h=`、`search.suggest/highlight/share` | https://squidfunk.github.io/mkdocs-material/setup/setting-up-site-search/ |
| Material 的 `navigation.tracking` / `toc.follow` | https://squidfunk.github.io/mkdocs-material/setup/setting-up-navigation/ |
| just-the-docs 构建期 `zzzz-search-data.json`、`boost: 10`、尾通配、`editDistance` 兜底、高亮 span | `just-the-docs/just-the-docs` → `lib/tasks/search.rake`、`assets/js/just-the-docs.js` |
| VitePress `MiniSearch.loadJSON` 与 `fuzzy: 0.2 / prefix: true / boost` 参数 | `vuejs/vitepress` → `src/client/theme-default/support/local-search.ts` |
| VitePress 用 `Intl.Segmenter` 处理无空格文本 | `vuejs/vitepress` → `src/shared/shared.ts` |
| VitePress 搜索弹窗的 `useFocusTrap`、`aria-activedescendant`、`inert` | `vuejs/vitepress` → `src/client/theme-default/components/VPLocalSearchBox.vue` |
| Pagefind 过滤属性与 `pagefind.search(term, { filters })` | https://pagefind.app/docs/filtering/ 、https://pagefind.app/docs/api/ |
| Pagefind 的 `data-pagefind-body` / `data-pagefind-ignore` 索引边界 | https://pagefind.app/docs/indexing/ |
| Pagefind 中文/日文/泰文需要 extended release 的分词 | https://pagefind.app/docs/multilingual/ |
| PagefindUI 初始化与 CSS 变量 | `Pagefind/pagefind` → `docs/content/docs/ui-usage.md` |
| Fuse 的 `keys` / `includeMatches` / 体积 | https://github.com/krisk/Fuse （README） |
| Fuse 默认 tokenizer 的正则（不识别中文词边界） | `krisk/Fuse` → `src/search/token/analyzer.ts` （`/[\p{L}\p{M}\p{N}_]+/gu`） |
| MiniSearch 的 `fields` / `storeFields` / `autoSuggest` / 离线 | https://github.com/lucaong/minisearch （README） |
| A11Y Project 的 `<details>` + Share Link + localStorage | `a11yproject/a11yproject.com` → `src/_includes/checklist__task.njk`、`src/js/checklist.js` |
| GOV.UK 手风琴的 `aria-expanded` / `aria-controls` / `sessionStorage` / `beforematch` | `alphagov/govuk-frontend` → `packages/govuk-frontend/src/govuk/components/accordion/accordion.mjs` |
| ts-fsrs 的 `DefaultScheduler` / `newCard` / `preview` / `review` | https://github.com/open-spaced-repetition/ts-fsrs （README） |
| quizdown 的 single/multiple/sequence 题型与洗牌 | `bonartm/quizdown-js` → `README.md`、`docs/syntax.md` |
| SurveyJS 的 JSON 驱动、浏览器运行、无需后端、`visibleIf` | https://github.com/surveyjs/survey-library （README + 源码检索） |
| ECharts `aria.enabled` 默认 false、`decal.show`、`label.description` | `apache/echarts-doc` → `en/option/component/aria.md` |
| ECharts `dataset` + `series.encode` | `apache/echarts-doc` → `en/tutorial/dataset.md` |
| ECharts 5 压缩包约 1.0 MB | jsDelivr `echarts@5/dist/echarts.min.js` 的 `Content-Length: 1034102` |
| SurveyJS / quizdown 体积 | jsDelivr 实测 `survey-core@1/survey.core.min.js` 925,280 字节、`quizdown@latest/public/build/quizdown.js` 297,062 字节 |

> 说明：星标为 2026-12-02 的 GitHub API 值，会随时间变化；「工时」是按本项目现有代码量（`search.js` 约 140 行、`fde-learning.html` 内联脚本约 300 行、`build.py` 约 350 行）估算的实现时间，不含写测试和跨浏览器回归。所有「建议」都是模式借鉴，不代表已在本项目验证过效果。