"""企业级 RAG 演进实验：同一批文档与问题上，逐级加入解析切分、混合检索、查询改写、重排、多轮上下文、ACL 与评测门禁。

纯标准库、离线、确定性。输出每阶段的 Recall@3、MRR、NDCG@3、Top1 正确率、拒答正确率、
跨租户/过期版本泄露数、平均打分数（成本代理），对应 docs/rag-advanced/ 的完整案例。
"""
from __future__ import annotations

import math
from collections import Counter

from examples.principles_lab import bm25_scores, cosine_similarity, rrf

# ---------------------------------------------------------------------------
# 小型企业制度语料：包含旧版本、跨租户文档、表格与长文分节
# ---------------------------------------------------------------------------

DOCS = [
    {
        "id": "D1", "title": "VPN 申请与审批制度", "revision": 2, "active": True, "scope": "public",
        "sections": [
            ("VPN 申请入口", "VPN 申请入口在服务门户，提交后由直属主管审批。"),
            ("外包人员", "外包人员申请 VPN 需另行备案，由部门安全接口人确认。"),
        ],
    },
    {
        "id": "D1", "title": "VPN 申请与审批制度（旧版）", "revision": 1, "active": False, "scope": "public",
        "sections": [("VPN 申请入口", "VPN 申请入口在旧 OA 系统，提交纸质单。")],
    },
    {
        "id": "D2", "title": "密码重置指南", "revision": 1, "active": True, "scope": "public",
        "sections": [("密码重置", "忘记密码请到统一身份中心自助重置，或联系服务台。")],
    },
    {
        "id": "D3", "title": "邮箱扩容说明", "revision": 1, "active": True, "scope": "public",
        "sections": [("邮箱扩容说明", "项目 | 要求\n材料 | 容量截图和用途说明\n审批 | 直属主管\n入口 | 服务门户邮箱设置")],
    },
    {
        "id": "D4", "title": "资产领用制度", "revision": 1, "active": True, "scope": "public",
        "sections": [("资产领用", "新电脑领用请在资产平台登记，凭工号领取；离职时归还。")],
    },
    {
        "id": "D5", "title": "差旅报销标准", "revision": 1, "active": True, "scope": "public",
        "sections": [("差旅报销标准", "住宿费上限 500 元/晚，交通费按实际报销；报销需提供发票与审批单。")],
    },
    {
        "id": "D7", "title": "乙部门 VPN 专线说明", "revision": 1, "active": True, "scope": "org-b",
        "sections": [("乙部门 VPN 专线", "乙部门 VPN 专线入口在服务门户的部门专区，由部门管理员审批。")],
    },
    {
        "id": "D8", "title": "信息安全制度", "revision": 1, "active": True, "scope": "public",
        "sections": [
            ("账号安全", "账号密码不得共享，离职当日停用。"),
            ("VPN 远程接入安全要求", "必须使用公司配发设备，禁止个人设备直连；离职时归还设备。"),
            ("数据外发", "敏感文件外发需加密并走审批流程。"),
        ],
    },
    {
        "id": "D9", "title": "会议室预订", "revision": 1, "active": True, "scope": "public",
        "sections": [("会议室预订", "会议室通过日历预订，超过 2 小时需部门审批。")],
    },
    {
        "id": "D10", "title": "年假制度", "revision": 1, "active": True, "scope": "public",
        "sections": [("年假制度", "年假需提前 3 个工作日在 HR 系统申请，由直属主管审批。")],
    },
]

# (问题, 金标版本键或 None, 租户, 历史对话)
CASES = [
    ("VPN 申请入口找谁审批", "D1@r2", "org-a", ""),
    ("忘记密码怎么办", "D2@r1", "org-a", ""),
    ("邮箱扩容需要什么材料", "D3@r1", "org-a", ""),
    ("新电脑去哪领", "D4@r1", "org-a", ""),
    ("住宿报销上限是多少", "D5@r1", "org-a", ""),
    ("VPN 安全要求 个人设备", "D8@r1", "org-a", ""),
    ("年假怎么申请", "D10@r1", "org-a", ""),
    ("口令忘了", "D2@r1", "org-a", ""),
    ("远程接入找谁批", "D1@r2", "org-a", ""),
    ("笔记本去哪拿", "D4@r1", "org-a", ""),
    ("邮件空间不够", "D3@r1", "org-a", ""),
    ("那需要谁审批？", "D1@r2", "org-a", "VPN 申请入口"),
    ("乙部门专线入口", "D7@r1", "org-b", ""),
    ("乙部门专线入口", None, "org-a", ""),
    ("VPN 报销标准", None, "org-a", ""),
    ("停车场在哪", None, "org-a", ""),
]

