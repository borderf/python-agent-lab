# 51 手写mini-react-v1

> React 与流式交互　·　深入　·　本课焦点：由 JSX 画出元素树　·　首轮约 1 小时，精读约 2.5 小时

## 引子 · JSX 写完时，浏览器里已经有按钮了吗？

把表单缩小到一个按钮和一份来源列表。先把它们在内存里的描述画成树，再找真正创建页面节点的那一步。

**学到什么程度**　能画出一次可暂停的渲染过程即可。生产版 Fiber 字段和调度实现可选。

## 第 1 步 · 把按钮和列表放到纸上

画一棵小树。form 的两个孩子依次是 button 和 ul，ul 下面只有一个 li。为了观察顺序，先忽略文本节点。每处理一个元素就画一个圈，真正接到页面时再把圈涂实。

### 案例推演 · 先预测结果，再看演示

在教学实现里，form 描述的 children 是 button 与 ul，ul 下面还有 li。建立这份描述时只是在组织数据。等渲染器遍历它、创建并挂接 DOM，页面才看得到内容。

### 从元素描述到页面更新

```
JSX
 │  Babel/SWC 编译
 ▼
React.createElement(...)        ← Element Tree（虚拟 DOM 描述）
 │  Reconciler（协调器）         ← 把 Element 转成 Fiber 链表，标记差异
 ▼
Fiber Tree
 │  Scheduler（调度器）          ← 决定何时干活，能中断
 ▼
Renderer（渲染器：react-dom / react-native）
 │  commit
 ▼
真实 DOM
```

类比一次装修：
- **JSX** = 户型图（你画的）
- **Element** = 设计稿（机器看的）
- **Reconciler** = 设计师（拆步骤）
- **Scheduler** = 项目经理（排期，可暂停）
- **Renderer** = 工人（真砸墙）

### JSX 转换 + 自己实现 createElement

JSX 不是 React 语法，是 Babel/SWC 把它编译成函数调用：

JSX 编译后就是 `createElement(type, props, ...children)`，`...children` 收第 3 个起所有实参。自定义版把文本包成文本节点对象、摊平子数组，返回普通 JS 嵌套对象即虚拟 DOM。要让 JSX 调你的函数，在 `esbuild.jsxFactory` 配置它并在文件内引入（自动 runtime 配 `jsxImportSource`）。

```tsx
const el = <div id="x">hi <b>!</b></div>
// 等价于
const el = React.createElement('div', { id: 'x' }, 'hi ', React.createElement('b', null, '!'))
```

**自己实现**：

```ts
// src/mini-react.ts
type Props = Record<string, any> & { children: any[] }
type Element = { type: string | Function, props: Props }

function createElement(type: any, props: any, ...children: any[]): Element {
  return {
    type,
    props: {
      ...props,
      children: children.flat().map(c =>
        typeof c === 'object' ? c : createTextElement(c)
      ),
    },
  }
}

function createTextElement(text: string | number | boolean) {
  return {
    type: 'TEXT_ELEMENT',
    props: { nodeValue: text, children: [] },
  }
}

export default { createElement }
```

让 Vite/TS 用我们的版本：

```jsonc
// tsconfig.json
{ "compilerOptions": {
  "jsx": "react",
  "jsxFactory": "MiniReact.createElement"
}}
```

```tsx
// main.tsx
/** @jsx MiniReact.createElement */
import MiniReact from './mini-react'
const el = <div id="x">hi <b>!</b></div>
console.log(el)
```

控制台会看到一棵嵌套对象，这就是 Element Tree。

### Element → DOM（递归版，演示问题）

```ts
function render(el: Element, container: HTMLElement) {
  const dom: any = el.type === 'TEXT_ELEMENT'
    ? document.createTextNode('')
    : document.createElement(el.type as string)

  const isProperty = (k: string) => k !== 'children'
  Object.keys(el.props).filter(isProperty).forEach(name => {
    if (name.startsWith('on')) {
      dom.addEventListener(name.toLowerCase().slice(2), el.props[name])
    } else {
      dom[name] = el.props[name]
    }
  })

  el.props.children.forEach(c => render(c, dom))
  container.appendChild(dom)
}
```

跑通了，但有大问题：**递归一旦开始就停不下来**。组件树一深，主线程被堵几百毫秒，按钮都点不动。
这就是 **Fiber 出现的原因**。

现在能描述页面，却还没有解释如何逐个处理节点。先写出 form、button、ul、li 的访问顺序，再假设处理完 button 必须暂停。

