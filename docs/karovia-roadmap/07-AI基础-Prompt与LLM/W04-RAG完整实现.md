# W04 · RAG 完整实现

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W04-RAG%E5%AE%8C%E6%95%B4%E5%AE%9E%E7%8E%B0.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

**本站配套**　[04　文档解析、切片与版本切换](../../ai/04-ingest.md) · [混合检索实验](../../ai/05-search.md)

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 建议 60 分钟 · 先修：[09　向量检索、BM25、ANN/HNSW 与重排](../../foundations/09-embedding-bm25-ann-rerank.md) · [10　RAG 数据谱系、切片、版本与权限一致性](../../foundations/10-rag-chunking-version-acl.md) · [原课 07 W03](W03-Function-Calling%E4%B8%8ETool-Use.md)

**核心原理（先懂再写）**
- RAG 全链路：文档解析 → 清洗 → 切片（保留 source/version/position/ACL）→ 向量化/索引 → 查询改写 → 检索（混合 + 权限过滤）→ 重排 → 上下文组装（预算内、带编号证据）→ 生成（强制引用来源、证据不足拒答）→ 评测。
- 检索质量决定上限：切块丢上下文、embedding 不匹配、权限过滤顺序错误、Top-K 太小或太大都会让生成“无米下锅”或“被噪声带偏”；每个环节要有评测指标（Hit@k/Recall@k/MRR/拒答正确率）而不是只看最终回答像不像。
- 证据不足必须拒答：把“检索不到/相关性低于阈值/证据不支持结论”作为显式分支返回 `unknown`，并给用户说明缺什么；不要逼模型在无证据时硬答。
- 引用必须可追溯：回答中的来源 id 对应检索结果 id，展示原文片段与文档版本；生成后再校验引用 id 是否在候选集合内，防止模型编造来源。

**勘误与版本边界**
- 第 18 节演示前后端协议，`pipeline` 需要自己实现。示例使用同源 `POST /api/ask` 和单行 JSON 数据的 SSE 事件。仓库的 `POST /ask` 独立返回完整 JSON。离线检索对照运行 `python -m examples.rag_evolution_lab`，流式分帧测试运行 `node --test tests/test_web_principles.mjs`。

**最小动手验收**
- 运行 `python -m examples.retrieval_lab` 与 `python -m examples.helpdesk`，观察无模型与有模型两条路径如何做到带来源回答与拒答。
- 为服务台补一个端到端测试：问题命中 F2 时返回 quote + 来源 F2；无匹配或含“报销”守卫时返回 unknown。

**主线下一步**：[原课 07 W05](W05-%E8%AF%84%E6%B5%8B%E4%B8%8ELLM-as-Judge.md) · [15　AI 评测的统计基础与裁判校准](../../foundations/15-eval-statistics-judge.md) —— 进入评测与 LLM-as-Judge，用数据证明 RAG 有效
:::

> RAG = **R**etrieval-**A**ugmented **G**eneration（检索增强生成）。一句话：**先查再答**。

---

## 0. 为什么要 RAG

周一制度写“通过邮件申请”，周二改成“在内网提交”。即使模型参数一个都没变，只要查询时能取到周二的有效版本，就有机会按新规回答。这是检索增强生成（RAG）的出发点。

把它拆成两个能单独检查的问题。先暂时关闭生成，只看返回的原文有没有周二的条款。接着把正确原文直接交给生成步骤，看它能否准确引用。如果第一步拿到过期材料，就查索引和版本。若已经拿到新规却仍回答邮件申请，再检查提示、裁剪和生成。这两次实验能把一句“模型答错了”缩小到具体环节。

---

## 1. RAG vs Fine-tuning，怎么决定先改哪里

制度每周更新时，先把有效内容、适用人群和版本管好，更新资料后重建受影响的索引并验证旧片段已经退出。需要知道“这张申请现在到哪一步”时，查的是交易系统里的当前状态，应调用有权限控制的查询接口。

只有在信息已经正确提供、任务定义稳定，输出仍持续偏离要求时，再考虑训练。例如手头有大量已核验的工单分类样本，提示与少量示例始终分不清两个相邻类别，可以拿相同的保留题比较微调前后效果。

两种方法还可以组合。用检索提供随时间变化的事实，用经过训练的分类器决定问题属于哪类。比较方案时要把索引维护、推理和训练分别计入成本。

---

## 2. 类比：开卷考试

LLM = 学霸（脑子好但不能现查）
RAG = 给学霸一摞书 + 一个图书管理员
管理员根据问题翻到最相关的几页递给学霸，学霸照着答。

---

## 3. RAG 完整流水线（10 步）

