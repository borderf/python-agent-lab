# 19　把网页和服务接在一起

今天第一次运行成品。先让它跑起来，沿着一条请求找到各自负责的文件。一次只改一处，再回到浏览器看证据。这比同时打开十几个文件容易得多。

## 先用自己写的网页搭一座小桥

暂时把数据库和问答放在一边。回想第 14 课，网页向 `./events.json` 要文件。接下来让一个 Python 函数接手这个地址，自己决定返回几场活动。浏览器能察觉背后的变化吗？

仓库里的 `examples/web` 是做完第 15 课的对照版。先运行 `python -m uvicorn examples.bridge:app --port 8001`，打开 `http://127.0.0.1:8001/`。明明 events.json 写了三条，现在却只看到两条。直接访问 `http://127.0.0.1:8001/events.json`，再访问 `http://127.0.0.1:8001/api/events`。两个地址都只返回蓝晒和速写。

```python
"""Serve the learner's HTML and the events feed together without a database."""
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()
web = Path(__file__).with_name("web")


@app.get("/events.json")
@app.get("/api/events")
def events():
    rows = json.loads((web / "events.json").read_text(encoding="utf-8"))
    return [row for row in rows if row["minutes"] <= 90]


app.mount("/", StaticFiles(directory=web, html=True))
```

把代码从下往上读。最后一行负责送出 HTML、CSS、JavaScript。两个装饰器让不同地址进入同一个函数。函数到磁盘上读取清单，先过滤掉超过 90 分钟的活动，剩下的两条才会抵达浏览器。此时即使把浏览器里的费用调到最高，也找不回观鸟课。

**换成你自己的作品。** 复制 `examples/bridge.py` 到个人的 `weekend-lab`，和 web 文件夹并排。用第 17 课安装依赖的 Python。Windows 可以回到仓库终端执行 `.\.venv\Scripts\python.exe -m uvicorn bridge:app --app-dir "你的weekend-lab完整路径" --port 8001`，把引号内的内容换成编辑器复制的真实文件夹路径。先停掉占用 8001 的旧服务。macOS 或 Linux 只需换解释器路径。

试着把个人 web/app.js 的 `fetch("./events.json")` 改成 `fetch("/api/events")`，然后删除个人 bridge.py 里的 `@app.get("/events.json")` 这一行并重启。现在文件地址返回三条，接口地址返回两条，页面显示两条。检查 Network，确认脚本确实走接口。你已经让第一版网页用上了自己控制的后端。完成后停止小服务，再回到仓库根目录。

## 启动周末去哪儿

先结束示例服务。回到仓库根目录，用第 17 课的环境解释器启动。Windows 示例是 `.\.venv\Scripts\python.exe -m uvicorn weekend.main:app --reload`。

```sh
python -m uvicorn weekend.main:app --reload
```

访问 `http://127.0.0.1:8000/`。初始有河岸观鸟、蓝晒工作坊、室内速写。选“仅免费”，应该剩两张卡。再勾“只看室内”，应该只剩速写。先别急着点报名。

## 追踪哪一步减少了记录

开发者工具 Network 里筛选 Fetch/XHR。选择“仅免费”，点开路径含 events 的请求。响应里的 price 都为 0。接下来勾室内时列表从两条变成一条，但并没有新请求。这两个控件选择了不同位置做计算。

1. `weekend/static/index.html` 提供 select 和 input。模块脚本 `app.js` 给两者绑定 change。
2. 价格变化触发 update，向 `/api/events?budget=0` 发请求。浏览器沿用加载网页的协议、主机和端口。
3. `weekend/main.py` 的 list_events 从 `store.py` 取出记录，按价格过滤后返回数组。当前数据少，先在 Python 里完成。
4. 浏览器把数组放到 rows，render 只对这份数据继续筛选室内。取消室内条件时不用再去网络取回观鸟。

## 让同一个服务托管文件

打开 main.py，找到最后的挂载语句。

```python
api.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True))
```

StaticFiles 把 URL 路径对应到 static 目录，html=True 让访问目录时能读到 index.html。根路径能匹配的范围很大，因此把它放在具体接口后面。不要把整个仓库挂载出去，数据文件和配置应在公开目录之外。

应用启动时会调用 prepare 建立数据库。用相同工作目录重新启动，可以读到上次报名。只改 catalog.json 中已有记录的标题不会覆盖数据库，第 22 课会解释原因。

## 练习

为费用下拉框增添“最多 38 元”和“最多 39 元”两项。分别记录浏览器发出的 URL、响应数量、勾选室内后的显示数量。怎样确定错误发生在筛选前还是筛选后？

<details>
<summary>做完再看参考解法</summary>

在 `weekend/static/index.html` 现有的 select 内加两行，保存后刷新。

```html
<option value="38">最多 38 元</option>
<option value="39">最多 39 元</option>
```

budget=38 的响应有 2 条，室内剩 1 条。budget=39 返回 3 条，室内剩 2 条。地址不对先查下拉框的 value 和 update，地址正确而响应不对查接口和数据库，响应正确而展示错误查 render。恢复为原始两项以便后续对照。

</details>
