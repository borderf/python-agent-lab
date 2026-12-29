# 02.01

## 先看哪个值发生了变化
@guide
@2 4
`{ ...draft }` 会逐个取出原稿的属性值，放进新的外层对象。`===` 比较两个对象时检查它们是否为同一份。先在纸上画两个外框，再猜应该画几个标签数组。

在同一个文件里运行下面的例子。第一行输出比较两个对象的身份，第二行输出比较它们内部的标签列表。
```js
const draft = { title: "VPN", tags: ["申请"] }
const copy = { ...draft }
copy.title = "邮箱"
copy.tags.push("草稿")
console.log(draft.title, copy === draft)
console.log(draft.tags, copy.tags === draft.tags)
```
@more 3

## 复制外层以后，为什么还有一个 true
@case
@9 10
用 `{ ...draft, tags: [...draft.tags] }` 重新构造副本。重跑整个文件，原稿的标签应该只剩“申请”。把“换掉属性”和“修改属性所指对象”分开看。

## 从输入框读来的值，和你想保存的一样吗
输入框里的 `"0"`、空字符串和数字 0，都可能让一次宽松比较产生误判。先在控制台打印值和 `typeof`，再决定何时转换。
@5 6 7
@8 12
@depth

## 发给服务器的副本还保留什么
@11
对原稿做一次 JSON 往返，重新比较标签数组的身份。这个例子能工作，再给对象加一个值为 undefined 的字段，检查它能否原样回来。
@13

# 02.02

## 取出一个方法，和调用它有什么区别
`client.ask` 取到函数，`client.ask()` 当场调用它。先对照 Python 里取出的实例方法，猜猜 JavaScript 会不会也替你记住原来的对象。
```js
const client = { url: "/ask", ask() { return this.url } }
const ask = client.ask
console.log(client.ask())
console.log(ask === client.ask)
```
两次拿到的是同一个函数。把最后一行换成 `console.log(ask())`，在 .mjs 文件中观察报错。既然函数没换，调用时少了谁？
@1
@more 3 4

## 把一次调用拆成函数和接收者
@case
@6

## 注册回调时，到底固定了什么
@2
@5
@depth
对比 `client.ask.bind(client)` 和 `() => client.ask()`。注册后把 client.ask 换成一个新函数。前者仍持有原函数，后者等按钮被点时才读取属性。
@7
把两种回调各调用一次，记录是哪一个改用了新逻辑。需要固定旧行为还是读取新行为，决定你选哪种写法。
@9

# 02.03

## 画出计数器住在哪里
在纸上画甲、乙两个聊天框，假设它们在同一页、共用同一段脚本，把 `let n = 0` 写在两者外面。按甲、甲、乙的顺序执行 `++n`（先加一，再返回新值），最后一个读到 3。若把声明移进每次点击的函数，三次又全是 1。
@1 2

## 让状态活得比一次点击更久
@case
```js
function makeNext() {
  let n = 0
  return () => ++n
}
const a = makeNext()
const b = makeNext()
console.log(a(), a(), b())
```
输出为 1、2、1。调用 `makeNext()` 创建一份计数和一个函数，调用 `a()` 只让已有计数加一。把第二处 makeNext() 改成 a，观察乙是否又跟着甲走。
@7 8 9

## 同名变量出现时，到底读哪一份
@3 4
@5
@depth
@6

## 关掉窗口后，计数器何时才能离开
@10
假设页面已经移除，外层事件监听器仍通过闭包持有计数变量。画出从监听器到计数的引用路径。只有找到仍在持有它的人，才能决定在哪里取消监听。
@11

# 02.04

## 用两条相反的断言描述需求
两位用户可以共用查询步骤，所以希望 `a.ask === b.ask`。历史属于用户自己，所以又希望 `a.history !== b.history`。一张对象图能同时满足它们吗？
@1 2

## 让构造过程只分配每人独有的部分
先用上一课的工厂函数试想一下。如果每次创建客户端都在里面定义一个新函数，历史确实隔离了，函数身份却也不同。把函数放到两个对象都能查到的原型上，调用 `a.ask(...)` 时仍由点左边的 a 决定本次使用哪份历史。
@case
@3 7 9
```js
class Client {
  constructor() { this.history = [] }
  ask(q) { this.history.push(q) }
}
const a = new Client(), b = new Client()
a.ask("VPN")
console.log(a.ask === b.ask, a.history === b.history, b.history.length)
```
预期依次为 true、false、0。若把 history 放到原型上，两次查找会落到同一处。
@8

