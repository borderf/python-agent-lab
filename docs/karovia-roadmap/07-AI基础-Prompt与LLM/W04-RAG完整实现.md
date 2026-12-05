# W04 · RAG 完整实现

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W04-RAG%E5%AE%8C%E6%95%B4%E5%AE%9E%E7%8E%B0.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“本节原理”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> RAG = **R**etrieval-**A**ugmented **G**eneration（检索增强生成）。一句话：**先查再答**。

---

## 0. 为什么要 RAG

LLM 三大痛：
1. 知识截止，不知公司私域
2. 容易幻觉，胡编人名/数字
3. 上下文虽长，但**全塞进去贵且糊涂**

RAG 让模型在回答前**先去你的资料库查相关片段**，再"开卷答题"。事实正确率立刻起飞。

---

<!-- course-supplement: 0. 为什么要 RAG -->
### 本节原理 0

**检索修复的是哪一层知识缺口**

把最新可访问资料送入当前上下文，能缓解参数记忆过时或缺失。若资料根本没有答案，RAG 也不会产生新证据。先确认存在有效原文，再定位过滤、召回和生成是否忠实。
<!-- /course-supplement -->

## 1. RAG vs Fine-tune

| 维度 | RAG | Fine-tune |
|---|---|---|
| 改了什么 | 上下文 | 模型权重 |
| 上线速度 | 分钟 | 几小时-几天 |
| 知识更新 | 改文档即可 | 重训 |
| 适合 | 事实/私域知识 | 风格、特定指令格式 |
| 成本 | 低 | 中-高 |
| 可解释 | 高（有引用） | 低 |

经验：**先做 RAG，撞墙再 fine-tune，几乎所有问题都不用 fine-tune**。

---

<!-- course-supplement: 1. RAG vs Fine-tune -->
### 本节原理 1

**知识与行为变化如何决定技术选择**

更换一条条款适合维护资料与检索；让输出长期遵守某种行为可先用提示与验证，再评训练收益。训练影响共享参数，检索在单次输入中显式提供来源，两者要以相同任务评测比较。
<!-- /course-supplement -->

## 2. 类比：开卷考试

LLM = 学霸（脑子好但不能现查）
RAG = 给学霸一摞书 + 一个图书管理员
管理员根据问题翻到最相关的几页递给学霸，学霸照着答。

---

<!-- course-supplement: 2. 类比：开卷考试 -->
### 本节原理 2

**有材料为什么仍会答错**

答案可能漏掉例外条款、把旧版当当前版或只引用相邻文字。评测必须同时核对检索命中和结论受支持。先人工提供正确证据再生成，若恢复则优先修上游。
<!-- /course-supplement -->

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

<!-- course-supplement: 3. RAG 完整流水线（10 步） -->
### 本节原理 3

**十步流水线如何保留反向定位**

每一步带来源、版本和处理状态，后续错误能回到输入。最终错金额时先看解析文本，再看切块与上下文，避免直接换模型。离线准备与在线查询使用同一套可追溯标识。
<!-- /course-supplement -->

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

<!-- course-supplement: 4. 第 1 步：数据接入 -->
### 本节原理 4

**接入的幂等怎样防止重复材料**

同租户同来源同版本重放可复用已有记录，同键不同内容应拒绝或产生新版本。若每次上传都给全新 ID，重复材料会挤占候选。保存文件指纹与业务来源键，各自表达物理相同和业务身份。
<!-- /course-supplement -->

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

<!-- course-supplement: 5. 第 2 步：解析 -->
### 本节原理 5

**解析状态怎样保留不可读页**

扫描页无文本层，提取为空不等于真空白。保留页号、状态和失败原因，走 OCR 或待复核。阅读顺序错误会把表格的金额与主语拆散，要用页级原文核查。
<!-- /course-supplement -->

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

<!-- course-supplement: 6. 第 3 步：切片（chunking） -->
### 本节原理 6

