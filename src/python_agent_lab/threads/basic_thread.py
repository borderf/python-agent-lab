import threading, queue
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

def test_queue():
    q = queue.Queue()
    def producer():
        for i in range(5):
            q.put(i)
            print(f"生产 {i}")
            time.sleep(0.5)
        q.put(None)

    def consumer():
        while True:
            item = q.get()
            if item is None:
                break
            print(f"消费 {item}")
            q.task_done()

    t = threading.Thread(target=consumer)
    t.start()
    producer()
    t.join()

def test_thread_pool():
    from concurrent.futures import ThreadPoolExecutor

    def fetch(url):
        import urllib.request
        return len(urllib.request.urlopen(url).read())

    urls = ["https://example.com/"] * 10

    with ThreadPoolExecutor(max_workers=5) as ex:
        sizes = list(ex.map(fetch, urls))


if __name__ == "__main__":
    # t1 = threading.Thread(target=worker, args=("A", 3))
    # t2 = threading.Thread(target=worker, args=("B", 1))
    # t1.start()
    # t2.start()
    # t1.join()
    # t2.join()
    # print("主线程退出")

    # threads = [threading.Thread(target=add) for _ in range(10)]
    # for t in threads:
    #     t.start()
    # for t in threads:
    #     t.join()
    # print(counter)

    # test_queue()

    test_thread_pool()
