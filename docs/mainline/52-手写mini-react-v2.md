# 52 手写mini-react-v2

> React 与流式交互　·　深入　·　本课焦点：解释组件状态为什么会串行　·　首轮约 1.5 小时，精读约 3.5 小时

## 引子 · 同一个错位问题，这次从渲染器内部看。

上一轮实例依次是 A、B，B 的本地备注是“已核对”。下一轮需要 X、A、B。先替渲染器决定哪份旧状态要交给谁。

**学到什么程度**　能区分组件身份和内部 Hook 顺序。完整复刻并发渲染器超出首轮目标。

## 第 1 步 · 先给旧树里的每个实例标上身份

在纸上写两列，左边 A、B，右边 X、A、B。把旧 B 的备注画在实例旁边，先连线，再写出哪一个需要新建。

### 案例推演 · 先预测结果，再看演示

按序号匹配，旧 0 交给 X，旧 1 交给 A，B 重新创建。按稳定 ID 和类型匹配，则只有 X 需要新建。确定实例后，实例内部的 Hook 还要按固定调用顺序找回各自的状态。

按位置连线会把旧 A 交给 X、旧 B 交给 A，最后给 B 新建实例。按稳定编号连线时，只有 X 需要新建。接下来只看仍然属于 B 的那一份状态。

## 第 2 步 · 找回了组件，怎样找回它内部的第几个状态

### 实现 useState

#### 关键事实
1. 每个**函数组件**对应一个 fiber，fiber 上挂一个 `hooks: Hook[]` 数组。
2. 调用 `useState` 的**顺序**就是它在数组里的下标——所以 React 严禁条件调用 hook。
3. 每次组件 rerender，hooks 数组重新建，但通过 `alternate` 指向上一次的 fiber，把旧值拿过来。

#### 数据结构

状态存在 fiber 的 hooks 数组而非函数局部变量里，重渲时按 `hookIndex` 下标取回。每个 Hook 对象含 `state` 和更新队列 `queue`：setState 先把更新函数塞进 queue，下次渲染统一消费算新值。这直接解释禁条件调用：一旦某次少调一个 Hook，后面所有 Hook 下标前移错位，读到别人的 state。

```ts
type Hook<T = any> = {
  state: T
  queue: Array<(prev: T) => T>   // 待消费的 setState
}

let wipFiber: Fiber | null = null
let hookIndex = 0
```

#### 处理函数组件

`type` 是函数走 `updateFunctionComponent`：先把全局 `wipFiber` 指到当前 fiber、`hookIndex` 归零，再执行组件函数——同步执行期间组件内 useState 才能借这两个游标存对位置；返回的 JSX 再交给 `reconcileChildren` 串子链。读取旧状态靠 `fiber.alternate`（上一次 commit 的旧 fiber）。

```ts
function performUnitOfWork(fiber: Fiber): Fiber | null {
  if (typeof fiber.type === 'function') {
    updateFunctionComponent(fiber)
  } else {
    updateHostComponent(fiber)
  }
  // ...child/sibling/parent 同上周
}

function updateFunctionComponent(fiber: Fiber) {
  wipFiber = fiber
  hookIndex = 0
  wipFiber.hooks = []
  const children = [(fiber.type as Function)(fiber.props)]   // 调一次组件函数
  reconcileChildren(fiber, children)
}
```

#### useState 本体

```ts
export function useState<T>(initial: T): [T, (a: T | ((p: T) => T)) => void] {
  const oldHook = wipFiber!.alternate?.hooks?.[hookIndex] as Hook<T> | undefined
  const hook: Hook<T> = {
    state: oldHook ? oldHook.state : initial,
    queue: [],
  }

  // 消费上一次累计的 setState
  const actions = oldHook?.queue ?? []
  actions.forEach(a => { hook.state = a(hook.state) })

  const setState = (action: T | ((p: T) => T)) => {
    const fn = (typeof action === 'function' ? action : (() => action)) as (p: T) => T
    hook.queue.push(fn)
    // 触发重新渲染：从根上重建 wip 树
    wipRoot = {
      ...currentRoot!,
      alternate: currentRoot,
    }
    nextUnitOfWork = wipRoot
    deletions = []
  }

  wipFiber!.hooks!.push(hook)
  hookIndex++
  return [hook.state, setState]
}
```

**这段是全周最重要的代码**，对照着白板画一画：
- 第一次渲染：`oldHook` 不存在 → 用 `initial`。
- 之后渲染：从 `alternate.hooks[i]` 拿到旧 state，把累积的 actions 消费掉。
- `setState` 只是把 action 推到 queue，然后**重置 wipRoot 让 workLoop 跑下一轮**。批量更新自然就实现了——一次事件里多次 setState，actions 都进同一个 queue，只触发一次 rerender。