### 为什么要手写

乞丐版 mini React 写完脱稿答三问：① JSX 里小写标签和大写组件生成的 type 有何不同、为什么 props 只读？② 为什么用 `child/sibling/return` 三根指针代替数组栈——靠它能不递归地精确定位“下一个小工作单元”，随时中断保存指针下次接着干？③ 为什么 render 阶段可中断而 commit 不能停——前者只算虚拟树没动页面 DOM，后者真改 DOM 中途停会出现半新半旧的撕裂界面。

- 面试常问"React 怎么不卡"——背答案没用，写过才能答得自然。
- 看官方源码（几十万行）会劝退；先写**乞丐版**，再去看源码就像看注释。
- 真正吃透三件事：**JSX、Fiber、调度**。

### 画图理解（务必动手画）

练习：在纸上画下面这棵树的 Fiber 结构（含 child/sibling/return 三个指针），并写出 `performUnitOfWork` 的访问顺序：

`App.child=Header` 且 `Header.sibling=Main`；`Header.child=Logo`、`Logo.sibling=Nav`；`Main.child=Article`，return 各指回父。访问顺序：**App → Header → Logo → Nav → Main → Article**。关键在 Nav 无子无兄弟时沿 return 回 Header 找它的兄弟 Main，而非直接回 App。

```tsx
<App>
  <Header>
    <Logo/>
    <Nav/>
  </Header>
  <Main>
    <Article/>
  </Main>
</App>
```

## 第 2 步 · 怎样记住暂停的位置

### Fiber 是什么

把递归的"调用栈"，**改成可遍历的链表**。每个 Fiber 节点长这样：

```ts
type Fiber = {
  type: string | Function
  props: Props
  dom: HTMLElement | Text | null
  parent: Fiber | null
  child: Fiber | null
  sibling: Fiber | null
  alternate: Fiber | null   // 指向"上一次的自己"（双缓冲）
  effectTag?: 'PLACEMENT' | 'UPDATE' | 'DELETION'
}
```

三个指针（**画图记**）：

```
     A
    /
   B───C───D       (B.sibling = C, C.sibling = D)
  /
 E
```
- `child`：第一个孩子
- `sibling`：右边的兄弟
- `return` / `parent`：父节点

遍历顺序（深度优先）：A → B → E → C → D。每访问一个节点 = **一个工作单元 (unit of work)**。

### 原理推演 · 保存一棵树还不够，暂停以后从哪里继续？

对 form、button、ul、li 依次安排工作。处理完 button 时，若它没有子节点就找同级 ul。处理完 li 时找不到同级，就沿父节点向上寻找未处理的分支。把子节点、兄弟和父节点关系保存在工作单元里，遍历进度就能脱离递归调用栈。暂停时保存下一单元，恢复时无需从 form 重来。

### 双缓冲（current vs workInProgress）

> 一边渲染，一边页面照常跑，怎么不打架？**两棵树**。

- `current` 树 = 屏幕上当前在用的。
- `wipRoot` 树 = 正在构建的下一版。
- 构建完整棵 wip 后，**一次性切换**（commit），用户看到无闪烁更新。

```
current ──┐         wipRoot ──┐
   App    │             App   │
   /\     │             /\    │
  H  M    │            H  M'  │  ← M 改了，标 UPDATE
```

每个 wip Fiber 的 `alternate` 指回 current 同位置的 Fiber，diff 时方便比较。

从 button 先找孩子，没有就找兄弟，找不到再向父级回退。给每个节点画上对应的箭头，再比较代码的下一步选择。

### requestIdleCallback 调度

浏览器每帧大概 16.6ms。React 的承诺：**渲染可以中断，让浏览器先处理用户输入**。

```ts
let nextUnitOfWork: Fiber | null = null
let wipRoot: Fiber | null = null

function workLoop(deadline: IdleDeadline) {
  let shouldYield = false
  while (nextUnitOfWork && !shouldYield) {
    nextUnitOfWork = performUnitOfWork(nextUnitOfWork)
    shouldYield = deadline.timeRemaining() < 1   // 这一帧没空了，暂停
  }
  if (!nextUnitOfWork && wipRoot) commitRoot()
  requestIdleCallback(workLoop)
}
requestIdleCallback(workLoop)
```

> 真实 React 不用 `requestIdleCallback`（兼容性差、调度时机不准），自己写了 Scheduler 包基于 `MessageChannel`。这里我们用 `requestIdleCallback` 演示概念。

