# 44 自定义Hook与Context

> React 与流式交互　·　主课　·　本课焦点：清理过期的查询　·　含验收约 2 小时

## 引子 · 用户切走页面后，旧请求还在跑。谁负责收尾？

每次显示工单详情就发起一次查询，从 T1 切换到 T2 时，旧组件可能卸载，也可能只是参数变化。

**学到什么程度**　能判断哪些数据真的共享，哪些只是重复使用一段逻辑。状态库选型可以延后。

## 第 1 步 · 从第一次请求画到第一次清理

只看 T1。组件进入时启动请求，离开时停止接收。现在让组件留在页面，把参数换成 T2。旧请求还能返回，却已经没有写入新页面的资格。

### 案例推演 · 先预测结果，再看演示

让每次 effect 创建自己的 AbortController 和局部有效标记。清理时先把这一次标为失效，再发出取消。即使某个异步步骤不理会取消，写入前也能看见标记。

### useFetch（loading / error / abort）

```tsx
// src/hooks/useFetch.ts
import { useState, useEffect } from 'react'

interface State<T> { data: T | null; loading: boolean; error: Error | null }

// parse 放在组件外，或用稳定的函数引用，避免每次渲染都重新请求
export function useFetch<T>(url: string, parse: (raw: unknown) => T) {
  const [state, setState] = useState<State<T>>({
    data: null, loading: true, error: null,
  })

  useEffect(() => {
    const ctrl = new AbortController()
    let active = true
    setState({ data: null, loading: true, error: null })

    fetch(url, { signal: ctrl.signal })
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json().then((raw: unknown) => parse(raw))
      })
      .then(data => {
        if (active) setState({ data, loading: false, error: null })
      })
      .catch(error => {
        if (!active || error.name === 'AbortError') return
        setState({ data: null, loading: false, error })
      })

    return () => {
      active = false
      ctrl.abort()
    }
  }, [url, parse])

  return state
}
```

先试一个最小解析函数 `function parseCount(x: unknown) { if (typeof x !== 'number') throw Error('需要数字'); return x }`，再用 `useFetch('/count', parseCount)`。让测试端点分别返回数字 3 和字符串 "3"，后者会进入错误分支。这个 Hook 只演示 GET。第 20 课的接口使用 POST，必须另传方法和请求体。第 45 课引入查询缓存后，解析步骤仍需保留。

给成功和失败处理分别设断点。先让 T2 成功，再让 T1 完成。观察 T1 那次调用自己的 `active`，它应该已经变成 false。即使模拟请求忽略取消信号，也没有机会再调用 `setState`。

## 第 2 步 · 两个页面都要查询，哪些逻辑可以搬走

### 什么时候该写自定义 Hook

判断公式：**两个组件里有 ≥3 行 useEffect / useState 写得几乎一样** → 抽成 `useXxx`。

类比：自定义 Hook = 「**逻辑乐高块**」。组件不再为"怎么订阅 / 怎么发请求 / 怎么读 storage"操心，通过 `useFetch(url, parse)` 指定数据地址和解析函数。

**两条命名约定**：
1. 必须以 `use` 开头（让 ESLint 能识别 Hook 规则）
2. 返回值要么是数组（位置无歧义时，模仿 useState），要么是对象（多个值时，避免顺序错）

```tsx
// 返回数组：字段少、位置无歧义（本课 useLocalStorage 就是这种）
const [theme, setTheme] = useLocalStorage('theme', 'light')

// 返回对象：字段多，按名字取（本课 useFetch 返回 { data, loading, error }）
const { data, loading, error } = useFetch(url, parse)
```

### useDebounce

`useDebounce` 内部用 state 存防抖值，effect 在 `value`/`delay` 变化时开定时器、返回 `clearTimeout` 清理——连续输入时上次的清理先跑取消旧表，停手满 delay 才更新 `dq`，外层请求 effect 依赖 `[dq]` 故只发一次。回答正文实验：两个组件各调一次 `useDebounce` 互不影响，因为 Hook 复用的是逻辑，每次调用都各自建一份独立 state 和定时器。