### 原理推演 · 同一条消息没有换 key，备注为什么仍读错？

教学实现按调用次序保存状态。第一轮依次执行“是否展开、备注、颜色”三个 Hook，第二轮若用条件跳过备注，颜色就会读到第二个位置。实际 React 还可能直接报告 Hook 数量变化。应保持这些状态 Hook 的调用顺序，把判断移到返回内容或对应的逻辑里。

假设第一格保存文字，第二格保存备注。下一轮如果跳过第一格调用，第二个调用就可能读到第一格。即使列表身份正确，内部顺序也需要稳定。

### 实现 useEffect

effect 与 state 共用 `hookIndex` 存 hooks 链表。`deps` 逐个用 `Object.is` 比旧值，有一项不同或没传 deps 才算 changed 入待执行队列。commit 完 DOM 后执行时顺序是**先调旧 destroy 清理再调新 create**，把返回的清理函数存作下次 destroy。真实 React 在绘制后异步跑（passive effect）不挡首屏。

```ts
type EffectHook = {
  tag: 'effect'
  create: () => (() => void) | void
  destroy?: () => void
  deps?: any[]
  next?: EffectHook
}
```

简化版（v2 教学版）：

```ts
export function useEffect(create: () => any, deps?: any[]) {
  const oldHook = wipFiber!.alternate?.hooks?.[hookIndex] as any
  const changed = !oldHook
    || !deps
    || deps.some((d, i) => !Object.is(d, oldHook.deps[i]))

  const hook = { tag: 'effect', create, deps, destroy: oldHook?.destroy }
  if (changed) wipFiber!.effects = [...(wipFiber!.effects ?? []), hook]
  wipFiber!.hooks!.push(hook)
  hookIndex++
}
```

在 `commitRoot` 之后跑：

```ts
function commitRoot() {
  deletions.forEach(commitWork)
  commitWork(wipRoot!.child)
  // 跑 effects
  runEffects(wipRoot!)
  currentRoot = wipRoot
  wipRoot = null
}

function runEffects(fiber: Fiber | null) {
  if (!fiber) return
  fiber.effects?.forEach(e => {
    e.destroy?.()                  // 先 cleanup 上一次
    e.destroy = e.create()         // 跑这一次，记下 cleanup
  })
  runEffects(fiber.child)
  runEffects(fiber.sibling)
}
```

> 真实 React 把 effect 放到下一个浏览器空闲后异步跑（passive effect），我们这里同步跑只为教学。

## 第 3 步 · 把纸面上的连线翻译为页面操作

### Diff 算法

上一课 reconcileChildren 一律标 PLACEMENT——更新和删除都没处理。补上。

```ts
function reconcileChildren(wipFiber: Fiber, elements: Element[]) {
  let oldFiber: Fiber | null = wipFiber.alternate?.child ?? null
  let prevSibling: Fiber | null = null
  let i = 0

  while (i < elements.length || oldFiber) {
    const el = elements[i]
    let newFiber: Fiber | null = null
    const sameType = !!oldFiber && !!el && oldFiber.type === el.type

    if (sameType) {                          // UPDATE：复用 dom，换 props
      newFiber = {
        type: oldFiber!.type,
        props: el.props,
        dom: oldFiber!.dom,
        parent: wipFiber,
        alternate: oldFiber!,
        child: null, sibling: null,
        effectTag: 'UPDATE',
      }
    } else if (el) {                         // PLACEMENT：新增
      newFiber = {
        type: el.type, props: el.props, dom: null, parent: wipFiber,
        alternate: null, child: null, sibling: null, effectTag: 'PLACEMENT',
      }
    }
    if (oldFiber && !sameType) {             // DELETION：删除
      oldFiber.effectTag = 'DELETION'
      deletions.push(oldFiber)
    }
    if (oldFiber) oldFiber = oldFiber.sibling

    if (i === 0) wipFiber.child = newFiber
    else if (newFiber) prevSibling!.sibling = newFiber
    if (newFiber) prevSibling = newFiber
    i++
  }
}
```

#### 多节点 + key

上面是按下标 diff，**列表顺序变就错配**：把第 3 项移到第 1 项，如果各项类型相同（例如都是 `li`），diff 会把它们全部标成 UPDATE、DOM 原地复用，但内容和每行的局部状态仍跟着下标走——文字整体挪一格，某行输入框里已填的备注留在原来的位置。只有类型不同才会删旧建新。
真实 React 用 **key**：先按 key 建 map，再按新顺序找——能复用就移动 (`Placement`)，不能复用才删。

