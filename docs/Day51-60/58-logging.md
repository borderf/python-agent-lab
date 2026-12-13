# 第 58 课　中间件、日志与耗时测量

中间件在请求进入处理函数前和返回响应后执行公共逻辑，例如记录请求编号、耗时和状态。多个中间件嵌套时，先进入的一层最后退出。

## 记录一次请求

在第 30 课环境中新建脚本并运行以下完整代码。

```python
import logging
from time import perf_counter
from uuid import uuid4
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("timing")
app = FastAPI()

@app.middleware("http")
async def timing(request: Request, call_next):
    rid = uuid4().hex[:10]
    start = perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = rid
        return response
    finally:
        ms = (perf_counter() - start) * 1000
        log.info("rid=%s method=%s status=%d ms=%.2f", rid, request.method, status, ms)

@app.get("/ready")
def ready():
    return {"ready": True}

with TestClient(app) as client:
    for url in ["/ready", "/absent"]:
        r = client.get(url)
        print(r.status_code, r.headers["X-Request-ID"])
```

两次分别得到 200 和 404。日志中可按编号定位同一次请求，耗时和编号每次都不同。finally 保证下游抛异常时仍记录耗时。这里测量的是服务开始处理到拿到响应对象之间的耗时，流式正文可能还没发完。

## 性能数据

只看一次运行容易受启动和机器负载影响。对同一种操作记录多次结果并说明样本量。把 100 个耗时从小到大排序，按向上取整的秩定义，P95 是第 95 项。这个指标帮助观察偏慢的请求。日志通常只需记录问题定位所需的字段，省去 Cookie、完整请求体和个人内容。

## 练习

模拟 99 个 10 毫秒、1 个 1010 毫秒的请求。计算平均值、P95 和最大值。哪个指标暴露了唯一一次极慢响应？

<details>
<summary>参考解答</summary>

总耗时 2000 毫秒，平均 20，P95 为 10，最大值为 1010。孤立的慢请求可以出现在 P95 之外，需结合样本量和错误明细。

</details>
