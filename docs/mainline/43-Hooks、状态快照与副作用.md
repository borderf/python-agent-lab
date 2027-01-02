# 43 Hooks、状态快照与副作用

> React 与流式交互　·　主课　·　本课焦点：预测状态更新的结果　·　含验收约 3.5 小时

## 引子 · 连续收到两段文字，为什么只留下后一段？

假设本次渲染中 text 是空串，同一个事件内先后执行 `setText(text + '申')` 与 `setText(text + '请')`。

**学到什么程度**　能解释触发渲染的状态、跨渲染保留的引用和旧闭包。调度器优先级可后学。

## 第 1 步 · 把同一次点击里的两次更新写到纸上

**先手写 Hooks，别急着上 React Compiler**：本课后半段会出现 `babel-plugin-react-compiler`，它需要在构建链里单独配置，且依赖组件严格遵守不可变与纯函数规则。主线理解 `useState` 快照、`useEffect` 依赖与闭包过期的问题时，先用原生 Hooks 写——把每次渲染当成一张独立快照照片（课内原理小节会展开），才不会把“编译器帮你记忆化”误认为“状态模型本身变了”。

把 `const [text, setText] = useState("")` 放进组件，想象在同一个按钮的点击函数里依次执行 `setText(text + "申")` 和 `setText(text + "请")`。本次渲染时 `text = ""`。先把表达式里的 text 都替换成这个值，暂时不要执行任何更新。两个表达式分别得到“申”和“请”。看看队列里究竟排进去了什么。

### 案例推演 · 先预测结果，再看演示

两次都读取同一份空串，队列里放进了两个替换值，后一个覆盖前一个。换成两次 `setText(t => t + 片段)`，把第一步算出的“申”交给第二步，才拼成“申请”。

### useState

#### 基础

`useState` 返回固定二元数组，`[count, setCount]` 只是按位置解构改名（约定 set+驼峰便于阅读）。`useState<User | null>(null)` 尖括号泛型很关键：初值给 null 若不标泛型，TS 会把状态类型推成只能存 null，后面 set 一个 User 直接报错。另外 setCount 不会立刻改本次函数里的变量值，而是触发下一次渲染。

```tsx
const [count, setCount] = useState(0)
const [user, setUser] = useState<User | null>(null)
```

`useState(initial)` 返回一对：当前值 + 修改函数。

#### 函数式更新

`setCount(count + 1)` 里的 count 是本次渲染捕获的快照，同一轮连写三次都是 0+1=1，批处理后仍是 1；函数式 `setCount(c => c + 1)` 传的是计算规则，React 按队列依次把前次结果喂给下个函数（0→1→2→3），故得 3。铁律：新值依赖旧值或写在 setTimeout/异步回调里，一律用函数式更新。

```tsx
// ❌ 连点 3 次只 +1（闭包陷阱）
const inc = () => {
  setCount(count + 1)
  setCount(count + 1)
  setCount(count + 1)
}

// ✅ 连点 3 次 +3
const inc = () => {
  setCount(c => c + 1)
  setCount(c => c + 1)
  setCount(c => c + 1)
}
```

**只要新值依赖旧值，就用函数式更新**——这是铁律。

#### 惰性初始化

`useState(expensiveCalc())` 带括号先执行再传结果——虽然 React 只在首次用初值，但组件每次重渲染都会白跑一次这个昂贵函数；`useState(() => expensiveCalc())` 传函数本身，React 只首次调用一次。坑点：开发模式 StrictMode 会故意把初始化函数跑两遍检测副作用，所以里面别发请求或改全局变量，保持纯函数。

```tsx
// ❌ 每次渲染都跑一遍 expensiveCalc
const [data, setData] = useState(expensiveCalc())

// ✅ 只在第一次渲染跑一次
const [data, setData] = useState(() => expensiveCalc())
```

#### 对象/数组要"产生新引用"

`useState` 用 `Object.is` 比引用：`user.name = 'Tom'` 后 `setUser(user)` 传的还是同一引用，React 判没变跳过重渲染。要改出 `{ ...user, name: 'Tom' }` 新对象。展开只是浅拷贝——改嵌套 `user.address.city` 得连内层 `address` 也一起展开拷贝；数组改某项用 `map` 返回新对象，别原地改属性。

