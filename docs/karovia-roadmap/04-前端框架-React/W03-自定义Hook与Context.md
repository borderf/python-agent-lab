---
courseOwned: true
---

# 处理异步请求

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 连续搜两次，怎样防止旧结果盖住新结果？

先搜“差”，紧接着搜“差旅”。第二次只等了 100 毫秒，第一次却等了 800 毫秒。如果谁最后回来就显示谁，屏幕上会留下哪条结果？让每次查询都有自己的 `active` 标记。

```jsx
import { useEffect, useState } from "react"

function useSearch(q) {
  const [result, setResult] = useState(null)
  useEffect(() => {
    let active = true
    fetch("/api/search?q=" + encodeURIComponent(q))
      .then(r => {
        if (!r.ok) throw new Error(String(r.status))
        return r.json()
      })
      .then(data => { if (active) setResult({ q, data }) })
      .catch(() => { if (active) setResult({ q, error: true }) })
    return () => { active = false }
  }, [q])
  return result?.q === q ? result : null
}
```

在组件顶层调用 `useSearch(q)`。每次 Effect 都有独立的 `active`。关键词变化后，React 先清理旧 Effect，再启动新的。先前回调仍可能执行，但没有资格写入。返回时再核对关键词，避免加载期间短暂显示旧数据。

### 不用网络也能复现旧结果晚到

先在浏览器控制台运行一个小实验，模拟两次搜索。数字是毫秒。

```js
let latest = 0
function search(word, delay) {
  const id = ++latest
  setTimeout(() => {
    console.log(word, id === latest ? "显示" : "忽略")
  }, delay)
}
search("差", 800)
search("差旅", 100)
```

第二次调用后，`latest` 是 2。先返回的是编号 2，允许显示。编号 1 晚到，比较时发现自己已过期。把两次关键词写成一样，编号仍能区分它们。

上面 Hook 里的清理函数解决的是相同问题。每次 Effect 都有自己的标记。清理会阻止旧回调写入状态，但请求可能仍在传输。如果希望节省网络资源，还需要把取消信号传给请求。

**试一试**　两个组件调用同一个 `useSearch` 会共享请求结果吗？

<details class="course-answer">
<summary>核对思路</summary>

自定义 Hook 复用的是逻辑，每个调用有自己的状态。要共享，可让共同父组件调用一次，再通过属性或 Context 把同一份结果传下去。

</details>

<details class="course-practice">
<summary>独立练习</summary>

人为让第一次请求最后到达。先搜“差”，再搜“差旅”，最终只能显示第二次的结果。把第一次改为失败也不能盖掉新页面。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 原理与实验</summary>

<!-- course-material -->

<a id="原理深挖-1--自定义-hook-的本质共享逻辑不共享状态"></a>

## 原理深挖 1 · 两次调用同一个 Hook 会共享数据吗

<!-- course-supplement: 原理深挖 1 · 两次调用同一个 Hook 会共享数据吗 -->
两个组件各自调用 `useCounter`，会分别得到自己的计数状态。它们共用的是函数里的更新规则。要显示同一个计数，让父组件调用一次，把结果传给两个孩子。

用纯 JS 模拟"当前实例 + 有序槽位"的存储结构，验证独立、累积与真共享三种情况。这是机制模拟，不是真实 React。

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

最常见的误解是以为多个组件调用同一个自定义 Hook 会"共用状态"——实际每个实例各有一份，N 个实例就有 N 份状态、N 份副作用（useFetch 会发 N 个请求）。"槽位链表"是当前实现细节，框架的稳定承诺是"状态按实例隔离、按调用顺序匹配"。另外，别用返回模块级对象来"共享状态"：那绕过了 React 的更新通知，状态改了视图也不刷新。
<!-- /course-supplement -->

<a id="原理深挖-2--usedebounce清理函数链与每轮渲染的快照"></a>

## 原理深挖 2 · 搜索防抖为什么必须清理定时器

<!-- course-supplement: 原理深挖 2 · 搜索防抖为什么必须清理定时器 -->
输入“差”时设置一次 300 毫秒后的更新。100 毫秒后又输入“旅”，旧 Effect 的清理函数先取消第一次计时，再为“差旅”重新计时。用户停下后只会提交最后的词。

