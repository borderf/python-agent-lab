"""企业级 RAG 演进实验测试：指标公式、切分/版本/ACL 不变量与最终效果。"""
import math
from unittest import TestCase

from examples.rag_evolution_lab import (
    CASES,
    build_chunks,
    metrics_for,
    retrieve,
    rewrite_query,
    run_evolution,
)


class RagEvolutionTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = run_evolution()
        cls.by_stage = {row["stage"]: row for row in cls.rows}
        cls.baseline = cls.by_stage["baseline"]
        cls.final = cls.by_stage["eval_gated"]
        cls.parsed = build_chunks("parsed")
        cls.by_id = {c["id"]: c for c in cls.parsed}
        texts = [c["title"] + " " + c["text"] for c in cls.parsed]
        cls.vocab = sorted({t[i:i + 2] for t in texts for i in range(len(t) - 1)})

    def test_final_quality_and_no_leakage(self):
        self.assertEqual(self.final["recall@3"], 1.0)
        self.assertEqual(self.final["mrr"], 1.0)
        self.assertEqual(self.final["ndcg@3"], 1.0)
        self.assertEqual(self.final["top1"], 1.0)
        self.assertEqual(self.final["refusal"], 1.0)
        self.assertEqual(self.final["leakage"], 0)

    def test_baseline_has_failures_to_fix(self):
        self.assertLess(self.baseline["recall@3"], self.final["recall@3"])
        self.assertLess(self.baseline["refusal"], self.final["refusal"])
        self.assertGreater(self.baseline["leakage"], 0)
        self.assertLess(self.baseline["mrr"], self.final["mrr"])

    def test_acl_blocks_other_tenant_and_stale_revision(self):
        org_a, _ = retrieve("乙部门专线入口", "", "acl_version_citation", self.parsed, self.vocab, "org-a")
        self.assertTrue(all(self.by_id[cid]["scope"] != "org-b" for cid in org_a))
        gated_a, _ = retrieve("乙部门专线入口", "", "eval_gated", self.parsed, self.vocab, "org-a")
        self.assertEqual(gated_a, [])
        org_b, _ = retrieve("乙部门专线入口", "", "acl_version_citation", self.parsed, self.vocab, "org-b")
        self.assertEqual(self.by_id[org_b[0]]["version"], "D7@r1")

        ranked, _ = retrieve("VPN 申请入口找谁审批", "", "acl_version_citation", self.parsed, self.vocab, "org-a")
        versions = {self.by_id[cid]["version"] for cid in ranked}
        self.assertIn("D1@r2", versions)
        self.assertNotIn("D1@r1", versions)

    def test_parsing_keeps_heading_with_body_and_table_rows(self):
        # 标题与正文不再分离：安全要求块同时包含 VPN 与个人设备
        d8 = [c for c in self.parsed if c["doc_id"] == "D8" and "个人设备" in c["text"]]
        self.assertTrue(d8)
        self.assertTrue(all("VPN" in c["text"] for c in d8))
        # 表格每一行都带表头/主题
        rows = [c for c in self.parsed if c["doc_id"] == "D3" and "材料" in c["text"]]
        self.assertTrue(rows)
        self.assertTrue(all(c["text"].startswith("邮箱扩容说明") for c in rows))

    def test_rewrite_synonyms_and_history(self):
        self.assertEqual(rewrite_query("口令忘了", enabled=True), "密码忘记")
        self.assertIn("VPN", rewrite_query("远程接入找谁批", enabled=True))
        with_history = rewrite_query("那需要谁审批？", "VPN 申请入口", use_history=True)
        self.assertTrue(with_history.startswith("VPN 申请入口"))

    def test_metric_formulas(self):
        by_id = {"x": {"active": True, "scope": "public", "version": "D1@r1"}}
        m = metrics_for(["x"], "D1@r1", "org-a", by_id)
        self.assertEqual((m["recall"], m["mrr"], m["top1"]), (1, 1.0, 1))
        self.assertAlmostEqual(m["ndcg"], 1.0)
        by_id2 = {"a": {"active": True, "scope": "public", "version": "D0@r1"},
                  "x": {"active": True, "scope": "public", "version": "D1@r1"}}
        m2 = metrics_for(["a", "x"], "D1@r1", "org-a", by_id2)
        self.assertAlmostEqual(m2["mrr"], 0.5)
        self.assertAlmostEqual(m2["ndcg"], 1 / math.log2(3))
        m3 = metrics_for(["a"], "D1@r1", "org-a", by_id2)
        self.assertEqual((m3["recall"], m3["mrr"], m3["ndcg"]), (0, 0, 0))

    def test_gate_refuses_unanswerable_and_keeps_answerable(self):
        answerable = [c for c in CASES if c[1] is not None]
        self.assertGreaterEqual(len(answerable), 10)
        # 拒答门禁：有英文实体但证据不含该实体时必须拒答
        ranked, _ = retrieve("VPN 报销标准", "", "eval_gated", self.parsed, self.vocab, "org-a")
        self.assertEqual(ranked, [])
        # 多轮上下文：指代问句借助历史命中
        ranked2, _ = retrieve("那需要谁审批？", "VPN 申请入口", "eval_gated", self.parsed, self.vocab, "org-a")
        self.assertTrue(ranked2)
        self.assertEqual(self.by_id[ranked2[0]]["version"], "D1@r2")

    def test_cost_proxy_is_recorded(self):
        self.assertGreater(self.final["avg_scored"], self.baseline["avg_scored"])
        self.assertGreater(self.final["avg_scored"], 0)