```tsx
// ❌ 不会触发渲染！React 用 Object.is 比较，引用没变
user.name = 'Tom'
setUser(user)

// ✅
setUser({ ...user, name: 'Tom' })
setList([...list, newItem])
setList(list.filter(x => x.id !== id))
```

#### 动手 1：写一个 Stopwatch

要求：开始 / 暂停 / 重置，显示 ss.ms。

<details><summary>答案</summary>

```tsx
import { useState, useEffect, useRef } from 'react'
export default function Stopwatch() {
  const [ms, setMs] = useState(0)
  const [running, setRunning] = useState(false)
  const startRef = useRef(0)

  useEffect(() => {
    if (!running) return
    startRef.current = Date.now() - ms
    const id = setInterval(() => setMs(Date.now() - startRef.current), 16)
    return () => clearInterval(id)
  }, [running])

  return (
    <div>
      <h2>{(ms / 1000).toFixed(2)}s</h2>
      <button onClick={() => setRunning(r => !r)}>{running ? '暂停' : '开始'}</button>
      <button onClick={() => { setMs(0); setRunning(false) }}>重置</button>
    </div>
  )
}
```
</details>

### 原理精讲 · React 核心公式：UI 是状态的纯函数投影，但渲染有快照

把 React 想成一个纯函数：`UI = f(props, state)`。组件函数本身应该是**纯函数**——给定同样的 props 和 state，返回同样的 JSX，不在渲染过程中改外部变量、不发网络请求、不改 DOM。

#### 状态更新不是“当场改这个变量”

在一次渲染中，`state` 是一个**不可变快照**。看这段经典代码（假设初始 `count = 0`）：

```tsx
function addThreeWrong() {
  setCount(count + 1); // 三次都读到同一次渲染快照里的 count = 0
  setCount(count + 1);
  setCount(count + 1);
} // 结果变成 1，不是 3

function addThreeRight() {
  setCount(c => c + 1); // 把“如何根据前一个状态计算新状态”排进更新队列
  setCount(c => c + 1);
  setCount(c => c + 1);
} // 结果变成 3
```

React 把你排队的更新按顺序应用：直接值更新相当于替换队尾状态，函数式更新则拿到上一步计算出的新状态。**这就是为什么闭包里读到的 `count` 与函数式更新算出来的 `count` 经常不一样。**

`examples/principles_web.mjs` 用纯函数模拟了这两组更新队列（`simulateStateQueue`），`tests/test_web_principles.mjs` 有对应断言。

#### key 为什么不能用数组下标（当列表会增删排序时）

React 协调（Reconciliation）靠元素的**类型 + key + 组件位置**判断“这是同一个实例还是全新实例”。如果用数组下标当 key，在列表头部插入一项后，原来第 0 项的 key 变成第 1 项，React 会复用原组件实例并保留它的内部 state（比如输入框未保存内容），导致“文字串行”。给稳定业务 ID（如 `ticket.id`）才能保住组件身份与局部状态。

<details>
<summary>按需展开 · 为什么有 Hooks</summary>

2018 年前，React 状态只能用 class 组件：

```tsx
// 旧时代痛苦
class Counter extends React.Component {
  constructor(props) {
    super(props)
    this.state = { n: 0 }
    this.inc = this.inc.bind(this)   // 又要 bind this
  }
  inc() { this.setState({ n: this.state.n + 1 }) }
  componentDidMount() { /* 副作用 */ }
  componentDidUpdate() { /* 同样的副作用又要写一遍 */ }
  componentWillUnmount() { /* 还要清理 */ }
  render() { return <button onClick={this.inc}>{this.state.n}</button> }
}
```

两大痛：
1. **this 地狱**——每个方法都要 bind
2. **逻辑无法复用**——同一份"订阅 - 取消订阅"要在三个生命周期里写

Hook 把状态和副作用变成「**函数**」，可以像乐高一样自由组合：