用手动推进的假时钟模拟"先清理上一轮、再执行本轮"的提交序列，并对照不清理的写法。这是机制模拟，不依赖真实时间，输出确定。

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

忘记返回清理函数是最常见的 bug：定时器越积越多，每次输入都会在 delay 后触发一次。还有两个边界值得知道：delay 也在依赖数组里，所以修改 delay 同样会重置计时，这是合理行为但要有预期。effect 读的是当轮快照而非最新值，若想在触发时刻读最新值，要用第 4 节的 ref 模式。防抖是"只执行最后一次"，节流是"每段间隔至多执行一次"，两者目标不同，不要混用。"清理先于下一次 effect 执行"是框架承诺，依赖比较与调度的具体算法属于实现细节。
<!-- /course-supplement -->

<a id="原理深挖-3--usefetch竞态与-abortcontroller-的两层防线"></a>

## 原理深挖 3 · 取消旧查询和忽略旧结果

<!-- course-supplement: 原理深挖 3 · 取消旧查询和忽略旧结果 -->
请求还在传输时，可以用 `AbortController` 请求停止。若响应已经到达，后续转换仍可能完成。提交结果前再检查这次查询是否仍有效，避免旧响应覆盖新页面。

手动控制响应到达顺序（旧请求慢、新请求快），对比有无清理时的最终状态。这是机制模拟，只建模状态写入这一侧，不模拟真实网络。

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

abort 是"取消"不是"回滚"——对非幂等的写请求，服务器可能已经执行完毕，客户端取消不会撤销服务端副作用。清理只在依赖变化或组件卸载时跑，不是每次渲染都跑。url 不变就不会重发请求。React 18 起卸载后 setState 不再警告，但竞态依然存在，不要把"不报警告"当成"没有问题"。"清理先于下一次 effect"是框架承诺，abort 如何取消底层连接则是浏览器实现细节。
<!-- /course-supplement -->

<a id="原理深挖-4--useeventlisteneruseref-与最新-handler-模式"></a>

## 原理深挖 4 · 监听器怎样用到最新回调

<!-- course-supplement: 原理深挖 4 · 监听器怎样用到最新回调 -->
注册一次监听器后，它引用的函数可能仍在读取旧状态。可以在更新后把最新回调写入 ref，让固定的监听器每次执行时再去读它。卸载时还要用同一监听器解除订阅。

模拟"ref 跨渲染是同一对象、包装函数现场读 current"，并对照直接绑定快照函数的写法。这是机制模拟。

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

不要把"需要显示在视图上"的数据放进 ref——写它不触发渲染，视图不会更新，那是状态的工作。读写 ref 应放在 effect 或事件回调里，而不是渲染期间，否则并发渲染下可能读到中间值。另外，"handler 变化不触发解绑"是这个模式的设计选择，不是 React 的承诺——event 或 target 变化时照样重绑。引用稳定的思路与 useMemo 缓存 Context value 同构（原理深挖 5）：一个稳定函数引用，一个稳定对象引用。
<!-- /course-supplement -->

<a id="原理深挖-5--context-传播value-按引用判等通知绕过-memo"></a>

## 原理深挖 5 · 为什么包了 memo 也会更新

<!-- course-supplement: 原理深挖 5 · 为什么包了 memo 也会更新 -->
组件直接读取某个 Context 时，提供者传入的 value 发生变化，它也会更新。`memo` 对传入属性的比较阻止不了这次通知。每次新建的对象会被视为不同的值，必要时把变化频率不同的数据分开提供。

模拟订阅表与 Object.is 判等通知，对比对象字面量、缓存引用、真实变化三种情况。这是机制模拟。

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

React 用的是 Object.is 而非 ===，差别在 NaN 等于自身、+0 与 -0 不等，对对象几乎无影响但值得知道。useMemo 是性能提示而非语义保证：React 未来可能丢弃缓存，不要把正确性押在"引用一定不变"上。依赖里若放了每轮新建的函数（比如自定义 toggle），useMemo 会失效——要配合 useCallback，或直接用 useState 返回的稳定 setState。最后，Context 适合低频全局状态。高频更新应选 selector（7.2）或外部 store（W04），而不是指望"多包几层 memo"。
<!-- /course-supplement -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W03-%E8%87%AA%E5%AE%9A%E4%B9%89Hook%E4%B8%8EContext.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
