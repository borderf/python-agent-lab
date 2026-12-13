# 15　在写更多代码前画出界面的状态

有人报告“没有活动”。可能今天真没有活动，也可能筛选条件太窄，还可能网络刚好断了。今天为三种情形做三条能走通的路，再把选择写成一个容易测试的函数。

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

沿用上课的重试练习。加载中与失败已有专门文案。把 render 末尾写入 notice 的一行换成下面代码，以便区分两类空结果。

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
<summary>做完再看参考解法</summary>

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
