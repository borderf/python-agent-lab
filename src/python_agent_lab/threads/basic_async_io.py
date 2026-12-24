import asyncio
import time


async def hello():
    print("hello")
    await asyncio.sleep(1)
    print("done")


async def cook_one(i, boil=5.0, cook=3.0):
    print(f"第 {i} 碗：烧水")
    await asyncio.sleep(boil)
    print(f"第 {i} 碗：下面")
    await asyncio.sleep(cook)
    print(f"第 {i} 碗：捞面")
    return i


async def main():
    return await asyncio.gather(*(cook_one(i) for i in range(1, 6)))


async def run_with_concurrency(items, worker, limit=2):
    """信号量限流演示：同时在跑的 worker 数不超过 limit。

    返回 {"results": 与输入同序的结果, "peak_active": 观测到的最大并发数, "elapsed": 墙钟耗时}。
    """
    sem = asyncio.Semaphore(limit)
    active = 0
    peak = 0
    lock = asyncio.Lock()

    async def wrapped(idx, item):
        nonlocal active, peak
        async with sem:
            async with lock:
                active += 1
                peak = max(peak, active)
            try:
                return await worker(item)
            finally:
                async with lock:
                    active -= 1

    start = time.perf_counter()
    results = await asyncio.gather(*(wrapped(i, item) for i, item in enumerate(items)))
    return {"results": list(results), "peak_active": peak, "elapsed": time.perf_counter() - start}


if __name__ == "__main__":
    asyncio.run(main())
