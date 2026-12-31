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
    if type(size) is not int or type(overlap) is not int or not 0 <= overlap < size:
        raise ValueError("要求整数参数且 0 <= overlap < size")
    out = []
    for start in range(0, len(text), size - overlap):
        out.append(text[start:start + size])
        if start + size >= len(text):
            break
    return out

assert fixed_chunks("", 4, 1) == []
assert fixed_chunks("甲乙丙丁", 4, 1) == ["甲乙丙丁"]
assert fixed_chunks("甲乙丙丁戊己庚", 4, 1) == ["甲乙丙丁", "丁戊己庚"]
```

拿掉 break 再试。最后一块已经覆盖了“庚”，循环仍可能从“庚”开始再生成一块。这样的短尾重复会占用召回名额。真实条款还要保留标题、例外和原文位置。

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

用同一份含标题与限制条件的制度，比较按标题和固定窗口两种切法。先检查问题所需的条件有没有被拆散，再量每块实际 token 数和检索结果。用 500 个字符、重叠 50 个作为首轮对照，按文档结构和评测结果调整。

---

## 7. 第 4 步：元数据

后面几节都以这条可见的 F2 为例。租户、适用范围和当前发布版本由可信的业务流程确定。这里约定 `org` 表示本租户内公开，`department` 表示只给列出的部门。

```python
chunk = {
    "id": "F2", "tenant_id": "demo", "release_id": "r3",
    "doc_type": "policy", "access_mode": "org", "departments": [],
    "text": "VPN 申请入口在服务门户，需直属主管审批。",
    "source": "员工手册.pdf", "page": 5,
}
```

在一次发布内，id 唯一标识一段原文。用租户、发布版本、片段号一起定位旧引用。页码指 PDF 文件的物理页序号，可能与纸面印刷页码不同。需要精确跳转时另存段落位置。

---

## 8. 第 5 步：向量化

下面列出几种用于对照的编码器。建表前先核对实际输出长度，示例 SQL 采用 1024 维。

| 模型 | 维度 | 适合 |
|---|---|---|
| **voyage-3** | 1024 | 此处作为区分文档与查询输入的历史示例 |
| **text-embedding-3-large** (OpenAI) | 3072 | 通用 |
| **bge-m3** (BAAI) | 1024 | 多语言 + 开源 |
| **Qwen3-Embedding** | 按具体模型和输出配置确定 | 用中文业务题做对照 |

```python
def embed_pair(client, chunk, q, model):
    vector = client.embed([chunk["text"]], model=model, input_type="document").embeddings[0]
    query_vector = client.embed([q], model=model, input_type="query").embeddings[0]
    if len(vector) != 1024 or len(query_vector) != 1024:
        raise ValueError("先匹配向量列维度")
    return vector, query_vector
```

这是外部服务接入片段，client 需要提供上面的 embed 接口，model 选择实际可用且支持该输入协议的模型。生产中入库和查询分开执行，已经写入的正文不需要每次提问重新编码。离线学习可直接跳到混合检索的固定数据。

---

## 9. 第 6 步：向量库

| 库 | 适合 |
|---|---|
| **pgvector** | 已用 Postgres，最省心 |
| **Qdrant** | 独立部署，过滤强 |
| **LanceDB** | 嵌入式，零运维 |
| **Milvus** | 超大规模 |

先用单租户内的两种可见范围搭一张小表。这里假设数据库已安装 pgvector 扩展包，当前用户能启用扩展。以下演示依赖 PostgreSQL，仓库离线实验不需要启动数据库。

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE chunks (
    tenant_id text NOT NULL, release_id text NOT NULL, id text NOT NULL,
    doc_type text NOT NULL, access_mode text NOT NULL CHECK (access_mode IN ('org','department')),
    departments text[] NOT NULL, source text NOT NULL,
    page integer NOT NULL CHECK (page > 0), body text NOT NULL,
    embedding vector(1024) NOT NULL,
    PRIMARY KEY (tenant_id, release_id, id)
);
```

下面用 psycopg 风格的参数绑定。调用方管理事务，传入数据库游标和上节生成的文档向量。示例按不可变版本新增，重复写同一主键会报冲突。批量导入重放时应先比对内容和元数据，变化了就生成新版本。

```python
import json

def insert_chunk(cur, chunk, vector):
    params = dict(chunk, vec=json.dumps(list(vector), allow_nan=False))
    cur.execute('''
        INSERT INTO chunks
          (tenant_id, release_id, id, doc_type, access_mode, departments, source, page, body, embedding)
        VALUES (%(tenant_id)s, %(release_id)s, %(id)s, %(doc_type)s, %(access_mode)s,
                %(departments)s, %(source)s, %(page)s, %(text)s, %(vec)s::vector)
    ''', params)
```

---

## 10. 第 7 步：向量检索

查询只返回当前租户、当前发布版本内的可见制度。这里把员工所属的任意一个部门与允许部门相交视为通过。三个权限参数和版本都由后端确定，不能由模型或浏览器自行指定。

