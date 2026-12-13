"""Check the printed examples against isolated copies, including the final exercise."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from importlib.util import find_spec
from unittest import TestCase, skipUnless

ROOT = Path(__file__).resolve().parents[1]


def blocks(number, lang="python"):
    chapter, = (ROOT / "docs").glob(f"Day*-*/{number:02}-*.md")
    return re.findall(r"^```" + lang + r"\n(.*?)^```", chapter.read_text(encoding="utf-8"),
                      flags=re.MULTILINE | re.DOTALL)


class LessonTest(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cwd = Path(folder.name)

    def run_example(self, code, inputs=""):
        script = self.cwd / "exercise.py"
        script.write_text(code, encoding="utf-8")
        result = subprocess.run([sys.executable, "-X", "utf8", str(script)],
                                input=inputs, capture_output=True, encoding="utf-8",
                                cwd=self.cwd, timeout=90,
                                env={**os.environ, "PYTHONPATH": str(ROOT),
                                     "HTTPS_ONLY": "0", "WEEKEND_MODEL": ""})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_python_course(self):
        self.assertEqual(self.run_example(blocks(14)[0]).strip(), "94")
        for signature, name in [("def select_events(", "filters.py"),
                                ("def load_events(", "catalog.py"),
                                ("class Preference:", "picker.py")]:
            body, = (part for part in blocks(27) if signature in part)
            (self.cwd / name).write_text(body, encoding="utf-8")
        (self.cwd / "events.json").write_text(blocks(27, "json")[0], encoding="utf-8")
        self.assertIn("3 个例子", self.run_example(blocks(27)[4]))
        self.assertIn("共 2 场", self.run_example(blocks(27)[3], "39\ny\n"))
        self.assertIn("观鸟", self.run_example(blocks(27)[1]))

    def test_intro_and_standard_library(self):
        for n in [*range(2, 15), 16, 17, 18, 19, *range(21, 27), 28]:
            with self.subTest(lesson=n):
                # Selected answer snippets are methods to be inserted into a class.
                code = "\n".join(x for x in blocks(n) if not x.startswith("    "))
                self.run_example(code, "12\n" * 8)
        self.assertEqual(self.run_example(blocks(7)[0]).splitlines(),
                         ["-1 False", "0 False", "1 False", "2 True",
                          "4 False", "17 True", "49 False"])
        (self.cwd / "number_tools.py").write_text(blocks(15)[1], encoding="utf-8")
        self.run_example("\n".join(blocks(15)))
        (self.cwd / "cart.py").write_text(blocks(20)[0], encoding="utf-8")
        self.run_example(blocks(20)[1])

    def test_aggregation_and_windows(self):
        setup = blocks(42)[0]
        sql = "\n".join(f"query({query!r})" for query in blocks(42, "sql"))
        self.assertIn("[(1,), (3,)]", self.run_example(setup + sql))
        self.assertIn("(2, 70, 4, 4, 3)", self.run_example(setup + "\n".join(blocks(44))))
        for n in [45, 53, 54, 55, 57, 58]:
            with self.subTest(lesson=n):
                for code in (blocks(n) if n == 53 else ["\n".join(blocks(n))]):
                    self.run_example(code)

    @skipUnless(find_spec("sklearn"), "Install requirements-data.txt for data lessons")
    def test_data_and_learning(self):
        # Run each lesson in a separate namespace. Keep imports warm for the slower libraries.
        code = ["import matplotlib", "matplotlib.use('Agg')"]
        for n in [*range(61, 72), *range(73, 79)]:
            sample = "\n".join(blocks(n))
            code.append(f"exec(compile({sample!r}, 'lesson-{n}', 'exec'), {{}})")
        self.assertIn("[[120.02]]", self.run_example("\n".join(code)))
        self.assertTrue(list(self.cwd.glob("*.png")))

    @skipUnless(find_spec("sklearn"), "Install requirements-data.txt for handbook")
    def test_handbook(self):
        from examples.handbook import answer, search
        q = "预约取消怎么办"
        self.assertEqual([r["id"] for r in search(q)], ["S2"])
        self.assertFalse(search("可以退订吗"))
        self.assertIn("缺少依据", answer("能停车吗", lambda *_: self.fail()))
        self.assertIn("待核对", answer(q, lambda *_: "提前十分钟。[S2]"))
        self.assertIn("未能核对", answer(q, lambda *_: "随时可以。[S8]"))
        self.run_example("\n".join(blocks(90)[:2]))

    def test_http_and_sql_lessons(self):
        (self.cwd / "examples").mkdir()
        (self.cwd / "examples/__init__.py").touch()
        hello = blocks(47)[0] + "\n" + blocks(48)[0]
        (self.cwd / "examples/hello_api.py").write_text(hello, encoding="utf-8")
        self.run_example("\n".join(blocks(48)[1:]))
        self.assertEqual(self.run_example(blocks(50)[1]).split(), ["403", "403", "200"])
        self.assertIn("(2, 29)", self.run_example("\n".join(blocks(41)[:3])))
        self.assertIn("draw 3 False", self.run_example(blocks(43)[0]))

    def test_ai_and_restore_lessons(self):
        for n in [60, 67, 70, 72, 79, 80, 82, 83, 85, 87, 89, 97, 98, 99]:
            with self.subTest(lesson=n):
                self.run_example("\n".join(blocks(n)))

    def test_capstone(self):
        # Apply the student's printed answer to a disposable copy of the original app.
        dst = self.cwd / "weekend"
        shutil.copytree(ROOT / "weekend", dst, ignore=shutil.ignore_patterns("__pycache__"))
        check, signature, output, condition, probe = blocks(100)
        main = (dst / "main.py").read_text(encoding="utf-8")
        main = re.sub(r"def list_events\(.*?\):", signature.rstrip(), main)
        main = re.sub(r"return \[row for row in rows if row.*", lambda m: output.rstrip(), main)
        (dst / "main.py").write_text(main, encoding="utf-8")
        assistant = (dst / "assistant.py").read_text(encoding="utf-8")
        spot = "    notes = retrieve(question)"
        (dst / "assistant.py").write_text(assistant.replace(spot, condition + spot), encoding="utf-8")
        tests = (ROOT / "tests/test_weekend.py").read_text(encoding="utf-8")
        (self.cwd / "solution.py").write_text(tests + "\n" + check, encoding="utf-8")
        self.run_example(probe + "\nimport unittest, solution\nunittest.main(module=solution, argv=['solution'])")