**切块大小怎样权衡上下文完整性**

太小可能拆开条件与结论，太大则带入无关内容和更多 token。重叠增加重复与存储，不能保证条件必定完整。以条款边界切分，再用同题记录命中块是否包含作答所需条件。
<!-- /course-supplement -->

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

<!-- course-supplement: 7. 第 4 步：元数据 -->
### 本节原理 7

**元数据怎样在排名前限定范围**

租户、版本、生效期与来源是可见范围和引用的依据。它们若仅藏在文本里由模型猜，会把权限判断交给生成。先可信过滤，再在允许集合中排序，空集合不调用生成。
<!-- /course-supplement -->

## 8. 第 5 步：向量化

主流 embedding 模型（2026）：

| 模型 | 维度 | 适合 |
|---|---|---|
| **voyage-3** (Anthropic 推荐) | 1024 | 通用强 |
| **text-embedding-3-large** (OpenAI) | 3072 | 通用 |
| **bge-m3** (BAAI) | 1024 | 多语言 + 开源 |
| **Qwen3-Embedding** | 1024 | 中文最强 |

```python
import voyageai
vo = voyageai.Client()
vecs = vo.embed(texts, model="voyage-3", input_type="document").embeddings
# 查询时 input_type="query"
```

注意：document 与 query 用**不同 input_type**，准确率明显提升。

---

<!-- course-supplement: 8. 第 5 步：向量化 -->
### 本节原理 8

**嵌入模型如何决定向量空间**

查询与文档需由匹配的模型和处理策略表示。维数相同也可能坐标含义不同，换模型要版本化或重建索引。度量用点积还是余弦也应与模型设计一致，用同题实测确认。
<!-- /course-supplement -->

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

<!-- course-supplement: 9. 第 6 步：向量库 -->
### 本节原理 9

**近似索引如何用速度交换召回**

精确比较所有向量成本随规模增加，近似结构只访问部分候选。索引参数调整会改变访问量、内存和漏检率。用小语料精确结果作参照，再扩大规模，看 Recall@k 与延迟的共同变化。
<!-- /course-supplement -->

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

<!-- course-supplement: 10. 第 7 步：向量检索 -->
### 本节原理 10

**top-k 为什么必须在正确范围中产生**

全局前三名若两条不可见，先截前二再过滤会空掉，先过滤可得到第三条有效来源。先权限与日期，再相似度。还要将正文打开与缓存读取纳入同样授权范围。
<!-- /course-supplement -->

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

<!-- course-supplement: 11. 第 8 步：混合检索 (BM25 + 向量 + RRF) -->
### 本节原理 11

**融合为什么不直接相加原分数**

BM25 与向量分数尺度不同，RRF 将名次映射为 1/(k+rank) 再加总。双路都靠前的候选会得更多票，候选不在任一路中则无法凭融合找回。固定候选深度再调融合常数。
<!-- /course-supplement -->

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

<!-- course-supplement: 12. 第 9 步：重排 (Rerank) -->
### 本节原理 12

**重排能改名次却补不回遗漏**

重排器只比较已经召回的文本，正确来源未入围时无从提升。分别记录每路候选、融合与重排，找到正解首次丢失处。统一最终展示数，以免只是多展示几项就看似提升。
<!-- /course-supplement -->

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

引用 `[n]` 与上面的列表一一对应，前端可点击跳转到 PDF 第 n 页。

---

<!-- course-supplement: 13. 第 10 步：生成 + 引用 -->
### 本节原理 13

**引用怎样从来源存在走到结论支持**

引用必须来自本次可见证据，文字位置可回切，版本与日期有效。原文存在仍可能只说提前申请而答案误写延期时长。自动检查位置与结构后，再逐断言核对主语、条件和数值。
<!-- /course-supplement -->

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

<!-- course-supplement: 14. 进阶技巧 -->
### 本节原理 14

**优化怎样做单变量对照**

