# 42 React入门与JSX

> React 与流式交互　·　主课　·　本课焦点：给每条消息稳定身份　·　含验收约 2.5 小时

## 引子 · 在聊天顶部插入一条消息，原来写给第二条的备注跑到了哪里？

给 A、B、C 三条消息各放一个保存在组件内部的备注框，只给 B 写“待复核”。现在在最前面插入 X。

**学到什么程度**　能从输入、状态和稳定标识解释界面变化。协调过程细节放到第 51–52 课。

## 第 1 步 · 让一条消息先出现在页面上

先用同一个组件显示两条不同的消息。把每条消息看成一份数据，组件根据收到的参数返回这一行的描述。暂时只用一个普通输入框放备注。

### 创建项目（Vite + React 19 + TS）

```bash
pnpm create vite my-app --template react-ts
cd my-app
pnpm install
pnpm dev
```

打开 `http://localhost:5173`，看到旋转 logo 就成功了。

> 没有 pnpm？`npm i -g pnpm` 装一下。或者用 `npm create vite@latest`。

#### 项目结构详解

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

### JSX：HTML 长在 JS 里

```tsx
const el = <h1 className="title">Hello, {name}</h1>
```

这就是 JSX——它**不是 HTML**，是 JS 语法糖。Vite 的 `@vitejs/plugin-react` 默认用 **automatic runtime**，编译成对 `react/jsx-runtime` 的调用（文件里不必 import React）：

```js
import { jsx as _jsx } from 'react/jsx-runtime'
const el = _jsx('h1', { className: 'title', children: ['Hello, ', name] })
```

只有配成 **classic runtime**（tsconfig 里 `"jsx": "react"`，或文件顶部写 `/** @jsx React.createElement */`）才编译成 `React.createElement`：

```js
const el = React.createElement('h1', { className: 'title' }, 'Hello, ', name)
```

#### JSX 五条铁律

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

### 函数组件 vs 类组件

函数组件接收 props 返回 JSX，省去 class、render 和易错的 `this` 绑定。类组件如今主要在维护老代码或写错误边界（Error Boundary）时遇到。重点记 Hook 铁律：只在组件顶层调用，别放进 `if` 或循环——React 按调用顺序对应每个 Hook 的状态，条件调用会让渲染间 Hook 顺序错位，state 全串。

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

### Props：组件的参数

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

#### Children prop

`children` 是写在 `<Card>...</Card>` 开闭标签中间内容的特殊 prop，组件把它渲染在内部指定位置，外壳自己定、内容调用方定（组合思想）。TS 类型标 `React.ReactNode` 以涵盖文字、元素和数组（标窄成 `ReactElement` 传纯文本会报错）。注意 `children` 里的 JSX 是在父组件渲染时先创建好元素对象再传进来的。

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

#### 动手 1：写一个 `<Avatar src size name>` 组件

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

### 一句话理解 React

设点击次数是 0，按钮显示“点击次数 0”。点击一次后，要让界面变成“点击次数 1”。直接操作 DOM 时，你要找到节点并修改文字。用 React 时，组件根据当前数据返回一份界面描述，点击处理函数提交状态更新，React 再根据新描述更新必要的节点。

读下面两段时找出各自把 0 变成 1 的位置。首次渲染和响应点击是两个不同的时刻。

```js
// 在普通网页上运行
const button = document.createElement('button')
let n = 0
button.textContent = '点击次数: 0'
button.addEventListener('click', () => {
  n += 1
  button.textContent = '点击次数: ' + n
})
document.body.appendChild(button)
```

```jsx
// 在 React 项目中渲染 <Counter />
import { useState } from 'react'

export default function Counter() {
  const [n, setN] = useState(0)
  return <button onClick={() => setN(n + 1)}>点击次数: {n}</button>
}
```

组件每次执行都读到这一轮的状态快照。第一次 n 为 0，点击时 `setN(n + 1)` 请求把下一轮的值设为 1。旧回调里的 n 仍然是 0。下一课会用连续两次更新说明为什么这一点很重要。

### 条件渲染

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

<details>
<summary>按需展开 · React 18 / 19 / Server Components 现状</summary>

到 2026 年，主流栈如下：