```python
import json

def visible_hits(cur, query_vector, *, tenant_id, release_id, departments):
    cur.execute('''
        SELECT id, body, source, page, 1 - (embedding <=> %(q)s::vector) AS score
        FROM chunks
        WHERE tenant_id = %(tenant)s AND release_id = %(release)s
          AND doc_type = 'policy'
          AND (access_mode = 'org' OR
               (access_mode = 'department' AND departments && %(teams)s::text[]))
        ORDER BY embedding <=> %(q)s::vector, id
        LIMIT 20
    ''', {"q": json.dumps(list(query_vector), allow_nan=False),
          "tenant": tenant_id, "release": release_id, "teams": list(departments)})
    return [dict(id=i, text=t, source=s, page=p, score=v)
            for i, t, s, p, v in cur.fetchall()]
```

先用这份精确查询做对照，分数相同按 id 排序。乙部门可读组织公开的 F2 和专属 B1，甲部门只能读 F2。旧版 OLD 即使相似度最高，也不在本次发布内。片段撤回或权限变化时还需核对当前授权与文档状态，单靠历史版本不能表达紧急撤权。

数据量大时再试 HNSW。SQL 中有过滤条件，不保证近似索引在遍历图之前就把所有不可见行物理排除。过滤可能让返回数量不足。对比精确查询的数量与命中，查看执行计划，并按安装版本评估扩大搜索、分区或迭代扫描。参见 [pgvector 过滤与近似搜索](https://github.com/pgvector/pgvector#filtering)。

---

## 11. 第 8 步：混合检索 (BM25 + 向量 + RRF)

先固定两个检索器的输出，单独验证融合。两路都应基于同一份已授权的文档快照，以下用 F2 和另一条公开制度 F1 做离线例子。排名从 1 开始，每一路中的重复编号只计一次。

```python
def rrf(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(dict.fromkeys(ranking), start=1):
            scores[doc_id] = scores.get(doc_id, 0) + 1 / (k + rank)
    return sorted(scores, key=lambda item: (-scores[item], item))

q = "VPN 在哪申请"
visible = {
    "F1": {"id": "F1", "source": "手册", "page": 2, "text": "密码可自助重置。"},
    "F2": {"id": "F2", "source": "手册", "page": 5, "text": "VPN 申请入口在服务门户。"},
}
vec_ids = ["F1", "F2"]
lex_ids = ["F2"]
ids = rrf([vec_ids, lex_ids])[:20]
assert ids == ["F2", "F1"]
fused = [visible[doc_id] for doc_id in ids]
assert fused[0]["page"] == 5
```

F2 从两路分别得到 1/62 和 1/61，F1 只得到 1/61。融合函数返回编号，重排前才按本次可见集合取回记录。若找不到编号，应停止并核对权限或快照。PostgreSQL 自带的 [ts_rank](https://www.postgresql.org/docs/current/textsearch-controls.html#TEXTSEARCH-RANKING) 可以建立词法基线，其评分公式与 BM25 不同。第 56 课再把固定列表换成真实检索结果。

---

## 12. 第 9 步：重排 (Rerank)

重排器通常接收问题和一组候选文本。它返回的索引指向这一次输入的列表。为便于复现，先用模拟分数代替服务端调用，沿用上一节的 fused。

```python
scores = [0.94, 0.11]  # 演示用分数，顺序与 fused 一致
ranked = sorted(zip(scores, fused, strict=True), key=lambda pair: -pair[0])
top = [row for score, row in ranked[:5]]
assert top[0]["id"] == "F2"
```

这次排序没有改变，不能把 0.94 解读为答案有 94% 的概率正确。再把输入顺序和对应分数一起反转，第一条仍应指向 F2。上线前用相同候选对比有无重排的首条命中、遗漏和耗时，尤其检查正确文档从未进入候选的失败题。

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

给片段补充标题和上下文后，要复测召回率、输入长度和索引成本。上下文摘要若来自模型，引用仍应指向原文，并保留原有权限边界。

### 14.4 GraphRAG (Microsoft)

当问题需要跨多份材料追踪实体关系时，可以对比图检索和普通检索。先检查关系抽取是否可靠、跨文档路径是否满足访问范围，再看多跳问题有没有改善。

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

甲问“外包人员能申请吗”，乙也问相同问题。即便文本完全一样，两人有权查看的材料也可能不同。先验证当前身份和授权，再决定能否复用。

- 文档向量按租户范围、原文内容和编码器版本区分，删除原文时同步处理派生数据。
- 检索结果还要区分可见范围、权限版本、语料版本、检索配置与改写后的完整问题。命中时仍要排除撤回的片段。
- 答案复用还要核对证据、会话条件、模型与提示版本。回答依赖实时工单状态时重新查询。提示前缀缓存只节省重复计算，不等同于复用历史答案。

---

## 17. 评测（详见 W05）

一题的金标是 A 和 B，前三条依次为 X、B、Y。先手算再决定要报告什么。

- Hit@3 为 1，至少找到一条相关材料。
- Recall@3 为 1/2，还缺 A。仅有一条金标时，这两个指标才会逐题相同。
- 首个相关结果排第 2，这题的 RR@3 是 1/2。前三条未命中记零，同一组可答题的 RR@3 求平均得到 MRR@3。
- 无依据题另算误答和拒答。即使在可答题上全部命中，仍需检查引用能否支持答案，以及有没有返回未授权材料。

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
