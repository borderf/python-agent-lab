# 第 36 课　Promise、异步函数与网络请求

异步操作发起之后，调用方可以先处理其他工作。Promise 表示一个最终可能成功或失败的结果。它从等待状态转为成功或失败后，结果便确定下来。

## then、catch 与 finally

```js
Promise.resolve(6)
  .then(x => x * 7)
  .then(value => console.log(value))
  .catch(error => console.error(error))
  .finally(() => console.log("结束"))
console.log("已安排")
```

输出顺序为“已安排”、42、“结束”。then 返回新的 Promise，前一个回调的返回值可交给下一个处理。把乘法改成 `.then(() => { throw new Error("无效") })`，后面的成功回调会跳过，错误进入 catch。async 函数让这类处理也能用 try 和 await 表达。

## 例题　读取 JSON

沿用第 35 课的网页，使用第 27 课的三条活动数据。

## 给练习页一个地址

在终端进入 `weekend-lab/web`，确认里面只有公开练习文件，不要在含有私人文件的上级目录启动。运行下面的命令。

```sh
python -m http.server 8080 --bind 127.0.0.1
```

终端停在服务中，保持它打开。浏览器输入 `http://127.0.0.1:8080/events.json`，应该能看到三条数据。再访问 `http://127.0.0.1:8080/`。127.0.0.1 指当前电脑，8080 是供这个程序接收连接的端口。用 Ctrl+C 可以结束服务。直接双击的 file 页面读取旁边文件时可能遇到浏览器限制，接下来的实验使用 http 地址。

## 两次 await 各等到了什么

想象你点开一份很长的活动清单。浏览器可能已经得知服务器找到了文件，但里面的活动还没全部读完。调用 `fetch` 时，JavaScript 先交给你一个 **Promise**，用它表示这项工作还在等待，之后会成功给出结果，或者失败并给出原因。

| 等待的表达式 | 成功后手里有什么 | 还不知道什么 |
| --- | --- | --- |
| `await fetch("./events.json")` | 一个响应对象，可以读状态码 | 正文能否按 JSON 解析 |
| `await response.json()` | 解析后的 JavaScript 值 | 这个值是否符合活动列表的要求 |

在浏览器控制台运行这段不依赖网络的小实验。先猜 A、B、C 的出现顺序。控制台可能另外显示 undefined，只看三条字母消息。

```js
async function demo() {
  console.log("A 开始等")
  const result = await Promise.resolve("B 结果到了")
  console.log(result)
}
demo()
console.log("C 继续做别的事")
```

顺序是 A、C、B。即使这里用 `Promise.resolve` 直接提供了结果，`await` 后面的语句也要等当前这一段同步代码执行完才继续。它暂停的是 demo 里余下的工作，外面那行 C 仍能先执行。

**服务器正常返回了 200，为什么仍可能走到 catch？**

正文如果只有一个左方括号，传输已经成功，但第二次等待会因 JSON 残缺而失败。正文如果是 `{}`，两次等待都成功，后面的数组检查仍会拒绝它。要分别判断请求结果、文本格式和数据结构。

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
<summary>参考解答</summary>

在 HTML 提示区旁加 `<button type="button" id="retry">重新读取</button>`。在脚本调用 load 之前绑定 `document.querySelector("#retry").addEventListener("click", load)`。在 load 开头禁用 retry。把 finally 里恢复预算与室内控件的语句移到成功 render 之后，finally 只负责恢复 retry。这样加载失败时唯一可用的操作是重试。连续点击一次只会有一个在途请求。

</details>