### performUnitOfWork：一次干一点活

每次处理一个 fiber：内存里 `createDom`（只建对象不插页面）、建子 fiber 链，再按“child → sibling → 沿 return 向上找兄弟 → 都没有返回 null”返回下一个 fiber。不在此挂 DOM 的原因：render 阶段可被中断重算，半途插进页面会让用户看到半新半旧的撕裂界面；等 commit 阶段同步一次挂载才一致。

```ts
function performUnitOfWork(fiber: Fiber): Fiber | null {
  // 1. 给当前 fiber 创建 DOM（先不挂载到页面）
  if (!fiber.dom) fiber.dom = createDom(fiber)

  // 2. 给 children 创建 fiber，串成链表
  reconcileChildren(fiber, fiber.props.children)

  // 3. 返回下一个工作单元：child > sibling > parent.sibling
  if (fiber.child) return fiber.child
  let next: Fiber | null = fiber
  while (next) {
    if (next.sibling) return next.sibling
    next = next.parent
  }
  return null
}

function createDom(fiber: Fiber) {
  const dom: any = fiber.type === 'TEXT_ELEMENT'
    ? document.createTextNode('')
    : document.createElement(fiber.type as string)
  updateDom(dom, { children: [] }, fiber.props)   // 新建时 prev 为空 props
  return dom
}

// 把 props 写到 DOM 上：先清旧事件/旧属性，再写新事件/新属性
// v2 的 UPDATE 分支复用同一个函数，只是 prev 换成上一版 props
function updateDom(dom: any, prev: Props, next: Props) {
  Object.keys(prev).filter(k => k !== 'children').forEach(name => {
    if (name.startsWith('on')) {
      dom.removeEventListener(name.toLowerCase().slice(2), prev[name])
    } else if (!(name in next)) {
      dom[name] = ''
    }
  })
  Object.keys(next).filter(k => k !== 'children').forEach(name => {
    if (name.startsWith('on')) {
      dom.addEventListener(name.toLowerCase().slice(2), next[name])
    } else {
      dom[name] = next[name]
    }
  })
}

function reconcileChildren(wipFiber: Fiber, children: Element[]) {
  let prevSibling: Fiber | null = null
  children.forEach((child, i) => {
    const newFiber: Fiber = {
      type: child.type,
      props: child.props,
      dom: null,
      parent: wipFiber,
      child: null,
      sibling: null,
      alternate: null,
      effectTag: 'PLACEMENT',
    }
    if (i === 0) wipFiber.child = newFiber
    else prevSibling!.sibling = newFiber
    prevSibling = newFiber
  })
}
```

**关键点**：**不要在 performUnitOfWork 里挂载 DOM**——挂一半被中断，用户会看到残缺页面。

## 第 3 步 · 一半新树和一半旧树能一起显示吗

### commit 阶段

构建完整棵 wip 后，**一次同步**地把 DOM 全挂上去：

`commitRoot` 同步一口气把整棵 wip 树的变更落 DOM，中途不 yield。找父容器循环 `while (p && !p.dom)` 往上爬，是因为 `<App>` 这类函数组件 fiber 的 `dom` 为 null，子元素得挂到最近的宿主节点或根容器上。只有 PLACEMENT 标签且自身 `dom` 存在才执行 appendChild。

```ts
function commitRoot() {
  commitWork(wipRoot!.child)
  wipRoot = null
}

function commitWork(fiber: Fiber | null) {
  if (!fiber) return
  let parentFiber = fiber.parent
  while (parentFiber && !parentFiber.dom) parentFiber = parentFiber.parent  // 跳过函数组件
  const parentDom = parentFiber!.dom!

  if (fiber.effectTag === 'PLACEMENT' && fiber.dom) {
    parentDom.appendChild(fiber.dom)
  }
  // UPDATE / DELETION 等 v2 再加

  commitWork(fiber.child)
  commitWork(fiber.sibling)
}
```

### 对外 API：render

```ts
function render(el: Element, container: HTMLElement) {
  wipRoot = {
    type: 'HOST_ROOT' as any,
    props: { children: [el] },
    dom: container,
    parent: null, child: null, sibling: null, alternate: null,
  }
  nextUnitOfWork = wipRoot
}

export default { createElement, render }
```

跑 demo（计数器先用回调写死，下一课再实现 hooks）：