```
PDF/Word/网页
   │ 1. 接入
   ▼
Raw Text + 元数据
   │ 2. 解析
   ▼
长文本块
   │ 3. 切片
   ▼
Chunks（含元数据）
   │ 4. 元数据
   ▼
Embedding 向量
   │ 5. 向量化
   ▼
向量库
   │ 6. 存储
   ▼
─────── 查询时 ───────
用户问题 → 7. 向量检索 → 8. 混合 BM25 → 9. 重排 → 10. 拼 prompt 生成
```

---

## 4. 第 1 步：数据接入

来源清单：
- **PDF**：合同、论文、说明书
- **Word/PPT**：内部文档
- **Markdown**：技术 wiki
- **HTML**：网页
- **Confluence / Notion**：用官方 API 拉
- **Google Drive / SharePoint**：connector

经验：先**统一转 Markdown**，所有下游环节只处理 markdown。

---

## 5. 第 2 步：解析

| 工具 | 适合 | 优点 | 坑 |
|---|---|---|---|
| **Docling** (IBM 2024) | 通用 | 表格/公式好 | 慢 |
| **Unstructured.io** | 通用 | 输出结构化元素 | 闭源高级版 |
| **PyMuPDF (fitz)** | PDF 文字 | 极快 | 不识表 |
| **pdfplumber** | 表格 PDF | 表抽得稳 | 慢 |
| **MarkItDown** (微软) | 多格式→md | 简单 | 表格糙 |

```python
# 简单版：PyMuPDF
import fitz
def parse_pdf(path):
    doc = fitz.open(path)
    pages = []
    for i, page in enumerate(doc):
        pages.append({"page": i+1, "text": page.get_text()})
    return pages
```

---

## 6. 第 3 步：切片（chunking）

四种策略：

### 6.1 固定窗口

```python
def fixed_chunks(text, size=500, overlap=50):
    out = []
    for i in range(0, len(text), size - overlap):
        out.append(text[i:i+size])
    return out
```

简单但会切断句子。

### 6.2 递归字符（最常用）

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter
splitter = RecursiveCharacterTextSplitter(
    chunk_size=500, chunk_overlap=50,
    separators=["\n\n", "\n", "。", "！", "？", " ", ""],
)
chunks = splitter.split_text(text)
```

按段→句→字逐级切，**首选**。

### 6.3 语义切片

用 embedding 比较相邻句子相似度，相似度骤降处切。

```python
# 伪代码
sims = [cos(emb(s[i]), emb(s[i+1])) for i in range(len(s)-1)]
breakpoints = [i for i, x in enumerate(sims) if x < threshold]
```

慢但块更"内聚"。

### 6.4 标题切（Markdown）

```python
from langchain_text_splitters import MarkdownHeaderTextSplitter
splitter = MarkdownHeaderTextSplitter(headers_to_split_on=[
    ("#", "h1"), ("##", "h2"), ("###", "h3"),
])
```

文档天然有结构时最准。

**经验值**：chunk 500-800 字符，overlap 50-100。

---

## 7. 第 4 步：元数据

每个 chunk 必须带：

```python
{
    "id": "doc_123_p5_c2",
    "text": "……",
    "source": "员工手册.pdf",
    "page": 5,
    "section": "请假流程",
    "created_at": "2026-03-01",
    "doc_type": "policy",
}
```

后续过滤、引用、时效性都靠它。

---

## 8. 第 5 步：向量化

主流 embedding 模型（2026）：

| 模型 | 维度 | 适合 |
|---|---|---|
| **voyage-3** (Anthropic 推荐) | 1024 | 通用强 |
| **text-embedding-3-large** (OpenAI) | 3072 | 通用 |
| **bge-m3** (BAAI) | 1024 | 多语言 + 开源 |
| **Qwen3-Embedding** | 按具体模型和输出配置确定 | 用中文业务题做对照 |

```python
import voyageai
vo = voyageai.Client()
vecs = vo.embed(texts, model="voyage-3", input_type="document").embeddings
# 查询时 input_type="query"
```

注意：document 与 query 用**不同 input_type**，准确率明显提升。

---

## 9. 第 6 步：向量库

| 库 | 适合 |
|---|---|
| **pgvector** | 已用 Postgres，最省心 |
| **Qdrant** | 独立部署，过滤强 |
| **LanceDB** | 嵌入式，零运维 |
| **Milvus** | 超大规模 |

pgvector 示例：

```sql
CREATE EXTENSION vector;
CREATE TABLE chunks (
    id text primary key,
    text text,
    embedding vector(1024),
    source text, page int, meta jsonb
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
```

```python
import psycopg2
cur.executemany("INSERT INTO chunks VALUES (%s,%s,%s,%s,%s,%s)",
    [(c["id"], c["text"], c["vec"], c["source"], c["page"], json.dumps(c["meta"]))
     for c in chunks])
```

---

## 10. 第 7 步：向量检索

```sql
SELECT id, text, source, page,
       1 - (embedding <=> %s::vector) AS score
FROM chunks
WHERE doc_type = 'policy'
ORDER BY embedding <=> %s::vector
LIMIT 20;
```

`<=>` 是 cosine 距离。先取 top 20，留给后面重排。

---

## 11. 第 8 步：混合检索 (BM25 + 向量 + RRF)

向量擅长**语义**，BM25 擅长**关键词**（产品 ID、错误码）。混合最稳。

```python
def rrf(lists, k=60):
    """Reciprocal Rank Fusion"""
    scores = {}
    for lst in lists:
        for rank, doc_id in enumerate(lst):
            scores[doc_id] = scores.get(doc_id, 0) + 1 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)

