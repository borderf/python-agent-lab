# 17　从空环境启动第一个 API

现在切换到**仓库根目录**。如果只在网页上看课程，通过项目主页的 Code → Download ZIP 下载，把压缩包完整解压，在 VS Code 打开同时含有 `examples`、`weekend`、`requirements.txt` 的那层目录。终端列出文件确认位置。自己的 weekend-lab 留着供对照。

## 给项目准备独立的 Python

[虚拟环境](https://docs.python.org/3.12/library/venv.html)是一套放在项目旁边的 Python 运行环境。不同项目可以安装不同版本的库。如果已经有自己的环境，另取一个空目录名，下面的路径跟着换。首次安装依赖需要联网。

Windows PowerShell 逐行运行。若只有 python 命令，把第一行的 `py -3.12` 换成已检查过的 python。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn examples.hello_api:app --reload
```

macOS 或 Linux 用以下三行。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn examples.hello_api:app --reload
```

**后续仓库里的 python 都代表这里的环境解释器**，包括新终端里的命令。使用完整路径不必先激活。pip 按清单安装依赖，Uvicorn 在本机端口接收 HTTP 消息，FastAPI 把请求交给对应的 Python 函数。`examples.hello_api:app` 表示进入 examples 包，找到 hello_api.py 里的 app 对象。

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
<summary>做完再看参考解法</summary>

```python
@app.get("/minutes")
def minutes(hours: int = Query(1, ge=0)):
    return {"minutes": hours * 60}
```

2 和 0 应返回 120 和 0，另外两项应得到 422。若提示 No module named uvicorn，用同一个环境解释器运行 `python -m pip show uvicorn`。若端口已占用，先找到自己上次运行的终端停止服务，或追加 `--port 8001` 并更改浏览器地址。

</details>
