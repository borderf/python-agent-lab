# W02 Hooks 全集

<!-- course-reading -->
<a id="原理主线先读这里"></a>

::: info 本章怎么读
**前置**：能用 props 编写和组合函数组件。

**本章问题**：一次渲染的状态快照怎样影响事件与副作用？

:::
<!-- /course-reading -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W02-Hooks%E5%85%A8%E9%9B%86.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

## 0. 为什么有 Hooks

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

---

## 1. Hook 三铁律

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

---

<!-- course-supplement: 1. Hook 三铁律 -->
### 原理深挖 1 · Hook 为什么必须按固定顺序调用：纤维节点上的 Hook 链表

**问题**：组件函数每次渲染都从头重新执行，局部变量全部重建，那 `useState` 返回的状态到底存在哪里？为什么把它写进 `if` 里会"拿错状态"，而不是报一个语法错误？

**机制推导**：

普通 Hook 的调用要保持稳定顺序，让 React 在各次渲染中把调用位置对应到同一份状态。把 Hook 放进可能跳过的分支或循环，会使后续位置错配；条件应放到 Hook 内部逻辑或拆分后的组件中。

Hook 的内部链表等结构是实现方式，调用规则才是使用契约。不要把“所有以 use 开头的 API 必须完全同样调用”当作跨版本定律；React 的 `use` API 等有单独规则，按对应文档使用。

**对照实验**：用数组 + 游标模拟 Hook 链表（这是机制模拟，React 实际行为以官方文档为准）。先预测第三段的输出再运行。

```javascript
// 机制模拟：用数组 + 游标模拟 React 挂在组件上的 Hook 链表
function createFiber() {
  return { hooks: [], cursor: 0 };
}
function useState(fiber, initial) {
  const i = fiber.cursor++;              // 每次调用按顺序取下一个槽位
  if (fiber.hooks.length <= i) fiber.hooks.push({ state: initial });
  return fiber.hooks[i].state;
}
const fiber = createFiber();
// 第一次渲染：两个 Hook 依次入链
const a1 = useState(fiber, 'A');         // 槽位 0
const b1 = useState(fiber, 'B');         // 槽位 1
console.log('第一次渲染:', a1, b1);
// 第二次渲染：游标归零，顺序不变
fiber.cursor = 0;
const a2 = useState(fiber, 'A');
const b2 = useState(fiber, 'B');
console.log('顺序稳定:', a2, b2);
// 第三次渲染：条件跳过第一个 Hook → 错位
fiber.cursor = 0;
const show = false;
let skipped = '(未调用)';
if (show) skipped = useState(fiber, 'A');
const wrong = useState(fiber, 'B');      // 想要 B，实际读到槽位 0
console.log('条件调用:', skipped, wrong);
console.log('发生错位:', wrong !== 'B');
```

```text
第一次渲染: A B
顺序稳定: A B
条件调用: (未调用) A
发生错位: true
```

前两段顺序稳定，两次渲染都拿到 A、B；第三段跳过第一个调用后，第二个 `useState` 读到了槽位 0 的 A——错位不是报错，而是"安静地拿错"，这正是它难排查的原因。

