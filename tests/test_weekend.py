from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase

from fastapi.testclient import TestClient

from examples.bridge import app as bridge
from weekend import store
from weekend.main import create_app

HEADERS = {"X-Weekend": "1"}
BLUE = "/api/bookings/blue"


class BookingTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.db"
        self.app = create_app(self.path)

    def test_bridge(self):
        with TestClient(bridge) as client:
            self.assertEqual(client.get("/").status_code, 200)
            for url in ["/events.json", "/api/events"]:
                self.assertEqual([r["id"] for r in client.get(url).json()], ["blue", "draw"])

    def test_concurrent_visitors(self):
        store.prepare(self.path)
        barrier = Barrier(8, timeout=15)

        def enter(n):
            barrier.wait()
            return store.reserve(self.path, "blue", str(n))

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(enter, range(8)))
        self.assertEqual(results.count("reserved"), 1)
        self.assertEqual(results.count("full"), 7)
        blue = next(r for r in store.events(self.path, "") if r["id"] == "blue")
        self.assertEqual(blue["seats"], 0)

    def test_identity_and_conflict(self):
        with TestClient(self.app) as a, TestClient(self.app) as b:
            self.assertEqual(a.put(BLUE, headers=HEADERS).status_code, 403)
            first = a.get("/api/events")
            self.assertIn("HttpOnly", first.headers["set-cookie"])
            self.assertEqual(first.headers["cache-control"], "no-store")
            self.assertEqual(a.put(BLUE).status_code, 403)
            b.get("/api/events")
            for _ in range(2):
                self.assertEqual(a.put(BLUE, headers=HEADERS).json(), {"status": "reserved"})
            self.assertEqual(b.put(BLUE, headers=HEADERS).status_code, 409)
            b.delete(BLUE, headers=HEADERS)
            self.assertEqual(b.put(BLUE, headers=HEADERS).status_code, 409)
            state = a.get("/api/events").json()
            self.assertEqual([r["id"] for r in state if r["mine"]], ["blue"])
            self.assertNotIn("visitor", state[0])
            reply = b.post("/api/ask", json={"text": "蓝晒工作坊还有位置吗"}).json()
            self.assertIn("剩 0 个", reply["text"])
            for _ in range(2):
                self.assertEqual(a.delete(BLUE, headers=HEADERS).status_code, 200)
            self.assertEqual(b.put(BLUE, headers=HEADERS).status_code, 200)
            self.assertEqual(b.put("/api/bookings/no", headers=HEADERS).status_code, 404)

    def test_routes(self):
        with TestClient(self.app) as c:
            for url in ["/", "/app.js", "/style.css"]:
                self.assertEqual(c.get(url).status_code, 200)
            self.assertEqual(c.get("/catalog.json").status_code, 404)
            self.assertEqual(c.get("/api/events?budget=-1").status_code, 422)
            self.assertEqual([r["id"] for r in c.get("/api/events?budget=0").json()], ["bird", "draw"])
            self.assertEqual(len(c.get("/api/events?budget=39").json()), 3)
            for body in [{}, {"text": "   "}, {"text": "字" * 201}, {"text": "问", "bad": 1}]:
                self.assertEqual(c.post("/api/ask", json=body).status_code, 422)
            for query, mode in [("还有位置吗", "追问"), (" 免费室内 ", "条件筛选"),
                                ("如何退订", "相关原文"), ("蓝晒停车吗", "未找到")]:
                self.assertEqual(c.post("/api/ask", json={"text": query}).json()["mode"], mode)
            self.assertEqual(c.post("/api/ask", json={"text": "字" * 200}).status_code, 200)

    def test_restart(self):
        store.prepare(self.path)
        store.reserve(self.path, "draw", "C")
        store.prepare(self.path)
        draw = next(r for r in store.events(self.path, "C") if r["id"] == "draw")
        self.assertEqual((draw["mine"], draw["seats"]), (True, 2))
