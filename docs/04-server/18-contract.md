# 18　设计提问接口，挡住无效输入

网页上已经限制了字数，为什么服务还要检查？访问者可以从交互文档、手机应用、Python 程序直接发请求。所有入口最后都要遵守同一份约定。

## 先做一个会重复问题的接口

把下面代码追加到 `examples/hello_api.py`。先验证输入能否被准确接收。此时还不需要检索，更不需要模型。

```python
from pydantic import BaseModel, ConfigDict, Field

class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    text: str = Field(min_length=1, max_length=200)

@app.post("/echo")
def echo(question: Question):
    return {"received": question.text, "length": len(question.text)}
```

按上节命令启动教学服务。进入 `http://127.0.0.1:8000/docs`，展开 POST /echo，点 Try it out。在 Request body 输入下方 JSON 后点 Execute。

```json
{"text": "   蓝晒需要带什么   "}
```

预期状态码 200，正文中 received 的首尾没有空格，length 为 7。逐个替换成下表的例子。浏览器地址栏直接打开 /echo 发送的是 GET，会收到 405。

| 输入 | 预期 | 出错位置 |
| --- | --- | --- |
| `{"text":"  "}` | 422 | 清理后太短 |
| `{"message":"你好"}` | 422 | 缺少 text，多出 message |
| `{"text":123}` | 422 | 类型不符 |
| `{"text":"你好","admin":true}` | 422 | 多出未约定的字段 |

## 为什么这里的类型声明会起作用

第 10 课的 dataclass 只帮忙组织字段。这里继承 Pydantic 的 BaseModel，FastAPI 根据[请求体声明](https://fastapi.tiangolo.com/tutorial/body/)把 JSON 交给模型验证，成功后才调用 echo。Field 限制长度，ConfigDict 指定去除空白和拒绝额外字段。错误正文里的 loc 指向出问题的字段，msg 说明原因。

## 不启动端口也能检查

在仓库根目录临时创建 `try_echo.py`。测试客户端把请求直接交给应用，方便重复执行。无需浏览器，也不用保留旧服务。

```python
from fastapi.testclient import TestClient
from examples.hello_api import app

with TestClient(app) as client:
    for size in [0, 1, 200, 201]:
        response = client.post("/echo", json={"text": "问" * size})
        print(size, response.status_code)
```

运行 `python try_echo.py`，预期依次是 422、200、200、422。客户端参数 json 会自动设置请求格式。服务器把输入错误的细节交给调用者，面向普通用户的页面还应翻译成更直白的提示。

## 练习

把检查改成自动验证，并多验证首尾空格的处理。假如禁止额外字段的配置被误删，什么测试能首先发现？

<details>
<summary>做完再看参考解法</summary>

```python
with TestClient(app) as client:
    for size, expected in [(0, 422), (1, 200), (200, 200), (201, 422)]:
        result = client.post("/echo", json={"text": "问" * size})
        assert result.status_code == expected
    assert client.post("/echo", json={"text": "  问  "}).json()["received"] == "问"
    assert client.post("/echo", json={"text": "问", "extra": 1}).status_code == 422
```

最后一条专门检查多余字段。把每条测试都设计成能抓住一种具体错误，失败时就有调查方向。教学文件中的新增接口可以留在自己的练习副本，正式项目用独立的 weekend.main。

</details>
