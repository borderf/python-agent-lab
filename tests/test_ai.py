import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import httpx

from examples import agent, evaluate, funnel, learn, semantic
from examples.backup import snapshot
from examples.chat import draft
from weekend import store
from weekend.assistant import answer, retrieve
from weekend.model import choose


def response(content):
    return httpx.Response(200, request=httpx.Request("POST", "http://localhost/"),
                          json={"done": True, "message": {"content": content}})


class TeachingTest(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "live.db"
        store.prepare(self.path)
        self.rows = store.events(self.path, "")

    def test_retrieval_baseline(self):
        with redirect_stdout(StringIO()):
            self.assertEqual(evaluate.report(self.rows), 7)
            self.assertEqual(evaluate.report(self.rows, improved=True), 8)
        self.assertEqual(answer("还有位置吗", self.rows)["mode"], "追问")
        self.assertEqual(answer("蓝晒车位", self.rows)["mode"], "未找到")
        self.assertEqual(answer("速写带画笔吗", self.rows)["source"], "F3")
        self.assertEqual(retrieve("雨"), [])

    @patch("weekend.model.httpx.post")
    def test_structured_output(self, post):
        question = "蓝晒材料"
        post.return_value = response(json.dumps({"id": "F2"}))
        result = answer(question, self.rows, "test")
        self.assertEqual((result["source"], result["mode"]), ("F2", "模型选文"))
        self.assertFalse(post.call_args.kwargs["json"]["stream"])
        post.return_value = response('{"id":"none"}')
        self.assertEqual(answer(question, self.rows, "test")["mode"], "未找到")
        for payload in ["oops", "[]", "null", '{"id":"F5"}', '{"id":"F2","text":"extra"}']:
            post.return_value = response(payload)
            with self.assertRaises(ValueError):
                choose("test", question, retrieve(question))
            self.assertIn("不可用", answer(question, self.rows, "test")["mode"])
        post.side_effect = httpx.ReadTimeout("timeout")
        self.assertIn("不可用", answer(question, self.rows, "test")["mode"])

    @patch("examples.chat.httpx.post")
    def test_generation(self, post):
        self.assertIn("没有", draft("位置", [], "test"))
        post.assert_not_called()
        post.return_value = response("需要铅笔 [F3]")
        self.assertIn("F3", draft("铅笔", retrieve("铅笔"), "test"))
        self.assertEqual(post.call_count, 1)

    def test_learning(self):
        weights, losses = learn.train()
        self.assertAlmostEqual(learn.train(1)[0][0], 0.8 / 6)
        self.assertLess(losses[-1], losses[0])
        self.assertEqual([round(learn.probability(learn.features(t), weights), 3)
                          for t, _ in learn.TEST], [0.843, 0.843, 0.134, 0.134])
        self.assertEqual(funnel.summarize(funnel.TRACES), [8, 6, 3])

    @patch("examples.semantic.httpx.post")
    def test_embeddings(self, post):
        post.return_value = httpx.Response(
            200, request=httpx.Request("POST", "http://localhost/"),
            json={"embeddings": [[1, 0], [0, 1], [1, 0], [-1, 0], [-1, 1]]},
        )
        ranked = semantic.search("材料")
        self.assertEqual(ranked[0], (1.0, "F2"))
        self.assertEqual(len(post.call_args.kwargs["json"]["input"]), 5)
        with self.assertRaises(ValueError):
            semantic.cosine([0, 0], [1, 2])

    def test_tools(self):
        self.assertEqual(agent.run(self.path)[1], "室内速写")
        self.assertIn("上限", agent.run(self.path, limit=1)[1])
        self.assertIn("无效", agent.run(self.path, policy=lambda seen: "book")[1])
        for name in ("A", "B", "C"):
            store.reserve(self.path, "draw", name)
        self.assertIn("没有", agent.run(self.path)[1])

    def test_backup(self):
        target = self.path.with_name("backup.db")
        store.reserve(self.path, "blue", "A")
        self.assertEqual(snapshot(self.path, target), 1)
        with self.assertRaises(FileExistsError):
            snapshot(self.path, target)
        store.reserve(self.path, "bird", "B")
        self.assertEqual(snapshot(target, self.path.with_name("restored.db")), 1)
        self.assertEqual(store.events(target, "")[0]["seats"], 2)
        self.assertEqual(store.events(self.path, "")[0]["seats"], 1)
