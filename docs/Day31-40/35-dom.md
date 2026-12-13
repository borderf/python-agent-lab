# 第 35 课　DOM 操作与事件处理

DOM 是浏览器为网页提供的对象模型。页面里的元素可以被查询、创建、插入、更新和删除。用户的点击、键盘输入、控件变化都能产生事件。

## 常见接口

| 操作 | 示例 |
| --- | --- |
| 查第一个匹配项 | `document.querySelector("h1")`，不存在时返回 null |
| 查全部匹配项 | `document.querySelectorAll("article")` |
| 改文字 | `node.textContent = "更新"` |
| 创建和追加 | `document.createElement("li")`、`parent.append(child)` |
| 切换样式类 | `node.classList.toggle("active")` |
| 监听事件 | `node.addEventListener("click", handle)` |

打开第 31 课的 web/index.html，先在控制台执行 `document.querySelector("h1").textContent = "活动目录"`。刷新后标题恢复，因为刚才只修改了浏览器里的节点。

## 让脚本找到控件

在 `web/index.html` 的 head 里加一行 `<script defer src="app.js"></script>`。defer 使脚本等到文档解析完再执行。保留 id 为 events 的外层 div，删掉里面三块 article。新建 `web/app.js`。

```js
const budget = document.querySelector("#budget")
const inside = document.querySelector("#inside")
const list = document.querySelector("#events")
const notice = document.querySelector("#notice")
let rows = [
  { title: "河岸观鸟", price: 0, indoors: false },
  { title: "蓝晒工作坊", price: 39, indoors: true },
  { title: "室内速写", price: 0, indoors: true }
]
console.log(budget.value, typeof budget.value)
```

打开浏览器开发者工具的 Console。预期看到 `999 string`。出现 null 相关错误时，检查选择器里的井号、HTML 的 id 和脚本加载时机。const 限制重新赋值，仍能改元素的文字。rows 下一课要换成远端数据，因此用 let。

## 传进去一个函数和立刻调用它

第 14 课里，`ticket_cost(39, 2)` 立刻算出金额。JavaScript 也用括号调用函数。这里多了另一种用法，函数本身也可以像一个值那样交给别人，等对方决定何时调用。这样的函数叫**回调函数**。

| 写法 | 谁来调用 | 什么时候调用 |
| --- | --- | --- |
| `render()` | 你写的脚本 | 运行到这一行时 |
| `fares.filter(affordable)` | 数组的 filter 方法 | 本次筛选中逐个检查价格时 |
| `inside.addEventListener("change", render)` | 浏览器的事件系统 | 复选框发生 change 事件时 |

这里的 **render（渲染）** 是我们自己给函数取的名字。它根据当前的数据和选择，计算哪些卡片该出现，再把它们写进页面。

**回调一定要等一会儿才执行吗？**

不一定。filter 在返回新数组之前就运行了它的回调。事件监听器则会等相应事件发生。两种写法的共同点是把“做什么”交给调用者安排。

## 从筛选写到显示

继续追加下面代码，保存、刷新。

```js
function render() {
  const limit = Number(budget.value)
  const visible = rows.filter(row =>
    row.price <= limit && (!inside.checked || row.indoors)
  )
  list.replaceChildren()
  for (const row of visible) {
    const card = document.createElement("article")
    const title = document.createElement("h3")
    title.textContent = row.title
    const fee = document.createElement("p")
    fee.textContent = row.price === 0 ? "免费" : row.price + " 元"
    card.append(title, fee)
    list.append(card)
  }
  notice.textContent = visible.length ? "找到 " + visible.length + " 场" : "请放宽筛选"
}

budget.addEventListener("change", render)
inside.addEventListener("change", render)
render()
```

filter 对每项调用箭头函数。`&&` 表示同时满足，`||` 表示任一成立，`!` 取反。没勾选室内时，括号里的第一项为真，室外活动也能过。`===` 要求类型和值吻合，因此要用 Number 转换下拉框读出的文字。问号和冒号是二选一表达式，条件成立取问号后面的值，否则取另一边。

事件监听器接收一个稍后调用的函数。写成 `render()` 会现在就执行，得到的返回值无法替你响应下一次操作。最后单独调用一次负责首屏。先勾室内，再选免费，再恢复全部价格，数量应该是 2、1、2。

## 练习

暂时删掉 replaceChildren，操作两次，解释为何卡片越来越多。恢复后给每张卡加“选这场”按钮，点击后在提示区显示当前场次名称。试试把标题写成 `<b>速写</b>`。

<details>
<summary>参考解答</summary>

把下面四行放到循环里的 `list.append(card)` 之前。

```js
const button = document.createElement("button")
button.textContent = "选这场"
button.addEventListener("click", () => { notice.textContent = "已选 " + row.title })
card.append(button)
```

每轮都新建按钮，回调记住了该轮的 row。replaceChildren 会清掉容器里的旧节点，省略后只会追加。textContent 把尖括号原样显示，外部传来的标题应当作为文字呈现。

</details>
