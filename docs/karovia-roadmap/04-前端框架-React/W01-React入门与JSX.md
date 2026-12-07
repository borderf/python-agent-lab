# W01 React 入门与 JSX

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W01-React%E5%85%A5%E9%97%A8%E4%B8%8EJSX.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：对应章节已合入原理详解、完整案例与进阶练习。

## 原理主线（先读这里）

本章 6 个原理深挖按 3 个阶段递进：先看 JSX 产出了什么，再看组件怎样被调用、数据怎样单向流动，最后处理列表身份与表单回流。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 元素 | JSX 编译后到底是什么？ | [JSX 的本质：编译成函数调用，元素只是对象](#原理深挖-1--jsx-的本质编译成函数调用元素只是对象) |
| 2 渲染与数据 | 组件何时执行，props 为什么只能下行？ | [函数组件的调用模型：渲染即调用，状态在函数之外](#原理深挖-2--函数组件的调用模型渲染即调用状态在函数之外) → [props 单向数据流：只读参数与回调上行](#原理深挖-3--props-单向数据流只读参数与回调上行) |
| 3 身份与输入 | 条件分支、列表 diff、受控输入各依赖什么？ | [条件渲染是表达式求值：&& 的返回值与 0 的去向](#原理深挖-4--条件渲染是表达式求值-的返回值与-0-的去向) → [key 与元素身份：diff 按 key 匹配，不按位置](#原理深挖-5--key-与元素身份diff-按-key-匹配不按位置) → [受控组件：value 是状态的投影，onChange 是回流通道](#原理深挖-6--受控组件value-是状态的投影onchange-是回流通道) |

深挖 2 的"渲染即调用"是后三块的前提：条件渲染只是这次调用里的 if/&&，key 是两次调用间的身份线索，受控组件是"状态 → 调用 → 回流"的闭环。深挖 1 的元素对象，正是深挖 5 diff 的比较单位。

---

## 0. 一句话理解 React

> React = "**用 JS 描述 UI**" 的库。

类比：以前写网页是「**手动操作 DOM**」——
拿到 div，改 textContent，再 appendChild 一个 button，再 addEventListener……像在工地搬砖。

React 是「**声明式 UI 模板引擎**」——
你只描述「**当数据是这样时，UI 应该长什么样**」，剩下的「**怎么把旧 UI 变成新 UI**」交给 React。

```js
// 命令式（旧）：你告诉浏览器一步一步怎么做
const div = document.createElement('div')
div.textContent = '点击次数: 0'
document.body.appendChild(div)

// 声明式（React）：你告诉 React UI 长什么样
function Counter() {
  const [n, setN] = useState(0)
  return <div onClick={() => setN(n + 1)}>点击次数: {n}</div>
}
```

记住这句：**UI = f(state)**。状态变了，UI 自动跟着变。

---

## 1. React 18 / 19 / Server Components 现状

到 2026 年，主流栈如下：

| 版本 | 关键特性 |
|---|---|
| React 18 (2022) | 并发渲染、Suspense、Automatic Batching |
| React 19 (2024) | `use()` Hook、Actions、Server Components 稳定、表单 hook |
| React Compiler (2024-2025) | 自动 memo，告别 useMemo/useCallback 滥用 |

**Server Components (RSC)**：组件可以"在服务端渲染、不发送 JS 到客户端"。本周不用，第 5 章讲 Next.js 时再深入。

**并发渲染**：React 可以"暂停"一个慢渲染去做更紧急的事，让界面不卡。靠 `useTransition` / `useDeferredValue` 触发。

本周只学**客户端 React + 函数组件 + Hook**——这是 90% 项目的基础。

---

## 2. 创建项目（Vite + React 19 + TS）

```bash
pnpm create vite my-app --template react-ts
cd my-app
pnpm install
pnpm dev
```

打开 `http://localhost:5173`，看到旋转 logo 就成功了。

> 没有 pnpm？`npm i -g pnpm` 装一下。或者用 `npm create vite@latest`。

### 2.1 项目结构详解

```
my-app/
├── index.html          # 入口 HTML，<div id="root"></div>
├── vite.config.ts      # Vite 配置
├── tsconfig.json       # TS 配置
├── package.json
├── public/             # 静态资源（不会被打包）
└── src/
    ├── main.tsx        # JS 入口，把 <App /> 挂到 #root
    ├── App.tsx         # 根组件
    ├── App.css
    ├── index.css       # 全局样式
    └── assets/         # 会被打包的资源
```

`main.tsx` 长这样：

```tsx
// src/main.tsx
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
```

类比：`index.html` 是「**舞台**」，`<div id="root">` 是「**演出区**」，`createRoot().render(<App/>)` 是「**把演员（组件树）放上舞台**」。

`StrictMode` 是「**严苛模式**」——开发时会**故意**让组件渲染两次帮你发现副作用 bug，生产环境不会。

---

## 3. JSX：HTML 长在 JS 里

```tsx
const el = <h1 className="title">Hello, {name}</h1>
```

这就是 JSX——它**不是 HTML**，是 JS 语法糖。Vite 会编译成：

```js
const el = React.createElement('h1', { className: 'title' }, 'Hello, ', name)
```

### 3.1 JSX 五条铁律

**① 花括号嵌入表达式**（不是语句）：

```tsx
const name = 'Tom'
<p>你好 {name}, 1+1={1 + 1}</p>          // ✅
<p>{ if (x) {...} }</p>                   // ❌ 不能写语句
<p>{ x > 0 ? '正' : '负' }</p>            // ✅ 三元是表达式
```

**② 单根元素**——一个组件 return 必须只有一个根：

```tsx
return <div><A/><B/></div>      // ✅
return <><A/><B/></>            // ✅ Fragment（不渲染额外标签）
return <A/><B/>                 // ❌ 编译报错
```

**③ class → className，for → htmlFor**（class 是 JS 关键字）。

**④ 自闭合标签必须斜杠**：`<img/>`、`<br/>`，不能 `<br>`。

**⑤ 属性驼峰**：`onclick → onClick`，`tabindex → tabIndex`。

---

<!-- course-supplement: 3. JSX：HTML 长在 JS 里 -->
### 原理深挖 1 · JSX 的本质：编译成函数调用，元素只是对象

**问题**：JS 里为什么能写"HTML"？`<h1 className="title">Hello, {name}</h1>` 里的 `{name}` 是什么时候变成 `'Tom'` 的？为什么花括号里不能写 `if`，属性要写 `className` 而不是 `class`？

**机制推导**：JSX 不是浏览器认识的语法，也不是模板字符串，而是一种**语法扩展**：构建工具在编译期把每个标签改写成一个函数调用。`<h1 className="title">Hello, {name}</h1>` 变成 `createElement('h1', { className: 'title' }, 'Hello, ', name)`——标签名是第一个参数，属性收集成一个对象作第二个参数，子内容依次作为后续参数。花括号里的 `{name}` 就是普通的 JS 实参位置：实参必须是**表达式**（能求出一个值的代码），`if` 是语句、没有值，所以放不进去；三元运算符有值，所以可以。

这个调用的返回值叫 **React 元素**（element）：一个普通 JS 对象，大致形如 `{ type, props, key }`。`type` 记录"是什么"——宿主标签是字符串 `'h1'`，自定义组件是函数引用本身；`props` 记录"带什么数据"，子内容也在 `props.children` 里。元素只是**对 UI 的一次轻量描述**，不是 DOM 节点：创建它不需要浏览器、不产生任何页面效果，真正把它变成 DOM 是后续渲染阶段的事。这也解释了单根规则：一次函数调用只能返回一个值，并列两个标签没有对应的调用形式；Fragment 则是一种特殊 `type` 的元素，渲染时不产生额外 DOM 标签。

至于 `className`：属性对象是 JS 对象，`class` 是 JS 保留字，且 React 的属性名对齐 DOM 的属性（property）API 而非 HTML 特性（attribute）拼写，所以是 `className`、`htmlFor`、`onClick`。

**对照实验**：手写一个 `createElement`，亲手摸一遍"编译产物"。这是机制模拟，React 实际行为以官方文档为准。

```javascript
// 机制模拟：手写 createElement，观察"JSX 编译产物"到底是什么
const assert = require('node:assert/strict')

function createElement(type, props, ...children) {
  return { type, props: { ...props, children: children.length === 1 ? children[0] : children } }
}

const name = 'Tom'
// <h1 className="title">Hello, {name}</h1> 的编译结果等价于：
const el = createElement('h1', { className: 'title' }, 'Hello, ', name)

assert.equal(typeof el, 'object')            // 元素是普通对象，不是 DOM 节点
assert.equal(el.type, 'h1')
assert.equal(el.props.className, 'title')
assert.deepEqual(el.props.children, ['Hello, ', 'Tom']) // {name} 在传参前已求值

function Hello() { return 'hi' }
const comp = createElement(Hello, null)
assert.equal(comp.type, Hello)               // 组件元素的 type 是函数引用本身

console.log('元素对象:', JSON.stringify(el))
console.log('组件元素的 type 是函数:', comp.type === Hello)
```

```text
元素对象: {"type":"h1","props":{"className":"title","children":["Hello, ","Tom"]}}
组件元素的 type 是函数: true
```

元素对象可以被 `JSON.stringify` 序列化、可以在 Node 里创建——它和 DOM 毫无关系；`{name}` 在传参那一刻就已求值成 `'Tom'`，元素里存的是结果而不是表达式。

**边界与常见误解**：现代编译器默认走 automatic runtime，生成 `jsx(...)` 调用而非 `React.createElement`，元素对象上还有 `$$typeof` 等内部字段——这些是实现细节，会随版本变化；稳定的承诺是"JSX 编译为创建元素对象的调用，元素是不可变的描述"。常见误区是把元素当 DOM 节点去 `appendChild`，或以为两次写出相同 JSX 会得到同一个对象——每次求值都新建一份描述，内容相同但引用不同。

**对应基础知识**：[TS08 · 2.1 组件是接收 props 返回 UI 的函数](#ts08--21-组件是接收-props-返回-ui-的函数)中组件返回的正是这种元素对象；props 如何构造与只读见原理深挖 3，组件函数何时被调用见原理深挖 2。

<!-- /course-supplement -->

## 4. 函数组件 vs 类组件

```tsx
// 类组件（旧，不学）
class Hello extends React.Component {
  render() { return <h1>Hi</h1> }
}

// 函数组件（现代，唯一推荐）
function Hello() {
  return <h1>Hi</h1>
}
```

理由：函数组件 + Hook 心智负担小，没有 `this` 烦恼，是 2026 年唯一标准。

---

<!-- course-supplement: 4. 函数组件 vs 类组件 -->

### 原理深挖 2 · 函数组件的调用模型：渲染即调用，状态在函数之外

**问题**：函数组件没有 `this`、没有实例，`useState` 的值存在哪里？为什么组件函数里定义的普通变量每次渲染都会"归零"，而 state 不会？

**机制推导**：把组件函数看成一个**描述生成器**：React 需要界面时调用 `Hello(props)`，拿到返回的元素树；状态更新后，React **再次调用同一个函数**拿新描述。函数本身不保存任何东西——每次调用都是全新的执行：局部变量重新创建、函数体从头跑到尾。这就是"渲染是状态的快照"的来源：这一次调用里读到的 props 和 state，是调用发生那一刻的固定值。

那 state 为什么能跨渲染保留？因为 React 把状态保管在**函数外部**：每个组件在树中的位置对应一份内部记录，Hook 的值存在那里。调用 `useState` 时，React 按当前渲染到第几个 Hook 去取对应记录，而不是靠函数实例。类组件把状态挂在 `this.state` 上，靠实例存续；函数组件没有实例，React 用"树中位置 + Hook 顺序"替代了实例的身份职责。这也解释了为什么 Hook 不能写在条件里——顺序错位就会取错记录。

由此推出**纯函数约定**：同样的 props 和 state 必须返回同样的描述，渲染中不要发请求、改全局变量。因为 React 可能多次调用你的函数（开发模式 StrictMode 故意双调用、并发渲染可能中断重来），任何渲染期副作用都会被放大成 bug。

**对照实验**：用纯 JS 模拟"外部保管 state + 每次重新调用"。这是机制模拟，React 实际行为以官方文档为准。

```javascript
// 机制模拟：渲染 = 调用函数；state 存在函数外部，局部变量每次重建
const assert = require('node:assert/strict')

const store = { count: 0 }                   // 模拟 React 在组件外部保管的 state
function Counter() {
  let local = 0                              // 局部变量：每次调用都重新创建
  local += 1
  return { text: `count=${store.count}, local=${local}` }
}

const first = Counter()                      // 第一次"渲染"
store.count += 1                             // 模拟 setState：改外部保管的值
const second = Counter()                     // 第二次"渲染"：再次调用同一函数

assert.equal(first.text, 'count=0, local=1')
assert.equal(second.text, 'count=1, local=1') // local 没有累积，count 保留了
assert.notEqual(first, second)               // 两次返回不同的元素对象

console.log('第一次渲染:', first.text)
console.log('第二次渲染:', second.text)
console.log('两次返回值是同一对象吗:', first === second)
```

```text
第一次渲染: count=0, local=1
第二次渲染: count=1, local=1
两次返回值是同一对象吗: false
```

`local` 两次都是 1，说明局部变量随调用重建；`count` 从 0 变 1，说明外部保管的值跨调用保留；两次返回不同对象，说明每次渲染产出新描述。

**边界与常见误解**：重渲染不等于重新挂载：只要组件在树中的位置不变，外部记录就在，state 保留；位置变了（条件分支切换、把组件定义在另一个组件内部导致每次都是新函数）才会销毁重建、state 丢失。常见误区是把函数组件当成"只跑一次的脚本"，在里面写 `let count = 0; count++` 指望它累积——它每次渲染都从头执行。Hook 按顺序索引是当前的实现机制，"状态与树中位置绑定"才是稳定承诺。

**对应基础知识**：[TS08 · 3.1 渲染是状态的快照](#ts08--31-渲染是状态的快照) · [TS08 · 3.2 重渲染不等于重新挂载](#ts08--32-重渲染不等于重新挂载)；返回值是什么样的对象见原理深挖 1，props 参数从哪来见原理深挖 3。

### 深入精讲：React 组件、状态与数据流

<!-- lesson-begin: typescript-book-08 -->

#### TS08 · 1. 学习目标与前置知识

能把界面拆成组件，用 props 传数据、用 state 表达变化，用判别联合表示加载/流式/完成/失败，用 `useEffect` 同步外部资源并在卸载时清理，并用 `useRef/useMemo/useCallback/useId` 稳定引用与关联表单。搜索页面先读第 1–5、7 章，掌握函数、对象与模块。流式状态在学第 6、10 章时再接。DOM/React 基础不熟先读[附录D](../02-JavaScript-从零到源码/TS-附录D-JavaScript与浏览器基础.md)。

**本章从这里开始：** 搜索框、结果列表和错误提示放在一起时，先问：搜索词存在哪里，点击后谁发请求，结果变化时谁更新界面？父组件通过props把数据交给子组件，组件用state记住会变化的数据；请求、订阅等与外部系统的交互则需要另行安排。我们沿这条数据变化过程理解React。

#### TS08 · 2. 基础知识讲解

##### TS08 · 2.1 组件是接收 props 返回 UI 的函数

```tsx
type CitationProps = {
  sourceId: string;
  quote: string;
  onOpen: (sourceId: string) => void;
};

export function CitationCard({ sourceId, quote, onOpen }: CitationProps) {
  return (
    <li>
      <button type="button" onClick={() => onOpen(sourceId)}>
        打开来源 {sourceId}
      </button>
      <blockquote>{quote}</blockquote>
    </li>
  );
}
```

组件是纯函数：相同 props 渲染相同 UI（忽略外部状态）。不要在渲染中发请求、改全局变量或写 `localStorage`；这些是副作用，放到事件处理器或 `useEffect`。

`children` 是特殊的 props：

```tsx
import type { ReactNode } from "react";

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section aria-labelledby="panel-title">
      <h2 id="panel-title">{title}</h2>
      {children}
    </section>
  );
}
```

`React.ReactNode` 表示可渲染内容；需要 `import type { ReactNode } from "react"` 时用类型导入。不要把 `children` 当成字符串，它可能是元素、数组或 `null`。

##### TS08 · 2.2 state 是组件自己的可变数据

```tsx
import { useState } from "react";

type SearchFormProps = {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
};

export function SearchForm({ value, onChange, onSubmit }: SearchFormProps) {
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (value.trim()) onSubmit();
      }}
    >
      <label>
        问题
        <input value={value} onChange={(event) => onChange(event.target.value)} />
      </label>
      <button type="submit" disabled={!value.trim()}>搜索</button>
    </form>
  );
}
```

`useState` 返回当前值和更新函数。更新是**替换**，不是合并：

```tsx
const [filters, setFilters] = useState({ status: "all", user: "" });
setFilters((current) => ({ ...current, status: "paid" })); // 基于最新快照并复制其余字段
```

不要直接 `filters.status = "paid"`；React 看不到可变对象的内部变化，也不会重新渲染。数组同理：用 `map/filter/concat` 生成新数组。

##### TS08 · 2.3 状态放在最近的共同祖先

查询草稿、业务日期和已提交条件属于页面；表单负责提交，列表负责展示。输入尚未提交时不发请求，提交后才把快照交给查询逻辑。重复提交同一条件应能明确刷新，而不依赖React恰好触发effect。

本章第4部分的SearchPage使用同一份输入、提交与结果状态。能由现有值计算出来的条件不另存一份，例如是否允许提交；来源打开通过回调交给已授权的来源入口，不在卡片里猜一个路由。

是否显示引用按钮可以从 `items.length` 和当前状态推导。若再用 effect 复制一份 `hasEvidence`，切换查询时两份状态可能短暂不一致。直接在渲染时推导可见性，独立保存用户选中的来源和版本，再用新结果核对这项选择是否有效。[React 派生状态](https://react.dev/learn/you-might-not-need-an-effect)

##### TS08 · 2.4 状态转换还要检查请求归属

只检查loading无法区分A、B两个正在先后执行的请求。开始B后，A的成功回调仍可能抵达。下面的LatestQuery用运行对象标识归属；即使加载器忽略取消，旧完成也不能提交到新状态。previous只在同一key下保留。

<<< ../../../typescript-examples/src/query.ts

##### TS08 · 2.5 effect安排启动与退出，结果由运行归属保护

在React中，effect启动当前请求，cleanup使旧运行失效并通知取消。身份、查询或日期变化后，界面先按key隐藏旧结果，不等effect运行才清空。退出不发布卸载后的状态。

读这段源码前先认识四个 Hook：

- `useRef(initial)` 返回跨渲染保持同一引用的可变容器 `{ current }`。改 `current` 不触发渲染；源码用 `loadRef.current = load` 让 effect 不因加载器函数引用变化而重跑，但每次调用都拿最新加载器。
- `useMemo(factory, deps)` 缓存计算结果，依赖不变时返回同一对象。源码用它保持 `LatestQuery` 控制器稳定，避免每次渲染重建运行归属。
- `useCallback(fn, deps)` 缓存函数引用，适合把稳定回调传给子组件或 effect。它不缓存执行结果，也不让函数自动变成“只执行一次”。
- `useId()` 生成组件实例内稳定的唯一 id，用于 `label/htmlFor` 等关联，避免多个搜索表单 id 冲突。

```tsx
const loadRef = useRef(load);
loadRef.current = load;
const controller = useMemo(() => new LatestQuery<string>(setState), []);
const retry = useCallback(() => setAttempt(n => n + 1), []);
const id = useId();
```

边界：`useRef` 适合保存“最新值/外部对象”，不是用来触发界面更新；`useMemo/useCallback` 是引用稳定与性能工具，不是服务端数据缓存，也不能替代请求归属检查。

<<< ../../../typescript-examples/src/hooks.ts#query-hook

片段的导入位于[hooks.ts](../../../typescript-examples/src/hooks.ts)文件顶部。身份参数描述缓存范围，不代替服务端授权；退出传null，授权或索引版本变化须得到新key。

##### TS08 · 2.6 列表、条件与可访问性

同一来源可能命中多段文字，key不能仅用sourceId:version。样例以来源、版本和引文组成稳定键，保留不同引文。每项只生成一层li，不在li内部再嵌套li。

输入使用label，来源动作用button，结果列表标记“搜索结果”，加载和错误分别使用status/alert。它们也是后续浏览器验收的可访问名称，测试与实际界面应一致。

##### TS08 · 2.7 替换更新与函数式更新对照

`setValue(next)` 使用你这次渲染看到的快照；`setValue(current => next)` 使用 React 即将写入的最新快照。需要基于旧值计算时，用后者。

```tsx
import { useState } from "react";

export function Counter() {
  const [count, setCount] = useState(0);
  return (
    <button type="button" onClick={() => {
      setCount(count + 1);
      setCount(count + 1);
    }}>
      当前计数：{count}
    </button>
  );
}
```

上面代码在**一次点击**里连续执行两次替换更新，预期只显示 `0 → 1`：同一个事件里的两次 `count + 1` 都读取点击前的 `0`，第二次写入的值仍是 `1`。**连续点击两次**才显示 `0 → 1 → 2`，不是 `0 → 2 → 4`。如果只想点击一次就让计数增加2，应写一次 `setCount(count + 2)`；若需要把多次基于旧值的增量累积起来，改成两次 `setCount(current => current + 1)`，一次点击会得到 `2`。

| 更新对象 | 正确形式 | 常见错误 |
| --- | --- | --- |
| 数字计数 | `setCount(current => current + 1)` | 在事件里写 `count += 1` |
| 筛选对象 | `setFilters(current => ({ ...current, status: "paid" }))` | `setFilters({ status: "paid" })` 丢掉 `user` |
| 列表 | `setItems(current => [...current, item])` | `items.push(item)` 后直接更新同一个引用 |
| 可由 props 计算 | 渲染时直接计算 | 用 effect 把派生值再复制进 state |

编译过程：`.tsx` 需要 `jsx: "react-jsx"` 和 React 类型依赖；`pnpm exec tsc --noEmit` 只检查。运行显示依赖 React 渲染，不是普通 Node 脚本输出。常见错误是把函数式更新用于“设置固定值”也无妨，但却在更新函数里修改 `current` 后原样返回，React 会因引用未变跳过渲染。

##### TS08 · 2.8 effect 的启动、重跑与清理对照

```tsx
useEffect(() => {
  const controller = new AbortController();
  void load(query, controller.signal);
  return () => controller.abort();
}, [query, load]);
```

| 情况 | 预期行为 | 必须核对 |
| --- | --- | --- |
| 首次挂载 | setup 启动一次读取 | 返回值是清理函数还是意外 Promise |
| `query` 从 A 变为 B | 先清理 A，再为 B setup | A 的迟到结果被运行归属丢弃 |
| `load` 每次渲染都是新函数 | effect 可能反复重跑 | 调用方用 `useCallback` 稳定引用，或用 ref 保存最新函数 |
| 组件卸载 | 只执行 cleanup，不再 setup | 定时器、监听器、请求都释放 |

不要把 `async` 直接作为 effect 回调：`useEffect(() => async () => {...})` 返回的是 Promise，React 不会把它当 cleanup。应像上面一样在同步函数内启动异步任务，再返回同步清理函数。`[]` 不是“永远不更新”的保证，而是声明 effect 不依赖任何响应式值；若函数体读取了 props/state，就会形成闭包旧值。

#### TS08 · 3. 原理讲解与推导

##### TS08 · 3.1 渲染是状态的快照

一次渲染看到的是当时 state/props 的固定值。事件处理器里的 `state` 也是那次渲染的快照；连续 `setCount(count + 1)` 可能只加一次。需要基于前值更新时用函数式：

```tsx
setCount((current) => current + 1);
```

不要在事件里读一个“稍后会被更新”的变量；React 不保证你在下一次渲染前看到新值。

##### TS08 · 3.2 重渲染不等于重新挂载

state 在组件保持同一位置时保留；条件切换导致组件卸载，state 丢失。把组件定义在另一个组件内部，每次父组件渲染都会创建新组件类型，导致子树重新挂载——这是常见的“输入框失焦/状态丢失”原因。

##### TS08 · 3.3 effect 的双重执行

开发模式下 Strict Mode 可能故意执行 effect 两次，用来暴露缺少清理的副作用。请求要可中止、订阅要退订、定时器要清除；不要用“只跑一次”的标记掩盖问题。

##### TS08 · 3.4 服务端状态与客户端状态

搜索结果、用户资料属于**服务端状态**，有缓存、失效、重新验证；输入框、展开面板属于**客户端状态**。第 9 章会用查询库处理服务端状态；本章先用 `useEffect` 理解基本数据流，不引入额外依赖。

##### TS08 · 为何连点两次与同一事件里更新两次不同

在同一个事件处理函数里执行两次 setCount(count + 1)，两次读取的是该次渲染捕获的同一数值。写成两次 setCount(c => c + 1) 时，更新函数依次接收前一次更新的结果。渲染快照解释了旧值从哪来，更新队列解释了最终值如何得到。[React 状态更新队列](https://react.dev/learn/queueing-a-series-of-state-updates)

#### TS08 · 4. 示例与逐步走查

以下是已纳入类型检查的组件。load传入已适配的SearchHit[]，来源打开由调用方对接已授权入口；它不是一份绕过后端的检索实现。

<<< ../../../typescript-examples/src/search-page.tsx

沿一次提交检查：草稿与业务日期→提交快照→包含主体/租户/授权版本的key→受限请求→只接受当前结果→空、加载、错误或成功。更换身份时，即使旧请求晚到也不能重新显示。

实际React Hook回归在tests/react.test.mjs，使用React DOM与jsdom并开启StrictMode，覆盖旧请求晚到、换租户与退出。jsdom不证明窄屏布局或真实读屏体验，浏览器验收继续在第16章完成。

`SearchPage` 的可观察行为可以逐项验收，不需要猜测组件内部实现：

| 操作/夹具 | 预期界面 |
| --- | --- |
| 首次进入且未提交 | 显示表单，不显示搜索结果 |
| 提交后加载器 pending | 出现 `role="status"` 的“搜索中…” |
| 加载器返回 `[]` | 显示“没有找到相关条款。” |
| 加载器返回两个命中 | `aria-label="搜索结果"` 的列表中有两个 `li` |
| 加载器 `throw new Error("服务不可用")` | `role="alert"` 显示消息，并提供重试按钮 |
| 加载中切换租户 | 立即隐藏旧租户结果；旧回调完成也不能恢复 |
| `identity` 变为 `null` | 显示“请先建立会话。”，数据状态回到 idle |

这些文字来自 `search-page.tsx`。当前 `react.test.mjs` 主要断言 hook 状态与身份隔离；DOM 文案、role 和可访问名称在第16章浏览器验收中核对。修改组件时应同步更新对应 hook 测试或浏览器断言。按钮的 `onClick` 只调用传入的 `onOpenSource(hit)`，不在组件内猜测来源 URL；测试可注入 spy 来核对收到的完整 `SearchHit`。不要把只检查 DOM 节点数量的测试当成授权验证，身份隔离仍要结合服务端权限。

#### TS08 · 5. 练习

##### TS08 · 练习一：跟写

`SearchForm` 已经是受控组件。给它增加“清空”按钮：调用 `onChange("")`，并让父组件重置已提交条件与搜索结果；确认清空后没有残留旧数据。

##### TS08 · 练习二：改造

阅读 `stream-state.ts` 的 `AnswerState`：它已有 `streaming` 分支并携带 `text` 和 `citations`。给它设计一个 `tools` 待复核分支（携带工具调用与状态），说明为什么不能只加一个 `isStreaming` 布尔值；再写出 reducer 需要新增的动作。

##### TS08 · 练习三：独立

实现 `useSearch` 自定义 hook：输入 `query`/`apiBaseUrl`，返回 `state` 和 `retry`。要求请求可中止、错误可重试、快速输入不产生竞态；为它写一个不依赖浏览器的 reducer 测试。

#### TS08 · 6. 验收与自测

**行为验收：** 快速修改查询不会显示旧结果；卸载后请求中止；空/加载/错误/成功四态互斥；列表 key 稳定；表单有 label，错误可被读屏识别。

**原理验收：** 能解释 state 快照、批处理、`useEffect` 清理、重渲染与重新挂载的差异；能说出一个“把服务端状态塞进客户端 state”的坏处。

##### TS08 · 6.1 先预测，再查看解释

在 `useEffect` 中发请求但不返回清理函数，快速把查询从 A 改成 B，可能出现什么？

<details>
<summary>完成预测后查看解释</summary>

A可能在B之后返回。取消控制资源等待，运行归属控制谁可以更新状态；两者一起使用。只忽略AbortError或只检查loading，都没有区分A和B。

</details>

#### TS08 · 7. 面试问答与参考回答

**问：props 和 state 的区别？**

props 由父组件传入，组件只读；state 由组件自己拥有，通过更新函数触发重渲染。能由 props 计算的值不要再存 state，避免两份数据不同步。

**问：为什么不能直接修改 state 对象？**

React 用引用比较判断是否变化；原地修改不会产生新引用，可能不重渲染，也会破坏历史快照。用展开、`map`、`filter` 创建新对象/数组。

**问：`useEffect` 的依赖数组怎么写？**

包含 effect 读取的所有响应式值；漏依赖会读旧值，多写不必要依赖会频繁重跑。清理函数负责取消请求、退订和清定时器；Strict Mode 双执行是检查清理的机会。

#### TS08 · 8. 本章小结与参考

##### TS08 · 8.1 一页知识地图

**本章主问题：** 一次搜索提交后，这一帧看到的是哪份 state，晚到的旧请求结果还能不能写回界面？

**一条主线：**

```text
props/state → 渲染快照 → 事件更新（替换而非原地改）→ effect 启停与 cleanup → 运行归属检查 → 新界面
```

**三个关键词：** 快照、归属、清理。渲染是状态的快照，运行归属决定哪个请求能提交结果，cleanup 让旧运行失效并取消请求。

**最容易错：**

- 直接改 `filters.status`，或用数组下标当 key，React 看不到变化、列表状态错位。
- 在渲染里发请求、写 `localStorage`：组件应是 props 到 UI 的纯函数，副作用放事件处理器或 effect。
- 只检查 `loading` 就相信结果，A 的迟到回调覆盖 B；只 cancel 不做归属检查同样不行。
- 漏 effect 依赖或没有 cleanup，Strict Mode 双执行时才暴露重复请求和定时器泄漏。

**与前后章：** 上一章的包边界让组件和 hooks 能按模块导入；下一章需要把请求、缓存、失效和错误隔离从组件里抽成查询 hook。

**学完应能：**

- 把搜索页拆成表单、结果列表和引用卡片，用判别联合或 reducer 表达空、加载、错误、成功四态，状态放在最近共同祖先、能算出的值不另存；
- 用 `LatestQuery` 的运行标识加 `AbortController`，让旧请求无法覆盖新身份；
- 解释 state 快照、重渲染和重新挂载的差别，并复现一次输入框失焦；
- 给列表用来源、版本、引文组成的稳定 key，让错误能被读屏识别。

##### TS08 · 8.2 参考与后续学习

参考：[React: Describing the UI](https://react.dev/learn/describing-the-ui)、[Managing State](https://react.dev/learn/managing-state)、[Synchronizing with Effects](https://react.dev/learn/synchronizing-with-effects)。

<!-- lesson-end -->

<!-- /course-supplement -->

## 5. Props：组件的参数

```tsx
// src/components/Greet.tsx
interface GreetProps {
  name: string
  age?: number          // ? = 可选
}

export function Greet({ name, age = 18 }: GreetProps) {
  return <p>{name} 今年 {age} 岁</p>
}
```

使用：

```tsx
import { Greet } from './components/Greet'

<Greet name="小明" />
<Greet name="小红" age={20} />
```

类比：组件是「**函数**」，props 是「**参数**」，UI 是「**返回值**」。

### 5.1 Children prop

```tsx
interface CardProps {
  title: string
  children: React.ReactNode
}

export function Card({ title, children }: CardProps) {
  return (
    <div className="card">
      <h3>{title}</h3>
      <div>{children}</div>
    </div>
  )
}

// 使用
<Card title="提示">
  <p>这里是任意内容</p>
  <button>关闭</button>
</Card>
```

`children` 是写在 `<Card>...</Card>` 中间的所有东西。

### 🔧 动手 1：写一个 `<Avatar src size name>` 组件

要求：size 默认 48，缺省 src 时显示 name 首字母。

<details><summary>答案</summary>

```tsx
// src/components/Avatar.tsx
interface Props { src?: string; size?: number; name: string }

export function Avatar({ src, size = 48, name }: Props) {
  const style = { width: size, height: size, borderRadius: '50%' }
  return src
    ? <img src={src} style={style} alt={name} />
    : <div style={{ ...style, background: '#888', color: '#fff',
        display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        {name[0].toUpperCase()}
      </div>
}
```
</details>

---

<!-- course-supplement: 5. Props：组件的参数 -->
### 原理深挖 3 · props 单向数据流：只读参数与回调上行

**问题**：子组件为什么不能直接改父组件传来的 props？想"修改"数据时，为什么要把一个函数传下去？`children` 又是怎么混进 props 的？

**机制推导**：props 的本质是**函数调用的实参对象**。父组件写 `<Greet name="小明" />`，编译后属性被收集成 `{ name: '小明' }`，React 调用 `Greet` 时把它传进去；写在标签中间的内容则成为 `props.children`——所以 children 不是什么特殊通道，只是一个约定俗成的参数名。数据的所有权在父组件：父组件从自己的 state 或上层 props 里取值构造这个对象，子组件拿到的是一份**只读快照**。

为什么必须只读？设想子组件直接改 `props.name`：父组件的 state 毫不知情，下一次父组件渲染又会用旧 state 构造新 props 覆盖回来——修改凭空消失，而且没有任何报错线索。为了让数据变化可追踪，React 规定**唯一合法的修改路径**：父组件把更新函数（回调）作为 props 传下去，子组件在事件里调用它，父组件在自己的 state 上完成更新，再渲染出携带新值的新 props。数据向下流，变更意图通过回调向上流，每一处界面值都能沿这条链找到唯一源头。React 在开发模式会冻结 props 对象，让"顺手改一下"当场抛错，把约定变成可发现的失败。

**对照实验**：模拟 props 的构造、冻结与"回调上行—新 props 下行"的完整回路。这是机制模拟，React 实际行为以官方文档为准。

```javascript
// 机制模拟：props 是父组件构造的参数对象，冻结后子组件无法修改
'use strict'
const assert = require('node:assert/strict')

function createElement(type, props, ...children) {
  return { type, props: Object.freeze({ ...props, children }) } // 模拟开发模式的冻结
}
function Child(props) {
  try {
    props.name = '小红'                      // 子组件试图改 props
  } catch (e) {
    return `修改被拒绝: ${e.constructor.name}`
  }
  return props.name
}

const el = createElement(Child, { name: '小明' })
console.log(Child(el.props))

// 正确的"修改"路径：回调上行 → 父组件换一份新数据 → 新 props 下行
let parentState = { name: '小明' }
const onChange = (next) => { parentState = { name: next } } // 父组件持有更新权
onChange('小红')
const el2 = createElement(Child, { name: parentState.name })
assert.equal(el2.props.name, '小红')
assert.equal(el.props.name, '小明')          // 旧 props 快照不受影响
console.log('新一轮 props:', el2.props.name)
```

```text
修改被拒绝: TypeError
新一轮 props: 小红
```

冻结让子组件的修改直接抛 TypeError；走回调路径后，新元素拿到新值，旧 props 快照保持原样——这正是"替换而非修改"的更新观。

**边界与常见误解**：开发模式的冻结是**浅冻结**且只在开发环境生效，属于辅助检查而非语言级保证；props 里引用的对象内部仍可能被改，只是这样做违反约定、后果自负。另一个常见误区是把 props 复制进 state 再编辑（`useState(props.value)`），之后父组件更新时子组件的副本不会跟着变，形成两份不同步的数据；能由 props 算出的值应在渲染时直接推导。

**对应基础知识**：[TS08 · 2.1 组件是接收 props 返回 UI 的函数](#ts08--21-组件是接收-props-返回-ui-的函数)（含 children 示例） · [TS08 · 2.3 状态放在最近的共同祖先](#ts08--23-状态放在最近的共同祖先)；props 对象的构造过程见原理深挖 1，"替换更新"的快照机制见原理深挖 2。

<!-- /course-supplement -->

## 6. 条件渲染

```tsx
// 三元
{isLogin ? <Dashboard/> : <Login/>}

// && 短路
{hasError && <p style={{color:'red'}}>出错了</p>}

// 提前 return（推荐复杂场景）
function User({ user }: { user: User | null }) {
  if (!user) return <p>请登录</p>
  return <Profile user={user} />
}
```

⚠️ **&& 坑**：`{count && <Foo/>}` 当 count 是 0，会渲染出"0"！改成 `{count > 0 && <Foo/>}`。

---

<!-- course-supplement: 6. 条件渲染 -->
### 原理深挖 4 · 条件渲染是表达式求值：&& 的返回值与 0 的去向

**问题**：`{count && <Foo/>}` 在 count 为 0 时为什么会把"0"显示到页面上？React 不是应该"条件不成立就不渲染"吗？

**机制推导**：分两步看。第一步是 **JS 求值**：花括号里是普通表达式，`&&` 的语义不是"返回布尔值"，而是**左操作数为假值时返回左操作数本身**，否则返回右操作数。`0 && <Foo/>` 的结果是数字 `0`，`false && <Foo/>` 的结果才是 `false`。这一步与 React 无关，是语言规则。

第二步是 **React 对子值的渲染规则**：拿到 children 里的每个值后，字符串和数字渲染成文本，元素递归渲染，而 `null`、`undefined`、布尔值被**跳过**（不产生任何输出）。注意这份跳过名单里没有 `0`、`NaN` 和空字符串——它们是合法的数字/字符串子节点。于是 `0` 作为数字被渲染成文本"0"。两个机制叠加，就解释了那个经典坑：不是 React 判断错了条件，而是 `&&` 根本就没产出布尔值。

修复思路因此很明确：让表达式**保证产出布尔值或元素**。`count > 0 && <Foo/>` 的左侧是比较运算，结果必为布尔；`!!count`、`Boolean(count)` 同理；三元 `count ? <Foo/> : null` 则显式给出两个分支的值。`if` 写不进花括号也是同一条规则的推论：它是语句、没有值，只能放在组件函数体里配合提前 return 使用。提前 return 还有额外好处：`if (!user) return <p>请登录</p>` 之后的代码可以安全地假定 user 非空，TypeScript 的类型收窄也随之生效，比在 JSX 里层层嵌套三元更清晰。

**对照实验**：先按 JS 语义求值，再模拟 React 的子值处理规则。这是机制模拟，React 实际行为以官方文档为准。

```javascript
// 机制模拟：先按 JS 语义求值，再按 React 的子节点规则决定渲染什么
const assert = require('node:assert/strict')

function renderChild(value) {                // 模拟 React 对单个子值的处理规则
  if (value === null || value === undefined || typeof value === 'boolean') return '(跳过)'
  if (typeof value === 'string' || typeof value === 'number') return String(value)
  return '(元素)'
}

const count = 0
assert.equal(count && 'x', 0)                // && 返回左操作数本身，不是布尔值
console.log('count && <Foo/> 的值:', renderChild(count && 'x'))
console.log('false && <Foo/> 的值:', renderChild(false && 'x'))
console.log('count > 0 && <Foo/> 的值:', renderChild(count > 0 && 'x'))
console.log('NaN 的值:', renderChild(NaN))
console.log('null 的值:', renderChild(null))
assert.equal(renderChild(0), '0')
assert.equal(renderChild(false), '(跳过)')
```

```text
count && <Foo/> 的值: 0
false && <Foo/> 的值: (跳过)
count > 0 && <Foo/> 的值: (跳过)
NaN 的值: NaN
null 的值: (跳过)
```

`0 && 'x'` 的值是 0，被当数字渲染；换成 `count > 0` 后左侧是 false，落进跳过名单；`NaN` 同样会显示出来。

**边界与常见误解**：跳过 `null/undefined/布尔值` 是 React 的文档化承诺，可放心依赖；但"假值都不渲染"是错误概括——`0`、`NaN`、`''` 都会进入渲染（空字符串只是看不见）。另一个边界：`&&` 左侧若是对象或数组则恒为真值，条件形同虚设。判断依据永远是"这个表达式的值是什么类型"，而不是"条件看起来成不成立"。

**对应基础知识**：本节"⚠️ && 坑"是结论，本块给出两步成因；假值清单与 `&&` 语义属于 JS 语言层，见 [W01 语法与类型](../02-JavaScript-从零到源码/W01-语法与类型.md)；children 如何成为元素的一部分见原理深挖 1。

<!-- /course-supplement -->

## 7. 列表渲染 + key

```tsx
const todos = [
  { id: 1, text: '学 React' },
  { id: 2, text: '学 TS' },
]

return (
  <ul>
    {todos.map(t => <li key={t.id}>{t.text}</li>)}
  </ul>
)
```

**key 必须稳定唯一**——React 用 key 判断"哪个是哪个"，否则增删时会复用错组件，导致**输入框内容串行**。

⚠️ **千万别用 index 做 key**（除非列表完全静态）。

---

<!-- course-supplement: 7. 列表渲染 + key -->
### 原理深挖 5 · key 与元素身份：diff 按 key 匹配，不按位置

**问题**：列表头部插入一项，用 index 做 key 时为什么输入框内容会"串"到别的行？React 到底拿什么判断"这一行还是原来那一行"？

**机制推导**：状态更新后 React 拿到新元素树，需要和上一次的树对比（协调，reconciliation），决定哪些组件实例和 DOM 可以**复用**、哪些要新建或销毁。对列表，React 用 **key 建立旧项的索引**：新项的 key 能在旧索引里找到，就复用对应的实例——实例里的 state、以及非受控 DOM 状态（比如用户敲进输入框但还没进 state 的文字）都原样保留，只更新变化的 props；找不到就新建；旧索引里剩下的则销毁。

用 index 做 key 时，"身份"被绑在了**位置**上。头部插入一项后，原来的第 0 项变成第 1 项，但新列表第 0 位的 key 仍是 0——React 认为"位置 0 还是原来那个实例"，于是复用它的 DOM 和输入内容，只把文本 props 换成新项的。结果：标签换了人，输入框里的字却留在原地，看起来就是内容串行。用数据自带的稳定 id 做 key，身份跟着数据走：插入的新项 key 找不到匹配、新建实例，旧项全部按 key 命中、连实例带输入内容一起移动。

key 的作用域是**同一层兄弟节点之间**，不要求全局唯一；它也不会作为 props 传进组件——它是给协调器看的元信息，不是数据。

**对照实验**：模拟按 key 匹配的列表 diff，对比稳定 id 与 index 两种 key。这是机制模拟，React 实际行为以官方文档为准。

```javascript
// 机制模拟：按 key 匹配新旧列表，统计复用/新建/销毁
const assert = require('node:assert/strict')

function reconcile(oldList, newList) {
  const oldByKey = new Map(oldList.map(item => [item.key, item]))
  const report = []
  for (const item of newList) {
    const prev = oldByKey.get(item.key)
    if (prev) {
      report.push(`key=${item.key} 复用旧实例（实例里的输入内容保留），文本更新为 ${item.text}`)
      oldByKey.delete(item.key)
    } else {
      report.push(`key=${item.key} 新建实例，文本 ${item.text}`)
    }
  }
  for (const key of oldByKey.keys()) report.push(`key=${key} 销毁`)
  return report
}

const oldList = [{ key: 'a', text: '学 React' }, { key: 'b', text: '学 TS' }]
const newList = [{ key: 'c', text: '学 Vite' }, ...oldList] // 头部插入一项

console.log('--- 用稳定 id 做 key ---')
for (const line of reconcile(oldList, newList)) console.log(line)

const oldIdx = oldList.map((item, i) => ({ key: i, text: item.text }))
const newIdx = newList.map((item, i) => ({ key: i, text: item.text }))
console.log('--- 用 index 做 key ---')
const lines = reconcile(oldIdx, newIdx)
for (const line of lines) console.log(line)
assert.ok(lines[0].includes('复用'))         // 位置 0 被复用，但内容已经换人
```

```text
--- 用稳定 id 做 key ---
key=c 新建实例，文本 学 Vite
key=a 复用旧实例（实例里的输入内容保留），文本更新为 学 React
key=b 复用旧实例（实例里的输入内容保留），文本更新为 学 TS
--- 用 index 做 key ---
key=0 复用旧实例（实例里的输入内容保留），文本更新为 学 Vite
key=1 复用旧实例（实例里的输入内容保留），文本更新为 学 React
key=2 新建实例，文本 学 TS
```

稳定 id 下只有新项新建、旧项全部复用；index 下位置 0 被"复用"但文本已换成新项——真实 React 里，这个被复用的实例还带着旧行的输入内容，串行由此发生。

**边界与常见误解**：完全静态、永不增删排序的列表用 index 做 key 是安全的，因为位置与身份恰好一一对应；反过来，故意改变某项的 key 可以强制销毁重建，常用来重置组件 state。常见误区有二：以为 key 会传进子组件（读 `props.key` 是 undefined，需要就另传一个 prop）；以为 key 是性能优化开关——它的首要职责是**身份正确**，性能只是复用带来的副产品。真实 diff 还有移动优化等实现细节，"按 key 匹配身份"才是稳定承诺。

**对应基础知识**：[TS08 · 2.6 列表、条件与可访问性](#ts08--26-列表条件与可访问性)（稳定键的组成） · [TS08 · 3.2 重渲染不等于重新挂载](#ts08--32-重渲染不等于重新挂载)；实例与 state 为何能跨渲染保留见原理深挖 2，非受控 DOM 状态的写回机制见原理深挖 6。

<!-- /course-supplement -->

## 8. 组件拆分原则

「**一个组件只做一件事**」——SRP（单一职责）。

判断标准：「**这段 JSX 我能起一个清晰的名字吗？**」能就拆。

```tsx
// 坏：UserPage 啥都管
function UserPage() { return <div>{/* 100 行 */}</div> }

// 好：拆开
function UserPage() {
  return <><UserHeader/><UserPosts/><UserFooter/></>
}
```

---

## 9. 受控 vs 非受控组件

```tsx
// 受控（推荐）：值由 React state 控制
const [v, setV] = useState('')
<input value={v} onChange={e => setV(e.target.value)} />

// 非受控：值由 DOM 自己管，用 ref 取
const ref = useRef<HTMLInputElement>(null)
<input ref={ref} defaultValue="hi" />
<button onClick={() => alert(ref.current?.value)}>读</button>
```

类比：受控 = 「**遥控车**」，每一帧都听你的；非受控 = 「**惯性玩具车**」，自己跑。

99% 用受控；表单大、性能敏感时用非受控（W05 React Hook Form 就是非受控）。

---

<!-- course-supplement: 9. 受控 vs 非受控组件 -->
### 原理深挖 6 · 受控组件：value 是状态的投影，onChange 是回流通道

**问题**：`<input value={v} />` 不写 onChange 时为什么打不进字？按键明明发生了，字去哪了？受控和非受控到底差在哪一步？

**机制推导**：DOM 的 input 节点自带一份内部值，用户敲键首先改的是**它**。受控模式下 React 还会多做一件事：每次渲染提交时，把 state 里的值**写回** DOM 节点的 value 属性。于是一次按键的完整旅程是：用户输入 → DOM 值先变 → 触发 onChange → 你调用 setState 更新 state → React 重渲染 → 提交时把新 state 写回 DOM。只要这条环闭合，DOM 显示的永远是 state 的投影，state 成为**唯一事实来源**。

写了 value 却不写 onChange（或 onChange 里不更新 state），环就断了：DOM 值短暂变化后，下一次渲染仍把旧 state 写回来，按键被"撤销"——这就是输入框打不进字的机制，不是浏览器禁止输入，而是 React 的写回覆盖了输入。非受控模式则相反：React 只在挂载时设置 `defaultValue`，之后不再写回，DOM 自己保管值，需要时用 ref 读取。两种模式的本质区别是**值的所有权**归 state 还是归 DOM。

**对照实验**：模拟"敲键 → onChange → 重渲染写回"的闭环与断环。这是机制模拟，React 实际行为以官方文档为准。

```javascript
// 机制模拟：受控 = 每次渲染把 state 写回 DOM；onChange 不更新 state 就会被写回旧值
const assert = require('node:assert/strict')

function makeInput() { return { value: '' } } // 模拟 DOM 节点自己的 value

// 受控组件：state 是唯一事实来源
let state = ''
const dom = makeInput()
const render = () => { dom.value = state }    // 提交阶段：把 state 写回 DOM
const type = (text, onChange) => {
  dom.value = text                            // 用户敲键，DOM 先变
  onChange(text)                              // 触发 onChange
  render()                                    // React 重渲染并写回
}

type('你', (v) => { state = v })              // 正确的 onChange：更新 state
assert.equal(dom.value, '你')
console.log('有 setState 的 onChange，输入保留:', dom.value)

type('好', () => {})                          // 空 onChange：state 仍是 '你'
assert.equal(dom.value, '你')
console.log('空 onChange，输入被写回旧值:', dom.value)

// 非受控：React 不写回，DOM 自己保管值
const dom2 = makeInput()
dom2.value = 'hi'                             // 相当于 defaultValue，仅初始设置
dom2.value = 'hi!'                            // 用户继续敲，没有人写回
console.log('非受控，DOM 自己保留:', dom2.value)
```

```text
有 setState 的 onChange，输入保留: 你
空 onChange，输入被写回旧值: 你
非受控，DOM 自己保留: hi!
```

onChange 更新 state 时输入保留；onChange 为空时写回旧值，输入被撤销；非受控没有人写回，DOM 值自然保留。

**边界与常见误解**：`value={undefined}`（或 null）会让 React 按非受控处理，运行中在受控/非受控之间切换会收到警告——事实来源必须从一而终；`defaultValue` 只在挂载时生效，之后改它不会更新输入框。常见误区是以为受控组件"拦截了每次按键"：React 并不阻止输入事件，它只是在提交阶段重新同步 DOM；写回的具体时机属于实现细节，"state 是唯一事实来源、onChange 是唯一回流通道"才是可依赖的模型。表单库（W05 React Hook Form）选择非受控，正是为了省掉每次按键的重渲染。

**对应基础知识**：[TS08 · 2.2 state 是组件自己的可变数据](#ts08--22-state-是组件自己的可变数据)（SearchForm 受控示例） · [TS08 · 2.7 替换更新与函数式更新对照](#ts08--27-替换更新与函数式更新对照)；回调为什么能"上行"更新父级数据见原理深挖 3，重渲染为何是重新调用函数见原理深挖 2。

<!-- /course-supplement -->

## 10. React DevTools

Chrome 扩展商店搜 "React Developer Tools" 装上。多两个面板：
- **Components**：看组件树、实时改 props/state
- **Profiler**：录一段操作，看哪个组件渲染了几次、多慢

调试 React 必备，**今天就装**。

---

## 11. 实战：Todo 最简版

```tsx
// src/App.tsx
import { useState } from 'react'

interface Todo { id: number; text: string; done: boolean }

export default function App() {
  const [todos, setTodos] = useState<Todo[]>([])
  const [input, setInput] = useState('')

  const add = () => {
    if (!input.trim()) return
    setTodos([...todos, { id: Date.now(), text: input, done: false }])
    setInput('')
  }

  const toggle = (id: number) =>
    setTodos(todos.map(t => t.id === id ? { ...t, done: !t.done } : t))

  const remove = (id: number) =>
    setTodos(todos.filter(t => t.id !== id))

  return (
    <div style={{ maxWidth: 400, margin: '40px auto' }}>
      <h1>Todo</h1>
      <input value={input} onChange={e => setInput(e.target.value)}
             onKeyDown={e => e.key === 'Enter' && add()} />
      <button onClick={add}>添加</button>
      <ul>
        {todos.map(t => (
          <li key={t.id}>
            <input type="checkbox" checked={t.done} onChange={() => toggle(t.id)} />
            <span style={{ textDecoration: t.done ? 'line-through' : 'none' }}>
              {t.text}
            </span>
            <button onClick={() => remove(t.id)}>删</button>
          </li>
        ))}
      </ul>
    </div>
  )
}
```

把它粘进 StackBlitz 的 vite-react-ts 模板，立刻能跑。

### 🔧 动手 2：扩展 Todo

加一个"全部完成 / 未完成 / 全部"过滤按钮。

<details><summary>提示</summary>

新增 `const [filter, setFilter] = useState<'all'|'done'|'todo'>('all')`，渲染前 `todos.filter(...)`。
</details>

---

## 周末检查

### ✅ Checklist
- [ ] 能讲清"声明式 vs 命令式"
- [ ] 用 Vite 起了一个 React-TS 项目
- [ ] 知道 JSX 五条规则
- [ ] 写过 ≥5 个函数组件，会用 Props 和 children
- [ ] 列表渲染懂 key
- [ ] 装好了 React DevTools
- [ ] Todo 实战跑通

### 🐛 错误清单
- "Each child should have unique key" → map 没加 key
- "Objects are not valid as a React child" → 直接 `{obj}` 渲对象，要 `{obj.name}`
- 输入框无法输入 → 写了 value 没写 onChange，或 value={undefined}
- `cannot read properties of null` → `useRef` 初始用得太早，加 `?.` 或 `if(ref.current)`

### 📚 资源
- 官方教程（**必读**）：<https://react.dev/learn>
- 中文版：<https://zh-hans.react.dev/>
- 《React 设计原理》关苏 - 进阶
- StackBlitz：<https://stackblitz.com/> 在线练手
