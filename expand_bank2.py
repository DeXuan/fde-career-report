# -*- coding: utf-8 -*-
"""第二轮完善：新增实战题型、动手项目、工具链、双版本学习计划。"""
import io, json, re

NEW_Q = [
    # ============ 故障排查 ============
    dict(cat="incident", d="进阶", q="上线第二天，客服反馈「大部分问题都超时」，你怎么排查？", k="考点：线上事故定位",
         a="先分诊再深挖：<ol><li><b>确认范围</b>：全员还是部分用户？所有场景还是特定问题？</li><li><b>分段看延迟</b>：检索 / 重排 / TTFT / 生成，哪一段涨了</li><li><b>看流量</b>：是否有突发峰值、是否被爬虫或压测打爆</li><li><b>看资源</b>：GPU 显存、队列长度、向量库连接数</li><li><b>看变更</b>：最近有没有发版、改配置、更新知识库</li></ol>先止损（限流/扩容/回滚），再定位根因。",
         f=["你会先回滚还是先定位？依据是什么？", "怎么避免下次同样的问题？"]),
    dict(cat="incident", d="基础", q="客户说「昨天还好好的，今天完全不能用」，第一步做什么？", k="考点：变更管理",
         a="第一步不是查代码，是<b>对齐事实与变更</b>：<ol><li>确认「完全不能用」的具体表现（报错？空白？超时？）</li><li>确认时间点与影响范围</li><li>拉变更清单：版本、配置、模型、数据、网络、证书</li><li>用回滚验证假设——能恢复就说明是变更引起</li></ol>经验：这类问题 80% 是变更导致，20% 是外部依赖（证书过期、上游接口改了）。",
         f=["如果客户说没做过任何变更呢？"]),
    dict(cat="incident", d="进阶", q="检索突然全部返回空结果，可能是什么原因？", k="考点：链路排查",
         a="按可能性排：<ol><li><b>索引被重建或清空</b>（最常见）</li><li><b>embedding 模型被换</b>，查询向量与索引维度/空间不一致</li><li><b>filter 条件过严</b>：权限或时间过滤把结果全滤掉</li><li><b>向量库连接失败</b>，代码降级成返回空而不是报错</li><li>数据被误删或 collection 名写错</li></ol>加分项：能说出「空结果必须告警，不能静默降级」。",
         f=["怎么快速验证是索引问题还是查询问题？"]),
    dict(cat="incident", d="进阶", q="模型输出开始夹带英文或格式错乱，怎么查？", k="考点：输出异常定位",
         a="<ol><li><b>Prompt 是否被改</b>：版本管理里对比最近一次变更</li><li><b>模型是否切换</b>：路由/配置/灰度是否把流量导到另一个模型</li><li><b>上下文是否被污染</b>：检索进来的块含大量英文或表格</li><li><b>参数</b>：temperature、max_tokens 是否被调整</li><li><b>输入异常</b>：用户问题本身是英文或超长</li></ol>做法：固定一个回归用例集，改完立刻跑，能第一时间发现行为漂移。",
         f=["怎么给输出格式做自动校验？"]),
    dict(cat="incident", d="高阶", q="GPU 显存 OOM 频繁出现，怎么定位？", k="考点：资源治理",
         a="<ol><li><b>看并发与上下文长度分布</b>：长请求是主因，看 P99 输入长度</li><li><b>KV Cache 配置</b>：gpu_memory_utilization、max_model_len 是否过大</li><li><b>是否有内存泄漏</b>：长时间运行显存缓慢上涨</li><li><b>是否多模型共存</b>：一个卡上跑两个服务</li><li><b>批大小</b>：max_num_seqs 过大</li></ol>应对：限制最大输入长度、请求分级（长请求单独队列）、设置显存水位告警。",
         f=["长请求为什么要单独队列？"]),
    dict(cat="incident", d="进阶", q="知识库更新后，答案开始引用旧内容，为什么？", k="考点：数据一致性",
         a="<ol><li><b>旧向量没删</b>：只做了增量写入，没做覆盖/删除</li><li><b>缓存未失效</b>：检索结果或答案缓存仍指向旧版本</li><li><b>版本没切换</b>：索引有版本号但服务还指向老 collection</li><li><b>多副本不同步</b>：部分实例读到新数据，部分没有</li><li><b>文档 id 生成规则</b>：同一文档每次上传生成新 id，导致新旧共存</li></ol>根治：文档级唯一 id + 内容哈希 + 版本化索引 + 缓存带版本号。",
         f=["怎么做「更新即生效」又不影响线上？"]),

    # ============ 场景判断 ============
    dict(cat="scenario", d="高阶", q="客户要求在合同里写「准确率 99%」，你怎么回应？", k="考点：期望管理",
         a="不要直接答应，也不要直接拒绝——<b>把模糊承诺变成可执行条款</b>：<ol><li>先定义「准确率」：是检索命中、答案正确，还是业务结果正确？</li><li>共同确定评测集与判定口径，写进附件</li><li>分场景承诺：高频标准问题 ≥95%，复杂问题给「拒答 + 转人工」</li><li>约定不达标时的处理方式（迭代期、验收分期）</li><li>明确「拒答」是正确行为，不是失败</li></ol>核心：<b>可验收的 90% 好过不可验证的 99%。</b>",
         f=["客户坚持要 99% 怎么办？", "你会怎么设计拒答策略？"]),
    dict(cat="scenario", d="进阶", q="客户技术负责人坚持用他们指定的开源模型，但你评估后觉得效果不够，怎么办？", k="考点：影响力与专业判断",
         a="<ol><li><b>不硬顶</b>：先接受，用他们的真实数据做小样本对照实验</li><li><b>用数据说话</b>：同一批 50 条问题，两个模型各跑一遍，看任务成功率差距</li><li><b>给折中方案</b>：双模型路由（简单问题用指定模型，难题升级）、或先小范围上线</li><li><b>讲清风险</b>：把「效果不达标」换算成业务影响（人工兜底比例）</li></ol>表达：<b>我不是反对你的选择，我是帮你把选择的代价算清楚。</b>",
         f=["如果对方是客户老板而不是技术负责人呢？"]),
    dict(cat="scenario", d="基础", q="客户现场演示时断网了，你怎么处理？", k="考点：交付准备",
         a="<ol><li><b>事前</b>：准备离线环境 + 本地模型 + 录屏 + 静态截图，永远不要只依赖现场网络</li><li><b>现场</b>：先坦诚说明，切换到本地环境或录屏；把演示转为讲架构与已交付案例</li><li><b>事后</b>：补一次线上演示，并复盘为什么没准备</li></ol>加分项：能说出「演示前 30 分钟必做一次全链路自检」的习惯。",
         f=["如果本地环境也起不来呢？"]),
    dict(cat="scenario", d="高阶", q="客户数据质量极差（大量重复、格式混乱、没有主数据），项目怎么推进？", k="考点：范围与预期控制",
         a="<ol><li><b>先出数据体检报告</b>：重复率、缺失率、格式一致性，用数据让客户看见问题</li><li><b>把数据治理拆成独立阶段</b>：单独的工作量与预算，不要默认含在 AI 项目里</li><li><b>限定范围</b>：先选数据最干净的 1–2 个场景跑通，建立信心</li><li><b>明确「垃圾进垃圾出」</b>：写进风险清单</li></ol>这是 FDE 最容易踩的坑——接了项目才发现 70% 时间在做数据清洗。",
         f=["客户不愿意为数据治理单独付费怎么办？"]),
    dict(cat="scenario", d="进阶", q="验收前一天发现效果不达标，怎么办？", k="考点：危机处理",
         a="<ol><li><b>立刻定位</b>：是哪类问题不达标？占多少比例？</li><li><b>区分可修与不可修</b>：参数/提示词能修 vs 需要补数据/换模型</li><li><b>主动沟通</b>：给出「已达标部分先验收 + 剩余给整改计划」的方案，不要拖到验收会上才说</li><li><b>复盘</b>：为什么没在中间节点发现——通常是缺少过程评测</li></ol>关键：<b>提前暴露问题叫专业，验收当天暴露叫事故。</b>",
         f=["客户拒绝分期验收怎么办？"]),
    dict(cat="scenario", d="进阶", q="客户想跳过 POC 直接上生产，你怎么处理？", k="考点：风险管理",
         a="<ol><li><b>先理解动机</b>：赶工期、预算年度、还是对技术有信心？</li><li><b>提轻量 POC</b>：1–2 周、只验证最关键的假设（数据能不能用、效果够不够）</li><li><b>列风险清单</b>：跳过 POC 的具体风险 + 责任边界，书面确认</li><li><b>分阶段上线</b>：先小范围灰度，保留回滚</li></ol>不要为了签单隐瞒风险——后期的返工会把利润吃光。",
         f=["怎么用一页纸讲清跳过 POC 的风险？"]),

    # ============ 代码审查 ============
    dict(cat="codereview", d="进阶", q="这段分块代码有什么问题？<pre style='background:#f4f1f8;padding:10px;border-radius:6px;font-size:11px;overflow:auto;margin-top:8px'>def chunk(text, size=500, overlap=50):\n    i = 0\n    while i &lt; len(text):\n        yield text[i:i+size]\n        i += size - overlap</pre>", k="考点：代码审查",
         a="至少五个问题：<ol><li><b>没有语义边界</b>：按字符硬切，中文句子和表格会被切断</li><li><b>overlap ≥ size 会死循环</b>：若 overlap 配置错误，i 不前进</li><li><b>空文本未处理</b>：返回空块或异常</li><li><b>缺元数据</b>：没有记录来源、页码、标题路径，后续无法溯源</li><li><b>表格会被切碎</b>：应表格单独处理</li></ol>改进：按段落/句子切、overlap 用语义单元而非字符、加参数校验、保留元数据。",
         f=["overlap 你会怎么设？依据是什么？"]),
    dict(cat="codereview", d="进阶", q="这段重试代码有什么风险？<pre style='background:#f4f1f8;padding:10px;border-radius:6px;font-size:11px;overflow:auto;margin-top:8px'>for _ in range(5):\n    try:\n        resp = requests.post(url, json=payload)\n        break\n    except Exception:\n        continue</pre>", k="考点：健壮性审查",
         a="<ol><li><b>没有超时</b>：requests 默认不超时，会一直挂住</li><li><b>重试非幂等 POST</b>：可能重复下单/重复建单</li><li><b>没有退避</b>：5 次瞬间重试，等于打对方接口</li><li><b>吞掉异常</b>：最后失败也没有抛出或记录</li><li><b>没判断状态码</b>：4xx 也会被当成成功</li></ol>改进：加 timeout、只对幂等请求重试、指数退避+抖动、区分可重试错误、失败要有明确出口。",
         f=["哪些状态码应该重试？"]),
    dict(cat="codereview", d="高阶", q="这段 RAG 检索代码有什么安全问题？<pre style='background:#f4f1f8;padding:10px;border-radius:6px;font-size:11px;overflow:auto;margin-top:8px'>docs = vector_store.search(query, top_k=10)\nallowed = [d for d in docs if d.metadata[\"dept\"] == user.dept]</pre>", k="考点：数据权限",
         a="<ol><li><b>先检索后过滤</b>：无权内容已经进入结果，日志/缓存/下游都可能泄露</li><li><b>top_k 被稀释</b>：10 条里可能只剩 1–2 条有权，召回质量骤降</li><li><b>只按部门过滤不够</b>：还有项目级、文档级、个人级权限</li><li><b>metadata 可被伪造</b>：入库时若未校验，权限字段可能不可信</li></ol>正确做法：把权限条件作为<b>检索时的 filter</b>下发到向量库，metadata 由服务端写入且不可被用户指定。",
         f=["多租户场景怎么设计隔离？"]),
    dict(cat="codereview", d="进阶", q="这段流式拼接代码为什么偶尔丢字？<pre style='background:#f4f1f8;padding:10px;border-radius:6px;font-size:11px;overflow:auto;margin-top:8px'>buffer = \"\"\nfor chunk in stream:\n    buffer += chunk\n    if \"}\" in chunk:\n        data = json.loads(buffer)\n        buffer = \"\"</pre>", k="考点：流式处理",
         a="<ol><li><b>用「chunk 里有没有 }」判断不严谨</b>：} 可能在字符串值内部，也可能跨 chunk</li><li><b>JSON 可能跨多个 chunk</b>：buffer 还没完整就解析，抛异常后数据丢失</li><li><b>一次 chunk 可能含多条 JSON</b>：只解一条就清空 buffer，后面的丢了</li><li><b>缺少长度上限</b>：异常时 buffer 无限增长</li></ol>正确做法：按分隔符（如换行）切分事件、累积到完整边界再解析、解析失败保留 buffer 等下一块、设置上限。",
         f=["SSE 的 data 行格式怎么处理？"]),
]

