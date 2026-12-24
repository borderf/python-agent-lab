import queue
import threading
import time


def worker(name, delay):
    print(f"{name} 开始")
    time.sleep(delay)
    print(f"{name} 结束")


lock = threading.Lock()
counter = 0


def add():
    global counter
    for _ in range(1_0_000):
        with lock:
            counter += 1


def test_queue(maxsize=0, count=5, produce_delay=0.05, consume_delay=0.0):
    """生产者-消费者演示：每次 q.get() 都在 finally 里配对 q.task_done()（包括 None 哨兵）。

    返回观测字典，方便测试 q.join() 不会死锁、以及慢消费者时队列积压深度。
    当消费者比生产者慢（consume_delay > produce_delay）时，max_qsize_seen 会增大。
    """
    q = queue.Queue(maxsize=maxsize)
    consumed = []
    peak_qsize = [0]

    def producer():
        for i in range(count):
            q.put(i)
            peak_qsize[0] = max(peak_qsize[0], q.qsize())
            time.sleep(produce_delay)
        q.put(None)
        peak_qsize[0] = max(peak_qsize[0], q.qsize())

    def consumer():
        while True:
            item = q.get()
            try:
                if item is None:
                    break
                consumed.append(item)
                time.sleep(consume_delay)
            finally:
                # 关键不变量：无论 break 还是异常，每次 get 必须恰好一次 task_done
                q.task_done()

    t = threading.Thread(target=consumer)
    t.start()
    producer()
    q.join()  # 所有已入队任务（含 None 哨兵）完成后立即返回
    t.join(timeout=2)
    return {"consumed": consumed, "peak_qsize": peak_qsize[0], "alive": t.is_alive()}


def test_thread_pool(urls=None, fetch=None, max_workers=5):
    """线程池示例：默认只跑本地假任务（不访问外网），测试可注入 fetch 验证并发。"""
    from concurrent.futures import ThreadPoolExecutor

    if fetch is None:
        def fetch(url):
            return len(url)
    if urls is None:
        urls = ["local-task"] * 10
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        return list(ex.map(fetch, urls))


if __name__ == "__main__":
    print(test_queue())
    print(test_thread_pool())