SYNONYMS = {
    "口令": "密码", "远程接入": "VPN", "笔记本": "电脑", "邮件": "邮箱",
    "空间不够": "扩容 材料", "空间不足": "扩容 材料", "找谁批": "审批",
    "忘了": "忘记", "去哪拿": "领用", "去哪领": "领用",
}


def tokenize(text):
    """中文按字符二元组、英文数字按词切分，供 BM25 与词项重合使用。"""
    text = text.lower()
    words = []
    buf = []
    for ch in text:
        if ch.isalnum() and ord(ch) < 128:
            buf.append(ch)
        else:
            if buf:
                words.append("".join(buf))
                buf = []
    if buf:
        words.append("".join(buf))
    cjk = [ch for ch in text if "\u4e00" <= ch <= "\u9fff"]
    bigrams = [cjk[i] + cjk[i + 1] for i in range(len(cjk) - 1)]
    return words + bigrams


def bigram_vector(text, vocab):
    grams = [text[i:i + 2] for i in range(len(text) - 1)]
    counts = Counter(g for g in grams if g in vocab)
    return [counts.get(g, 0) for g in vocab]


def build_chunks(mode):
    """mode='baseline' 为固定长度硬切；mode='parsed' 为按节/表格行切并带标题。"""
    chunks = []
    for doc in DOCS:
        version = f"{doc['id']}@r{doc['revision']}"
        if mode == "baseline":
            text = doc["title"] + " " + " ".join(h + " " + t for h, t in doc["sections"])
            for i in range(0, len(text), 26):
                chunks.append({
                    "id": f"{version}:b{i}", "version": version, "doc_id": doc["id"],
                    "revision": doc["revision"], "active": doc["active"], "scope": doc["scope"],
                    "title": doc["title"], "heading": "", "text": text[i:i + 26],
                })
            continue
        for heading, body in doc["sections"]:
            if "\n" in body and "|" in body:
                for row in body.splitlines()[1:]:
                    chunks.append({
                        "id": f"{version}:{heading}:{row[:6]}", "version": version, "doc_id": doc["id"],
                        "revision": doc["revision"], "active": doc["active"], "scope": doc["scope"],
                        "title": doc["title"], "heading": heading, "text": f"{heading} | {row}",
                    })
                continue
            # 递归式按句号切分，每块都带标题前缀，避免标题与正文分离
            pieces = [p for p in body.replace("；", "。").split("。") if p]
            for i, piece in enumerate(pieces):
                chunks.append({
                    "id": f"{version}:{heading}:{i}", "version": version, "doc_id": doc["id"],
                    "revision": doc["revision"], "active": doc["active"], "scope": doc["scope"],
                    "title": doc["title"], "heading": heading, "text": f"{heading} {piece}",
                })
    # 去重：同一版本文本完全相同只留一份
    seen, out = set(), []
    for chunk in chunks:
        key = (chunk["version"], chunk["text"])
        if key not in seen:
            seen.add(key)
            out.append(chunk)
    return out


def rewrite_query(question, history="", enabled=False, use_history=False):
    if not enabled and not use_history:
        return question
    q = question
    if enabled:
        for src, dst in SYNONYMS.items():
            q = q.replace(src, dst)
    if use_history and history:
        # 省略/指代问句补上上一轮主题词，模拟多轮 query rewriting
        q = history + " " + q
    return q