```tsx
// src/hooks/useDebounce.ts
import { useState, useEffect } from 'react'

export function useDebounce<T>(value: T, delay = 300): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(id)
  }, [value, delay])
  return debounced
}
```

```tsx
const [q, setQ] = useState('')
const dq = useDebounce(q, 400)
useEffect(() => { /* 用 dq 发请求 */ }, [dq])
```

把请求的建立、取消与状态更新收进一个 Hook。调用两次，给其中一个换参数，观察另一个是否也发起请求。共用函数和共用一份状态是两个决定。

### 原理推演 · 两个组件调用同一个 Hook，会共用输入框内容吗？

如果 useDraft 内部创建 useState，两个组件各调一次就有两份状态。把函数抽到同一文件不会合并它们。若编辑器和预览必须同步，在共同父组件只调用一次，再把返回值往下传。层次很深时用 Context 传递同一份值，状态仍需有明确的所有者。

### useLocalStorage

把 `useState` 持久化到 localStorage。

惰性 `useState` 首次读 localStorage，`try/catch` 包 `JSON.parse` 防脏数据首屏白屏回退默认值；effect 负责写回。`as const` 把返回锁成元组保证 setter 类型精确。三边界：SSR 无 `localStorage` 会报 ReferenceError（判 `typeof window`）；跨标签同步需监听 `storage` 事件；别存敏感 token。

```tsx
// src/hooks/useLocalStorage.ts
import { useState, useEffect } from 'react'

export function useLocalStorage<T>(key: string, initial: T) {
  const [value, setValue] = useState<T>(() => {
    const raw = localStorage.getItem(key)
    if (raw === null) return initial
    try { return JSON.parse(raw) as T } catch { return initial }
  })

  useEffect(() => {
    localStorage.setItem(key, JSON.stringify(value))
  }, [key, value])

  return [value, setValue] as const
}
```

使用：

```tsx
const [theme, setTheme] = useLocalStorage<'light'|'dark'>('theme', 'light')
```

刷新后 theme 还在。

### useEventListener

绑监听器、自动解绑：

```tsx
// src/hooks/useEventListener.ts
import { useEffect, useRef } from 'react'

export function useEventListener<K extends keyof WindowEventMap>(
  event: K,
  handler: (e: WindowEventMap[K]) => void,
  target: Window | HTMLElement = window,
) {
  const saved = useRef(handler)
  useEffect(() => { saved.current = handler }, [handler])

  useEffect(() => {
    const listener = (e: any) => saved.current(e)
    target.addEventListener(event, listener)
    return () => target.removeEventListener(event, listener)
  }, [event, target])
}
```

用 `useRef` 存 handler 是为了「**handler 变化不触发解绑**」。

```tsx
useEventListener('keydown', e => { if (e.key === 'Escape') onClose() })
```

<details>
<summary>按需展开 · useMediaQuery</summary>

响应式断点：

```tsx
// src/hooks/useMediaQuery.ts
import { useState, useEffect } from 'react'

export function useMediaQuery(query: string) {
  const [match, setMatch] = useState(() => window.matchMedia(query).matches)
  useEffect(() => {
    const mql = window.matchMedia(query)
    const onChange = () => setMatch(mql.matches)
    mql.addEventListener('change', onChange)
    return () => mql.removeEventListener('change', onChange)
  }, [query])
  return match
}
```

```tsx
const isMobile = useMediaQuery('(max-width: 768px)')
```


**动手 1：写 `useToggle`**


要求：返回 `[value, toggle, setTrue, setFalse]`。

**答案**