教学版思路（伪代码）：
```ts
const oldMap = new Map<string, Fiber>()
let cur = oldFiber
while (cur) { oldMap.set(cur.props.key ?? cur.index, cur); cur = cur.sibling }
elements.forEach((el, i) => {
  const old = oldMap.get(el.props.key ?? i)
  if (old && old.type === el.type) {
    // 复用，可能移动
  } else {
    // 新建
  }
})
// 剩下没匹配到的 oldMap 全部 DELETION
```

#### commit 增加 UPDATE / DELETION 分支

三分支对应 DOM 增改删：PLACEMENT 调 appendChild；UPDATE 调 `updateDom` 对比新旧 props 只改变化的属性与 `nodeValue` 文字——不销毁重建节点所以输入框焦点和光标不丢；DELETION 把子树 DOM 移除（删的是函数组件要递归找它底下带 dom 的后代宿主节点，删根后别再对子节点普通递归）。列表 key 作用就在 reconcile 对齐复用 fiber，乱用下标 key 易误判重建丢状态。

```ts
function commitWork(fiber: Fiber | null) {
  if (!fiber) return
  let p = fiber.parent
  while (p && !p.dom) p = p.parent
  const parentDom = p!.dom!

  if (fiber.effectTag === 'PLACEMENT' && fiber.dom) {
    parentDom.appendChild(fiber.dom)
  } else if (fiber.effectTag === 'UPDATE' && fiber.dom) {
    updateDom(fiber.dom, fiber.alternate!.props, fiber.props)
  } else if (fiber.effectTag === 'DELETION') {
    commitDeletion(fiber, parentDom); return
  }
  commitWork(fiber.child)
  commitWork(fiber.sibling)
}

function commitDeletion(fiber: Fiber, parentDom: Node) {
  if (fiber.dom) parentDom.removeChild(fiber.dom)
  else commitDeletion(fiber.child!, parentDom)         // 函数组件没 dom，下钻
}

function updateDom(dom: any, prev: Props, next: Props) {
  // 1. 删旧事件 / 旧属性
  Object.keys(prev).filter(k => k !== 'children').forEach(name => {
    if (name.startsWith('on')) {
      dom.removeEventListener(name.toLowerCase().slice(2), prev[name])
    } else if (!(name in next)) {
      dom[name] = ''
    }
  })
  // 2. 加新事件 / 新属性
  Object.keys(next).filter(k => k !== 'children').forEach(name => {
    if (name.startsWith('on')) {
      dom.addEventListener(name.toLowerCase().slice(2), next[name])
    } else {
      dom[name] = next[name]
    }
  })
}
```

### Lane 模型（优先级调度）

> 用户输入比 setTimeout 重要，过渡动画又比埋点重要——React 用 **Lane（车道）** 表达优先级。

| Lane | 二进制位 | 用途 |
| --- | --- | --- |
| `SyncLane` | `0b0001` | 离散事件（点击、输入），最高优先级 |
| `DefaultLane` | `0b0010` | `setState` 默认 |
| `TransitionLane` | `0b0100` | `startTransition`，可被打断 |
| `IdleLane` | `0b1000` | 闲时再做（埋点等） |

为什么用位图？因为一次更新可能**同时属于多条 lane**（比如同步事件里又触发了过渡），用位运算可以飞快地合并 / 提取。

```ts
const SyncLane = 0b0001
const DefaultLane = 0b0010
const TransitionLane = 0b0100

function pickHighestLane(lanes: number) {
  return lanes & (-lanes)            // 取最低位的 1
}
```

教学版只演示概念：

```ts
let pendingLanes = 0
function scheduleUpdate(lane: number) {
  pendingLanes |= lane
  const lane2run = pickHighestLane(pendingLanes)
  if (lane2run === SyncLane) {
    flushSync()                       // 立即跑
  } else {
    requestIdleCallback(workLoop)     // 让 workLoop 跑
  }
}
```

> 真实 React 在 `markRootUpdated` / `getNextLanes` 里做了非常细的位运算，配合 expirationTime 兜底"饥饿"。看 big-react 的 `react-reconciler/src/fiberLanes.ts` 是最佳路径。

检查教学代码是否真的按 key 查找旧节点。如果仍按位置依次比较，把它当作对照组，单独列出需要按 key 和类型匹配、移动及删除的操作。

## 第 4 步 · 再让渲染中途暂停

### 并发渲染（可中断）