```tsx
function Counter() {
  const [n, setN] = useState(0)
  useEffect(() => { /* 副作用 */ return () => { /* 清理 */ } }, [])
  return <button onClick={() => setN(n + 1)}>{n}</button>
}
```

</details>

## 第 2 步 · 把替换值改成计算步骤

用普通 JavaScript 重演一次。这里仅模拟更新队列的计算，省去组件和调度，先把结果算对。
```js
function apply(queue) {
  let text = ""
  for (const step of queue) {
    text = typeof step === "function" ? step(text) : step
  }
  return text
}
console.log(apply(["申", "请"]))
console.log(apply([t => t + "申", t => t + "请"]))
console.log(apply(["旧", () => "", t => t + "请"]))
```
三行依次是“请”“申请”“请”。第二组的后一步能拿到前一步的结果。第三组中途清空了内容，函数式写法也照样执行清空指令。

### useReducer

state 多、转换复杂时，把"怎么变"集中到一个 reducer 里：

```tsx
type Action =
  | { type: 'add'; text: string }
  | { type: 'toggle'; id: number }
  | { type: 'remove'; id: number }

function reducer(state: Todo[], action: Action): Todo[] {
  switch (action.type) {
    case 'add': return [...state, { id: Date.now(), text: action.text, done: false }]
    case 'toggle': return state.map(t => t.id === action.id ? { ...t, done: !t.done } : t)
    case 'remove': return state.filter(t => t.id !== action.id)
  }
}

function App() {
  const [todos, dispatch] = useReducer(reducer, [])
  return <button onClick={() => dispatch({ type: 'add', text: 'Hi' })}>+</button>
}
```

类比：useState 是「**散装变量**」，useReducer 是「**状态机**」——所有变更走 dispatch，可追溯可测试。

判断：**state 字段超过 3 个 + 转换逻辑复杂时**用 useReducer。

<details>
<summary>按需展开 · useContext</summary>

跨层传值，避免 props 钻孔：

```tsx
const ThemeCtx = createContext<'light' | 'dark'>('light')

function App() {
  return <ThemeCtx.Provider value="dark"><Page/></ThemeCtx.Provider>
}

function Page() {
  return <Title/>
}

function Title() {
  const theme = useContext(ThemeCtx)
  return <h1 className={theme}>Hi</h1>
}
```

⚠️ **Provider 的 value 变 → 所有用 useContext 的子组件都重渲**。性能优化看 第 44 课。

</details>

## 第 3 步 · 文字拼对了，为什么还会混入上一道题

假设先问 VPN，再问邮箱，VPN 的最后一个片段姗姗来迟。即使拼接完全正确，这个片段也不应该再被接收。每次提交生成一个序号，决定谁还能更新界面。

### useRef

两大用途：

#### 访问 DOM

`useRef` 是生命周期内身份不变的盒子，挂 `ref={inputRef}` 后 React 提交 DOM 时自动填入节点。`focus()` 放 `useEffect` 里是因为 render 阶段 DOM 还没插进页面，`inputRef.current` 还是 null；effect 在挂载完成后跑才拿得到 DOM。核心心智：改 `ref.current` 不触发重渲染，故适合存 DOM、定时器 ID，不适合存界面显示数据。

```tsx
const inputRef = useRef<HTMLInputElement>(null)
useEffect(() => { inputRef.current?.focus() }, [])
return <input ref={inputRef} />
```

#### 存可变值（不触发渲染）

```tsx
const renderCount = useRef(0)
useEffect(() => { renderCount.current += 1 })
```

类比：useState 是「**展柜里的展品**」（动了通知大家），useRef 是「**抽屉里的笔记**」（自己改自己看，不通知）。

⚠️ **不要在渲染期读 ref.current** 来决定 UI——它不会触发更新。

### 原理推演 · 请求序号和页面文字为什么要放在两处？

组件内普通局部变量会随下一次执行重新初始化。ref 能跨渲染保存当前请求号，更新 current 却不会自动重画界面。把序号存在 ref 中供完成回调核对，把用户正在读的答案放在 state。让旧请求最后完成，确认它能看到最新序号，又不会把先前的文字写回来。