## 一次读取失败后，查找还会往哪里走
@5
@4
@depth
给 a 单独赋一个 ask 函数，再执行 `delete a.ask`。每次都打印 `Object.hasOwn(a, "ask")` 和 `a.ask === b.ask`。一旦能解释这两列，就能区分遮住原型属性和改动原型本身。
@10

# 03.01

## 从一次完全不用鼠标的提交开始
把下面几行保存为 UTF-8 编码的 `ask.html`，用浏览器打开。尖括号内是元素名和属性，`form` 包住一次提交所需的控件，`method="get"` 会把输入写进地址。用 Tab 找到输入框，输入 VPN 并回车。只使用练习文字，观察地址栏中新增了哪个参数。
```html
<form method="get">
  <label for="q">问题</label>
  <input id="q" name="question" required>
  <button type="submit">提问</button>
</form>
```
@case
@more 1 2 5 6

## 为什么看得见的值没有送出去
依次只删除 name、只删除 id，每次从原例重新开始。观察提交参数和点击标签能否聚焦。这两件事依靠不同的属性。
@4
@depth

## 提交后，如何让用户知道结果变了
@7
在表单下方预先放一个 `<p role="status"></p>`，给后续脚本更新“查询中”和“没有依据”。第一轮用键盘测焦点，第二轮再用读屏软件核对提示。焦点能到按钮只完成了前半段。
@9

# 03.02

## 先查一个输入框的宽度
在上一课的 HTML 顶部放入 `<style>form { width: 320px } input { box-sizing: content-box; width: 100%; padding: 0 16px; border: 1px solid }</style>`。前一条规则选中表单，后一条选中输入框。表单内容区宽 320 像素，输入框内容宽度为 100%，左右内边距各 16，边框各 1。先预测最外侧会停在 320 还是 354。
@4
@3 5
@depth
@more 1

## 一行能放下，为什么放到两栏又溢出了
在 640 像素的容器里放宽 160 的侧栏和 16 的间距。主栏理论上剩 464。把普通句子换成长编号，观察哪一项的最小尺寸挡住了收缩。
@7 8
@case

## 允许缩窄之后，文字该往哪里去
```css
.answer { display: grid; grid-template-columns: minmax(0, 1fr) 10rem; gap: 1rem; }
.answer > article { overflow-wrap: anywhere; }
@media (max-width: 32rem) { .answer { grid-template-columns: 1fr; } }
```
把样式写进 `<style>` 标签内，下面加 `<div class="answer"><article>这里放一串连续的长编号</article><aside>来源</aside></div>`。将正文换成 80 个连续的 A。先移除换行规则，再移除媒体查询，对照“内容越界”和“栏数不合适”两类问题。
@9
@6
@more 10

# 02.06

## 先把用户的话原样放回页面
页面里放一个 `<p id="answer"></p>`。在浏览器控制台运行下面两行。页面应该连尖括号一起显示，元素面板里也没有新增 b 节点。
```js
const output = document.querySelector("#answer")
output.textContent = "<b>VPN</b>"
```
@1 3

## 把点击和回车收进同一个入口
给表单下方再放一个空的 `<ul id="sources"></ul>` 保存来源。新问题提交时先清空旧来源，否则用户会把上一次的引用当成本次证据。
@case
把这一版另存为 `submit.html`，直接用浏览器打开。脚本要放在表单后面，执行时才能找到前面的元素。
```html
<meta charset="utf-8">
<form>
  <label for="q">问题</label><input id="q" required>
  <button type="submit">提问<span>↗</span></button>
</form>
<p id="answer"></p>
<ul id="sources"><li>旧引用 F2</li></ul>
<script>
  const form = document.querySelector("form")
  form.addEventListener("submit", event => {
    event.preventDefault()
    document.querySelector("#sources").replaceChildren()
    document.querySelector("#answer").textContent = form.querySelector("#q").value
  })
</script>
```
输入 `<b>VPN</b>` 并回车。旧引用应该消失，字母 b 和尖括号仍可见。刷新后改点箭头，检查结果是否相同。
@4