| 版本 | 关键特性 |
|---|---|
| React 18 (2022) | 并发渲染、Suspense、Automatic Batching |
| React 19 (2024) | `use()` Hook、Actions、Server Components 稳定、表单 hook |
| React Compiler (2024-2025) | 自动 memo，告别 useMemo/useCallback 滥用 |

**Server Components (RSC)**：组件可以"在服务端渲染、不发送 JS 到客户端"。本课不用，主线第 49 课（Next.js）再深入。

**并发渲染**：React 可以"暂停"一个慢渲染去做更紧急的事，让界面不卡。靠 `useTransition` / `useDeferredValue` 触发。

本课只学**客户端 React + 函数组件 + Hook**——这是 90% 项目的基础。

</details>

<details>
<summary>按需展开 · React DevTools</summary>

Chrome 扩展商店搜 "React Developer Tools" 装上。多两个面板：
- **Components**：看组件树、实时改 props/state
- **Profiler**：录一段操作，看哪个组件渲染了几次、多慢

调试 React 必备，**今天就装**。

</details>

## 第 2 步 · 插入一行，旧备注为什么换了主人

在刚建好的项目中用下方整段替换 `src/App.tsx`。先给 B 写“待复核”，再点“插入 X”。这里先借用下一课的 `useState`，只需知道它保存列表，`setIds` 让组件用新列表再画一次。不要手动改源码来模拟插入，重新加载页面可能会丢掉输入。
```tsx
import { useState } from "react"

export default function App() {
  const [ids, setIds] = useState(["A", "B", "C"])
  return <>
    <button onClick={() => setIds(["X", "A", "B", "C"])}>插入 X</button>
    <button onClick={() => setIds(ids.filter(id => id !== "A"))}>删除 A</button>
    <Rows ids={ids} />
  </>
}

function Rows({ ids }: { ids: string[] }) {
  return ids.map((id, index) => (
    <label key={index}>{id}<input defaultValue="" /></label>
  ))
}
```

### 案例推演 · 先预测结果，再看演示

用位置作 key 时，原来第 2 个组件仍在第 2 个位置，显示的消息却成了 A。改用消息 ID 作 key，React 可以在同级列表中找到原来那个 B，即使它已经移到第三位。

### 列表渲染 + key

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

把 `key={index}` 换成 `key={id}`，把 `(id, index)` 改为 `(id)`，刷新后从填写备注开始重做。此时再删除 A，B 的输入应该继续跟着 B。不要让每次渲染临时生成的随机数充当身份。

## 第 3 步 · 如果 B 整行消失，谁替它保存备注

### 组件拆分原则

「**一个组件只做一件事**」——SRP（单一职责）。

判断标准：「**这段 JSX 我能起一个清晰的名字吗？**」能就拆。

判断拆组件看能否起出具体业务名（如 `UserHeader`）或有无独立状态；三行标签也包组件属于过度拆分。回答标题问题：若备注输入框的 state 存在 `B` 内部，`B` 被条件渲染卸载时 state 随之销毁——想让切换后数据还在，要把 `useState` 提升到不会被卸载的共同父组件里（或持久化存储），这就是状态提升。

```tsx
// 坏：UserPage 啥都管
function UserPage() { return <div>{/* 100 行 */}</div> }

// 好：拆开
function UserPage() {
  return <><UserHeader/><UserPosts/><UserFooter/></>
}
```

### 受控 vs 非受控组件

受控用 `value={v}` 让 React state 说了算（输入 → onChange → setState → 回写 value），方便实时校验；非受控写 `defaultValue` 让 DOM 自己存值、用时读 `ref.current.value`，省去每次按键重渲染。两个坑：受控初值别给 undefined（一打字变成 string 触发受控/非受控切换警告）；`defaultValue` 只管首次挂载初值，之后改它输入框不会跟着变。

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

99% 用受控；表单大、性能敏感时用非受控（第 46 课 React Hook Form 就是非受控）。

### 原理推演 · 备注应该保存在行组件里，还是提到父组件？

稳定 key 能帮 React 在重排中识别原来的行。若用户过滤列表使该行真的卸载，局部状态也会消失。取消过滤时使用同一个 key 仍可能得到新实例。若要求备注跨过滤保留，把它放到继续存在的父组件，按消息 ID 存取。若还要求刷新后恢复，就需要更长寿命的存储。

