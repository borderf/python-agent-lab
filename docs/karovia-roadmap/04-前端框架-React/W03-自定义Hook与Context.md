# W03 自定义 Hook 与 Context

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W03-%E8%87%AA%E5%AE%9A%E4%B9%89Hook%E4%B8%8EContext.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

## 原理主线（先读这里）

本章 5 个原理深挖按 3 个阶段递进：先厘清"共享逻辑不共享状态"，再用三个自定义 Hook 处理时序问题，最后处理跨层传播。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 抽象边界 | 自定义 Hook 复用了什么，没复用什么？ | [自定义 Hook 的本质：共享逻辑，不共享状态](#原理深挖-1--自定义-hook-的本质共享逻辑不共享状态) |
| 2 时序与竞态 | 延迟、取消、最新回调各靠什么机制？ | [useDebounce：清理函数链与每轮渲染的快照](#原理深挖-2--usedebounce清理函数链与每轮渲染的快照) → [useFetch：竞态与 AbortController 的两层防线](#原理深挖-3--usefetch竞态与-abortcontroller-的两层防线) → [useEventListener：useRef 与最新 handler 模式](#原理深挖-4--useeventlisteneruseref-与最新-handler-模式) |
| 3 跨层传播 | Context 为什么能让深层组件收到更新？ | [Context 传播：value 按引用判等，通知绕过 memo](#原理深挖-5--context-传播value-按引用判等通知绕过-memo) |

深挖 1 的边界（逻辑共享、状态隔离）是后四块的前提：每个 Hook 调用都有自己的槽位。深挖 2–4 分别是"清理函数、取消信号、ref 通道"三种时序武器；深挖 5 把同样的引用判等规则搬到跨层通知上。

---

## 0. 什么时候该写自定义 Hook

判断公式：**两个组件里有 ≥3 行 useEffect / useState 写得几乎一样** → 抽成 `useXxx`。

类比：自定义 Hook = 「**逻辑乐高块**」。组件不再为"怎么订阅 / 怎么发请求 / 怎么读 storage"操心，调用一句 `useFetch(url)` 即可。

**两条命名约定**：
1. 必须以 `use` 开头（让 ESLint 能识别 Hook 规则）
2. 返回值要么是数组（位置无歧义时，模仿 useState），要么是对象（多个值时，避免顺序错）

```tsx
// 推荐
const [data, loading] = useFetch(url)        // 简单
const { data, loading, error, refetch } = useFetch(url)  // 字段多
```

---

<!-- course-supplement: 0. 什么时候该写自定义 Hook -->
### 原理深挖 1 · 自定义 Hook 的本质：共享逻辑，不共享状态

**问题**：两个组件都调用 `useFetch(url)`，它们拿到的是同一份 data 和 loading 吗？自定义 Hook 号称"逻辑乐高块"，那这块积木是全局单例吗？为什么它必须以 `use` 开头、又不能写在 if 里？

**机制推导**：自定义 Hook 就是普通函数，特殊之处只在函数体里调用了 useState、useEffect 等内置 Hook。React 不把状态存在"函数里"，而是存在每个组件实例自己的状态表中——当前实现是挂在 fiber 节点（React 内部代表组件实例的工作单元）上的有序槽位链表。渲染时先把"当前实例"指针指向该组件再执行函数体；每次调用 useState，按顺序从状态表领一个槽位。所以同一个 useXxx 被两个组件调用时，共享的只有代码，状态分别登记在两份状态表里——"共享逻辑、不共享状态"由存储结构直接决定。

由此也能推出两条规矩的真实理由。状态按调用顺序匹配：首次渲染按顺序建槽，后续渲染按同样顺序读回；把 Hook 写进条件分支，某次渲染少调用一个，后面槽位整体错位，状态就张冠李戴——"不能放在条件/循环里"是顺序匹配的硬性要求。`use` 前缀则是给 ESLint 插件和 DevTools 的静态命名契约，让工具检查"这个函数遵守 Hook 规则"，运行时不会因前缀做特殊分支。

如果确实想跨组件共享状态，Hook 机制本身做不到——要么提升到共同祖先再用 Context 下发（第 6、7 节），要么放进外部 store（W04）。在自定义 Hook 里写模块级变量才是真正的全局共享，但那是 JS 模块单例在起作用，与 Hook 机制无关。

**对照实验**：用纯 JS 模拟"当前实例 + 有序槽位"的存储结构，验证独立、累积与真共享三种情况。这是机制模拟，不是真实 React。

```javascript
// 机制模拟：React 按「当前组件实例 + 调用顺序」保存 Hook 状态
let current = null;                      // 当前正在渲染的实例
function useState(initial) {
  const inst = current, i = inst.cursor++;
  if (inst.slots.length <= i) inst.slots.push(initial);   // 首次渲染建槽
  const set = v => { inst.slots[i] = typeof v === 'function' ? v(inst.slots[i]) : v; };
  return [inst.slots[i], set];
}
function useCounter() {                  // 自定义 Hook 只是普通函数
  const [n, setN] = useState(0);
  return [n, () => setN(x => x + 1)];
}
function render(inst, hookFn) {          // 渲染 = 指向实例、归零游标、执行函数体
  current = inst; inst.cursor = 0;
  const out = hookFn();
  current = null;
  return out;
}
const A = { slots: [], cursor: 0 }, B = { slots: [], cursor: 0 };
render(A, useCounter)[1]();              // A 自增两次
render(A, useCounter)[1]();
console.log('A =', render(A, useCounter)[0], 'B =', render(B, useCounter)[0]);
let moduleShared = 0;                    // 模块级变量：这才是真共享
function useModuleCount() { return ++moduleShared; }
render(A, useModuleCount);
console.log('moduleShared =', render(B, useModuleCount));
```

```text
A = 2 B = 0
moduleShared = 2
```

实例 A 自增两次后重渲染读到 2，B 仍是 0——同一个 useCounter，两份独立状态；moduleShared 却跨实例累积，说明模块级变量才是真共享。

**边界与常见误解**：最常见的误解是以为多个组件调用同一个自定义 Hook 会"共用状态"——实际每个实例各有一份，N 个实例就有 N 份状态、N 份副作用（useFetch 会发 N 个请求）。"槽位链表"是当前实现细节，框架的稳定承诺是"状态按实例隔离、按调用顺序匹配"。另外，别用返回模块级对象来"共享状态"：那绕过了 React 的更新通知，状态改了视图也不刷新。

**对应基础知识**：本节判断公式与两条命名约定的机制解释；"工厂调用产生独立状态"的同构结构见 JS W03 闭包与作用域的 makeCounter；共享状态的 Context 路线见 [6. Context = 跨层传值（再讲一次）](#6-context--跨层传值再讲一次) 与 [7. Context 性能陷阱](#7-context-性能陷阱)（原理深挖 5）；内置 Hook 全集与规则前向引用 W02 Hooks 全集。

<!-- /course-supplement -->

## 1. useLocalStorage

把 `useState` 持久化到 localStorage。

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

---

## 2. useDebounce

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

---

<!-- course-supplement: 2. useDebounce -->
### 原理深挖 2 · useDebounce：清理函数链与每轮渲染的快照

**问题**：连续打字时，为什么只有停下来之后的最后一次输入会触发请求？前面设置的那些 setTimeout 都去哪儿了？effect 里读到的 value，为什么恰好是"那一轮渲染"的值而不是最新值？

**机制推导**：先确立两个事实。第一，每次渲染都产生一组新的状态快照，那一轮写出的 effect 函数是一个闭包（携带出生环境变量的函数），捕获的是那一轮的 value——之后状态再变，这个 effect 里读到的仍是当轮旧值。第二，提交完成后 React 用 Object.is（与 === 几乎相同、但认为 NaN 等于自身的比较）逐项对比依赖数组，任何一项变化，就先执行上一次 effect 返回的清理函数（cleanup），再执行新的 effect。清理不只在卸载时跑，"下一次执行之前"同样是固定时机。

把这两个事实套进 useDebounce：value 每变一次就触发一轮新 effect——先 clearTimeout 取消上一轮设的定时器（上一轮的 setDebounced 永远没机会执行），再 setTimeout 为"本轮的 value"设一个新定时器。连续输入时，每一轮的定时器都在到期前被下一轮取消，相当于不停把闹钟往后拨；只有输入停下，最后一轮的定时器才完整走完 delay，setDebounced(value) 把最后一轮的值写进状态，进而触发下游发请求的 effect。所以防抖的本质是"重置计时"，而 React 的清理链恰好提供了重置时机，不需要任何额外的全局定时器变量。

**对照实验**：用手动推进的假时钟模拟"先清理上一轮、再执行本轮"的提交序列，并对照不清理的写法。这是机制模拟，不依赖真实时间，输出确定。

```javascript
// 机制模拟：假时钟 + 「先清理上一轮，再执行本轮」的 effect 提交序列
let now = 0, nextId = 1; const timers = new Map();
const setTimeoutSim = (fn, ms) => { const id = nextId++; timers.set(id, { at: now + ms, fn }); return id; };
const clearTimeoutSim = id => timers.delete(id);
function advance(to) {                   // 把时钟拨到 to，按到期顺序触发定时器
  for (;;) {
    let best = null;
    for (const [id, t] of timers) if (t.at <= to && (!best || t.at < best.at)) best = { id, at: t.at, fn: t.fn };
    if (!best) break;
    now = best.at; timers.delete(best.id); best.fn();
  }
  now = to;
}
const fired = []; let cleanup = null;
function commit(value) {                 // 模拟 value 变化后的一次 effect 提交
  if (cleanup) cleanup();                // 先取消上一轮的定时器
  const id = setTimeoutSim(() => fired.push(value), 300);
  cleanup = () => clearTimeoutSim(id);
}
commit('a'); advance(100);               // 连续输入，间隔 100ms < 300ms
commit('ab'); advance(200);
commit('abc'); advance(600);
console.log('有清理:', fired.join(','));
const fired2 = [];
function commitNoCleanup(value) { setTimeoutSim(() => fired2.push(value), 300); }
commitNoCleanup('x'); commitNoCleanup('xy');
advance(1000);
console.log('无清理:', fired2.join(','));
```

```text
有清理: abc
无清理: x,xy
```

有清理时只有 abc 存活到到期；无清理时每轮定时器都到期触发——那不是防抖，是延迟批量触发。

**边界与常见误解**：忘记返回清理函数是最常见的 bug：定时器越积越多，每次输入都会在 delay 后触发一次。还有两个边界值得知道：delay 也在依赖数组里，所以修改 delay 同样会重置计时，这是合理行为但要有预期；effect 读的是当轮快照而非最新值，若想在触发时刻读最新值，要用第 4 节的 ref 模式。防抖是"只执行最后一次"，节流是"每段间隔至多执行一次"，两者目标不同，不要混用。"清理先于下一次 effect 执行"是框架承诺，依赖比较与调度的具体算法属于实现细节。

**对应基础知识**：本节代码的机制解释；同一条清理链用于取消请求见 [3. useFetch（loading / error / abort）](#3-usefetchloading--error--abort)（原理深挖 3）；闭包快照与活绑定的区分见 JS W03 闭包与作用域；定时器背后的事件循环与宏任务调度前向引用 JS W05 异步与事件循环。

<!-- /course-supplement -->

## 3. useFetch（loading / error / abort）

```tsx
// src/hooks/useFetch.ts
import { useState, useEffect } from 'react'

interface State<T> { data: T | null; loading: boolean; error: Error | null }

export function useFetch<T>(url: string) {
  const [state, setState] = useState<State<T>>({
    data: null, loading: true, error: null,
  })

  useEffect(() => {
    const ctrl = new AbortController()
    setState({ data: null, loading: true, error: null })

    fetch(url, { signal: ctrl.signal })
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json() as Promise<T>
      })
      .then(data => setState({ data, loading: false, error: null }))
      .catch(error => {
        if (error.name === 'AbortError') return
        setState({ data: null, loading: false, error })
      })

    return () => ctrl.abort()
  }, [url])

  return state
}
```

> 真实项目优先用 W04 的 **TanStack Query**，缓存、重试、并发都帮你处理了。这个 hook 是"懂原理"用的。

---

<!-- course-supplement: 3. useFetch（loading / error / abort） -->
### 原理深挖 3 · useFetch：竞态与 AbortController 的两层防线

**问题**：快速切换 url 时，页面为什么可能显示旧 url 的数据？`ctrl.abort()` 到底中止了什么？catch 里为什么要专门放走 AbortError，而不是把它当错误显示出来？

**机制推导**：fetch 是异步的：请求发出的顺序不等于响应到达的顺序。旧 url 的请求可能慢、新 url 的请求可能快，如果只做"响应到了就写状态"，晚到的旧响应就会覆盖新数据——这种结果取决于到达时序的错误叫竞态（race condition）。React 的清理时机提供了第一层防线：url 变化时，先执行上一轮 effect 的清理函数再跑新 effect，也就是 `ctrl.abort()`。AbortController 是一个取消信号对象：把它的 signal 传给 fetch，调用 abort() 后，fetch 会以名为 AbortError 的错误拒绝（reject），底层请求也被取消。

第二层防线在 catch 里：`if (error.name === 'AbortError') return`。被取消是我们主动发起的预期动作，不是请求失败——少了这个判断，每次切换 url 都会往 error 状态里写一条"取消错误"，界面闪出报错。还要注意：abort 并不绝对保证旧响应永不到达（取消信号的传递有时差，服务器可能已处理完），所以严谨的实现还会加"忽略标志"：清理函数里把局部变量 ignored 置 true，回调写状态前先检查，彻底丢弃过期响应。本节 useFetch 依靠 abort 加 AbortError 过滤，W04 的 TanStack Query 则内置了更完整的竞态处理。

**对照实验**：手动控制响应到达顺序（旧请求慢、新请求快），对比有无清理时的最终状态。这是机制模拟，只建模状态写入这一侧，不模拟真实网络。

```javascript
// 机制模拟：请求挂起在队列里，响应到达顺序由我们手动决定
function simulate(withCleanup) {
  let state = { url: null, data: null };
  const inflight = [];
  let cleanup = null;
  function request(url) {
    if (cleanup) cleanup();              // url 变化：先清理上一轮
    const req = { url, aborted: false };
    cleanup = withCleanup ? () => { req.aborted = true; } : null;
    inflight.push(req);
  }
  function respond(req, data) {          // 响应到达
    if (req.aborted) return;             // 已中止：忽略（对应 AbortError 分支）
    state = { url: req.url, data };
  }
  request('/a'); request('/b');          // 快速切换 url
  const [a, b] = inflight;
  respond(b, 'B数据'); respond(a, 'A数据'); // b 先回，a 后回
  return state;
}
console.log('无清理:', JSON.stringify(simulate(false)));
console.log('有清理:', JSON.stringify(simulate(true)));
```

```text
无清理: {"url":"/a","data":"A数据"}
有清理: {"url":"/b","data":"B数据"}
```

无清理时晚到的 A 响应覆盖了 B；有清理时旧请求被标记中止，其响应被直接忽略，状态停留在 B。

**边界与常见误解**：abort 是"取消"不是"回滚"——对非幂等的写请求，服务器可能已经执行完毕，客户端取消不会撤销服务端副作用。清理只在依赖变化或组件卸载时跑，不是每次渲染都跑；url 不变就不会重发请求。React 18 起卸载后 setState 不再警告，但竞态依然存在，别把"不报警告"当成"没有问题"。"清理先于下一次 effect"是框架承诺，abort 如何取消底层连接则是浏览器实现细节。

**对应基础知识**：本节 loading/error/abort 三件套的机制解释；同一条清理链见 [2. useDebounce](#2-usedebounce)（原理深挖 2）；Promise 的状态与异步错误传播前向引用 JS W05 异步与事件循环；生产级缓存、重试与竞态处理前向引用 W04 TanStack Query。

<!-- /course-supplement -->

## 4. useEventListener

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

---

<!-- course-supplement: 4. useEventListener -->
### 原理深挖 4 · useEventListener：useRef 与最新 handler 模式

**问题**：传给 useEventListener 的箭头函数每次渲染都是新建的，为什么监听器没有不停地解绑重绑？直接把 handler 放进依赖数组不行吗？useRef 和 useState 到底差在哪里？

**机制推导**：useRef 同样在实例状态表里占一个槽位，但它存的是一个可变对象 `{ current }`——同一实例的每次渲染拿到的都是同一个对象，引用永远稳定。这是它与 useState 的本质区别：写状态会触发重渲染，写 ref.current 只是改一个普通对象属性，React 不感知、不重渲。所以 ref 适合存"需要跨渲染存活、但不需要驱动视图"的实例变量。

本节的两个 effect 正是利用这个性质分工。第一个 effect 依赖 [handler]，唯一工作是每轮把最新 handler 写进 saved.current，它不绑事件；第二个 effect 依赖 [event, target]，只在这两者变化时才解绑重绑，绑上去的是一个稳定的包装函数 `e => saved.current(e)`。事件触发那一刻，包装函数现场读取 ref.current，执行的永远是最新 handler。若把 handler 直接放进第二个 effect 的依赖，每轮渲染的新函数引用都会触发解绑重绑——功能上正确但白白浪费，解绑与重绑之间还存在丢事件的时间窗口。这种"绑定稳定指针、内容另行更新"的手法，社区称为 latest-ref 模式。

**对照实验**：模拟"ref 跨渲染是同一对象、包装函数现场读 current"，并对照直接绑定快照函数的写法。这是机制模拟。

```javascript
// 机制模拟：同一实例的 useRef 每次渲染返回同一个 { current } 对象
function makeInstance() {
  const ref = { current: null };         // 实例状态表里的 ref 槽位
  let bound = null;
  return {
    useRef: () => ref,                   // 每次渲染都返回同一对象
    render(handler) { ref.current = handler; },          // effect 1：同步最新 handler
    bind() { if (!bound) bound = () => ref.current(); }, // effect 2：只绑一次稳定包装
    bindSnapshot(handler) { bound = handler; },          // 对照组：直接绑本轮函数
    dispatch() { bound(); },
  };
}
const inst = makeInstance();
const refBefore = inst.useRef();
let log = [];
for (let round = 1; round <= 3; round++) {
  inst.render(() => log.push('最新handler round=' + round));
}
inst.bind(); inst.dispatch();
console.log(log.join(''), '| ref 同一对象:', inst.useRef() === refBefore);
const inst2 = makeInstance(); log = [];
inst2.bindSnapshot(() => log.push('快照handler round=1'));
for (let round = 2; round <= 3; round++) {
  inst2.render(() => log.push('最新handler round=' + round));
}
inst2.dispatch();
console.log(log.join(''));
```

```text
最新handler round=3 | ref 同一对象: true
快照handler round=1
```

ref 版执行的是第 3 轮的最新 handler；快照版永远停在第 1 轮——闭包快照与活引用的差别，正是这两种模式的分水岭。

**边界与常见误解**：别把"需要显示在视图上"的数据放进 ref——写它不触发渲染，视图不会更新，那是状态的工作。读写 ref 应放在 effect 或事件回调里，而不是渲染期间，否则并发渲染下可能读到中间值。另外，"handler 变化不触发解绑"是这个模式的设计选择，不是 React 的承诺——event 或 target 变化时照样重绑。引用稳定的思路与 useMemo 缓存 Context value 同构（原理深挖 5）：一个稳定函数引用，一个稳定对象引用。

**对应基础知识**：本节两个 effect 分工的机制解释；useRef 与 useState 的完整对照前向引用 W02 Hooks 全集；闭包快照与活绑定见 JS W03 闭包与作用域；同一"引用稳定"主题在 Context 上的应用见 [7. Context 性能陷阱](#7-context-性能陷阱)（原理深挖 5）。

<!-- /course-supplement -->

## 5. useMediaQuery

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

### 🔧 动手 1：写 `useToggle`

要求：返回 `[value, toggle, setTrue, setFalse]`。

<details><summary>答案</summary>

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

---

## 6. Context = 跨层传值（再讲一次）

```tsx
const Ctx = createContext<Value | null>(null)

function useCtx() {
  const v = useContext(Ctx)
  if (!v) throw new Error('必须在 Provider 内使用')
  return v
}
```

`useCtx` 自定义 hook 是经典模式——把"必须在 Provider 内"的检查塞进去，使用方不用每次写。

---

## 7. Context 性能陷阱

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

### 7.1 拆分 Context

读得多的"值"和读得少的"setter"分开：

```tsx
const ThemeValueCtx = createContext<'light'|'dark'>('light')
const ThemeSetterCtx = createContext<(t: 'light'|'dark') => void>(() => {})
```

只读组件订阅 Value，按钮组件订阅 Setter——切主题不会让按钮重渲。

### 7.2 use-context-selector

更精细：选 Context 中的某个字段，字段没变就不重渲：

```bash
pnpm add use-context-selector
```

```tsx
import { useContextSelector } from 'use-context-selector'
const theme = useContextSelector(Ctx, v => v.theme)   // 只订阅 theme
```

判断：**Context value 字段超过 3 个 + 字段更新频率不一样** → 用 selector 或 Zustand（W04）。

---

<!-- course-supplement: 7. Context 性能陷阱 -->
### 原理深挖 5 · Context 传播：value 按引用判等，通知绕过 memo

**问题**：theme 根本没变，为什么 Layout 里切换一个无关状态，所有读 ThemeCtx 的组件都跟着重渲染？加一个 useMemo 为什么就能治好？给中间组件包上 memo，能挡住这种传播吗？

**机制推导**：Context 是一条独立于 props 链的订阅通道。组件调用 useContext(Ctx) 时，就把自己登记为该 Ctx 的消费者；Provider 重渲染时，React 用 Object.is 比较新旧 value——对对象而言这是引用相等，只问"是不是同一个对象"，不问"内容是否一样"。比较结果不同，React 就直接通知子树内所有消费者重渲染。这条通知走的是订阅通道而非 props，所以中间组件包了 memo 或 shouldComponentUpdate 也挡不住——它们拦截的是 props 那条路。

由此可以推出性能陷阱的完整因果链：`value={{ theme, setTheme }}` 是对象字面量，Layout 每次渲染都新建一个对象；即使 theme 没变，新旧 value 的引用必然不同，Object.is 判为不等，全体消费者收到通知。useMemo 的作用是按依赖数组缓存对象：theme 不变就返回同一个引用，Object.is 判等，通知被跳过。拆分 Context（7.1）则是另一个维度的优化——缩小订阅范围：只读 setter 的组件订阅 SetterCtx，theme 变化只通知 ValueCtx 的订阅者。两个手段针对的环节不同，可以叠加使用。

**对照实验**：模拟订阅表与 Object.is 判等通知，对比对象字面量、缓存引用、真实变化三种情况。这是机制模拟。

```javascript
// 机制模拟：Provider 用 Object.is 比较新旧 value，不同才通知订阅表
function makeContext() {
  let value = null; const subs = [];
  return {
    publish(next) {
      if (Object.is(next, value)) return;  // 引用相同：跳过通知
      value = next;
      subs.forEach(fn => fn());
    },
    subscribe(fn) { subs.push(fn); },
  };
}
const theme = 'light', setTheme = () => {};
const ctx1 = makeContext(); let n1 = 0;
ctx1.subscribe(() => n1++);
ctx1.publish({ theme, setTheme });
ctx1.publish({ theme, setTheme });         // 内容相同，引用不同
console.log('对象字面量：通知次数 =', n1);
const ctx2 = makeContext(); let n2 = 0;
ctx2.subscribe(() => n2++);
const cached = { theme, setTheme };        // useMemo：依赖不变就复用同一引用
ctx2.publish(cached);
ctx2.publish(cached);
console.log('useMemo 缓存：通知次数 =', n2);
ctx2.publish({ theme: 'dark', setTheme }); // theme 真变了，缓存更新
console.log('theme 变化后：通知次数 =', n2);
```

```text
对象字面量：通知次数 = 2
useMemo 缓存：通知次数 = 1
theme 变化后：通知次数 = 2
```

内容相同但引用不同，照样通知两次；复用同一引用只通知一次；theme 真变化时缓存必须更新，通知正常发出——useMemo 不是"永不通知"，而是"值不变就不通知"。

**边界与常见误解**：React 用的是 Object.is 而非 ===，差别在 NaN 等于自身、+0 与 -0 不等，对对象几乎无影响但值得知道。useMemo 是性能提示而非语义保证：React 未来可能丢弃缓存，别把正确性押在"引用一定不变"上。依赖里若放了每轮新建的函数（比如自定义 toggle），useMemo 会失效——要配合 useCallback，或直接用 useState 返回的稳定 setState。最后，Context 适合低频全局状态；高频更新应选 selector（7.2）或外部 store（W04），而不是指望"多包几层 memo"。

**对应基础知识**：本节错误/正确写法的机制解释；订阅范围缩小见 [7.1 拆分 Context](#71-拆分-context)，字段级订阅见 [7.2 use-context-selector](#72-use-context-selector)；useCtx 检查模式见 [6. Context = 跨层传值（再讲一次）](#6-context--跨层传值再讲一次)；对象引用相等见 JS W01 语法与类型；useMemo/useCallback 全集前向引用 W02 Hooks 全集；同构的"稳定身份"手法见 [4. useEventListener](#4-useeventlistener)（原理深挖 4）。

<!-- /course-supplement -->

## 8. Theme Context 实战（暗黑模式）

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

---

## 9. i18n Context 实战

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

---

## 10. Auth Context 实战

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

---

## 11. 综合实战：mini App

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

### 🔧 动手 2

加一个 `<RequireAuth>{children}</RequireAuth>` 组件：未登录时显示 "请先登录"。

<details><summary>答案</summary>

```tsx
import { useAuth } from './context/AuthContext'
export function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user } = useAuth()
  if (!user) return <p>请先登录</p>
  return <>{children}</>
}
```
</details>

---

## 周末检查

### ✅ Checklist
- [ ] 写过 ≥3 个自定义 Hook
- [ ] 知道 Context value 必须用 useMemo
- [ ] 会拆分 Context 优化性能
- [ ] 跑通 Theme + i18n + Auth 三件套
- [ ] 理解"什么逻辑该抽 Hook，什么不该"

### 🐛 错误清单
- "Cannot find Context" → 忘记用 Provider 包，或者 Provider 在子树外
- 切主题时整个页面闪烁重渲 → value 没 useMemo
- 自定义 Hook 不工作 → 没以 use 开头，或写在条件里
- 自定义 Hook 死循环 → 依赖数组里放了"每次新引用"的对象

### 📚 资源
- usehooks-ts：<https://usehooks-ts.com/> 现成 hook 仓库（学过原理后可以直接用）
- react-i18next：<https://react.i18next.com/>
- use-context-selector：<https://github.com/dai-shi/use-context-selector>
