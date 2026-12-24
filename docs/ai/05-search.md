# 05　混合检索、RRF 与重排

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 建议 50 分钟 · 先修：[09　向量检索、BM25、ANN/HNSW 与重排](../foundations/09-embedding-bm25-ann-rerank.md) · [04　文档解析、切片与版本切换](04-ingest.md)

**核心原理（先懂再写）**
- 混合检索的价值是**互补**：BM25 擅长精确词项（型号、条款号、错误码）且可解释，向量检索擅长同义改写；RRF 只融合排名名次而不需要分数可比，避免不同编码器分数尺度不可比的问题。
- 两阶段漏斗：Bi-Encoder 粗召回追求快与召回率（Hit@k/Recall@k），Cross-Encoder 精排追求排序质量（Precision@k/MRR）；重排只对少量候选做，成本可控。
- 权限过滤必须发生在检索前或作为不可绕过的候选约束：先取全局 Top-K 再按权限后过滤，在窄权限下会只剩 0–1 条且浪费召回名额；同时绝不能把无权限文本送进重排器或外部模型。
- RRF 的 `k=60` 是平滑常数，只改变排序融合权重，不代表“有答案”；检索器永远要允许“无足够证据 → 拒答”。

**最小动手验收**
- 运行 `python -m examples.retrieval_lab`，对照 `tests/test_engineering.py` 的断言解释 RRF 为何能把正确条目排到前二。
- 用 `examples/principles_lab.py` 的 `bm25_scores`、`rrf`、`filter_candidates` 复算一组两路检索融合结果。

**主线下一步**：[06　从十道题到一次上线判定](06-evals.md) · [15　AI 评测的统计基础与裁判校准](../foundations/15-eval-statistics-judge.md) —— 有了检索与拒答，下一步用评测证明它真的更好
:::

接 [07 W04 RAG](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md) 和 [06 W05 向量库与全文检索](../karovia-roadmap/06-数据库与工程化/W05-向量数据库与全文搜索.md)。先在仓库根目录运行 `python -m examples.retrieval_lab`，再看 `examples/retrieval_lab.py`。实验把检索和回答拆开，方便单独改变排名。

## 为什么“口令丢了”搜不到“忘记密码”

字面支路把句子拆成相邻两字符集合，按交集大小排序。它完全看不出“口令”和“密码”的联系。向量支路先用人工词表把问题映射到密码、VPN、电脑、邮箱四个维度。口令丢了和 F1 都是 `[1,0,0,0]`，余弦为 1。与 F2 点积为零，得分为零。没有命中的零向量单独跳过。

| 默认离线实验 | 8 个有答案问题 Hit@2 | MRR@2 | 2 个无答案问题仍有候选 |
| --- | --- | --- | --- |
| 相邻双字 | 4/8 | 0.500 | 1/2 |
| 人工概念向量 | 8/8 | 1.000 | 1/2 |
| RRF 融合 | 8/8 | 1.000 | 1/2 |

词表是手工针对样本构造的，这组结果只用于解释机制。它还说明融合在本组数据上没有超过更好的单路。试加“通行凭据遗失”，不改词表先跑一次。可选真实嵌入路径为 `python -m examples.retrieval_lab --ollama`，需本机已运行 Ollama 并备好 `embeddinggemma`，参考 [embed API](https://docs.ollama.com/api/embed)。小实验每题重算库向量，生产中要离线预计算。

## 为什么不直接把两个分数相加

BM25 对词频做饱和处理、提升稀有词、修正文档长度，适合工单编号和专有词。向量余弦用方向相似性，分值尺度不同。脚本的字面支路没有实现 BM25。要换成真实全文检索，可以固定候选数，只替换 `lexical` 这一路，保留相同的评测和融合代码。

假设两个排名分别为 `[F1,F2]` 和 `[F2,F3]`。用 [RRF](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion)，文档在每个榜单的贡献是 `1/(60+名次)`，未出现记 0。F2 得到 `1/62 + 1/61`，超过只得 `1/61` 的 F1。去掉第二个榜单，F1 重回第一。常数 60 是本次配置，切换前重新评测。RRF 只懂排名，不能据此推断问题可答。

## 从精确搜索切换到近似搜索

先用 [pgvector](https://github.com/pgvector/pgvector) 在测试表上做精确最近邻，保留每题前十个 ID。再建 HNSW 索引、跑同一查询，核对执行计划和返回数量。下面是参数化 SQL 模板，绑定查询向量与所属租户。

```sql
SELECT chunk_id, embedding <=> $1::vector AS distance
FROM chunks
WHERE tenant_id = $2 AND active
ORDER BY embedding <=> $1::vector
LIMIT 10;
```

余弦距离越小越近。近似索引扫描后再执行过滤时，窄权限范围可能导致结果不足。对比提高搜索宽度、支持时启用迭代扫描、按业务分区。记录与精确前十的交集比例以及 p95，另算与人工标注的相关性。两者回答的问题不同。

## 最后一轮重排

对融合的前 20 条用 query 与原文成对打分，取前 3 条给模型。按返回索引映射回原始 ID，别把重排名次当来源编号。可查 [百炼重排接口](https://help.aliyun.com/zh/model-studio/rerank)。把“只召回、融合、融合再重排”三版逐题比较。如果正确资料根本不在前 20，重排救不回来。

**过关**　指出“VPN 报销标准”为什么三路都能命中却都没回答问题。写出一例融合无收益、一例权限过滤导致候选不足的诊断步骤。进入 [评测](./06-evals.md)。