过滤掉 B 再恢复。若产品要求保留备注，就把备注按消息编号存到仍存在的父组件中。换 key 能解决错位，无法让已经卸载的本地状态一直存在。

### 实战：Todo 最简版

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

#### 动手 2：扩展 Todo

加一个"全部完成 / 未完成 / 全部"过滤按钮。

过滤结果别存成第二个 state（双份数据不同步易出 bug），渲染前直接由 `todos` 和 `filter` 现场算出展示数组；按钮高亮用 `filter === 'all'` 条件加 class。注意“未完成筛选”是视图过滤不改数据，与“全部标为已完成”动作不同。自测：切到未完成新增一条应立即出现，把它勾完成后应立即从列表消失。

<details><summary>提示</summary>

新增 `const [filter, setFilter] = useState<'all'|'done'|'todo'>('all')`，渲染前 `todos.filter(...)`。
</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 为什么列表要 key**

在列表头部插入一项，用 index 做 key 会发生什么？

**自测 2 · 为什么不能直接改 state**

解释为什么 `user.name = 'x'; setUser(user)` 不触发渲染，而 `setUser({...user, name: 'x'})` 可以。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 为什么列表要 key**

- 直觉：同层 diff 用 key 判断新旧元素是不是同一个；没有 key 或 key 用下标，插入和排序时会错配 DOM 与状态。
- 卡点：用数组下标当 key，删除中间项后输入框内容串位。

**2. 为什么不能直接改 state**

- 直觉：React 靠引用比较判断是否变化，直接改对象再传回同一个引用不会触发渲染；每次渲染是一次函数执行，state 是那次渲染的快照。
- 卡点：`user.name = 'x'; setUser(user)` 不生效；要产生新对象。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- JSX 是 `React.createElement` 的语法糖，最终生成描述 UI 的普通 JS 对象（虚拟 DOM 元素）；组件名必须大写，`{表达式}` 中不能写语句，`className` 代替 `class`。
- 渲染是**声明式**的：你只描述“状态为 X 时 UI 长什么样”，React 负责比较新旧元素树并更新真实 DOM（协调/Reconciliation）；不要手动操作 DOM 节点来“配合”React。
- 列表渲染必须给稳定 `key`（用业务 id，不要用数组下标）：key 是 React 判断组件身份的依据，下标 key 在插入/删除/排序时会导致状态错位到错误项。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末检查**


**Checklist**

- [ ] 能讲清"声明式 vs 命令式"
- [ ] 用 Vite 起了一个 React-TS 项目
- [ ] 知道 JSX 五条规则
- [ ] 写过 ≥5 个函数组件，会用 Props 和 children
- [ ] 列表渲染懂 key
- [ ] 装好了 React DevTools
- [ ] Todo 实战跑通


**错误清单**

- "Each child should have unique key" → map 没加 key
- "Objects are not valid as a React child" → 直接 `{obj}` 渲对象，要 `{obj.name}`
- 输入框无法输入 → 写了 value 没写 onChange，或 value={undefined}
- `cannot read properties of null` → `useRef` 初始用得太早，加 `?.` 或 `if(ref.current)`


**资源**

- 官方教程（**必读**）：<https://react.dev/learn>
- 中文版：<https://zh-hans.react.dev/>
- 《React 设计原理》关苏 - 进阶
- StackBlitz：<https://stackblitz.com/> 在线练手

</details>

## 本课验收

用 JSX 渲染三条消息，每条有可编辑备注。在列表开头插入新消息，确认旧备注仍跟着原来的消息编号。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

插入后检查 B 仍显示“待复核”，X 和 A 都为空。再删除 A 复查一次。若每次渲染都生成随机 key，原来的备注会跟着组件一同丢失。

</details>

---

原作者 Karovia · [W01-React入门与JSX](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W01-React%E5%85%A5%E9%97%A8%E4%B8%8EJSX.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./41-V8引擎与性能优化.md)　·　[主线目录](./index.md)　·　[下一课 · 43 Hooks、状态快照与副作用 →](./43-Hooks、状态快照与副作用.md)