def retrieve(question, history, stage, chunks, vocab, tenant):
    cfg = {
        "baseline": dict(parse=False, hybrid=False, rewrite=False, rerank=False, context=False, acl=False, gate=False),
        "parsing_chunking": dict(parse=True, hybrid=False, rewrite=False, rerank=False, context=False, acl=False, gate=False),
        "hybrid_bm25_rrf": dict(parse=True, hybrid=True, rewrite=False, rerank=False, context=False, acl=False, gate=False),
        "query_rewrite": dict(parse=True, hybrid=True, rewrite=True, rerank=False, context=False, acl=False, gate=False),
        "reranker": dict(parse=True, hybrid=True, rewrite=True, rerank=True, context=False, acl=False, gate=False),
        "multi_turn_context": dict(parse=True, hybrid=True, rewrite=True, rerank=True, context=True, acl=False, gate=False),
        "acl_version_citation": dict(parse=True, hybrid=True, rewrite=True, rerank=True, context=True, acl=True, gate=False),
        "eval_gated": dict(parse=True, hybrid=True, rewrite=True, rerank=True, context=True, acl=True, gate=True),
    }[stage]

    pool = chunks
    if cfg["acl"]:
        # 检索前过滤：只保留当前租户可见、有效版本；同 doc 只保留 active 的最高 revision
        pool = [c for c in chunks if c["active"] and c["scope"] in ("public", tenant)]
        latest = {}
        for c in pool:
            latest[c["doc_id"]] = max(latest.get(c["doc_id"], 0), c["revision"])
        pool = [c for c in pool if c["revision"] == latest[c["doc_id"]]]

    q = rewrite_query(question, history, enabled=cfg["rewrite"], use_history=cfg["context"])
    q_tokens = tokenize(q)
    scored = 0

    def lexical_rank(query_tokens, pool_):
        nonlocal scored
        scored += len(pool_)
        docs_tokens = [tokenize(c["title"] + " " + c["text"]) for c in pool_]
        scores = bm25_scores(query_tokens, docs_tokens)
        return [pool_[i]["id"] for i in sorted(range(len(pool_)), key=lambda i: (-scores[i], pool_[i]["id"])) if scores[i] > 0]

    def vector_rank(query, pool_):
        nonlocal scored
        scored += len(pool_)
        qv = bigram_vector(query, vocab)
        if not any(qv):
            return []
        sims = []
        for c in pool_:
            cv = bigram_vector(c["title"] + " " + c["text"], vocab)
            sims.append((cosine_similarity(qv, cv) if any(cv) else 0.0, c["id"]))
        return [cid for sim, cid in sorted(sims, key=lambda x: (-x[0], x[1])) if sim > 0]

    by_id = {c["id"]: c for c in pool}
    if cfg["hybrid"]:
        fused_pairs = rrf([lexical_rank(q_tokens, pool), vector_rank(q, pool)])
        fused = [item for item, _ in sorted(
            fused_pairs, key=lambda kv: (-kv[1], -by_id[kv[0]]["revision"], kv[0])
        )]
    elif cfg["parse"]:
        fused = vector_rank(q, pool)
    else:
        fused = vector_rank(q, pool)

    candidates = [by_id[cid] for cid in fused if cid in by_id]

    if cfg["rerank"]:
        qset = set(q_tokens)

        def rerank_score(chunk):
            chunk_tokens = set(tokenize(chunk["title"] + " " + chunk["text"]))
            overlap = len(qset & chunk_tokens) / max(1, len(qset))
            heading_hit = 1.0 if any(tok in chunk["heading"].lower() for tok in q_tokens) else 0.0
            title_hit = 1.0 if any(tok in chunk["title"].lower() for tok in q_tokens) else 0.0
            phrase = 1.0 if q in chunk["text"] else 0.0
            return 0.5 * overlap + 0.2 * heading_hit + 0.15 * title_hit + 0.15 * phrase

        top = candidates[:12]
        scored += len(top)
        candidates = sorted(top, key=lambda c: (-rerank_score(c), -c["revision"], c["id"]))
    else:
        candidates = candidates[:12]

    if cfg["gate"]:
        # 校准后的拒答门禁：至少两个查询词项命中、重合度足够，且查询里的英文实体必须被证据覆盖
        if not candidates:
            return [], scored
        top = candidates[0]
        top_tokens = set(tokenize(top["title"] + " " + top["text"]))
        qset = set(q_tokens)
        required_ascii = {t for t in qset if t.isascii() and len(t) >= 2}
        hit_ratio = len(qset & top_tokens) / max(1, len(qset))
        if (not required_ascii <= top_tokens) or len(qset & top_tokens) < 2 or hit_ratio < 0.34:
            return [], scored
    elif cfg["acl"]:
        # 引用校验：Top1 必须与查询有词项交集
        if not candidates or not (set(q_tokens) & set(tokenize(candidates[0]["title"] + " " + candidates[0]["text"]))):
            return [], scored
    return [c["id"] for c in candidates[:3]], scored