```tsx
import { useState, useCallback } from 'react'
export function useToggle(initial = false) {
  const [v, setV] = useState(initial)
  const toggle = useCallback(() => setV(x => !x), [])
  const setTrue = useCallback(() => setV(true), [])
  const setFalse = useCallback(() => setV(false), [])
  return [v, toggle, setTrue, setFalse] as const
}
```

</details>

## 第 3 步 · 当两个页面确实需要看同一份信息

### Context = 跨层传值（再讲一次）

Context 默认 null 代表没包 Provider，`useCtx` 里检查抛错既提示清晰又帮 TS 把返回类型从 `Value | null` 收窄成 `Value`，调用方免判空。细节：若合法值可能是 `0`、`''` 或 `false`，`if (!v)` 会误杀——改用 `undefined` 做默认值并判 `v === undefined`。

```tsx
const Ctx = createContext<Value | null>(null)

function useCtx() {
  const v = useContext(Ctx)
  if (!v) throw new Error('必须在 Provider 内使用')
  return v
}
```

`useCtx` 自定义 hook 是经典模式——把"必须在 Provider 内"的检查塞进去，使用方不用每次写。

### Context 性能陷阱

⚠️ **Provider 的 value 引用变 → 所有消费者都重渲染**。

错误：

```tsx
// 每次 Layout 重渲染都生成新对象
<ThemeCtx.Provider value={{ theme, setTheme }}>
```

正确：

```tsx
const value = useMemo(() => ({ theme, setTheme }), [theme])
return <ThemeCtx.Provider value={value}>...</ThemeCtx.Provider>
```

#### 拆分 Context

读得多的"值"和读得少的"setter"分开：

Context 的 Provider value 引用一变，所有订阅该 Context 的组件都重渲，哪怕某组件只用了里面的 setter。拆成 ValueCtx 和 SetterCtx 后，只订阅 SetterCtx 的按钮在切主题时不重渲——因为 useState 的 setter 引用跨渲染天然稳定。Provider 给 SetterCtx 直接传稳定的 `setTheme` 即可。

```tsx
const ThemeValueCtx = createContext<'light'|'dark'>('light')
const ThemeSetterCtx = createContext<(t: 'light'|'dark') => void>(() => {})
```

只读组件订阅 Value，按钮组件订阅 Setter——切主题不会让按钮重渲。

#### use-context-selector

更精细：选 Context 中的某个字段，字段没变就不重渲：

```bash
pnpm add use-context-selector
```

```tsx
import { useContextSelector } from 'use-context-selector'
const theme = useContextSelector(Ctx, v => v.theme)   // 只订阅 theme
```

判断：**Context value 字段超过 3 个 + 字段更新频率不一样** → 用 selector 或 Zustand（第 45 课）。

让用户名从同一个 Provider 读，输入草稿仍各自保存。只改草稿时检查另一个输入框，只换用户时检查两个页面。两次测试应体现不同的共享范围。

### Auth Context 实战

```tsx
// src/context/AuthContext.tsx
import { createContext, useContext, useMemo, useState } from 'react'

interface User { id: string; name: string }
interface Ctx {
  user: User | null
  login: (name: string, pwd: string) => Promise<void>
  logout: () => void
}
const AuthCtx = createContext<Ctx | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem('user')
    return raw ? JSON.parse(raw) : null
  })

  const value = useMemo<Ctx>(() => ({
    user,
    login: async (name, pwd) => {
      // 真实项目走 API
      await new Promise(r => setTimeout(r, 500))
      const u = { id: '1', name }
      setUser(u)
      localStorage.setItem('user', JSON.stringify(u))
    },
    logout: () => {
      setUser(null)
      localStorage.removeItem('user')
    },
  }), [user])

  return <AuthCtx.Provider value={value}>{children}</AuthCtx.Provider>
}

export const useAuth = () => {
  const v = useContext(AuthCtx); if (!v) throw new Error('AuthProvider missing')
  return v
}
```

<details>
<summary>按需展开 · Theme Context 实战（暗黑模式）</summary>

