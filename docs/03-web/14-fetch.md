# 14　等待网络结果，分清空数据和加载失败

把清单写在脚本里有个代价。编辑活动的人每次都要改程序。第 9 课的 JSON 文件已经能表达所有活动，今天就从它读取。

## 给练习页一个地址

在终端进入 `weekend-lab/web`，确认里面只有公开练习文件，不要在含有私人文件的上级目录启动。运行下面的命令。

```sh
python -m http.server 8080 --bind 127.0.0.1
```

终端停在服务中，保持它打开。浏览器输入 `http://127.0.0.1:8080/events.json`，应该能看到三条数据。再访问 `http://127.0.0.1:8080/`。127.0.0.1 指当前电脑，8080 是供这个程序接收连接的端口。用 Ctrl+C 可以结束服务。直接双击的 file 页面读取旁边文件时可能遇到浏览器限制，接下来的实验使用 http 地址。

## 分两次等

在 app.js 把原来整段 `let rows = [...]` 改成 `let rows = []`。保留两个 change 监听，把末尾单独的 `render()` 改成下方代码。

```js
async function load() {
  budget.disabled = inside.disabled = true
  notice.textContent = "正在读取活动…"
  try {
    const response = await fetch("./events.json")
    if (!response.ok) throw new Error("状态码 " + response.status)
    const data = await response.json()
    if (!Array.isArray(data)) throw new Error("需要数组")
    rows = data
    render()
  } catch (error) {
    console.error(error)
    rows = []
    list.replaceChildren()
    notice.textContent = "活动读取失败，请刷新再试。"
  } finally {
    budget.disabled = inside.disabled = false
  }
}
load()
```

fetch 立刻交回一个代表未来结果的对象，叫 Promise。async 函数里面可以用 await 暂停这次函数执行，浏览器仍然能处理别的事情。第一次等到响应可用，第二次读取响应体并解析 JSON。网络请求成功送达也可能收到 404，所以要主动检查 ok。

出错后会进入 catch，无论成功还是失败都会进入 finally。打开开发者工具 Network，按 Ctrl+R 刷新，选 events.json，看请求地址、状态和 Response。若看到 304，浏览器复用了之前的内容，调试时可以临时勾选禁用缓存。

## 做一次排障实验

| 修改一次，只改一处 | 观察 | 下一步 |
| --- | --- | --- |
| 脚本把文件名写成 event.json | 404 | 对照网址和实际名称 |
| 文件由三条改成 `[]` | 200，页面请你放宽筛选 | 请求成功，源数据没有记录 |
| 文件由三条改成 `[` | 200，控制台解析失败 | 检查响应正文 |
| 页面打开后停止服务，在控制台执行 `load()` | 无法建立连接 | 重新启动服务 |

每次恢复上一项再进行下一项。若只看页面上的一句“读取失败”，无法判断后三类问题。

## 练习

加载失败后切换筛选器，提示会变成“请放宽筛选”。怎样防止误导，并允许原地重试？

<details>
<summary>做完再看参考解法</summary>

在 HTML 提示区旁加 `<button type="button" id="retry">重新读取</button>`。在脚本调用 load 之前绑定 `document.querySelector("#retry").addEventListener("click", load)`。在 load 开头禁用 retry。把 finally 里恢复预算与室内控件的语句移到成功 render 之后，finally 只负责恢复 retry。这样加载失败时唯一可用的操作是重试。连续点击一次只会有一个在途请求。

</details>