PROJECTS = [
    dict(no="P1", t="企业知识库问答", d="进阶", dur="5–8 天",
         goal="做出一个能演示、能量化效果的 RAG 系统，而不是跑通 Demo。",
         out=["50 页以上真实文档", "召回率 ≥85%", "回答带可点击引用", "能口头讲清切分与排查思路"],
         stack="LlamaIndex · bge-m3 · pgvector · bge-reranker"),
    dict(no="P2", t="多工具 Agent", d="进阶", dur="4–6 天",
         goal="实现一个带 3 个工具、有护栏、可观测的 Agent。",
         out=["检索 / 查询 / 写库三类工具", "任务成功率 ≥80%", "有步数上限与重复检测", "能演示失败降级"],
         stack="LangGraph · MCP · FastAPI"),
    dict(no="P3", t="vLLM 部署与压测", d="进阶", dur="3–5 天",
         goal="能在客户内网独立部署一套推理服务并出报告。",
         out=["单卡部署 7B 模型", "AWQ 量化前后对比", "并发-吞吐-P95 曲线", "显存估算与硬件建议"],
         stack="vLLM · Qwen2.5-7B · nvidia-smi"),
    dict(no="P4", t="RAG 评测体系", d="高阶", dur="3–4 天",
         goal="把「效果不错」变成可量化、可回归的指标。",
         out=["100 条评测集（含边界）", "RAGAS 基线分数", "一轮优化的量化提升", "可复跑的评测脚本"],
         stack="RAGAS · pandas · LLM-as-Judge"),
    dict(no="P5", t="离线交付包", d="高阶", dur="3–5 天",
         goal="模拟客户内网，从零装一遍。",
         out=["镜像 + 权重 + 依赖清单", "无网环境安装成功", "离线升级与回滚方案", "部署手册"],
         stack="Docker · K8s/k3s · Nginx"),
    dict(no="P6", t="交付 SOP 与案例库", d="基础", dur="2 天",
         goal="沉淀方法论，面试时能讲体系而不只是零散经验。",
         out=["五阶段 SOP（诊断/方案/POC/上线/运营）", "验收标准模板", "3 个 STAR 项目故事", "常见问题库"],
         stack="文档 · 复盘"),
]