```tsx
// src/context/ThemeContext.tsx
import { createContext, useContext, useMemo, useEffect } from 'react'
import { useLocalStorage } from '../hooks/useLocalStorage'

type Theme = 'light' | 'dark'
interface Ctx { theme: Theme; toggle: () => void }
const ThemeCtx = createContext<Ctx | null>(null)

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useLocalStorage<Theme>('theme', 'light')

  useEffect(() => {
    document.documentElement.dataset.theme = theme
  }, [theme])

  const value = useMemo<Ctx>(() => ({
    theme,
    toggle: () => setTheme(t => t === 'light' ? 'dark' : 'light'),
  }), [theme, setTheme])

  return <ThemeCtx.Provider value={value}>{children}</ThemeCtx.Provider>
}

export function useTheme() {
  const v = useContext(ThemeCtx)
  if (!v) throw new Error('useTheme must be inside ThemeProvider')
  return v
}
```

CSS：

```css
:root[data-theme='light'] { --bg: #fff; --fg: #111; }
:root[data-theme='dark']  { --bg: #111; --fg: #eee; }
body { background: var(--bg); color: var(--fg); }
```

按钮：

```tsx
function ThemeToggle() {
  const { theme, toggle } = useTheme()
  return <button onClick={toggle}>{theme === 'light' ? '🌙' : '☀️'}</button>
}
```

</details>

<details>
<summary>按需展开 · i18n Context 实战</summary>

```tsx
// src/context/I18nContext.tsx
import { createContext, useContext, useMemo } from 'react'
import { useLocalStorage } from '../hooks/useLocalStorage'

const dict = {
  zh: { hello: '你好', logout: '退出' },
  en: { hello: 'Hello', logout: 'Logout' },
}
type Lang = keyof typeof dict
type Key = keyof typeof dict['zh']

interface Ctx { lang: Lang; setLang: (l: Lang) => void; t: (k: Key) => string }
const I18nCtx = createContext<Ctx | null>(null)

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLang] = useLocalStorage<Lang>('lang', 'zh')
  const value = useMemo<Ctx>(() => ({
    lang, setLang,
    t: (k) => dict[lang][k],
  }), [lang, setLang])
  return <I18nCtx.Provider value={value}>{children}</I18nCtx.Provider>
}

export const useI18n = () => {
  const v = useContext(I18nCtx); if (!v) throw new Error('I18nProvider missing')
  return v
}
```

正式项目用 **react-i18next** 或 **lingui**——这里只学原理。

</details>

<details>
<summary>按需展开 · 综合实战：mini App</summary>

把三个 Context 套起来。

```tsx
// src/main.tsx
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { ThemeProvider } from './context/ThemeContext'
import { I18nProvider } from './context/I18nContext'
import { AuthProvider } from './context/AuthContext'
import App from './App'
import './index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider>
      <I18nProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </I18nProvider>
    </ThemeProvider>
  </StrictMode>,
)
```

```tsx
// src/App.tsx
import { useState } from 'react'
import { useTheme } from './context/ThemeContext'
import { useI18n } from './context/I18nContext'
import { useAuth } from './context/AuthContext'

export default function App() {
  const { theme, toggle } = useTheme()
  const { lang, setLang, t } = useI18n()
  const { user, login, logout } = useAuth()
  const [name, setName] = useState('')

  return (
    <div style={{ padding: 24 }}>
      <header style={{ display: 'flex', gap: 12 }}>
        <button onClick={toggle}>{theme === 'light' ? '🌙' : '☀️'}</button>
        <select value={lang} onChange={e => setLang(e.target.value as any)}>
          <option value="zh">中</option>
          <option value="en">EN</option>
        </select>
        {user
          ? <><span>{t('hello')}, {user.name}</span><button onClick={logout}>{t('logout')}</button></>
          : (
            <>
              <input value={name} onChange={e => setName(e.target.value)} placeholder="name" />
              <button onClick={() => login(name, '')}>Login</button>
            </>
          )}
      </header>
      <main><h1>{t('hello')}</h1></main>
    </div>
  )
}
```