vec_top = vector_search(q)
bm25_top = bm25_search(q)
fused = rrf([vec_top, bm25_top])[:20]
```

Postgres 也支持 `ts_rank` 做 BM25 的近似。

---

## 12. 第 9 步：重排 (Rerank)

混合检索后剩 20 条，用一个**交叉编码器**对每条 (query, chunk) 打分：

```python
import cohere
co = cohere.Client()
out = co.rerank(model="rerank-3.5", query=q,
                documents=[c["text"] for c in fused], top_n=5)
top = [fused[r.index] for r in out.results]
```

或开源 `bge-reranker-v2-m3`。**重排是 RAG 提升幅度最大的一步**，能 +10-20% 命中率。

---

## 13. 第 10 步：生成 + 引用

```python
SYSTEM = """你是文档助手。只能根据 <context> 内的资料回答。
每个事实后面用 [n] 标注引用编号；找不到就回答"资料中未提及"。"""

ctx = "\n\n".join(f"[{i+1}] (来源:{c['source']} p.{c['page']})\n{c['text']}"
                  for i, c in enumerate(top))

resp = client.messages.create(
    model="claude-sonnet-4-5", max_tokens=1024,
    system=SYSTEM,
    messages=[{"role":"user","content":
        f"<context>\n{ctx}\n</context>\n\n问题：{q}"}],
)
```

引用 `[n]` 对应候选列表的第 n 项。点击时读取这一项的 `page` 和 `source`，避免把候选序号误当作 PDF 页码。

---

## 14. 进阶技巧

### 14.1 HyDE（Hypothetical Document Embeddings）

让模型先**假装回答**，用假答案去检索：

```python
fake_answer = llm("假设你知道答案，回答这个问题：" + q)
top = vector_search(emb(fake_answer))
```

短问题 → 长假答案，向量更稳。

### 14.2 父子文档

切两套：小切片（精准查）+ 大切片（完整给）。查命中小，回填用大。

### 14.3 Contextual Retrieval（Anthropic 2024）

每个 chunk 入库前，让 LLM 加一段**它在原文中的上下文摘要**再 embed：

```
chunk_with_context = "本节属于《员工手册》第 3 章请假流程，描述年假天数计算规则。\n\n" + chunk_text
```

Anthropic 实测：召回错误率降 49%。配合 prompt cache 成本可控。

### 14.4 GraphRAG (Microsoft)

把文档抽成知识图谱，问"X 与 Y 的关系"这类多跳问题特别准。重型方案。

### 14.5 多查询扩展

让 LLM 把用户问题改写成 3-5 个不同表述并行检索：

```
请把以下问题改写成 4 个不同表述，输出 JSON 数组：
{q}
```

---

## 15. 多轮对话 + RAG

每轮先做**问题改写**：把当前问题 + 前几轮历史融合成自包含问题，再去检索。

```python
def rewrite(history, q):
    sys = "把当前问题改写为不依赖上下文的独立问题。"
    return llm(sys, history + [{"role":"user","content":q}])
```

---

## 16. 缓存

- **embedding 缓存**：text → vec 用 sqlite/redis 缓存，重复文档不重算
- **检索缓存**：query → top-k 缓存 5 分钟，热门问题秒答
- **LLM 缓存**：完全相同的 prompt 直接返回上次结果

---

## 17. 评测（详见 W05）

- **召回率 Recall@k**：金标 chunk 是否在 top-k 里
- **MRR**：金标排第几
- **答案相关度**：用 LLM-as-Judge 打分
- **忠实度 (Faithfulness)**：答案里的事实是否都能在 context 找到

工具：**Ragas** 是 RAG 专用评测库。

---

## 18. 实战：对接 RAG 检索与流式界面

先沿着一条请求读完下面两个文件。前端把问题放入 JSON，后端选出 top，流中先发送答复片段，再发送来源列表。注意最后的 citations 包含全部入选候选，尚未证明每条都支持回答。把返回的编号与候选和原文逐一核对，才能展示为已核验的引用。

这是接口骨架，仅适合用公开的模拟材料演示传输。上传、检索和返回来源前还需自行实现身份校验、文件限制与资料授权。需要自己提供 `pipeline`、配置模型客户端，并将同源 `/api/ask` 代理到 FastAPI。下文用单行 JSON 和 LF 换行发送 SSE 事件。仓库可直接运行的 `examples.helpdesk` 另有只读 `/ask` 接口，返回普通 JSON。

### 18.1 后端 FastAPI

```python
# app.py
from fastapi import FastAPI, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
import anthropic
import json
from pipeline import parse, chunk, embed, store, retrieve, rerank