**边界与常见误解**：不要以为"React 会检测条件调用并抛错"——开发模式有警告，生产环境可能只是静默错位；提前 `return` 是允许的，只要放在所有 Hook 调用**之后**（上文 Good 示例正是这样写的）；React 19 的 `use` 能写进 `if`（见 [8.4 use（React 19 新）](#84-usereact-19-新)）是该 API 的特殊设计，不是铁律放宽。链表的完整实现见本系列 W09/W10《手写 mini-react》。


<!-- /course-supplement -->

## 2. useState

### 2.1 基础

```tsx
const [count, setCount] = useState(0)
const [user, setUser] = useState<User | null>(null)
```

`useState(initial)` 返回一对：当前值 + 修改函数。

### 2.2 函数式更新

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

### 2.3 惰性初始化

```tsx
// ❌ 每次渲染都跑一遍 expensiveCalc
const [data, setData] = useState(expensiveCalc())

// ✅ 只在第一次渲染跑一次
const [data, setData] = useState(() => expensiveCalc())
```

### 2.4 对象/数组要"产生新引用"

```tsx
// ❌ 不会触发渲染！React 用 Object.is 比较，引用没变
user.name = 'Tom'
setUser(user)

// ✅
setUser({ ...user, name: 'Tom' })
setList([...list, newItem])
setList(list.filter(x => x.id !== id))
```

### 🔧 动手 1：写一个 Stopwatch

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

---

<!-- course-supplement: 2. useState -->
### 原理深挖 2 · setState 不立即改变量：渲染快照、批处理与函数式更新

**问题**：为什么连写三次 `setCount(count + 1)` 只加了 1？为什么 `setCount` 的下一行读 `count` 还是旧值——setState 难道不是"改值"吗？

**机制推导**：

一次渲染中的 state 是该次执行的快照。setter 提交更新请求，不会重写当前闭包里的值；因此连续三次 `setCount(count + 1)` 可能都提交同一个结果。

函数形式提交更新规则：三个 `setCount(c => c + 1)` 可按队列依次得到 `0→1→2→3`。React 可以批处理这些更新，新旧状态相同时也可跳过不必要的工作。依赖旧值计算时用函数式更新，并避免原地修改共享状态。

**对照实验**：用队列模拟"入队 → 批处理 → 新快照"（这是机制模拟，React 实际行为以官方文档为准）。

```javascript
// 机制模拟：setState 只入队，事件结束后统一处理队列并产生新快照
function createComponent(initial) {
  let state = initial;
  let queue = [];
  const setState = (update) => queue.push(update);  // 入队，不立即改 state
  const flush = () => {                             // 模拟批处理
    for (const u of queue) {
      state = typeof u === 'function' ? u(state) : u;
    }
    queue = [];
    return state;                                   // 下一次渲染的新快照
  };
  return { snapshot: () => state, setState, flush };
}
const c = createComponent(0);
const count = c.snapshot();            // 本轮渲染闭包里的 count 永远是 0
c.setState(count + 1);
c.setState(count + 1);
c.setState(count + 1);
console.log('三次值更新:', c.flush());
const d = createComponent(0);
d.setState(x => x + 1);
d.setState(x => x + 1);
d.setState(x => x + 1);
console.log('三次函数式更新:', d.flush());
console.log('setState 后立刻读:', count);
// Object.is 比较：引用没变就跳过渲染
const user = { name: 'Ann' };
console.log('同一引用:', Object.is(user, user));
user.name = 'Tom';
console.log('原地修改后仍同引用:', Object.is(user, user));
console.log('新对象:', Object.is(user, { ...user }));
```

```text
三次值更新: 1
三次函数式更新: 3
setState 后立刻读: 0
同一引用: true
原地修改后仍同引用: true
新对象: false
```

第一组三个值请求都基于快照 0 算出 1，合并后仍是 1；第二组函数请求串联成 3。后半段验证 Object.is：原地改属性后引用比较仍"相等"，只有新对象才被判为变化。

**边界与常见误解**：函数式更新只保证"更新链"正确，不会让你在当前闭包里读到最新值——要读最新值，等下一次渲染，或用 useRef（原理深挖 4）；`setCount(1)` 三次与 `setCount(c => c + 1)` 三次语义不同：前者是"设为 1"，后者是"每次加 1"，选哪个取决于意图是否依赖旧值，不是谁对谁错；Object.is 认为 NaN 等于 NaN，所以把状态设为 NaN 不会触发重渲染，这是少有人知的边界。


<!-- /course-supplement -->

## 3. useEffect

「**渲染后**」执行的副作用——发请求、订阅、改 document.title 等。

```tsx
useEffect(() => {
  document.title = `${count} 条消息`
}, [count])
```

### 3.1 依赖数组三种写法

```tsx
useEffect(() => { ... })          // 每次渲染都跑（几乎不用）
useEffect(() => { ... }, [])      // 只在挂载时跑一次（StrictMode 会两次）
useEffect(() => { ... }, [a, b])  // a 或 b 变就跑
```

### 3.2 清理函数

```tsx
useEffect(() => {
  const id = setInterval(tick, 1000)
  return () => clearInterval(id)   // 卸载或下次执行前调用
}, [])
```

类比：`useEffect` 是「**布置任务**」，return 的函数是「**收拾善后**」。订阅了就要退订，setInterval 了就要 clear，监听了 window event 就要 remove。

### 3.3 闭包陷阱

```tsx
function Chat({ roomId }: { roomId: string }) {
  useEffect(() => {
    const conn = connect(roomId)
    return () => conn.disconnect()
  }, [roomId])   // ⚠️ 必须把 roomId 写进依赖
}
```

如果忘写依赖，effect 里的 `roomId` 会**永远是第一次的值**——这是新人 80% bug 来源。

ESLint 插件 `react-hooks/exhaustive-deps` 会自动报警。

### 3.4 fetch 数据放 useEffect 的取舍

```tsx
useEffect(() => {
  let cancelled = false
  fetch('/api/users').then(r => r.json()).then(d => {
    if (!cancelled) setUsers(d)
  })
  return () => { cancelled = true }
}, [])
```

**坑**：竞态条件——快速切换 props 时，旧请求晚到会覆盖新数据。要么用 `cancelled` 标志，要么用 AbortController，要么直接上 **TanStack Query**（W04 讲，强烈推荐）。

---

<!-- course-supplement: 3. useEffect -->
### 原理深挖 3 · effect 在提交之后执行：依赖比较、清理顺序与陈旧闭包

**问题**：为什么忘写依赖时，effect 里的 `roomId` 永远是第一次的值？return 的清理函数到底在哪一刻执行——新 effect 之前还是之后？

**机制推导**：

effect 在提交后与外部系统同步。依赖按 `Object.is` 比较；依赖改变时，先清理上一轮设置，再执行新一轮设置，卸载时也要清理。它不保证一律晚于浏览器绘制。

闭包读取的是创建它的那次渲染快照，遗漏依赖可能让操作使用旧值。清理应对称释放订阅、定时器或请求关联；开发模式的额外设置与清理用于暴露不完整的生命周期处理。

**对照实验**：用日志模拟"渲染 → 提交 → 提交后执行"与依赖比较（这是机制模拟，React 实际行为以官方文档为准）。

```javascript
// 机制模拟：effect 在渲染期收集、提交后统一执行；依赖用 Object.is 逐项比较
const log = [];
const pending = [];
function createEffectSlot() {
  let prevDeps;
  let cleanup = null;
  return (deps, effect) => {
    const same = prevDeps !== undefined &&
      deps.length === prevDeps.length &&
      deps.every((d, i) => Object.is(d, prevDeps[i]));
    prevDeps = deps;
    if (same) { log.push('依赖未变 → 跳过 effect'); return; }
    pending.push(() => {
      if (cleanup) cleanup();            // 新 effect 执行前，先清理上一个
      cleanup = effect() || null;
    });
  };
}
function render(slot, roomId, deps) {
  log.push('render ' + roomId);
  slot(deps, () => {
    log.push('effect 连接 ' + roomId);   // 闭包捕获本轮渲染的 roomId
    return () => log.push('清理断开 ' + roomId);
  });
  log.push('commit ' + roomId);
  while (pending.length) pending.shift()();  // 模拟提交后异步执行
}
const correct = createEffectSlot();
render(correct, 'A', ['A']);
render(correct, 'B', ['B']);
console.log(log.join('\n'));
log.length = 0;
const stale = createEffectSlot();
render(stale, 'A', []);                  // 忘写 roomId 依赖
render(stale, 'B', []);
console.log(log.join('\n'));
```

```text
render A
commit A
effect 连接 A
render B
commit B
清理断开 A
effect 连接 B
render A
commit A
effect 连接 A
render B
依赖未变 → 跳过 effect
commit B
```

第一组依赖正确：B 到来时先断开 A 再连接 B，且 effect 日志都在 commit 之后；第二组依赖为空，roomId 变成 B 也跳过 effect（跳过决定在渲染期就做出），连接停留在 A。再看竞态清理：

```javascript
// 机制模拟：竞态——清理时作废本次请求，晚到的旧响应被忽略
let current = null;
function makeRequest() {
  let cancelled = false;
  return {
    done: (data) => { if (!cancelled) current = data; },
    cancel: () => { cancelled = true; }
  };
}
const oldReq = makeRequest();
const newReq = makeRequest();
oldReq.cancel();            // 依赖变化触发清理：旧请求作废
newReq.done('新数据');
oldReq.done('旧数据');      // 旧响应晚到，但已被忽略
console.log('屏幕显示:', current);
```

```text
屏幕显示: 新数据
```

**边界与常见误解**：空依赖不等于"闭包里的值被冻结"，而是"effect 不再重跑"，两者因果相连但不是一回事；useEffect 不是生命周期的同义词，它的语义是"与外部系统同步"，能从 props/state 算出的派生数据应在渲染期直接计算，别塞进 effect；StrictMode 的"挂载-卸载-再挂载"双调用只发生在开发模式，用来暴露缺失的清理；需要在绘制前同步读写 DOM 时用 useLayoutEffect，那是另一种时机。


<!-- /course-supplement -->

## 4. useRef

两大用途：

### 4.1 访问 DOM

```tsx
const inputRef = useRef<HTMLInputElement>(null)
useEffect(() => { inputRef.current?.focus() }, [])
return <input ref={inputRef} />
```

### 4.2 存可变值（不触发渲染）

```tsx
const renderCount = useRef(0)
useEffect(() => { renderCount.current += 1 })
```

类比：useState 是「**展柜里的展品**」（动了通知大家），useRef 是「**抽屉里的笔记**」（自己改自己看，不通知）。

⚠️ **不要在渲染期读 ref.current** 来决定 UI——它不会触发更新。

---

<!-- course-supplement: 4. useRef -->
### 原理深挖 4 · ref 是跨渲染存活的可变盒子：身份稳定、与渲染无关

**问题**：为什么改 `ref.current` 不触发重渲染，值却不会在下一次渲染时丢掉？为什么第一次渲染期间 `ref.current` 还是 null，要到 useEffect 里才拿得到 DOM？

**机制推导**：

`useRef` 为组件保留一个跨渲染稳定的对象，修改 `.current` 不会因此触发渲染。它适合保存 DOM 引用、计时器或不直接决定 UI 的运行信息。

需要更新界面时使用 state。ref 不能让任意闭包自动取得新值，必须在合适时机更新并读取；也不要把读取和写入可变 ref 当作破坏渲染纯净性的通用捷径。

**对照实验**：模拟"同一个盒子 + 写入不调度"（这是机制模拟，React 实际行为以官方文档为准）。

```javascript
// 机制模拟：useRef 每次渲染返回同一个对象；写 current 不经过更新队列
function createRefSlot(initial) {
  const box = { current: initial };      // 存在 Hook 槽位里，跨渲染复用
  return () => box;                      // 每次渲染都返回同一引用
}
function createStateSlot(initial) {
  let state = initial;
  let renders = 0;
  return {
    set: (v) => { state = v; renders++; },  // 状态更新会调度重渲染
    renders: () => renders
  };
}
const useRef = createRefSlot(0);
const state = createStateSlot(0);
const ref1 = useRef();
ref1.current += 1;
ref1.current += 1;
const ref2 = useRef();                   // “下一次渲染”
console.log('同一个盒子:', ref1 === ref2);
console.log('ref 的值:', ref2.current);
console.log('写 ref 后的渲染次数:', state.renders());
state.set(1);
console.log('写 state 后的渲染次数:', state.renders());
// DOM ref：渲染期为 null，提交阶段才被写入节点
const domRef = createRefSlot(null)();
console.log('渲染期:', domRef.current);
const fakeInput = { focus: () => 'focused' };
domRef.current = fakeInput;              // 模拟 commit 阶段赋值
console.log('提交后:', domRef.current.focus());
```

```text
同一个盒子: true
ref 的值: 2
写 ref 后的渲染次数: 0
写 state 后的渲染次数: 1
渲染期: null
提交后: focused
```

写 ref 两次，渲染计数保持 0，值却跨渲染累积到 2；写 state 一次，计数立刻变 1。DOM ref 在渲染期是 null，提交后才拿到节点。

**边界与常见误解**：ref 不是"轻量版 state"——值变了 UI 就该变的场景必须用 state，放 ref 只会得到"值变了画面没变"；渲染期间写 ref 不被推荐（一次性初始化模式除外），因为并发渲染可能中途丢弃某次渲染，写入就成了不可控的副作用；把 ref 放进 useEffect/useMemo 的依赖数组没有意义——Object.is 比较的是盒子引用，它永远不变，依赖比较永远"没变"（与原理深挖 5 呼应）。


<!-- /course-supplement -->

## 5. useMemo / useCallback

```tsx
// useMemo：缓存计算结果
const expensive = useMemo(() => slowFn(items), [items])

// useCallback：缓存函数引用
const handle = useCallback(() => doThing(id), [id])
```

### 5.1 什么时候用？

**不要默认全包**！包裹本身有成本（要存依赖、对比依赖）。规则：

| 场景 | 用吗 |
|---|---|
| 普通的 onClick 处理 | ❌ 不用 |
| 计算 100ms+ 的值 | ✅ useMemo |
| 传给被 memo 包裹的子组件的 prop | ✅ useCallback / useMemo |
| 当 useEffect 依赖项 | ✅ useCallback |

### 5.2 React Compiler（2026 趋势）

React 19 配套的 **React Compiler**（实验稳定中）会**自动**给所有组件加 memo。装上后，你**几乎不用再写 useMemo/useCallback**。

```bash
pnpm add babel-plugin-react-compiler
```

```ts
// vite.config.ts
plugins: [react({ babel: { plugins: ['babel-plugin-react-compiler'] } })]
```

口诀：**"先把代码写清楚，性能交给 Compiler"**。

---

<!-- course-supplement: 5. useMemo / useCallback -->
### 原理深挖 5 · memo 缓存的是引用：Object.is 依赖比较与失效链

**问题**：为什么包了 useMemo，子组件还是照样重渲染？为什么"默认全包"反而亏？useCallback 缓存的到底是什么？

**机制推导**：

`useMemo` 按依赖缓存计算结果，`useCallback` 缓存函数引用；依赖变化时重新计算或取得新函数。依赖按 `Object.is` 比较，新建对象即使内容相同也可能使缓存失效。

缓存用于减少已确认的重复工作，不是程序正确性的前提。省略依赖会保留旧闭包，原地修改对象又可能让真实变化无法被引用比较发现。先保持数据流正确，再决定缓存是否值得其维护成本。

**对照实验**：模拟依赖比较与缓存命中（这是机制模拟，React 实际行为以官方文档为准）。

```javascript
// 机制模拟：useMemo 存“上次依赖 + 上次结果”，Object.is 逐项比较
function createMemoSlot() {
  let prevDeps, prevValue, computes = 0;
  return (factory, deps) => {
    const same = prevDeps !== undefined &&
      deps.length === prevDeps.length &&
      deps.every((d, i) => Object.is(d, prevDeps[i]));
    if (!same) { prevValue = factory(); computes++; }
    prevDeps = deps;
    return { value: prevValue, computes };
  };
}
const items = [1, 2, 3];
const stable = createMemoSlot();
const sum = () => items.reduce((a, b) => a + b);
console.log('稳定依赖第 1 次:', stable(sum, [items]).computes);
console.log('稳定依赖第 2 次:', stable(sum, [items]).computes);
const unstable = createMemoSlot();
unstable(() => 42, [{ page: 1 }]);       // 每次渲染都传新对象字面量
const r = unstable(() => 42, [{ page: 1 }]);
console.log('新对象依赖的计算次数:', r.computes);
// useCallback(fn, deps) ≡ useMemo(() => fn, deps)
const cbSlot = createMemoSlot();
const fn = () => 'click';
const h1 = cbSlot(() => fn, [1]).value;
const h2 = cbSlot(() => fn, [1]).value;
console.log('handler 引用稳定:', h1 === h2);
// memo 子组件：浅比较 props（Object.is），引用不同就重渲染
function memoChild(prevProps, nextProps) {
  return Object.keys(nextProps).every(k => Object.is(prevProps[k], nextProps[k]));
}
console.log('内联新函数 → 重渲染:', !memoChild({ onClick: () => {} }, { onClick: () => {} }));
console.log('缓存同一函数 → 跳过:', memoChild({ onClick: h1 }, { onClick: h2 }));
```

```text
稳定依赖第 1 次: 1
稳定依赖第 2 次: 1
新对象依赖的计算次数: 2
handler 引用稳定: true
内联新函数 → 重渲染: true
缓存同一函数 → 跳过: true
```

稳定依赖只计算一次；新对象依赖每次都失效；useCallback 缓存的 handler 引用跨渲染相同，memo 子组件的浅比较因此跳过重渲染。

**边界与常见误解**：别用 memo 去"修"bug——子组件重渲染会出错是纯函数性问题，缓存只会掩盖它；依赖比较是逐项 Object.is 而非深比较，对象内容变了但引用没变不会触发重算，所以依赖应填不可变值；把 ref 放进依赖没有意义（原理深挖 4）；"何时用"按 5.1 的表格判断，而不是全量包裹。


<!-- /course-supplement -->

## 6. useReducer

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

---

## 7. useContext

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

⚠️ **Provider 的 value 变 → 所有用 useContext 的子组件都重渲**。性能优化看 W03。

---

## 8. React 18/19 新 Hook

### 8.1 useId

生成稳定唯一 id（SSR 不冲突）：

```tsx
const id = useId()
return <><label htmlFor={id}>姓名</label><input id={id} /></>
```

### 8.2 useTransition

把更新标记为"非紧急"，让浏览器先处理紧急的（比如打字）：

```tsx
const [isPending, startTransition] = useTransition()
const handleChange = (e) => {
  setQuery(e.target.value)              // 紧急（保证输入流畅）
  startTransition(() => {
    setResults(slowSearch(e.target.value))  // 非紧急（搜索结果可以慢一拍）
  })
}
```

### 8.3 useDeferredValue

延迟一个值，让昂贵渲染滞后：

```tsx
const deferredQuery = useDeferredValue(query)
return <SlowList q={deferredQuery} />
```

### 8.4 use（React 19 新）

可以「**直接 await Promise**」，配合 Suspense：

```tsx
function User({ promise }: { promise: Promise<User> }) {
  const user = use(promise)   // 自动 throw promise → Suspense 接住
  return <div>{user.name}</div>
}

<Suspense fallback="loading…">
  <User promise={fetchUser()} />
</Suspense>
```

`use` 还可以读 Context，且**能写在 if 里**（破例！）。

---

## 9. 实战：搜索框（防抖 + transition）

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

  // 防抖
  useEffect(() => {
    const id = setTimeout(() => setDebounced(q), 300)
    return () => clearTimeout(id)
  }, [q])

  useEffect(() => {
    if (!debounced) { setList([]); return }
    let cancelled = false
    fakeSearch(debounced).then(r => {
      if (!cancelled) startTransition(() => setList(r))
    })
    return () => { cancelled = true }
  }, [debounced])

  return (
    <div>
      <input value={q} onChange={e => setQ(e.target.value)} placeholder="搜水果" />
      {pending && <span>搜索中…</span>}
      <ul>{list.map(x => <li key={x}>{x}</li>)}</ul>
    </div>
  )
}
```

### 🔧 动手 2：模态框

写一个 `<Modal open onClose>{children}</Modal>`，要求：
1. open=false 不渲染
2. 点击遮罩关闭
3. ESC 关闭
4. 打开时禁止 body 滚动

<details><summary>答案</summary>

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

---

## 周末检查

### ✅ Checklist
- [ ] 会用 useState 函数式更新避坑
- [ ] 知道 useEffect 依赖数组规则
- [ ] 写过带清理函数的 useEffect
- [ ] 会用 useRef 取 DOM 和存值
- [ ] 知道 useMemo/useCallback **何时不该用**
- [ ] useReducer 写过 Todo
- [ ] useContext 跨层传过值
- [ ] 试过 useTransition / useDeferredValue
- [ ] 装了 React Compiler 体验自动 memo

### 🐛 错误清单
- "useState 不更新" → 直接改了对象/数组的属性，没产生新引用
- "Maximum update depth exceeded" → useEffect 里 setState 又触发 effect 又 set
- "react-hooks/exhaustive-deps 警告" → 别简单加 // eslint-disable，先想清楚是不是闭包问题
- "Cannot read properties of null (reading 'focus')" → ref 在第一次渲染时还是 null

### 📚 资源
- React 文档"You Might Not Need an Effect"：<https://react.dev/learn/you-might-not-need-an-effect>
- React 文档"Synchronizing with Effects"：<https://react.dev/learn/synchronizing-with-effects>
- Dan Abramov《useEffect 完全指南》（中文版可搜）

<!-- course-recap -->

**本章带走**：能说明更新、闭包、依赖和清理的时序。

<!-- /course-recap -->