🎉 一个能切换主题、切换语言、登录登出的 mini App 就完工了——刷新页面状态都还在。


**动手 2**


加一个 `<RequireAuth>{children}</RequireAuth>` 组件：未登录时显示 "请先登录"。

**答案**

```tsx
import { useAuth } from './context/AuthContext'
export function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user } = useAuth()
  if (!user) return <p>请先登录</p>
  return <>{children}</>
}
```

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 自定义 Hook 不共享状态**

两个组件都调用 useLocalStorage('theme')，修改一个另一个会立刻变吗？为什么？

**自测 2 · Context 为什么会引起多余渲染**

Context 里放 `{user, setUser}` 对象、每次渲染都新建，会发生什么？怎么优化？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 自定义 Hook 不共享状态**

- 直觉：自定义 Hook 只是把逻辑抽出来复用，每个组件调用都有自己独立的一份 state。
- 卡点：以为两个组件用同一个 useFetch 就共享数据；共享要提升状态或放 Context 与 store。

**2. Context 为什么会引起多余渲染**

- 直觉：Provider 的 value 引用变化会通知所有消费者重渲染；每次父组件渲染都新建对象就会一直变。
- 卡点：把频繁变化的值和稳定值放同一个 Context；用 memo 稳定 value 或拆分 Context。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 自定义 Hook 是**复用状态逻辑**的函数（以 `use` 开头、内部调用其他 Hook），不是复用 UI；每次调用都是独立的闭包与状态副本，不要在 Hook 之间共享可变模块级变量。
- Context 解决跨层级传值，但每次 Provider 的 `value` 引用变化会让所有消费者重渲染：用稳定引用（`useMemo`）或拆分 Context；高频变化的状态不适合放 Context，考虑专门状态库。
- 跨组件共享异步数据应交给服务端状态库（如 TanStack Query）处理缓存、重试、失效与乐观更新，不要手写 `useEffect + fetch` 大杂烩。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末检查**


**Checklist**

- [ ] 写过 ≥3 个自定义 Hook
- [ ] 能解释 Context 值变化何时触发更新，并用测量决定是否稳定引用
- [ ] 会拆分 Context 优化性能
- [ ] 跑通 Theme + i18n + Auth 三件套
- [ ] 理解"什么逻辑该抽 Hook，什么不该"


**错误清单**

- "Cannot find Context" → 忘记用 Provider 包，或者 Provider 在子树外
- 切主题后出现意外重渲染，先区分主题值确实改变和无关状态导致的新对象。useMemo 只能避免后者的一部分开销。
- 自定义 Hook 不工作 → 没以 use 开头，或写在条件里
- 自定义 Hook 死循环 → 依赖数组里放了"每次新引用"的对象


**资源**

- usehooks-ts：<https://usehooks-ts.com/> 现成 hook 仓库（学过原理后可以直接用）
- react-i18next：<https://react.i18next.com/>
- use-context-selector：<https://github.com/dai-shi/use-context-selector>

</details>

## 本课验收

把请求状态封装成 Hook。让组件先卸载、请求再完成，确认取消和清理生效，用户不会看到多余错误。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

请求挂起时换工单，再完成旧请求。新页应保留 T2，取消不显示网络错误。卸载场景还要检查传入请求的 signal 已经 aborted，光看页面消失无法证明清理生效。

</details>

---

原作者 Karovia · [W03-自定义Hook与Context](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W03-%E8%87%AA%E5%AE%9A%E4%B9%89Hook%E4%B8%8EContext.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./43-Hooks、状态快照与副作用.md)　·　[主线目录](./index.md)　·　[下一课 · 45 状态管理与数据获取 →](./45-状态管理与数据获取.md)
