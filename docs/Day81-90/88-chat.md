# 第 88 课　网页问答与异常处理

现在从用户按下回车开始走一遍全程。目标很具体，同一个问题只能提交一次，用户知道是否正在处理，能区分实时数字与相关原文，服务出错后仍可以继续。

## 同一句问题在网页和服务里分别长什么样

假设你在输入框写下“如何退订”。看同一条信息怎样从网页走到 Python，再回到网页。

| 所在位置 | 当前拿到的东西 |
| --- | --- |
| 输入框 | 一串文字“如何退订” |
| JavaScript | 一个带 text 字段的对象 |
| 请求正文 | JSON 文本 `{"text":"如何退订"}` |
| Python | 校验通过的 Question 实例，从 `question.text` 取问题 |
| 响应 | 带 mode、text 和可选 source 的答案对象，传输时再次转成 JSON |

把内存中的对象转换成适合传输的表示，叫**序列化**。接收方按约定的格式把它还原为可操作的数据，叫**反序列化**。第 23 课写入和读取 JSON 文件时，你就做过这一对操作。现在传递信息的途径换成了网络。

**请求和响应里都有 text，为什么不能直接把请求里的 text 当答案显示？**

同名字段在不同消息里有不同含义。请求里的 text 是你刚输入的问题，响应里的 text 才是助手答复。看 Network 时分开查看 Payload 和 Response，可以定位“页面把问题重复了一遍”的错误。

## 浏览器负责什么

打开 `weekend/static/index.html`，找到 form、question 和 answer。用 label 给出能成功的例句，先让没看过代码的人也能开口。role 为 status 的段落负责更新答案。再看 `weekend/static/app.js` 文件末尾。

```js
$("form").addEventListener("submit", async event => {
  event.preventDefault()
  const output = $("#answer")
  const text = $("#question").value.trim()
  if (!text) {
    output.textContent = "请先填写问题。"
    return
  }
  const button = $("form button")
  button.disabled = true
  output.textContent = "查询中…"
  try {
    const data = await request("/api/ask", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text })
    })
    const source = data.source ? " · " + data.source : ""
    output.textContent = "【" + data.mode + source + "】" + data.text
  } catch {
    output.textContent = "助手暂时不可用，请稍后再试。"
  } finally {
    button.disabled = false
  }
})
```

监听 form 的 submit 能同时照顾按钮和回车。preventDefault 取消浏览器原本的跳转。trim 先去掉空白，随后把问题保存在本次调用的局部变量中。`{ text }` 是 `{ text: text }` 的简写。对象交给 JSON.stringify 变成网络上传递的字符串。

button 在等待期间不可点。finally 恢复按钮，使失败不会把用户困住。响应的 source 是可选字段，缺少时不显示。无论来自外部模型还是本地文档，答案都用 textContent 写入，避免把返回值当作网页标签解析。

## 服务如何接住问题

```python
@api.post("/api/ask")
def ask(question: Question):
    return answer(question.text, store.events(path, ""), model)
```

这是 create_app 内的路由。第 48 课的 Question 负责校验。查询传空的访客标识，助手只需要活动公共信息，不需要知道“我报过什么”。本地模型接收的是问题和候选资料，报名表不会随之发送。当前实现每次问答都会查询表，即便只是查材料；将来可按意图延后查询。

## 用 Network 验证四条路径

保持默认无模型设置。问“观鸟下雨怎么办”应看到来源 F1。问“还有位置吗”应收到追问。问“室内速写有几个名额”来源应是 draw。最后输入三个空格，网页提示先填写问题，不应多出 POST。保持页面打开，停止服务器再问一次，检查按钮能否恢复。重启后再次提交。

## 练习

慢速网络下，提问后若改了输入框文字，旧问题的答案可能看起来像对新问题的回答。怎样让两者明确对应？如果浏览器连续派发两个提交事件，还能怎样拦住第二次？

<details>
<summary>参考解答</summary>

在取到 button 后、禁用之前加 `if (button.disabled) return`。展示答案时使用本次闭包里保存的 text。

```js
output.textContent = "关于「" + text + "」【" + data.mode + source + "】" + data.text
```

不要等结果回来才重新读取输入框，它可能已经变成另一个问题。如果要支持多轮对话，再为每个来回分配编号，把对应状态放入各自的消息旁。当前实现是单轮问答，下一次只会发送本次输入的文字。

</details>