## 第 4 步 · 组件离开页面，谁来停止接收

### useEffect

「**渲染后**」执行的副作用——发请求、订阅、改 document.title 等。

```tsx
useEffect(() => {
  document.title = `${count} 条消息`
}, [count])
```

#### 依赖数组三种写法

无依赖数组每次渲染后都跑（里面调 setState 易死循环）；`[]` 只首次挂载跑；`[a, b]` 每次渲染后用 `Object.is` 对比任一变化才重跑，重跑前先执行上次的清理函数，组件卸载也执行清理。注意开发模式 StrictMode 会把挂载 effect 跑“执行→清理→再执行”两遍帮你验证清理函数，生产只跑一次。

```tsx
useEffect(() => { /* 同步 */ })          // 每次提交后
useEffect(() => { /* 同步 */ }, [])      // 挂载时。开发环境根级 StrictMode 会额外执行一次 setup 和 cleanup 检查
useEffect(() => { /* 同步 */ }, [a, b])  // 挂载后，以及 a 或 b 按 Object.is 比较发生变化时
```

#### 清理函数

```tsx
useEffect(() => {
  const id = setInterval(tick, 1000)
  return () => clearInterval(id)   // 卸载或下次执行前调用
}, [])
```

类比：`useEffect` 是「**布置任务**」，return 的函数是「**收拾善后**」。订阅了就要退订，setInterval 了就要 clear，监听了 window event 就要 remove。

#### 闭包陷阱

effect 回调闭包捕获它所在那次渲染的 `roomId`：依赖写 `[]` 则只第一次跑，切到 room-2 后界面名字变了、WebSocket 却还连在 room-1 上。改成 `[roomId]` 后，roomId 一变先执行上次返回的 `conn.disconnect()` 再建新连接。开 ESLint `react-hooks/exhaustive-deps` 自动抓漏依赖；别把每次新建的 `{}` 对象放进依赖导致每次渲染重连。

```tsx
function Chat({ roomId }: { roomId: string }) {
  useEffect(() => {
    const conn = connect(roomId)
    return () => conn.disconnect()
  }, [roomId])   // ⚠️ 必须把 roomId 写进依赖
}
```