def metrics_for(ranked, gold, tenant, by_id):
    """ranked 为 chunk id 列表；返回单题指标与泄露标记。"""
    visible = lambda c: c["active"] and c["scope"] in ("public", tenant)
    leakage = sum(1 for cid in ranked if not visible(by_id[cid]))
    if gold is None:
        return {"answerable": False, "refused": len(ranked) == 0, "leakage": leakage,
                "recall": 0, "mrr": 0, "ndcg": 0, "top1": 0}
    ranks = [i + 1 for i, cid in enumerate(ranked) if by_id[cid]["version"] == gold]
    rank = ranks[0] if ranks else None
    return {
        "answerable": True, "refused": len(ranked) == 0, "leakage": leakage,
        "recall": 1 if rank and rank <= 3 else 0,
        "mrr": 1 / rank if rank else 0.0,
        "ndcg": (1 / math.log2(rank + 1)) if rank and rank <= 3 else 0.0,
        "top1": 1 if rank == 1 else 0,
    }


STAGES = [
    "baseline", "parsing_chunking", "hybrid_bm25_rrf", "query_rewrite",
    "reranker", "multi_turn_context", "acl_version_citation", "eval_gated",
]


def run_evolution():
    """跑完整 8 阶段演进，返回每个阶段的指标字典列表。"""
    baseline_chunks = build_chunks("baseline")
    parsed_chunks = build_chunks("parsed")
    all_texts = [c["title"] + " " + c["text"] for c in parsed_chunks]
    vocab = sorted({t[i:i + 2] for t in all_texts for i in range(len(t) - 1)})
    rows = []
    for stage in STAGES:
        chunks = baseline_chunks if stage == "baseline" else parsed_chunks
        by_id = {c["id"]: c for c in chunks}
        per_case, total_scored = [], 0
        for question, gold, tenant, history in CASES:
            ranked, scored = retrieve(question, history, stage, chunks, vocab, tenant)
            total_scored += scored
            per_case.append(metrics_for(ranked, gold, tenant, by_id))
        answerable = [m for m in per_case if m["answerable"]]
        unanswerable = [m for m in per_case if not m["answerable"]]
        rows.append({
            "stage": stage,
            "recall@3": sum(m["recall"] for m in answerable) / len(answerable),
            "mrr": sum(m["mrr"] for m in answerable) / len(answerable),
            "ndcg@3": sum(m["ndcg"] for m in answerable) / len(answerable),
            "top1": sum(m["top1"] for m in answerable) / len(answerable),
            "refusal": sum(m["refused"] for m in unanswerable) / len(unanswerable),
            "leakage": sum(m["leakage"] for m in per_case),
            "avg_scored": total_scored / len(CASES),
        })
    return rows


def main():
    rows = run_evolution()
    header = f"{'stage':22} {'Recall@3':>8} {'MRR':>6} {'NDCG@3':>7} {'Top1':>6} {'拒答':>6} {'泄露':>4} {'平均打分':>8}"
    print(header)
    print("-" * len(header))
    for r in rows:
        print(f"{r['stage']:22} {r['recall@3']:8.3f} {r['mrr']:6.3f} {r['ndcg@3']:7.3f} "
              f"{r['top1']:6.3f} {r['refusal']:6.3f} {r['leakage']:4d} {r['avg_scored']:8.1f}")
    print("\n说明：平均打分数是成本代理（每阶段参与词项/向量/重排打分的 chunk 数），不是毫秒延迟。")
    print("真实项目请在相同语料与问题集上另测 p50/p95 延迟、token 成本与新增错误。")


if __name__ == "__main__":
    main()
