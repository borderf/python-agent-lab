"""6 个 Python 基础练习文件的行为回归测试（导入不报错、逻辑不空转、不死锁、不访问外网）。"""
import asyncio
from pathlib import Path
import sys
import time
from unittest import TestCase

# 允许 CI 只做 `pip install -r requirements.txt` 而未 `pip install -e .` 时也能导入 src 包
SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from python_agent_lab.basics import basic_context_manager, basic_decorator, basic_generator, basic_iterator
from python_agent_lab.threads import basic_async_io, basic_thread


class DecoratorBasicsTest(TestCase):
    def test_import_and_metadata(self):
        self.assertEqual(basic_decorator.hello.__name__, "hello")
        self.assertEqual(basic_decorator.hello.__doc__, "say hi")
        self.assertEqual(basic_decorator.hello(), "HI!!!")

    def test_timer_returns_value(self):
        @basic_decorator.timer
        def add(a, b):
            return a + b
        self.assertEqual(add(2, 3), 5)
        self.assertEqual(add.__name__, "add")

    def test_retry_recovers_and_reraises(self):
        import io
        from contextlib import redirect_stdout

        attempts = [0]

        @basic_decorator.retry(times=3, delay=0.001)
        def flaky(x):
            attempts[0] += 1
            if attempts[0] < 3:
                raise TimeoutError("flaky")
            return x * 2

        with redirect_stdout(io.StringIO()):
            self.assertEqual(flaky(21), 42)
        self.assertEqual(attempts[0], 3)

        bad_attempts = [0]

        @basic_decorator.retry(times=5, delay=0.001, retryable=(TimeoutError,))
        def bad_arg():
            bad_attempts[0] += 1
            raise ValueError("不可重试")

        with self.assertRaises(ValueError):
            bad_arg()
        self.assertEqual(bad_attempts[0], 1)

        with self.assertRaises(KeyboardInterrupt):
            basic_decorator.retry(times=3, delay=0)(lambda: (_ for _ in ()).throw(KeyboardInterrupt()))()

    def test_count_call_instance(self):
        basic_decorator.greet("Test")
        self.assertGreaterEqual(basic_decorator.greet.n, 1)


class ContextAndGeneratorTest(TestCase):
    def test_context_manager_exit_does_not_swallow_exception(self):
        cm = basic_context_manager.Timer()
        with self.assertRaises(ValueError):
            with cm:
                raise ValueError("boom")
        self.assertGreaterEqual(cm.cost, 0.0)

        with self.assertRaises(ValueError):
            with basic_context_manager.timer("t"):
                raise ValueError("propagate")

    def test_generators_and_iterators(self):
        self.assertEqual(list(basic_generator.count_down(2)), [2, 1, 0])
        self.assertEqual(list(basic_iterator.count_down(3)), [3, 2, 1])
        g = basic_generator.outer()
        self.assertEqual(next(g), 1)
        self.assertEqual(next(g), 2)
        self.assertEqual(next(g), 3)
        self.assertEqual(list(basic_iterator.main()), [1, 2])


class ThreadAndAsyncTest(TestCase):
    def test_queue_join_completes_without_deadlock(self):
        res = basic_thread.test_queue(produce_delay=0.001, consume_delay=0.001)
        self.assertEqual(res["consumed"], [0, 1, 2, 3, 4])
        self.assertFalse(res["alive"])

    def test_slow_consumer_backpressure_visible(self):
        res = basic_thread.test_queue(produce_delay=0.001, consume_delay=0.01, count=6)
        self.assertGreater(res["peak_qsize"], 1)

    def test_thread_pool_offline_and_injectable(self):
        res = basic_thread.test_thread_pool(urls=["a", "bb", "ccc"])
        self.assertEqual(res, [1, 2, 3])

    def test_async_semaphore_limits_concurrency(self):
        async def job(i):
            await asyncio.sleep(0.01)
            return i * 10

        out = asyncio.run(basic_async_io.run_with_concurrency([1, 2, 3, 4, 5, 6], job, limit=2))
        self.assertEqual(out["results"], [10, 20, 30, 40, 50, 60])
        self.assertLessEqual(out["peak_active"], 2)
        self.assertEqual(out["peak_active"], 2)

        fast = asyncio.run(basic_async_io.cook_one(1, boil=0.001, cook=0.001))
        self.assertEqual(fast, 1)
