# 第 47 课　FastAPI 路由与查询参数

Web 框架负责把请求分配给相应的处理函数，并把函数的结果变成 HTTP 响应。示例使用 FastAPI 定义接口，用 Uvicorn 启动服务。

## 运行示例

先完成第 30 课的环境安装。在仓库根目录执行以下命令，其中 python 代表该虚拟环境的解释器。

```sh
python -m uvicorn examples.hello_api:app --reload
```

examples.hello_api 表示 examples 包中的 hello_api 模块，冒号右边是其中的应用对象 app。--reload 在源文件保存后重新加载，适用于开发时调试。终端保持开启，浏览器另开窗口访问服务。

## 一个网址怎样找到对应的 Python 函数

**API** 是程序向其他程序提供的一组调用方式。你可以把以前写的 `select_events(rows, 0)` 放在同一个 Python 程序里调用。现在浏览器和 Python 各自运行，浏览器要通过约定好的请求，才能拿到同样的筛选结果。

后端根据请求方法和路径决定运行哪段代码，这套对应关系叫**路由**。拿 `GET /events?budget=0` 来拆解。

1. `GET` 表示希望读取信息，`/events` 指定要读取的资源。二者一起匹配本课的活动处理函数。
2. 问号后的 `budget=0` 提供查询参数。这里的框架会尝试把文字形式的 0 转成函数声明需要的整数。
3. 函数返回筛选后的列表，框架把它转换成浏览器能接收的 JSON 响应。

**把预算从 0 改成 39，服务需要再注册一条路由吗？**

不需要。两次都是 GET，路径也都是 `/events`，变化的只是交给同一函数的参数。对照下面的代码，找出决定执行哪个函数的那一行，再找出决定价格上限的那一行。

## 在浏览器看函数的返回值

访问 `http://127.0.0.1:8000/hello`，试着在末尾加 `?name=小安`。再访问 `http://127.0.0.1:8000/events?budget=0`，现在应该只剩观鸟。默认根路径 / 没有写处理函数，出现 404 很正常。

打开 `examples/hello_api.py`，把下面每一处和浏览器的结果配起来。

```python
from fastapi import FastAPI, Query

app = FastAPI()


@app.get("/hello")
def hello(name: str = "新同学"):
    return {"message": f"你好，{name}"}


@app.get("/events")
def events(budget: int = Query(100, ge=0)):
    rows = [{"title": "观鸟", "price": 0}, {"title": "蓝晒", "price": 39}]
    return [row for row in rows if row["price"] <= budget]
```

以 @ 开头的装饰器把路径和函数关联。参数 name 写在函数签名里，FastAPI 从查询串提取。budget 应当是整数且不小于零。传 -1 看看服务器如何拒绝它。return 交出字典或列表，框架把它们转成 JSON。

## 练习

添加一个 `/minutes` 接口，接收非负整数 hours，默认 1，返回分钟数。保存文件，等终端提示重载完成，再从 `/docs` 的交互页面尝试 2、0、-1 和 abc。完成后按 Ctrl+C 释放端口。

<details>
<summary>参考解答</summary>

```python
@app.get("/minutes")
def minutes(hours: int = Query(1, ge=0)):
    return {"minutes": hours * 60}
```

2 和 0 应返回 120 和 0，另外两项应得到 422。若提示 No module named uvicorn，用同一个环境解释器运行 `python -m pip show uvicorn`。若端口已占用，先找到自己上次运行的终端停止服务，或追加 `--port 8001` 并更改浏览器地址。

</details>
