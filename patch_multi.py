# -*- coding: utf-8 -*-
"""多选题题型 + 题库分批渲染（首屏压缩）。"""
import io, json

P = 'src/pages/fde-learning.html'
s = io.open(P, encoding='utf-8').read()


def rep(old, new, label):
    global s
    assert old in s, "anchor missing: " + label
    s = s.replace(old, new, 1)
    print("OK", label)


# ---------- 1. 多选题数据 ----------
DATA_FILE = 'src/data/learning.json'
d = json.load(io.open(DATA_FILE, encoding='utf-8'))

d["mcqMulti"] = [
    {"q": "下列哪些做法能降低 RAG 的幻觉率？（多选）",
     "o": ["接入 bge-reranker 做精排", "强制引用溯源并对无依据内容拒答", "把 temperature 调到 1.0 增加多样性", "将 chunk 统一放大到 2000 字"],
     "r": [0, 1],
     "a": "rerank 提升上下文相关性；引用校验 + 拒答从机制上拦截无据输出。调高 temperature 会增加随机性；超长 chunk 会引入更多噪声。"},
    {"q": "客户内网私有化部署时，哪些属于必做项？（多选）",
     "o": ["全部组件打包为离线镜像", "权限过滤前置到检索层", "用公网 CDN 加速模型下载", "API Key 明文存放在前端配置"],
     "r": [0, 1],
     "a": "离线镜像与权限前置是私有化的硬要求；内网环境不存在 CDN 场景，密钥必须走服务端。",
     "zh": True},
    {"q": "哪些手段能提升 Agent 的任务成功率？（多选）",
     "o": ["工具入参做 schema 校验并自纠正", "设置最大步数、超时与重复检测", "建评测集做回归防止改坏", "把所有工具不加筛选地塞给单个 Agent"],
     "r": [0, 1, 2],
     "a": "校验、护栏与回归评测是成功率三大支柱；工具越多模型选错的概率越高，应按场景拆分。"},
    {"q": "信创环境适配时，哪些是真实存在的差异点？（多选）",
     "o": ["用 CANN / MindIE 替代 CUDA 推理栈", "麒麟 OS 的 glibc 与字体差异", "达梦数据库的 SQL 方言与分页语法", "CUDA 二进制可直接在昇腾上运行"],
     "r": [0, 1, 2],
     "a": "昇腾不能直接运行 CUDA 二进制，需要模型转换与算子适配；其余三条是交付中高频踩坑点。"},
    {"q": "AI 交付项目的评测体系里，哪些指标值得关注？（多选）",
     "o": ["任务成功率", "faithfulness（忠实度）", "人工干预率", "模型参数量"],
     "r": [0, 1, 2],
     "a": "成功率衡量结果、忠实度衡量幻觉、干预率衡量可用性；参数量是模型属性，不反映交付效果。"}
]
json.dump(d, io.open(DATA_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print("mcqMulti:", len(d["mcqMulti"]))

# ---------- 2. HTML：多选题卡片 + 章节重编号 ----------
rep('''    <div class="card cp rv" style="margin-top:16px">
      <div style="font-size:13px;font-weight:700;margin-bottom:14px;color:var(--pri)">二、简答题（5 题）</div>''',
'''    <div class="card cp rv" style="margin-top:16px">
      <div style="font-size:13px;font-weight:700;margin-bottom:14px;color:var(--pri)">二、多项选择题（5 题）</div>
      <div class="ex" id="mcqMultiList"></div>
      <p style="font-size:11px;color:var(--muted2);margin-top:10px">多选：选中全部正确选项且不选任何干扰项才算对。</p>
    </div>

    <div class="card cp rv" style="margin-top:16px">
      <div style="font-size:13px;font-weight:700;margin-bottom:14px;color:var(--pri)">三、简答题（5 题）</div>''', 'multi-card')

rep('''      <div style="font-size:13px;font-weight:700;margin-bottom:6px;color:var(--pri)">三、排序题（3 题）</div>''',
'''      <div style="font-size:13px;font-weight:700;margin-bottom:6px;color:var(--pri)">四、排序题（3 题）</div>''', 'renum-order')

rep('''      <div style="font-size:13px;font-weight:700;margin-bottom:14px;color:var(--pri)">四、系统设计题（3 题）</div>''',
'''      <div style="font-size:13px;font-weight:700;margin-bottom:14px;color:var(--pri)">五、系统设计题（3 题）</div>''', 'renum-design')

io.open(P, 'w', encoding='utf-8').write(s)
print('done')