## 从图标点下去，谁收到了事件
@5
@depth
在上面脚本末尾加 `form.addEventListener("click", event => console.log(event.target, event.currentTarget))`。这次观察的是点击事件，提交事件的目标仍是表单。先点按钮文字，再点内部图标。若使用列表统一监听，要从目标向上找对应按钮，并确认它属于这份列表。
@10
@more 6

## 连续输入时，哪些动作值得推迟
@7
@more 8 9
联想查询可以等用户停顿后再发。明确按下回车则应立即提交，并清掉待触发的联想计时器。数一次实际请求，验证有没有重复发送。
@11

# 02.07

## 先测集合认为什么是同一个值
```js
const a = {id: "F2", rev: 1}
const b = {id: "F2", rev: 1}
console.log(new Set([a, a]).size, new Set([a, b]).size)
```
第一组两次拿到同一个引用，第二组却是两份独立对象。要按业务含义去重，必须先决定哪几个字段共同标识一段证据。
@6
@case
@1

## 同一份制度更新了，旧证据要不要消失
先用 `const byVersion = new Map([a, b].map(row => [JSON.stringify([row.id, row.rev]), row]))`，打印 `byVersion.size`。再把 b.rev 改成 2，从头运行。按 id 合并只剩一项；用 `JSON.stringify([row.id, row.rev])` 作键则留下两项。若同一修订里还有多个片段，继续加入片段编号。
@2 3
假设输入改成逐条产出，用 Map 边读边合并。即使没有保存完整输入，保留下来的独立键仍然占内存。

## 临时附加信息与正式统计能共用一种表吗
@5
@depth
给页面节点附上临时测量结果可以随节点寿命结束。要列出本月所有工单，必须能遍历记录。重新检查开头的选择，哪一份表需要永久稳定的业务键？
@4 10
@more 9

# 02.08

## 用最小导入重现故障
让 `format.mjs` 顶层执行 `document.querySelector("p")`，再导出一个只拼接字符串的函数。命令行执行 `node -e "import('./format.mjs')"`。调用者还没用函数，模块加载就已报错。
@3

## 拆开计算和展示
@case
把第一段保存为 `format.mjs`，替换掉刚才访问页面的代码。第二段单独保存为同一目录里的 `check.mjs`。网页入口仍可访问 DOM，命令行只加载格式化函数。
```js
export function format(id) {
  return "[" + id + "]"
}
```
```js
import { format } from "./format.mjs"
console.log(format("F2"))
```
运行 `node check.mjs` 应得到 `[F2]`。如果仍出现 document，顺着导入链检查被加载的下一个文件。
@9

## 不调用就不会产生影响吗
@4
@depth
给模块顶层加一句日志，观察两次导入同一模块时它出现几次。把“是否加载”“是否执行顶层代码”和“构建后是否保留”分开回答。
@2
@more 5 6 7 8
@10 11

# 02.09

## 让错误在自己的电脑上出现
下面把 `Quote` 当成一份字段约定。`unknown` 要求先检查再使用，`as Quote` 则让编译器接受你给出的判断。先读代码预测，按下方安装步骤准备好 TypeScript 后再运行。先猜编译器能检查到什么，再看运行时实际打印的对象。
```ts
type Quote = { status: "quote"; source: string }
const raw: unknown = JSON.parse('{"status":"quote","source":null}')
const claimed = raw as Quote
console.log(claimed.source)
```
输出依然是 null。把最后一行换成读取 `claimed.source.length`，假设才会暴露。接下来要把外部输入和已验证结果分开。
@2 3
@1 7 4

## 能否让非法组合根本写不出来
@5
@8
@depth
先列三个状态。引用要带来源和原文，缺少资料和系统不可用则需要不同提示。按 status 分支后，只有一个分支可以访问来源。
@more 9

## 收到字节以后，谁兑现这份约定
@case
@6
先补齐正文，使用 `{status:"quote", source:null, text:"申请入口"}`。保持 text 不变，只把 `source` 从 null 依次换成空串、空格和 F2。若漏掉 text，四次都失败，就判断不出是哪一项出了问题。若纯空格也应拒绝，字符串类型检查之后还要检查 trim 后的长度。用同一组输入核对下面的解析器。
@more 10 12
@14 15