TOOLCHAIN = [
    dict(c="运行时", items=["Python 3.10+", "uv 或 conda", "Docker", "Git"]),
    dict(c="模型", items=["Qwen2.5-7B-Instruct", "bge-m3（embedding）", "bge-reranker-v2-m3", "（可选）DeepSeek-V3 API"]),
    dict(c="检索", items=["pgvector（起步）", "Qdrant / Milvus（进阶）", "rank_bm25 或 Elasticsearch"]),
    dict(c="编排", items=["LangGraph", "LlamaIndex", "FastAPI（服务化）"]),
    dict(c="评测与观测", items=["RAGAS", "Langfuse / LangSmith", "自建评测脚本"]),
    dict(c="部署", items=["vLLM / SGLang", "k3s（本地模拟 K8s）", "Nginx（反代与限流）"]),
]

PLANS = {
    "std": dict(
        name="8 周标准版", hours="每周 10–12 小时", tag="适合在职",
        note="按「先跑通链路、再补工程化、最后练表达」的顺序。每周有明确验收物，做不出来就不要进入下一周。",
        weeks=[
            dict(w="W1", h="RAG 检索链路", p="目标是能画出完整链路并解释每一步。",
                 t=["读 LlamaIndex 索引与检索章节（3h）", "用 bge-m3 + pgvector 搭最小检索（4h）", "实现 BM25 + 向量混合检索（RRF）（2h）", "在 50 页文档上测 Hit Rate@10（1h）"],
                 out="链路图 + Hit Rate ≥80%", q="RAG 1–5", res="LlamaIndex 文档"),
            dict(w="W2", h="RAG 工程化", p="从「能跑」到「敢交付」。",
                 t=["实现父子块与 rerank（4h）", "处理表格与扫描件（3h）", "加引用溯源与拒答（3h）", "记录三组对比实验（2h）"],
                 out="召回率 ≥85% + 可点击引用", q="RAG 6–9", res="bge-reranker / RAGAS"),
            dict(w="W3", h="评测体系", p="把效果变成数字，这是面试最加分的一项。",
                 t=["建 100 条评测集（含边界 case）（4h）", "跑 RAGAS 基线（3h）", "做一轮优化并复测（3h）"],
                 out="评测报告：基线 / 优化后 / 结论", q="RAG 10–15", res="RAGAS 文档"),
            dict(w="W4", h="Agent 与 MCP", p="能实现一个带护栏的多步 Agent。",
                 t=["读 MCP 规范并跑通示例 server（3h）", "LangGraph 实现 ReAct 循环（4h）", "加步数上限 / 超时 / 重复检测（2h）", "做一个三工具 Agent（3h）"],
                 out="任务成功率 ≥80% + 降级演示", q="Agent 1–13", res="MCP 规范 / LangGraph"),
            dict(w="W5", h="推理部署", p="能在内网独立部署并出具压测报告。",
                 t=["vLLM 单卡部署 7B（3h）", "AWQ 量化并对比效果（3h）", "压测吞吐-P95 曲线（4h）", "整理压测报告（2h）"],
                 out="4 组数据 + 硬件选型建议", q="推理部署 1–11", res="vLLM 文档 / Self-LLM"),
            dict(w="W6", h="私有化与信创", p="把技术串成可交付的方案。",
                 t=["整理离线交付清单（3h）", "昇腾 CANN/MindIE 跑通推理（4h）", "写验收标准模板（2h）", "整理 3 个信创踩坑案例（1h）"],
                 out="无网环境完成一次安装演练", q="私有化 1–10", res="昇腾文档 / ModelArts"),
            dict(w="W7", h="交付方法论", p="从工程师变成交付负责人。",
                 t=["写 FDE 项目交付 SOP（4h）", "准备 3 个 STAR 项目故事（3h）", "做 2 道系统设计题（3h）"],
                 out="SOP 五阶段齐全 + 3 分钟能讲完故事", q="笔试设计题 1–3", res="行为题 1–9"),
            dict(w="W8", h="模拟面试", p="把会的东西讲清楚，这是最后一公里。",
                 t=["过一遍 88 道题，标记不熟（4h）", "录音复盘 3 次模拟面试（3h）", "按目标 JD 定制简历（2h）", "准备反问清单（1h）"],
                 out="不熟题 <15 道 + 简历 30 秒讲清", q="全部", res="—"),
        ]),
    "sprint": dict(
        name="4 周冲刺版", hours="每周 20–24 小时", tag="适合脱产 / 急投",
        note="压缩掉「系统学习」，只保留「能演示 + 能讲清」。适合已经有交付经验、只需要补齐 AI 部分的人。",
        weeks=[
            dict(w="W1", h="RAG 全链路 + 评测", p="一周内做出能演示的知识库并给出评测报告。",
                 t=["搭最小 RAG：解析→切分→混合检索（6h）", "加 rerank 与引用溯源（6h）", "建 100 条评测集（5h）", "跑基线并做一轮优化（5h）"],
                 out="召回率 ≥85% + 评测报告", q="RAG 1–15", res="LlamaIndex / RAGAS"),
            dict(w="W2", h="Agent + 部署", p="Agent 和推理部署各出一份可展示产物。",
                 t=["LangGraph ReAct + 三工具（8h）", "vLLM 部署 + AWQ 量化（7h）", "压测报告（4h）", "给 Agent 加护栏（3h）"],
                 out="Agent 成功率 ≥80% + 压测报告", q="Agent 1–13 / 部署 1–11", res="LangGraph / vLLM"),
            dict(w="W3", h="私有化 + 交付", p="把技术能力包装成交付能力。",
                 t=["做离线交付包并演练安装（8h）", "昇腾环境跑通推理（6h）", "写 SOP 与验收模板（5h）", "准备 3 个 STAR 故事（3h）"],
                 out="离线演练成功 + SOP", q="私有化 1–10", res="昇腾文档"),
            dict(w="W4", h="面试冲刺", p="只做三件事：刷题、模拟、投递。",
                 t=["刷 88 题并标记不熟（8h）", "5 次模拟面试录音（6h）", "简历定制 + 投递 5 家（5h）", "复盘补漏（3h）"],
                 out="不熟 <10 题 + 投出 5 家", q="全部", res="—"),
        ]),
}


def main():
    p = 'deploy/fde-learning.html'
    s = io.open(p, encoding='utf-8').read()
    m = re.search(r'<script type="application/json" id="fde-study-data">(.*?)</script>', s, re.S)
    data = json.loads(m.group(1))

    data["questions"].extend(NEW_Q)
    data["projects"] = PROJECTS
    data["toolchain"] = TOOLCHAIN
    data["plans"] = PLANS

    s = s[:m.start(1)] + json.dumps(data, ensure_ascii=False) + s[m.end(1):]
    io.open(p, 'w', encoding='utf-8').write(s)

    cnt = {}
    for q in data["questions"]:
        cnt[q["cat"]] = cnt.get(q["cat"], 0) + 1
    print("questions:", len(data["questions"]), cnt)
    print("projects:", len(PROJECTS), "| toolchain:", len(TOOLCHAIN))


if __name__ == "__main__":
    main()