```tsx
/** @jsx MiniReact.createElement */
import MiniReact from './mini-react'

const container = document.getElementById('app')!
let n = 0
function rerender() {
  const el = (
    <div>
      <h1>计数: {n}</h1>
      <button onClick={() => { n++; rerender() }}>+1</button>
    </div>
  )
  MiniReact.render(el, container)
}
rerender()
```

打开浏览器，点按钮——计数会加，但**容器里多出一棵新树**：这一版 `reconcileChildren` 一律标 `PLACEMENT`，`commitWork` 只做 `appendChild`，连点两次就叠出三棵树。到这里你写出的是**可中断、可提交的渲染骨架**，还不会复用旧 DOM：UPDATE / DELETION 与按 key 匹配留到 v2 的 Diff 补上。

在教学实现的提交前暂停，核对已创建的节点是否真的接入页面。继续提交后再检查一次。最后保存第一次渲染的树，下一课会用它决定哪些旧节点还可以复用。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 常见错误（用到再查）</summary>

| 现象 | 原因 | 解法 |
| --- | --- | --- |
| JSX 不识别 `MiniReact` | tsconfig `jsx`/`jsxFactory` 没改，或文件没加 `/** @jsx */` 注释 | 二选一加上 |
| 页面渲染一半 | 在 `performUnitOfWork` 里 appendChild | 移到 `commitRoot` |
| children 是字符串报错 | 没把字符串转 TEXT_ELEMENT | `createTextElement` 别忘 |
| 死循环 | sibling/parent 链断了 | 检查 `prevSibling.sibling = newFiber` |

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> "**用过 ≠ 懂**"。本课用 ~300 行代码复刻一个能跑的小 React，
> 直到你能在白板上画出 Fiber 树。

**资源**

- Build your own React (didact)：https://pomb.us/build-your-own-react/
- big-react（卡颂手把手版）：https://github.com/BetaSu/big-react
- React 源码导读：https://react.iamkasong.com/
- React 团队 RFC：https://github.com/reactjs/rfcs

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 为什么需要 Fiber**

Fiber 用哪三个指针遍历整棵树？为什么不用递归？

**自测 2 · 双缓冲在解决什么**

为什么 commit 阶段要一次做完，而 render 阶段可以中断？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 为什么需要 Fiber**

- 直觉：递归渲染一旦开始就无法中断，大组件树会卡住主线程；Fiber 把树变成链表节点，每个节点是一个工作单元，可以暂停、恢复、丢弃。
- 卡点：把 Fiber 当成"更快的虚拟 DOM"；它的核心是调度单位。

**2. 双缓冲在解决什么**

- 直觉：current 是屏幕上正在显示的树，workInProgress 在内存里构建下一棵树，构建完一次性 commit 切换。
- 卡点：边渲染边改真实 DOM 会让用户看到半成品或闪烁；alternate 指向旧节点方便 diff。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- Fiber 架构把递归渲染改成**可中断的链表遍历**：每个 Fiber 节点记录 child/sibling/return 指针，渲染工作可分片执行并在浏览器帧间让出，避免长任务卡死交互。
- 渲染分两阶段：render 阶段（协调，可中断、纯计算、不碰真实 DOM）与 commit 阶段（把变更一次性应用到 DOM，不可中断）。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末 Checklist**

- [ ] 自己实现的 `createElement` 输出对的 Element Tree
- [ ] 跑通递归版 `render`
- [ ] 能口头解释为什么递归 render 会卡
- [ ] 能在白板上画 Fiber 三指针
- [ ] 能写出 `performUnitOfWork` 的"child / sibling / parent" 三档返回
- [ ] 能解释双缓冲（current vs wip）
- [ ] commit 阶段一次性挂载 DOM 跑通
- [ ] 计数器 demo 能提交新树，并能说清为什么旧树没被复用（UPDATE / DELETION 在 v2 补）

</details>

## 本课验收

手画表单、按钮、来源列表对应的元素树，标记首次创建时产生的节点和下一次更新时可能复用的节点。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

把按钮文字从“提问”改为“重试”。树的类型和位置未变，更新器可以复用 form、button、ul，只改文字。若当前教学版本只支持首次挂载，把复用标成下一课的预期。

</details>

---

原作者 Karovia · [W09-手写mini-react-v1](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W09-%E6%89%8B%E5%86%99mini-react-v1.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./50-性能优化.md)　·　[主线目录](./index.md)　·　[下一课 · 52 手写mini-react-v2 →](./52-手写mini-react-v2.md)
