# 13　从数据生成页面，响应每一次选择

手写三张卡做原型很快。等到筛选条件发生变化，要靠人手同步就麻烦了。这次让页面只保存一份原始数据，每次变化都从它重新算出结果。

## 先认识浏览器里的这门语言

在网页上点右键，选“检查”，再点 Console（控制台）。也可以按 F12 打开开发者工具。你可以在这里逐行自己敲命令，不要把陌生人让你运行的内容直接粘进来。每一行输完按回车。刷新页面后，本次临时定义的名字会清空。

```js
const fares = [0, 39, 0]
fares.length
fares[1]
let limit = 30
limit = limit + 10
fares[1] <= limit
```

长度是 3，第二项是 39，最后比较得到 true。控制台在声明名字时可能显示 undefined，表示这条语句没有给你一个需要显示的结果。Python 的列表在这里叫数组，len 换成 .length，True 和 False 用小写。字符串可以用单引号或双引号，数字直接写。重新输入同一条 const 声明有时会提示名字已经使用，刷新后重新开始即可。

再用同一份数据试一次函数。JavaScript 用花括号标出函数和分支范围，不依靠缩进决定哪几行属于循环。下面两个写法依次执行，它们的输出相同。

```js
function affordable(price) {
  return price <= 30
}
console.log(fares.filter(affordable))
console.log(fares.filter(price => price <= 30))
console.log(fares)
```

前两次打印 [0, 0]，最后仍是 [0, 39, 0]。箭头左边的 price 是每次传进来的数，右边的比较结果直接返回。把右边换成花括号包住的多行语句时，需要自己写 return。数组里也可以放对象，`{title: "蓝晒", price: 39}` 相当于一张记录，保存成变量 row 后可以通过 `row.title` 或 `row["title"]` 取到名称。

现在回到真正的页面。在控制台输入 `document.querySelector("h1").textContent` 读取标题，再输入 `document.querySelector("h1").textContent = "周日去哪儿"`。刷新，原来的标题又回来了。脚本操作的是浏览器当前的文档。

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
<summary>做完再看参考解法</summary>

把下面四行放到循环里的 `list.append(card)` 之前。

```js
const button = document.createElement("button")
button.textContent = "选这场"
button.addEventListener("click", () => { notice.textContent = "已选 " + row.title })
card.append(button)
```

每轮都新建按钮，回调记住了该轮的 row。replaceChildren 会清掉容器里的旧节点，省略后只会追加。textContent 把尖括号原样显示，外部传来的标题应当作为文字呈现。

</details>