我们已经写过 `workLoop` + `deadline.timeRemaining()`，所以**已经是并发的**。要让它"看起来更并发"，可加：

- `useTransition` / `useDeferredValue` 把"非紧急更新"标到 TransitionLane。
- workLoop 中遇到更高优先级 update，**丢掉当前 wip 树**，从 currentRoot 重建。
- commit 阶段不可中断（保持 DOM 一致性）。

教学版可加一个粗糙 `startTransition`：

```ts
let currentLane = DefaultLane
export function startTransition(fn: () => void) {
  const prev = currentLane
  currentLane = TransitionLane
  try { fn() } finally { currentLane = prev }
}
// useState 的 setState 内：scheduleUpdate(currentLane)
```

### 三类 Fiber

HostRoot 的 `dom` 指向挂载容器本身；HostComponent（div 等）的 `dom` 是自己的 DOM 节点；FunctionComponent 只返回 JSX 不产生 DOM，`dom` 恒为 null（Fragment 也是）。所以 `commitWork` 用 `while (p && !p.dom)` 往上爬跳过中间函数组件，把子 DOM 挂到最近的真实父节点上。

| Tag | 什么 | dom 字段 | 怎么处理 |
| --- | --- | --- | --- |
| `HostRoot` | 整棵树根 (`render` 入口) | 容器 dom | 不创建新 dom，children 挂到容器 |
| `HostComponent` | `'div'` `'span'` 等字符串 | 自己创建的 dom | createDom + updateDom |
| `FunctionComponent` | `function App(){}` | null | 调用函数拿 children，自身没有 dom |

`commitWork` 找 `parentDom` 时要**跳过函数组件**——上面代码已处理。

### 项目验收：跑一个小应用

目标：用 mini-react 写下面应用并跑通。

```tsx
/** @jsx MiniReact.createElement */
import MiniReact, { useState, useEffect } from './mini-react'

interface Item { id: number; text: string }
let nextId = 1

// 备注是每行自己的局部状态：它属于哪一行，由 key 决定
function TodoItem({ item, onRemove }: { item: Item; onRemove: () => void }) {
  const [note, setNote] = useState('')
  return (
    <li>
      <span onClick={onRemove}>{item.text}</span>
      <input value={note} placeholder="备注"
             onInput={(e: any) => setNote(e.target.value)} />
    </li>
  )
}

function TodoApp() {
  const [list, setList] = useState<Item[]>([])
  const [text, setText] = useState('')

  useEffect(() => {
    console.log('list 变了', list)
    return () => console.log('cleanup')
  }, [list])

  const add = (atHead: boolean) => {
    if (!text) return
    const item = { id: nextId++, text }
    setList(atHead ? [item, ...list] : [...list, item])
    setText('')
  }

  return (
    <div>
      <input value={text} onInput={(e: any) => setText(e.target.value)} />
      <button onClick={() => add(false)}>添加</button>
      <button onClick={() => add(true)}>插到开头</button>
      {list.length === 0 ? <p>空空如也</p> :
        <ul>
          {list.map((item, i) => (
            <TodoItem key={i} item={item}
                      onRemove={() => setList(list.filter(x => x.id !== item.id))} />
          ))}
        </ul>
      }
    </div>
  )
}

MiniReact.render(<TodoApp />, document.getElementById('app')!)
```

通过的标志：
- 输入字符不丢失（useState 工作）。
- 添加 / 删除项后 DOM 正确（diff + UPDATE/DELETION 工作）。
- 切换"空 / 列表"分支不报错（条件渲染）。
- console 看到 effect 的 log（useEffect 工作）。
- 给 A、B 两行各填一句备注，用"插到开头"加入 X，再删掉 X：B 的备注仍留在 B 行。

最后一条要求先按上面"多节点 + key"的思路实现按 key 匹配，并把 `key={i}` 换成 `key={item.id}`。仍用下标当 key 时，备注会跟着位置走——这正是对照组要暴露的问题。

重复开头的插入，再删掉 X。用 B 的备注有没有保存来验收，不能只比较最终三段文字是不是都在。

### 写一篇博客《React Fiber 是什么，为什么需要它》

要点提示（**一定要带图**）：
1. 旧 stack reconciler 的卡顿现象——递归不可中断。
2. 把递归改成链表 → 工作单元化。
3. 工作单元 + `requestIdleCallback` → 时间切片。
4. 双缓冲保证一致性。
5. Lane 模型表达优先级，配合并发模式。
6. 我自己写的 mini-react 跑通了 demo，附 GitHub 链接。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 常见错误（用到再查）</summary>