扩大块、查询改写、多路召回和压缩分别影响不同阶段。一次只改一项，保留逐题改进与退步和调用成本。只报平均分会盖掉特定日期或租户场景的严重失败。
<!-- /course-supplement -->

## 15. 多轮对话 + RAG

每轮先做**问题改写**：把当前问题 + 前几轮历史融合成自包含问题，再去检索。

```python
def rewrite(history, q):
    sys = "把当前问题改写为不依赖上下文的独立问题。"
    return llm(sys, history + [{"role":"user","content":q}])
```

---

<!-- course-supplement: 15. 多轮对话 + RAG -->
### 本节原理 15

**对话历史怎样形成当前查询**

“那去年呢”需要从历史补出主题与日期，但改写过程可能带入旧租户或错误对象。身份仍由当前会话确定，改写文本作为候选查询保存。用同一短问句配两个历史，检查应变化的条件是否被正确展开。
<!-- /course-supplement -->

## 16. 缓存

- **embedding 缓存**：text → vec 用 sqlite/redis 缓存，重复文档不重算
- **检索缓存**：query → top-k 缓存 5 分钟，热门问题秒答
- **LLM 缓存**：完全相同的 prompt 直接返回上次结果

---

<!-- course-supplement: 16. 缓存 -->
### 本节原理 16

**缓存键为什么要包含业务上下文**

同题在不同租户、日期、资料版本下可能答案不同。只按问题缓存会跨条件复用。撤权还要使相关缓存失效，不能等内容 TTL 碰巧结束。缓存命中也应核对当前授权。
<!-- /course-supplement -->

## 17. 评测（详见 W05）

- **召回率 Recall@k**：金标 chunk 是否在 top-k 里
- **MRR**：金标排第几
- **答案相关度**：用 LLM-as-Judge 打分
- **忠实度 (Faithfulness)**：答案里的事实是否都能在 context 找到

工具：**Ragas** 是 RAG 专用评测库。

---

<!-- course-supplement: 17. 评测（详见 W05） -->
### 本节原理 17

**检索与生成分别评哪种失败**

来源 Recall 看找回多少必要证据，MRR 看首条相关位置，忠实性看结论是否受证据支持。无依据题评拒答，异常和超时也留在分母。先固定题集和预期来源再比较。
<!-- /course-supplement -->

## 18. 实战：完整 RAG 系统

### 18.1 后端 FastAPI

```python
# app.py
from fastapi import FastAPI, UploadFile
from fastapi.responses import StreamingResponse
import voyageai, anthropic
from pipeline import parse, chunk, embed, store, retrieve, rerank

app = FastAPI()
ant = anthropic.Anthropic()

@app.post("/upload")
async def upload(file: UploadFile):
    text = parse(await file.read(), file.filename)
    chunks = chunk(text, file.filename)
    embed(chunks)
    store(chunks)
    return {"ok": True, "chunks": len(chunks)}

@app.post("/ask")
async def ask(q: str):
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
                yield t
        yield "\n\n__CITATIONS__:" + json.dumps(top)
    return StreamingResponse(gen(), media_type="text/plain")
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
    const r = await fetch("/api/ask", {method:"POST", body: JSON.stringify({q})});
    const reader = r.body!.getReader(); const dec = new TextDecoder();
    let buf = "";
    while (true) {
      const { done, value } = await reader.read(); if (done) break;
      buf += dec.decode(value);
      if (buf.includes("__CITATIONS__:")) {
        const [text, json] = buf.split("__CITATIONS__:");
        setAns(text); setCites(JSON.parse(json));
      } else setAns(buf);
    }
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

<!-- course-supplement: 18. 实战：完整 RAG 系统 -->
### 本节原理 18

**整合交付怎样从替身走到真实链路**

先用离线回调验证过滤与引用，接持久化后重启复查，最后用真实模型补语义、延迟与费用。每阶段留下同一题的输入与中间结果，外部版本变化时才知道应重验哪一层。
<!-- /course-supplement -->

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