app = FastAPI()
ant = anthropic.Anthropic()

@app.post("/upload")
def upload(file: UploadFile):
    text = parse(file.file.read(), file.filename)
    chunks = chunk(text, file.filename)
    embed(chunks)
    store(chunks)
    return {"ok": True, "chunks": len(chunks)}

class Query(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    q: str = Field(min_length=1, max_length=200)

@app.post("/api/ask")
def ask(body: Query):
    q = body.q.strip()
    top = rerank(q, retrieve(q, k=20), k=5)
    ctx = "\n\n".join(f"[{i+1}] (来源:{c['source']} p.{c['page']})\n{c['text']}"
                      for i, c in enumerate(top))
    def gen():
        with ant.messages.stream(
            model="claude-sonnet-4-5", max_tokens=1024,
            system="只根据 context 回答，事实标 [n]，找不到说不知道。",
            messages=[{"role":"user","content":
                f"<context>\n{ctx}\n</context>\n问题：{q}"}],
        ) as s:
            for t in s.text_stream:
                yield "data: " + json.dumps({"delta": t}) + "\n\n"
        sources = [{"source": c["source"], "page": c["page"]} for c in top]
        yield "data: " + json.dumps({"citations": sources}) + "\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")
```

### 18.2 前端 Next.js（关键片段）

```tsx
// app/page.tsx
"use client";
import { useState } from "react";
export default function Home() {
  const [q, setQ] = useState("");
  const [ans, setAns] = useState("");
  const [cites, setCites] = useState<any[]>([]);

  async function ask() {
    setAns(""); setCites([]);
    const r = await fetch("/api/ask", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({q})
    });
    if (!r.ok || !r.body) { setAns("请求失败"); return; }
    const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
    let buf = "";
    let complete = false;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += value;
      let end;
      while ((end = buf.indexOf("\n\n")) >= 0) {
        const frame = buf.slice(0, end);
        buf = buf.slice(end + 2);
        if (!frame.startsWith("data: ")) continue;
        const msg = JSON.parse(frame.slice(6));
        if (typeof msg.delta === "string") setAns(prev => prev + msg.delta);
        if (Array.isArray(msg.citations)) { setCites(msg.citations); complete = true; }
      }
    }
    if (!complete) setAns("响应中断，请重试");
  }
  return (
    <main className="p-8 max-w-3xl mx-auto">
      <input className="border p-2 w-full" value={q} onChange={e=>setQ(e.target.value)}/>
      <button onClick={ask} className="bg-black text-white px-4 py-2 mt-2">问</button>
      <article className="prose mt-6 whitespace-pre-wrap">{ans}</article>
      <ol className="mt-6 text-sm">
        {cites.map((c,i)=><li key={i}>[{i+1}] {c.source} p.{c.page}</li>)}
      </ol>
    </main>
  );
}
```

把 `[n]` 渲染为可点击 anchor，跳到底部引用并高亮 PDF 页（用 react-pdf）即可。

---

## 19. 练习

1. 上传 3 份不同 PDF（合同、论文、说明书），各问 5 个问题，记录命中率
2. 关掉重排，看准确率掉多少
3. 用 Contextual Retrieval 改造 chunk，对比效果
4. 给 RAG 加多轮对话，验证问题改写的必要性
5. 用 Ragas 跑出忠实度 / 答案相关度指标

---

## 20. Checklist

- [ ] RAG 10 步流水线能口述
- [ ] 至少 3 种切片策略实现并比较过
- [ ] 元数据 schema 设计完整
- [ ] embedding 模型选过、文档/查询 input_type 区分
- [ ] pgvector 或 Qdrant 跑通
- [ ] 实现混合检索（BM25 + 向量 + RRF）
- [ ] 重排接通
- [ ] 答案带可跳转引用
- [ ] HyDE / Contextual Retrieval 至少试一种
- [ ] FastAPI + Next.js 端到端 demo 跑通
- [ ] Ragas 出过一次评测报告

下一周：解决"我怎么知道改好了"的问题 — 评测与 LLM-as-Judge。
