# 第 95 课　界面布局、交互反馈与可访问性

页面排版的第一个问题是眼睛先看到什么。活动列表里，人需要先认出活动，再比较费用和时长，最后才决定是否报名。让字号、位置和间距体现这个顺序，就形成了视觉层级。

## 用对齐和距离表示关系

把同一张卡里的标题和说明左对齐，把多张卡的价格放在相同位置，比较时视线就不必来回找。组内间距比组间间距小，相关信息会自然聚在一起。窄屏容不下两列时允许文字换行，保持阅读顺序。

把下面的代码存成 `feedback.html`，用浏览器打开。先只用 Tab 和空格键操作，再放大页面观察长文字。

```html
<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>时长筛选原型</title>
<style>
  body { max-width: 32rem; margin: 2rem auto; padding: 0 1rem;
         font: 1rem/1.6 system-ui; color: #182636; }
  label { display: block; padding: .75rem 0; }
  input:focus-visible { outline: 3px solid #805000; outline-offset: 3px; }
  p { padding: 1rem; background: #ecf4fa; }
</style>
<h1>周末活动</h1>
<label><input type="checkbox" id="short"> 最长 60 分钟（不含往返）</label>
<p role="status" id="count">共 3 场活动</p>
<script>
  const box = document.querySelector("#short")
  const count = document.querySelector("#count")
  box.addEventListener("change", () => {
    count.textContent = box.checked ? "共 1 场活动，室内速写" : "共 3 场活动"
  })
</script>
</html>
```

点击文字也能切换复选框，因为标签包住了控件。浏览器已经为原生控件处理键盘操作。状态区域在变化前就存在，辅助技术可以获知文字更新。保持焦点在复选框上，方便继续调整。这里用固定结果测试交互，逻辑接入真实列表时再根据数组长度更新。

## 反馈与错误恢复

成功时说明结果。等待时说明正在处理什么。失败时保留刚才的输入，告诉人可以做什么。“红色代表失败”还需要文字说明，避免信息只能靠颜色传达。报名超时可以提示“暂时无法确认，请刷新报名状态”。这句话同时说明了已知事实和下一步操作。

检查时至少走一次键盘操作、窄屏、文字放大、长标题和网络失败。再用屏幕阅读器核对名称、选中状态和结果变化能否被听到。

## 练习

设计一个“清除时长限制”按钮。清除后怎样避免视觉状态已经重置，结果仍显示一场？

<details>
<summary>参考解答</summary>

将渲染提成一个函数，在 change 事件和清除操作后分别调用。直接给 checked 赋值不会自动触发 change。把下面的按钮放到原脚本之前，用下列函数和事件监听替换原监听部分。

```html
<button type="button" id="clear">清除时长限制</button>
```

```js
function render() {
  count.textContent = box.checked ? "共 1 场活动，室内速写" : "共 3 场活动"
}
box.addEventListener("change", render)
document.querySelector("#clear").addEventListener("click", () => {
  box.checked = false
  render()
})
```

</details>
