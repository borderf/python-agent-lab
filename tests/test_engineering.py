import asyncio
from contextlib import closing
from importlib.util import find_spec
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from examples.retrieval_lab import CASES, fuse, rank, visible


class EngineeringTest(TestCase):
    def test_private_and_stale_before_embedding(self):
        def probe(inputs):
            self.assertFalse(any("乙部门" in item or "前台" in item for item in inputs))
            return [[1] for _ in inputs]
        results = rank("VPN 申请入口", visible("org-a"), probe)
        for candidates in results.values():
            self.assertFalse({"B1", "OLD"}.intersection(candidates))
        self.assertIn("B1", rank("乙部门", visible("org-b"))["lexical"])

    def test_ablation_and_negative(self):
        self.assertEqual(fuse(["a", "a", "b"], ["b"]), ["b", "a"])
        rows = [(gold, rank(q, visible("org-a"))) for q, gold in CASES if gold]
        self.assertEqual(sum(g in r["lexical"][:2] for g, r in rows), 4)
        self.assertEqual(sum(g in r["rrf"][:2] for g, r in rows), 8)
        self.assertEqual(rank("VPN 报销标准", visible("org-a"))["rrf"], ["F2"])

    @skipUnless(find_spec("langgraph") and find_spec("langgraph.checkpoint.sqlite"),
                "Install requirements-agent.txt")
    def test_restart_and_replay(self):
        from examples.approval_lab import demo, issue
        for choice in (True, False, "false"):
            with self.subTest(choice=choice), TemporaryDirectory() as tmp:
                ledger = demo(Path(tmp), choice)
                if choice is not True:
                    self.assertFalse(ledger.exists())
                    continue
                with closing(sqlite3.connect(ledger)) as db:
                    self.assertEqual(db.execute("SELECT * FROM receipt").fetchall(), [("R1", "vpn")])
                with self.assertRaises(ValueError):
                    issue(ledger, {"request_id": "R1", "category": "mail"})

    @skipUnless(find_spec("mcp"), "Install requirements-agent.txt")
    def test_stdio(self):
        from examples.mcp_lab import probe
        version, content, rejected = asyncio.run(asyncio.wait_for(probe(), timeout=40))
        self.assertEqual(version, "2025-11-25")
        self.assertEqual(content["result"][0], "F2")
        self.assertTrue(rejected)
