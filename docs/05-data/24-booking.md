# 24　一次报名要经历几次请求

如果点击成功后直接把页面的余位减一，有什么问题？你上次读到余位 2，另一人先报了一次，你再成功一次。浏览器显示 1，数据库却已经是 0。今天用 Network 检查我们如何处理这段时间差。

## 写入后重新读取

运行第 19 课项目。打开浏览器 Network，先点一次刷新清掉过期状态，再清空请求记录。点击一场有余位的活动。正常情况下先出现 PUT，再出现 GET。PUT 响应只描述你自己的报名结果，GET 返回现在的列表，里面的 mine 和 seats 才负责决定卡片怎么画。

打开 `weekend/static/app.js`。看完整的更新函数，先只读 try 中间几行，再把注意力移到两端。

```js
async function update(row = null) {
  if (busy) return
  busy = true
  const controls = [...document.querySelectorAll(".bar input, select, #refresh, article button")]
  controls.forEach(control => { control.disabled = true })
  notice.textContent = "正在更新…"
  let message = ""
  try {
    if (row) {
      try {
        await request("/api/bookings/" + encodeURIComponent(row.id), {
          method: row.mine ? "DELETE" : "PUT", headers: { "X-Weekend": "1" }
        })
        message = row.mine ? "已取消报名。" : "报名成功。"
      } catch (error) {
        message = "请核对报名状态。" + error.message + "。"
      }
    }
    rows = await request("/api/events?budget=" + $("#budget").value)
    render()
    notice.textContent = message + "余位已更新。"
  } catch {
    rows = []
    list.replaceChildren()
    notice.textContent = message + "无法读取活动，请稍后刷新。"
  } finally {
    busy = false
    controls.forEach(control => { control.disabled = false })
  }
}
```

无参数调用是刷新，传入一条活动则先改报名。mine 为真时需要取消，所以方法是 DELETE。busy 让当前页面暂时只执行一次更新，减少误触。控件禁用只是交互反馈，两个窗口仍可同时提交，上一课的事务仍有必要。

## 为什么有两层错误处理

最内层处理写入失败。包括名额冲突，也包括请求已到服务器但返回途中断线。这时文案是“请核对报名状态”，然后仍尝试刷新。如果刷新也失败，外层 catch 清掉过期的卡片，保留重试入口。finally 负责恢复操作。render 会生成新按钮，之前保存的控件列表里只有被替换掉的旧按钮，因此新按钮能保留自己的禁用状态。

试一次过期页面。打开两个独立会话，都看到蓝晒还有一席。在 A 报名，B 暂不刷新也点报名。B 应收到 409，随后更新成已满。回 A 取消，B 刷新又能报名。若两端都能取消，先看是否误用了共享 Cookie 的两个普通标签页。

## 练习

甲已报最后一席，乙未报名。写出两人看到的按钮文案和是否可点。再为页面增加“已报名”筛选，怎样避免取消后仍保留那张卡？

<details>
<summary>做完再看参考解法</summary>

甲 mine 为真，看到能点的“取消报名”。乙 mine 为假且 seats 为零，看到禁用的“已满”。优先处理 mine，才能避免把甲困在已满状态。

在 bar 加 `<label><input type="checkbox" id="mine"> 只看已报名</label>`。把 render 内的过滤表达式替换为下方代码，并在首次 update 前加入监听 `$("#mine").addEventListener("change", render)`。

```js
const visible = rows.filter(row =>
  (!$("#inside").checked || row.indoors) && (!$("#mine").checked || row.mine)
)
```

取消后重新拉取活动，再应用同一筛选，卡片就会消失。提醒用户价格筛选也会生效，否则“我的报名”可能显得不完整。

</details>
