"""Check the printed examples against isolated copies, including the final exercise."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]


def blocks(number, lang="python"):
    chapter, = (ROOT / "docs").glob(f"0*-*/{number:02}-*.md")
    return re.findall(r"^```" + lang + r"\n(.*?)^```", chapter.read_text(encoding="utf-8"),
                      flags=re.MULTILINE | re.DOTALL)


class LessonTest(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cwd = Path(folder.name)

    def run_example(self, code, inputs=""):
        result = subprocess.run([sys.executable, "-X", "utf8", "-c", code],
                                input=inputs, capture_output=True, encoding="utf-8",
                                cwd=self.cwd, timeout=40,
                                env={**os.environ, "PYTHONPATH": str(ROOT),
                                     "HTTPS_ONLY": "0", "WEEKEND_MODEL": ""})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_python_course(self):
        for chapter, fragment, name in [(8, 0, "filters.py"), (9, 0, "catalog.py"), (10, 0, "picker.py")]:
            body = blocks(chapter)[fragment]
            (self.cwd / name).write_text(body, encoding="utf-8")
        (self.cwd / "events.json").write_text(blocks(9, "json")[0], encoding="utf-8")
        self.assertIn("3 个例子", self.run_example(blocks(10)[1]))
        self.assertIn("共 2 场", self.run_example(blocks(10)[0], "39\ny\n"))
        self.assertIn("draw", self.run_example(blocks(9)[1]))

    def test_http_and_sql_lessons(self):
        (self.cwd / "examples").mkdir()
        (self.cwd / "examples/__init__.py").touch()
        hello = blocks(17)[0] + "\n" + blocks(18)[0]
        (self.cwd / "examples/hello_api.py").write_text(hello, encoding="utf-8")
        self.run_example("\n".join(blocks(18)[1:]))
        self.assertEqual(self.run_example(blocks(20)[1]).split(), ["403", "403", "200"])
        self.assertIn("(2, 29)", self.run_example("\n".join(blocks(21)[:3])))
        self.assertIn("draw 3 False", self.run_example(blocks(22)[0]))

    def test_ai_and_restore_lessons(self):
        for n in [26, 27, 29, 31, 35, 37, 39]:
            with self.subTest(lesson=n):
                self.run_example("\n".join(blocks(n)))

    def test_capstone(self):
        # Apply the student's printed answer to a disposable copy of the original app.
        dst = self.cwd / "weekend"
        shutil.copytree(ROOT / "weekend", dst, ignore=shutil.ignore_patterns("__pycache__"))
        check, signature, output, condition, probe = blocks(40)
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