| 现象 | 原因 | 解法 |
| --- | --- | --- |
| `useState` 第二次返回还是初始值 | 没把 `oldHook` 从 `alternate` 取出来 | 检查 `wipFiber.alternate?.hooks?.[i]` |
| 输入框输入字符就丢焦点 | 输入触发 rerender，整个 input 被重建 | diff 时同 type 必须复用 dom，不要新建 |
| effect 永远不跑 cleanup | 没把上次的 `destroy` 通过 `oldHook` 传过来 | hook 上记 `destroy` 字段 |
| 列表删一项跑飞 | 没处理 DELETION 或没用 key | 走 `deletions` 队列 + key map |
| 函数组件挂到 DOM 报错 | `commitWork` 找父节点没跳过没 dom 的 fiber | `while(!p.dom) p = p.parent` |

</details>

<details>
<summary>速查 · 第 04 章 完结语（用到再查）</summary>

到这里，第 04 章 React 全部结束。你应当已经做到：
1. 能用 React + TS + 路由 + 状态库 写出生产级 SPA。
2. 能用 Next.js 写 SSR/SSG/RSC + Server Actions 全栈应用。
3. 能写测试（70%+ 覆盖）+ 跑 CI。
4. 能用 Profiler 定位性能问题并优化。
5. 能手写 ~500 行 mini-react 跑通真实小应用。

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 上一课把"骨架"立起来了：Element → Fiber → Commit。
> 这一课往里塞**灵魂**：useState、useEffect、diff、优先级调度。
> 写完你不仅会用 React，还能讲源码。

**资源**

- big-react 课程：https://github.com/BetaSu/big-react （强烈推荐看完）
- 卡颂《React 设计原理》：电子书或纸质
- A Cartoon Intro to Fiber：https://www.youtube.com/watch?v=ZCuYPiUIONs
- React 源码导读：https://react.iamkasong.com/
- React Lane 模型源码：`packages/react-reconciler/src/ReactFiberLane.js`

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 为什么 Hooks 不能写在条件里**

如果第一次渲染调用了 useState、第二次跳过了它，第二次读到的是谁的状态？

**自测 2 · diff 和 Lane 优先级**

为什么说并发渲染是"可中断"，而不是"并行"？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 为什么 Hooks 不能写在条件里**

- 直觉：Hooks 状态按调用顺序存在链表上，每次渲染按同样顺序读取；条件里调用会让顺序错位，状态张冠李戴。
- 卡点：在 if 里调用 useState 或 useEffect；在循环里调用 Hook。

**2. diff 和 Lane 优先级**

- 直觉：同层比较加 key 复用；类型不同直接替换；Lane 用位掩码表示优先级，高优先级更新可以打断低优先级渲染。
- 卡点：以为并发渲染是多线程；它仍是单线程，只是在工作单元之间让出。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- Hooks 在 Fiber 节点上以**链表**保存状态：`memoizedState` 指向第一个 Hook，每个 Hook 记录 state 与 next 指针；这就是为什么 Hooks 必须在顶层无条件调用（依赖调用顺序一一对应）。
- Diff 基于同层比较 + key 复用：同类型同 key 复用 Fiber 节点、更新 props；类型变化或 key 不匹配则卸载旧子树、挂载新子树；列表 key 不稳定会导致状态错位与多余 DOM 操作。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末 Checklist**

- [ ] useState 跑通（多次调用顺序对得上）
- [ ] useEffect 跑通（依赖数组 + cleanup）
- [ ] 三种 effectTag (PLACEMENT / UPDATE / DELETION) 都验证过
- [ ] 列表加 key，故意打乱顺序仍然 OK
- [ ] 能讲清楚 Lane 模型为什么用位图
- [ ] 区分 HostRoot / HostComponent / FunctionComponent
- [ ] TodoApp demo 完整跑通
- [ ] 把 mini-react 仓库 push 到 GitHub
- [ ] 博客《React Fiber 是什么》发出来

</details>

## 本课验收

比较索引 key 与消息 ID。列表首部插入一项后，画出旧实例与新消息的对应关系，解释如何防止列表项的局部状态（如输入框草稿）错位。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

画两层对应关系。外层写 B → 旧 B，内层写第一个 Hook → 备注、第二个 → 展开状态。调换 Hook 顺序与换错 key 造成的错位发生在不同层。

</details>

---

原作者 Karovia · [W10-手写mini-react-v2](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W10-%E6%89%8B%E5%86%99mini-react-v2.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./51-手写mini-react-v1.md)　·　[主线目录](./index.md)　·　[下一课 · 53 大模型、Token 与 API →](./53-大模型、Token与API.md)
