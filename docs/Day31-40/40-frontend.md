# 第 40 课　前端综合练习　筛选、加载与空状态

综合第 31 至 36 课的 HTML、CSS 和 JavaScript，完成一个能从 JSON 文件获取数据的筛选页面。完整对照版放在 `examples/web`，可以单独进入这个目录运行 `python -m http.server 8080 --bind 127.0.0.1`。

## 文件和执行次序

| 文件 | 内容 |
| --- | --- |
| index.html | 筛选控件、结果容器、重新读取和清除筛选按钮 |
| style.css | 页面宽度、卡片网格、按钮和焦点样式 |
| events.json | 三条活动记录 |
| app.js | 读取、筛选、绘制、错误恢复 |

打开 `http://127.0.0.1:8080/`。初始显示三条。选免费剩两条，再选室内剩一条。取消筛选时应恢复三条。进入开发者工具 Network，可以检查本地筛选并未重复下载文件。

## 用五张纸做一个低成本原型

拿纸画五张手机屏。每张上方都画同样的标题与筛选位置，中间只画当下必要的信息。先用手换纸模拟交互。让同伴在没有口头说明的情况下选一场免费室内课。你只负责根据操作换纸。

| 当前状态 | 告诉使用者什么 | 可以做什么 |
| --- | --- | --- |
| loading | 正在读取活动 | 等待，不重复发送 |
| failed | 暂时读不到活动 | 重试，保留条件 |
| empty | 本期还没有活动 | 稍后刷新 |
| filtered | 没有符合条件的活动 | 清除条件 |
| ready | 活动数量和卡片 | 继续挑选 |

这张表也定义了优先级。请求还没结束时，内存里的空数组没有资格说明本期没活动。

## 为什么不能只看屏幕上有几张卡片

**状态**是此刻足以决定界面怎么显示、用户能做什么的一组信息。**事件**是刚刚发生的事。事件让系统从一个状态进入另一个状态，这个变化叫**状态转换**。

试着沿一条路径换纸。第一次请求失败，界面从 loading 变到 failed。点“重试”让它回到 loading。第二次成功拿到三条，但没有一条符合条件，于是进入 filtered。清除筛选后转成 ready。最后这一步只重新计算了显示结果。

如果你只记住“展示数量为零”，loading、failed 和 filtered 就难以区分。当前请求进展、原始条数和筛选后的条数，才足够还原这些画面。

**在 failed 状态按“清除筛选”，为什么不一定有用？**

清除筛选只能改变本地条件。此时还没拿到可信的原始数据，应先提供重试。等数据成功返回，再判断要不要显示清除筛选按钮。

## 把判断集中到一处

先在浏览器控制台运行这段代码。也可写进 `web/app.js`。

```js
function stateOf(phase, total, visible) {
  if (phase === "loading" || phase === "failed") return phase
  if (total === 0) return "empty"
  return visible === 0 ? "filtered" : "ready"
}
console.assert(stateOf("failed", 0, 0) === "failed")
console.assert(stateOf("done", 0, 0) === "empty")
console.assert(stateOf("done", 3, 0) === "filtered")
console.assert(stateOf("done", 3, 1) === "ready")
```

如果没有红色断言失败，四组条件都符合预期。这个函数只根据输入给答案，不读网页，修改起来不容易破坏其他界面。试着交换第二行和第三行的顺序，观察是哪一个断言先失败。

沿用第 36 课的重试练习。加载中与失败已有专门文案。把 render 末尾写入 notice 的一行换成下面代码，以便区分两类空结果。

```js
const state = stateOf("done", rows.length, visible.length)
const tips = {
  empty: "本期还没有活动，稍后再来看看。",
  filtered: "没有符合条件的活动，试试清除筛选。",
  ready: "找到 " + visible.length + " 场"
}
notice.textContent = tips[state]
```

模拟只剩收费活动，选择仅免费，再用空数组模拟本期无活动。确认得到两句不同的提示。我们以后使用服务端筛选时，浏览器可能只收到筛完的结果，想保留这一区分就需要额外的总数。

## 练习

为 filtered 增加“清除筛选”按钮。要求在其他状态不出现，按键盘 Enter 可以触发，恢复后焦点落在能继续操作的位置。试着解释为什么要考虑焦点。

<details>
<summary>参考解答</summary>

在 bar 后面放 `<button type="button" id="reset" hidden>清除筛选</button>`。把定义和绑定放在调用 load 之前。

```js
const reset = document.querySelector("#reset")
reset.addEventListener("click", () => {
  budget.value = "999"
  inside.checked = false
  render()
  budget.focus()
})
```

render 设置提示后加 `reset.hidden = state !== "filtered"`，load 开头也加 `reset.hidden = true`。通过脚本设置 value 不会自动模拟人的 change 操作，所以主动调用 render。按钮隐藏后让焦点回到预算框，键盘用户就能知道下一步从哪里继续。

</details>