把 `[roomId]` 换成 `[]`，组件从房间 A 切到房间 B 时不会为了 roomId 的变化重建订阅，仍然监听 A。若把整个依赖数组省略，效果正相反，每次提交后都会重新同步。保留 `[roomId]` 时，先用旧闭包断开 A，再用新闭包连接 B。参见 [React 对依赖和清理顺序的说明](https://react.dev/reference/react/useEffect)。

ESLint 插件 `react-hooks/exhaustive-deps` 会自动报警。

#### fetch 数据放 useEffect 的取舍

```tsx
useEffect(() => {
  let cancelled = false
  fetch('/api/users').then(r => r.json()).then(d => {
    if (!cancelled) setUsers(d)
  })
  return () => { cancelled = true }
}, [])
```

**坑**：竞态条件——快速切换 props 时，旧请求晚到会覆盖新数据。要么用 `cancelled` 标志，要么用 AbortController，要么直接上 **TanStack Query**（第 45 课 讲，强烈推荐）。

### 原理精讲 · Effect 的真正定义：与外部系统同步，不是生命周期仪式

**从一条多发的消息反推清理时机**

用户先打开工单 T1，再切到 T2。若每次都添加订阅却没有解除，T1 更新时也会向 T2 页面推消息。画出正确顺序，先订阅 T1，切换时解除 T1，再订阅 T2，离开时解除 T2。

清理函数用的是创建订阅那次渲染捕获的编号。切换到 T2 后，它仍能正确关闭 T1。把编号从依赖里删掉，组件就可能继续监听旧单。用一个日志数组同时记录订阅和解除，检查任一时刻还剩哪些活跃连接。

很多初学者把 `useEffect` 当成“组件挂载/更新回调”，什么逻辑都往里塞，于是写出连环重渲染。

Effect 把已经提交的界面与网络、WebSocket、计时器等外部系统同步。若同步过程建立了连接、订阅或计时器，要返回对应的清理函数。像更新 document.title 这样的简单赋值，是否恢复旧值取决于页面要求，并非每个 effect 都需要清理。

判断“该不该写 effect”的三问：
1. 这个值能不能在渲染期间直接从已有 props/state 算出来？能就直接算（或 `useMemo` 缓存昂贵计算），不要 `useEffect` + `setState` 制造二次渲染。
2. 它是不是用户点击按钮直接触发的动作（提交工单、点审批按钮）？是就写在**事件处理函数**里，不要设一个 `submitted` state 再写 effect 去监听它——那样既多一次渲染，又容易在参数变化时误触发。
3. 它订阅/连接了外部资源吗？是就写 effect，并在返回的清理函数里关闭连接/取消订阅/abort 请求。

Effect 依赖数组与闭包：effect 函数闭包捕获哪次渲染的变量，就依赖哪些变量（React 官方 ESLint 规则 `react-hooks/exhaustive-deps` 不是唠叨，是在抓过期闭包 bug）。

触发一次依赖变化，按顺序写下旧订阅清理、新订阅建立和旧回调到达的时刻。先丢弃过期片段，再把属于本次请求的片段交给函数式更新。

### Hook 三铁律

1. **必须在组件函数顶层调用**——不能写在 if/for/嵌套函数里
2. **只能在函数组件或自定义 Hook 里调用**——不能在普通函数里
3. **每次渲染顺序必须一致**——React 靠调用顺序识别哪个是哪个 state

类比：Hook 是「**抽屉编号**」，React 按顺序 1、2、3 取。如果有时跳过 2，就拿错抽屉里的东西。

错误示例：

```tsx
function Bad({ show }: { show: boolean }) {
  if (show) {
    const [n, setN] = useState(0)   // ❌ 条件调用
  }
}
```

正确：

```tsx
function Good({ show }: { show: boolean }) {
  const [n, setN] = useState(0)   // ✅ 顶层
  if (!show) return null
  return <p>{n}</p>
}
```

ESLint 插件 `eslint-plugin-react-hooks` 会自动检查，**必装**。

### React 18/19 新 Hook

#### useId

生成稳定唯一 id（SSR 不冲突）：

`useId` 按组件在树中的位置生成稳定 id，保证 SSR 服务端 HTML 与客户端首次水合（hydration）的 id 完全一致（用 `Math.random()` 两边不同会报 hydration 错误），配合 `htmlFor`/`id` 让点 label 聚焦输入框。两个注意：它是 DOM 关联 id 不是列表 `key`（key 应用数据自身稳定 id）；多个组件实例会自动拿到不同 id 不撞车。

```tsx
const id = useId()
return <><label htmlFor={id}>姓名</label><input id={id} /></>
```

#### useTransition

把更新标记为"非紧急"，让浏览器先处理紧急的（比如打字）：

`setQuery` 紧急更新让输入框立即回显；`startTransition` 包住 `setResults` 把列表重渲染降为可中断低优先级任务，输入不卡、`isPending` 可加半透明提示。坑：React 18 中 async transition 回调里 `await` 之后的 set 已跑出 transition 作用域，需拿到结果后再单独包一次 `startTransition`。

```tsx
const [isPending, startTransition] = useTransition()
const handleChange = (e) => {
  setQuery(e.target.value)              // 紧急（保证输入流畅）
  startTransition(() => {
    setResults(slowSearch(e.target.value))  // 非紧急（搜索结果可以慢一拍）
  })
}
```

#### useDeferredValue

延迟一个值，让昂贵渲染滞后：

`useDeferredValue(query)` 返回可滞后一拍的副本：query 紧急更新输入框立即变，SlowList 先拿旧 `deferredQuery` 保持原样，后台闲时再拿新值渲染好替换。适合 `query` 来自父组件 prop 等没处包 startTransition 的场景。和防抖区别：防抖固定等满毫秒数，useDeferredValue 不掐时间而是资源允许就马上追平，机器快几乎无感；可用 `query !== deferredQuery` 加更新中样式。

```tsx
const deferredQuery = useDeferredValue(query)
return <SlowList q={deferredQuery} />
```

#### use（React 19 新）

可以「**直接 await Promise**」，配合 Suspense：

`use(promise)` 在 Promise 未完成时交给外层 `<Suspense>` 显示 fallback，完成后自动重渲染并同步返回结果，省掉 useEffect+useState 请求模板；它破例允许写进 `if` 分支。致命坑：别在客户端组件函数体里直接写 `use(fetchUser())`——每次渲染新建 Promise 又触发 Suspense，resolve 后重渲染再新建，陷入无限 loading！Promise 必须在父层稳定传下来或在外部缓存好。

```tsx
function User({ promise }: { promise: Promise<User> }) {
  const user = use(promise)   // 未 resolved 时 throw promise → Suspense 接住
  return <div>{user.name}</div>
}

// promise 在渲染之外创建一次，引用保持稳定
const userPromise = fetchUser()

function App() {
  return (
    <Suspense fallback="loading…">
      <User promise={userPromise} />
    </Suspense>
  )
}
```

⚠️ **不要写成 `<User promise={fetchUser()} />`**：每次渲染都新建 promise，`use` 会再次挂起，形成"渲染 → 挂起 → 再渲染"的无限循环。要按参数请求时，用 Map 按 id 缓存 promise（或交给 第 45 课 的 TanStack Query），保证同一参数拿到同一个 promise。

`use` 还可以读 Context，且**能写在 if 里**（破例！）。

### 原理精讲 · React 19 与 React Compiler / 并发模型的正确位置

- **React Compiler 1.0**（2025 年 10 月正式发布）会在编译期自动推断哪些值和 JSX 子树需要记忆化（memoization）。它减轻手写 `useMemo/useCallback` 的负担，但**修不了错误的 effect 依赖、竞态请求和纯函数违规**。
- **并发渲染（Concurrent Rendering）**：React 在更新紧急状态（如用户输入框打字）和非紧急状态（如背后渲染长对话列表）时，可以让高优先级更新打断尚未提交的渲染工作。**渲染阶段因此必须可重入、无副作用**；副作用统一放到已提交后的 effect 或事件中。这也解释了为什么 `requestIdleCallback` 版的玩具 mini-react 和真实 React Scheduler 差距很大（原课 W09–W10 自己也注明部分为教学简化）。

<details>
<summary>按需展开 · useMemo / useCallback</summary>

```tsx
// useMemo：缓存计算结果
const expensive = useMemo(() => slowFn(items), [items])

// useCallback：缓存函数引用
const handle = useCallback(() => doThing(id), [id])
```


**什么时候用？**


**不要默认全包**！包裹本身有成本（要存依赖、对比依赖）。规则：

| 场景 | 用吗 |
|---|---|
| 普通的 onClick 处理 | ❌ 不用 |
| 计算 100ms+ 的值 | ✅ useMemo |
| 传给被 memo 包裹的子组件的 prop | ✅ useCallback / useMemo |
| 当 useEffect 依赖项 | ✅ useCallback |


**React Compiler（2026 趋势）**


React 19 配套的 **React Compiler** 已于 2025 年 10 月发布 1.0（不再是实验特性），会在编译期**自动**为符合 Rules of React 的组件与值加 memo。装上后，多数场景**不用再手写 useMemo/useCallback**；但它修不了错误的 effect 依赖、竞态请求和不纯的渲染。

```bash
pnpm add babel-plugin-react-compiler
```

```ts
// vite.config.ts
plugins: [react({ babel: { plugins: ['babel-plugin-react-compiler'] } })]
```

口诀：**"先把代码写清楚，性能交给 Compiler"**。

</details>

<details>
<summary>按需展开 · 实战：搜索框（防抖 + transition）</summary>

```tsx
// src/components/Search.tsx
import { useState, useEffect, useTransition } from 'react'

const fakeSearch = (q: string) =>
  new Promise<string[]>(r =>
    setTimeout(() => r(['apple', 'orange', 'banana'].filter(x => x.includes(q))), 200)
  )

export default function Search() {
  const [q, setQ] = useState('')
  const [debounced, setDebounced] = useState('')
  const [list, setList] = useState<string[]>([])
  const [pending, startTransition] = useTransition()
  const [loading, setLoading] = useState(false)

  // 防抖
  useEffect(() => {
    const id = setTimeout(() => setDebounced(q), 300)
    return () => clearTimeout(id)
  }, [q])

  useEffect(() => {
    if (!debounced) { setList([]); setLoading(false); return }
    setLoading(true)
    let cancelled = false
    fakeSearch(debounced).then(r => {
      if (!cancelled) {
        setLoading(false)
        startTransition(() => setList(r))
      }
    })
    return () => { cancelled = true }
  }, [debounced])

  return (
    <div>
      <input value={q} onChange={e => setQ(e.target.value)} placeholder="搜水果" />
      <span role="status">{loading ? "搜索中…" : pending ? "更新列表…" : ""}</span>
      <ul>{list.map(x => <li key={x}>{x}</li>)}</ul>
    </div>
  )
}
```

这里的假请求只会成功，列表对应的是最后一次完成防抖的查询。loading 跟踪等待请求的时间，pending 跟踪 startTransition 包住的列表更新。请求完成之前还没有调用 startTransition，单独依赖 pending 会漏掉全部网络等待时间。真实请求的失败与清理见下一课。


**动手 2：模态框**


写一个 `<Modal open onClose>{children}</Modal>`，要求：
1. open=false 不渲染
2. 点击遮罩关闭
3. ESC 关闭
4. 打开时禁止 body 滚动

**答案**

```tsx
import { useEffect } from 'react'
import { createPortal } from 'react-dom'

interface Props { open: boolean; onClose: () => void; children: React.ReactNode }

export function Modal({ open, onClose, children }: Props) {
  useEffect(() => {
    if (!open) return
    const handler = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    document.addEventListener('keydown', handler)
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', handler)
      document.body.style.overflow = ''
    }
  }, [open, onClose])

  if (!open) return null
  return createPortal(
    <div onClick={onClose}
         style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,.5)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div onClick={e => e.stopPropagation()}
           style={{ background: '#fff', padding: 20, borderRadius: 8 }}>
        {children}
      </div>
    </div>,
    document.body
  )
}
```

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 专项练习 · 慢响应实验

在 React 组件内用 `useRef(0)` 保存序号。每次提交先 `const mine = ++seq.current`，清空旧来源，发送 JSON 请求。检查 `response.ok` 后再把 `await response.json()` 交给解析器。成功、失败和 finally 更新状态前都检查 `mine === seq.current`。卸载时取消挂起请求，取消错误不显示成系统故障。

让 A 请求延迟 900 ms，B 只用 100 ms。用户先搜 VPN，再搜邮箱。如果把序号写成组件内普通局部变量，重新渲染会重置它。若只在成功分支判断，旧请求失败仍会覆盖新结果。给这两种情况各写一条测试。

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 状态快照与闭包陷阱**

为什么连续调用三次 `setCount(count + 1)` 只加一，而传函数就加三？

**自测 2 · useEffect 的依赖与清理**

一个 useEffect 里开了 setInterval，应该在哪里清理？依赖写什么？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 状态快照与闭包陷阱**

- 直觉：每次渲染的 count 是常量，事件处理函数捕获的是那次渲染的值；函数式更新 `setCount(c => c + 1)` 能拿到最新值。
- 卡点：定时器或异步回调里读旧 state；依赖数组漏项导致 useEffect 读到旧值。

**2. useEffect 的依赖与清理**

- 直觉：依赖数组决定什么时候重新执行；清理函数在下一次执行前和卸载时运行，用来取消订阅、定时器、请求。
- 卡点：依赖里放了每次新建的对象或函数导致死循环；不写清理造成重复订阅；StrictMode 开发环境会双执行以暴露问题。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- `useState` 返回当前渲染的**状态快照**与 setter：同一次事件里连续 `setCount(count+1)` 三次，读到的都是同一个旧 `count`，最终只加 1；函数式更新 `setCount(c=>c+1)` 依次作用于队列中的前一个状态，三次加 3。
- `useEffect` 用于把组件同步到**外部系统**（订阅、定时器、网络、DOM）；依赖数组决定何时重新执行，返回清理函数在卸载或依赖变化前执行；不要在 effect 里做“由状态推导状态”的事（用渲染期计算或事件处理函数）。
- `useRef` 保存跨渲染可变值且不触发重渲染（适合定时器 id、最新值引用）；`useMemo/useCallback` 是性能优化而非语义保证，不要用它们掩盖错误的依赖数组。
- 状态更新是异步批处理的（React 18+ 自动批处理）：更新后不要立刻读 state 期望新值，需要基于旧值计算用函数式更新，需要监听变化用 effect。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末检查**


**Checklist**

- [ ] 会用 useState 函数式更新避坑
- [ ] 知道 useEffect 依赖数组规则
- [ ] 写过带清理函数的 useEffect
- [ ] 会用 useRef 取 DOM 和存值
- [ ] 知道 useMemo/useCallback **何时不该用**
- [ ] useReducer 写过 Todo
- [ ] useContext 跨层传过值
- [ ] 试过 useTransition / useDeferredValue
- [ ] 装了 React Compiler 体验自动 memo


**错误清单**

- "useState 不更新" → 直接改了对象/数组的属性，没产生新引用
- "Maximum update depth exceeded" → useEffect 里 setState 又触发 effect 又 set
- "react-hooks/exhaustive-deps 警告" → 别简单加 // eslint-disable，先想清楚是不是闭包问题
- "Cannot read properties of null (reading 'focus')" → ref 在第一次渲染时还是 null


**资源**

- React 文档"You Might Not Need an Effect"：<https://react.dev/learn/you-might-not-need-an-effect>
- React 文档"Synchronizing with Effects"：<https://react.dev/learn/synchronizing-with-effects>
- Dan Abramov《useEffect 完全指南》（中文版可搜）

</details>

## 本课验收

在一次事件中连续执行三次 `setCount(count + 1)`，再对比三次函数式更新。初始为 0 时结果应为 1 和 3。解释哪一个值来自旧快照。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

React 在一次事件处理函数里执行多次 `setState` 会做**批处理**：组件不会中间重渲染 3 次，函数里的 `count` 变量始终是本次渲染闭包捕获的旧快照 `0`。保存为 `batch.mjs` 运行。

```javascript
import assert from "node:assert/strict"

// 模拟 React 在事件结束时统一回放更新队列
function replayBatch(initial, updates) {
  let state = initial
  for (const u of updates) state = typeof u === "function" ? u(state) : u
  return state
}

function simulateEvent(initial) {
  const snapshotCount = initial // 本次渲染闭包里的 count，事件过程中 React 不会改这个局部变量
  const valueQueue = [snapshotCount + 1, snapshotCount + 1, snapshotCount + 1] // setCount(count + 1) x3
  const fnQueue = [(c) => c + 1, (c) => c + 1, (c) => c + 1]                   // setCount(c => c + 1) x3
  return { direct: replayBatch(initial, valueQueue), functional: replayBatch(initial, fnQueue) }
}

const res = simulateEvent(0)
assert.deepEqual(res, { direct: 1, functional: 3 })

// 再验证：下一次事件拿到的新快照已是 3，叠加 2 次直接值更新（都入队常量 4）只会到 4
const nextEvent = replayBatch(res.functional, [res.functional + 1, res.functional + 1])
assert.equal(nextEvent, 4)
console.log("同一事件三次直接值更新 ->", res.direct, "；三次函数式更新 ->", res.functional)
```

根因：`setCount(count + 1)` 在调用那一刻就已经算出了数字 `1`，等于三次入队常量 `1`；而 `setCount(c => c + 1)` 入队的是函数，回放时第一个拿到 0 返回 1，第二个拿到 1 返回 2。快速点击、定时器回调和异步 `await` 之后更新状态时，优先写函数式更新。

</details>

---

原作者 Karovia · [W02-Hooks全集](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W02-Hooks%E5%85%A8%E9%9B%86.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./42-React入门与JSX.md)　·　[主线目录](./index.md)　·　[下一课 · 44 自定义Hook与Context →](./44-自定义Hook与Context.md)
