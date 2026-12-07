# W11 · 浏览器存储与 Web Worker

> 本站原创增补：本章不在上游原路线中，是为填补「浏览器存储系统性选型」与「Web Worker 实操」两个缺口而补写的周课。
> 前置：[W05 · 异步与事件循环](W05-异步与事件循环.md)（主线程、任务队列、取消）、[W06 · DOM 与事件](W06-DOM与事件.md)（渲染与帧调度）。
> 衔接：学完本章再进入 [04-React W04 · 状态管理与数据获取](../04-前端框架-React/W04-状态管理与数据获取.md) 的状态持久化，以及 [W03 · 自定义 Hook](../04-前端框架-React/W03-自定义Hook与Context.md) 的 useLocalStorage，你会知道每个 Hook 背后的存储代价与边界。

> **实验环境说明**：本课程无浏览器环境，所有 ```javascript 围栏都是**纯 JavaScript 机制模拟**，用 Node 直接运行，复现的是 API 背后的时序、配额与序列化机制；**浏览器 API 的真实行为以 MDN 为准**。浏览器端 API 示意代码使用 ```js 围栏标注，不在 Node 中运行。

## 1. 学习目标与前置知识

> **任务卡 · 本周场景**
> 你在做一个离线笔记应用：主题偏好要跨会话记住；多步表单草稿只在本标签页有效，关页即弃；几千篇笔记要能离线全文检索；登录凭证要让服务端每次请求都能识别；导出大 JSON 时页面不能卡。
> **问题**：这五份数据分别放哪里？为什么？导出计算能不能丢给另一个线程，丢过去的数据还是原来那份吗？
> **前置**：W05 的事件循环四步规则与「await 只暂停函数、不暂停线程」；W06 的渲染帧概念。
> **本周产出**：一张四种存储的选型对比表 + 一棵可执行的选型决策树；一个带配额与 LRU 驱逐的存储模拟；一个按 id 配对、能抗乱序的 Worker RPC 模拟。

学完应能：

- 说清 Cookie / localStorage / sessionStorage / IndexedDB 在容量、生命周期、作用域、同步性上的差异，并沿维度推导选型，而不是背结论。
- 解释 localStorage 同步写入为什么阻塞渲染，什么量级下必须换异步方案。
- 解释 JSON 序列化与结构化克隆的信息损失差异：undefined、函数、Date、Map、循环引用各是什么下场。
- 解释存储配额的两层结构与 LRU 驱逐，把「数据可能消失」当正常分支处理。
- 用消息队列 + id 配对写出抗乱序、抗竞态的 Worker 通信骨架，知道 Worker 无 DOM 访问的边界。

## 原理主线（先读这里）

本章 5 个原理深挖按"存储代价 → 跨线程机制 → 选型"递进。阅读顺序为 1 → 3 → 2 → 4 → 5：先把主线程上的同步代价与容量风险看清，再看跨线程通信，最后用决策树收口。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 存储代价 | 同步读写会卡多久，数据会不会被清掉？ | [同步存储阻塞主线程的代价](#原理深挖-1--同步存储阻塞主线程的代价) → [存储配额与驱逐策略](#原理深挖-3--存储配额与驱逐策略) |
| 2 跨线程 | 消息和数据怎样穿过线程边界？ | [序列化边界：结构化克隆 vs JSON 的信息损失](#原理深挖-2--序列化边界结构化克隆-vs-json-的信息损失) → [Worker 消息时序与竞态](#原理深挖-4--worker-消息时序与竞态) |
| 3 选型 | 五种方案按什么维度过滤？ | [选型决策树：五个维度依次过滤](#原理深挖-5--选型决策树五个维度依次过滤) |

深挖 2–4 共用同一条边界：Worker 与主线程不共享内存，postMessage 必然经过结构化克隆。理解克隆的损失与时序，才能解释竞态；深挖 5 把容量、生命周期、同步性、跨线程与安全五个维度排成一张依次过滤的决策树。

---

## 2. 用法与机制

### 2.1 四种存储：一张表看清差异

| 维度 | Cookie | localStorage | sessionStorage | IndexedDB |
|------|--------|--------------|----------------|-----------|
| 典型容量 | 单条约 4KB，每域名条数有限 | 每源约 5MB（厂商可调） | 每源约 5MB，按标签页隔离 | 源级大配额，按磁盘空间比例分配 |
| 生命周期 | Expires/Max-Age 到期失效；会话 Cookie 关浏览器即清 | 持久，直到脚本或用户清除 | 标签页会话结束即清；刷新保留 | 持久，直到清除或被浏览器驱逐 |
| 作用域 | 域 + 路径，随 HTTP 请求自动携带 | 同源（协议+域名+端口）共享 | 同源**且同标签页** | 同源共享 |
| 同步/异步 | 同步（document.cookie） | 同步 | 同步 | 异步（事务 + 事件回调） |
| 值类型 | 字符串 | 字符串 | 字符串 | 结构化克隆支持的对象图（含二进制） |
| 服务端可见 | 是（自动携带） | 否 | 否 | 否 |
| 典型用途 | 会话凭证、服务端要读的小状态 | 主题偏好、小型持久配置 | 多步表单草稿、本页临时状态 | 离线数据、大量结构化记录、二进制 |

浏览器端基本用法（示意，不在 Node 运行）：

```js
// 键值存储：值槽位只接受字符串
localStorage.setItem('theme', 'dark');
const theme = localStorage.getItem('theme'); // 'dark'
sessionStorage.setItem('draft', JSON.stringify({ step: 2 }));

// IndexedDB：异步事务模型
const req = indexedDB.open('notes', 1);
req.onupgradeneeded = () => req.result.createObjectStore('notes', { keyPath: 'id' });
req.onsuccess = () => {
  const db = req.result;
  const tx = db.transaction('notes', 'readwrite');
  tx.objectStore('notes').put({ id: 1, text: '...' });
  tx.oncomplete = () => console.log('写入完成');
};
```

三个首现术语：**源（origin）**指协议、域名、端口三元组，是浏览器隔离数据的基本单位；**事务（transaction）**是 IndexedDB 里一组要么全做、要么全不做的读写操作；**结构化克隆（structured clone）**是一种能复制对象图（含循环引用与多种内置类型）的算法，2.4 与原理深挖 2 展开。

Cookie 的安全取舍：会话凭证放 Cookie 是因为只有它会随请求自动携带，服务端才能识别身份；但「自动携带」正是 CSRF（跨站请求伪造）的温床——别的站点诱导浏览器发请求时 Cookie 也会带上。对策是三件套：**HttpOnly**（禁止 JS 读取，XSS 也偷不走）、**Secure**（仅 HTTPS 传输）、**SameSite**（限制跨站携带）。反过来，localStorage 里的凭证不会被自动携带（天然免疫 CSRF），但任何同源脚本都能读（XSS 一旦得手就全丢）。没有免费的安全，只有按威胁模型做的取舍。

### 2.2 选型决策：沿维度过滤，而不是背结论

选型的五个维度按优先级排：**服务端要不要读 → 数据量与结构 → 生命周期 → 是否跨标签页 → 同步代价能否接受**。第一刀切掉大多数纠结：服务端要读的小状态只能走 Cookie；剩下的数据里，大容量、要索引查询、含二进制的走 IndexedDB；只活在本标签页的走 sessionStorage；其余小量持久键值走 localStorage。完整推导与可执行决策树见原理深挖 5。

### 2.3 存储事件与跨标签页同步

localStorage 被某个标签页写入时，浏览器会向**同源的其他标签页**派发 `storage` 事件，携带 `key`、`oldValue`、`newValue` 和触发写入的页面 `url`；**写入者自己收不到**。这让它成为最廉价的跨页广播通道：A 页改了主题，B 页监听 `window.addEventListener('storage', ...)` 即可跟随。`sessionStorage` 按标签页隔离，不参与跨页广播；`localStorage.clear()` 触发的事件 `key` 为 `null`。需要更自由的跨页消息（不限于存储变更）时用 BroadcastChannel。

下面的模拟复现「只通知其他标签页」这条规则（机制模拟，浏览器 API 行为以 MDN 为准）：

```javascript
const assert = require('node:assert/strict');
// 机制模拟:同源多标签页共享一份 localStorage,写入只通知"其他"标签页。
const tabs = [
  { name: 'tab-A', events: [] },
  { name: 'tab-B', events: [] },
  { name: 'tab-C', events: [] },
];
const storage = new Map();
function setItem(writer, key, value) {
  const oldValue = storage.get(key) ?? null;
  storage.set(key, value);
  for (const tab of tabs) {
    if (tab === writer) continue; // 写入者自己收不到 storage 事件
    tab.events.push({ key, oldValue, newValue: value });
  }
}
setItem(tabs[0], 'theme', 'dark');  // A 写,B、C 收到
setItem(tabs[1], 'theme', 'light'); // B 写,A、C 收到
console.log('tab-A events:', tabs[0].events.length);
console.log('tab-B events:', tabs[1].events.length);
console.log('tab-C events:', tabs[2].events.length);
assert.deepEqual(tabs[2].events.map(e => e.newValue), ['dark', 'light']);
assert.equal(tabs[0].events[0].oldValue, 'dark'); // A 收到的是 B 的写入,旧值是 A 之前写的 dark
assert.equal(tabs[0].events[0].newValue, 'light');
```

```text
tab-A events: 1
tab-B events: 1
tab-C events: 2
```

A 只收到 B 的那次写入，B 只收到 A 的那次，旁观者 C 两次都收到——这就是「写入者不通知自己」的完整含义。

### 2.4 Web Worker：独立线程与 postMessage

**Web Worker** 让浏览器在**独立线程**里运行一段 JS：它有自己的全局作用域（`self`）和事件循环，与主线程并行执行，互不阻塞。代价是隔离：**Worker 里没有 `window`、`document`，不能操作 DOM**，也不能访问主线程的变量；两边唯一的通信通道是 `postMessage`，消息经过**结构化克隆**——传过去的是独立副本，不是共享引用。Worker 里可以用 `fetch`、IndexedDB、定时器，所以它既能做 CPU 密集计算，也能做后台数据预处理。

浏览器端最小骨架（示意，不在 Node 运行）：

```js
// main.js —— 主线程
const worker = new Worker('heavy.js');
worker.postMessage({ rows: bigArray }); // 结构化克隆后送达
worker.onmessage = (e) => render(e.data); // 结果回主线程渲染

// heavy.js —— Worker 线程
self.onmessage = (e) => {
  const result = crunch(e.data.rows); // CPU 密集计算,不卡主线程
  self.postMessage(result);
};
```

**主线程卸载的适用边界**：Worker 解决的是「CPU 密集任务占住主线程」——大 JSON 解析、加密、压缩、图像处理、大数组排序。它不解决 I/O 等待：网络请求本来就是异步的，主线程在等响应时照常渲染，丢进 Worker 反而多付一次克隆与调度开销。判断标准一句话：**任务会不会让主线程连续忙超过一帧（约 16ms）？会，才值得卸载**。消息时序、乱序与竞态的机制见原理深挖 4。

## 3. 原理深挖

### 原理深挖 1 · 同步存储阻塞主线程的代价

**问题**：`localStorage.setItem` 看起来只是「存个字符串」，为什么写入大对象会让页面掉帧？同为存储，IndexedDB 为什么被设计成异步？同步与异步的差别到底落在哪条线程上？

**机制推导**：浏览器主线程负责 JS 执行、样式计算、布局、绘制与事件响应，这些工作排成任务队列依次执行（W05 的事件循环）。localStorage / sessionStorage 的 API 是**同步**的：调用 `setItem` 时，字符串要真正写进浏览器为该源维护的存储区，涉及磁盘 I/O，现代浏览器里还常涉及与独立存储进程的跨进程通信，调用线程必须**原地等待写入确认**才返回。等待期间调用栈不空，队列里的渲染任务、点击回调全部轮不到——这就是「阻塞」的准确含义：不是 CPU 在空转，而是其他任务被剥夺了执行机会。写 1KB 与写 5MB 的耗时差距是数量级的；`getItem` 同理要等存储层返回。IndexedDB 则把请求对象立刻返回，真正的磁盘工作交给浏览器内部线程，完成后以事件回调通知主线程，等待期间主线程照常渲染。`document.cookie` 的读写也是同步的，每次写入还要解析整条 Cookie 字符串。

**对照实验**：用 busy 循环模拟同步写盘耗时，用 `setTimeout` 模拟排在主线程队列里的渲染任务，对比同步与异步两条路径下「第一帧」的等待时间。这是机制模拟，浏览器 API 行为以 MDN 为准。

```javascript
const assert = require('node:assert/strict');
// 机制模拟:busy 循环模拟同步写盘耗时,setTimeout 模拟排队中的渲染任务。
const log = [];
function busy(ms) { const end = Date.now() + ms; while (Date.now() < end) {} }
function syncSetItem(key, value) {
  JSON.stringify(value); // 真实 localStorage 只收字符串
  busy(30);              // 模拟同步写盘:调用线程原地等待
  log.push('sync-written');
}
function asyncPut(key, value) {
  JSON.stringify(value);
  // 模拟 IndexedDB:磁盘工作交给"内部线程",完成后回调排队通知
  setTimeout(() => { busy(30); log.push('async-written'); }, 0);
}
const t0 = Date.now();
let frameDelay = -1;
setTimeout(() => { frameDelay = Date.now() - t0; log.push('frame-1'); }, 0);
syncSetItem('draft', { text: 'x'.repeat(1000) });
setTimeout(() => { log.push('frame-2'); }, 0);
asyncPut('draft', { text: 'x'.repeat(1000) });
setTimeout(() => {
  assert.deepEqual(log, ['sync-written', 'frame-1', 'frame-2', 'async-written']);
  assert.ok(frameDelay >= 30, '同步写入把第一帧推迟了至少 30ms');
  console.log(log.join(' '));
  console.log('frame-1 delayed >= 30ms: ' + (frameDelay >= 30));
}, 0);
```

```text
sync-written frame-1 frame-2 async-written
frame-1 delayed >= 30ms: true
```

`frame-1` 明明先注册，却要等 `sync-written` 完成才执行，实测被推迟至少 30ms——约两帧的时间；异步路径下 `frame-2` 先于 `async-written` 渲染，写入耗时不再占用帧间隙。

**边界与常见误解**：「放进 async 函数里调 localStorage 就不阻塞」是错的——await 只让出异步函数的后半段，同步 API 本身仍在主线程原地执行（W05 原理深挖 4 的结论）。也别把模拟里的 busy 循环当成浏览器真实实现：真实耗时取决于存储后端、磁盘与数据量，这里只复现「同步调用占住主线程、后续任务排队」的时序结构。几 KB 的配置同步写入代价可忽略，不必一律逃向 IndexedDB；高频写入大对象才是危险区。sessionStorage 与 localStorage 共享同一套同步机制，换 API 不解决阻塞。

**对应基础知识**：[W05 · 异步与事件循环](W05-异步与事件循环.md) 的调用栈与任务队列规则、原理深挖 4「await 的展开语义」；渲染帧与布局代价见 [W06 · DOM 与事件](W06-DOM与事件.md) 的 rAF 一节；四种存储的同步性对比见本章 2.1 表格。

### 原理深挖 2 · 序列化边界：结构化克隆 vs JSON 的信息损失

**问题**：往 localStorage 存一个对象、取出来又「变回」对象，中间经历了什么？为什么 `postMessage` 能传 Map、Date 甚至循环引用，JSON 却不行？undefined 和函数到底去哪了？

**机制推导**：localStorage 的值槽位只接受**字符串**。存对象必须先序列化：`JSON.stringify` 把对象图压平成文本，规则是「只保留 JSON 类型系统认识的东西」——undefined、函数、Symbol 作为属性值被直接跳过；Date 没有专属语法，被它的 `toJSON` 转成 ISO 字符串；Map/Set 没有可枚举自有属性，被写成 `{}`；循环引用则因为「文本是树、不是图」根本无法表达而抛 TypeError。取回时 `JSON.parse` 按文本重建，类型信息已在压平时丢失，所以 Date 变字符串、Map 变空对象。**结构化克隆**是另一套算法：它遍历对象图，用一张「已见对象表」记录每个源对象对应的副本，再次遇到同一对象时直接复用副本——循环因此能被保留；它认识 Date/Map/Set/ArrayBuffer 等内置类型并逐一复制；但它同样**拒绝函数**（函数携带词法环境，无法跨线程复制），遇到就抛 DataCloneError。`postMessage` 用的正是这套算法，所以两个线程拿到的是彼此独立的副本，改一边不影响另一边。

**对照实验**：同一个对象分别走 JSON 与克隆两条路，逐项对比信息损失；克隆一侧用手写 miniClone 复现「已见对象表」，再与 Node 内置 `structuredClone`（与浏览器 postMessage 同一算法）交叉验证。这是机制模拟，浏览器 API 行为以 MDN 为准。

```javascript
const assert = require('node:assert/strict');
// 机制模拟:miniClone 用 seen Map 复现结构化克隆的"已见对象表"。
const plain = { n: 1, u: undefined, f: () => {}, d: new Date(0), m: new Map([['k', 'v']]), s: Symbol('x') };
const revived = JSON.parse(JSON.stringify(plain));
assert.deepEqual(Object.keys(revived), ['n', 'd', 'm']); // u/f/s 被丢弃
console.log('json keys:', Object.keys(revived).join(','));
console.log('json date type:', typeof revived.d); // Date 退化为字符串
console.log('json map:', JSON.stringify(revived.m)); // Map 退化为空对象

const cyclic = { name: 'node' };
cyclic.self = cyclic;
let jsonError = '';
try { JSON.stringify(cyclic); } catch (e) { jsonError = e.constructor.name; }
assert.equal(jsonError, 'TypeError');
console.log('json circular:', jsonError);

function miniClone(value, seen = new Map()) {
  if (value === null || typeof value !== 'object') {
    if (typeof value === 'function') throw new TypeError('function cannot be cloned');
    return value; // undefined 作为属性值被保留,与 JSON 不同
  }
  if (seen.has(value)) return seen.get(value); // 复用副本 → 循环保留
  if (value instanceof Date) return new Date(value.getTime());
  const out = value instanceof Map ? new Map() : (Array.isArray(value) ? [] : {});
  seen.set(value, out);
  if (value instanceof Map) {
    for (const [k, v] of value) out.set(miniClone(k, seen), miniClone(v, seen));
    return out;
  }
  for (const k of Object.keys(value)) out[k] = miniClone(value[k], seen);
  return out;
}
const cloned = miniClone(cyclic);
assert.equal(cloned.self, cloned);
console.log('clone circular kept:', cloned.self === cloned);
const real = structuredClone(cyclic); // Node 内置,与浏览器同一算法
assert.equal(real.self, real);
console.log('structuredClone circular kept:', real.self === real);
let cloneError = '';
try { structuredClone({ f: () => {} }); } catch (e) { cloneError = e.name; }
assert.equal(cloneError, 'DataCloneError');
console.log('structuredClone function:', cloneError);
const kept = miniClone({ u: undefined, d: new Date(0) });
assert.ok('u' in kept && kept.d instanceof Date);
console.log('clone keeps undefined:', 'u' in kept, kept.d instanceof Date);
```

```text
json keys: n,d,m
json date type: string
json map: {}
json circular: TypeError
clone circular kept: true
structuredClone circular kept: true
structuredClone function: DataCloneError
clone keeps undefined: true true
```

JSON 一路丢类型、丢属性、遇循环即抛错；克隆一路保留循环、Date、undefined，唯独函数同样过不去——两条序列化路径的能力边界一目了然。

**边界与常见误解**：直接 `localStorage.setItem('obj', obj)` 会先隐式 `String(obj)` 得到 `"[object Object]"`，这是新手第一大坑。`JSON.stringify(undefined)` 返回 undefined 而不是字符串，顶层值与属性值的丢弃规则要分开记。结构化克隆也不克隆原型链：类实例克隆后只剩自有属性，方法全部丢失。需要零拷贝传大缓冲区时用 **Transferable**（转移所有权而非复制），原线程的 ArrayBuffer 会被置空（detached），这是克隆之外的第三条路。

**对应基础知识**：值类型与引用类型的区分见 [W01 · 语法与类型](W01-语法与类型.md)；Map/Set/Symbol 的语义见 [W07 · ES6 进阶特性](W07-ES6进阶特性.md)；postMessage 何时触发克隆见本章 2.4 与原理深挖 4。

### 原理深挖 3 · 存储配额与驱逐策略

**问题**：都说 localStorage 有 5MB 上限，写满会怎样？IndexedDB 容量大得多，浏览器磁盘不够时谁先被清？配额是「保证」还是「尽力而为」？

**机制推导**：配额分两层。第一层是**单 API 的硬限制**：localStorage / sessionStorage 通常每源约 5MB（厂商可调整），`setItem` 超限时同步抛出 QuotaExceededError，已有数据不动；Cookie 单条约 4KB、每域名条数有限。第二层是**源级总配额**：IndexedDB、Cache API 等共享一个按磁盘空间比例计算的预算，写入超出会被拒绝；而当整盘空间紧张时，浏览器以「最近最少使用的源」为单位**整体驱逐**存储——注意驱逐单位是整个源，不是单条记录。LRU（Least Recently Used，最近最少使用）的机制是：每次访问把条目移到「最近使用」端，空间不足时从「最久未用」端开始淘汰；Map 的迭代序恰好是插入序，把命中条目删掉再重插，就能兼任这个队列。还要区分「驱逐」与「过期」：Cookie 的 Expires/Max-Age 是到期即失效，存储驱逐是空间压力下的被动回收，数据可能提前消失。所以持久层必须把「读不到」当正常分支处理。

**对照实验**：用 Map + 容量上限模拟配额与 LRU 驱逐，验证「命中刷新最近使用」与「超限先驱逐再写入」。这是机制模拟，真实浏览器配额与驱逐策略因厂商而异，以 MDN 为准。

```javascript
const assert = require('node:assert/strict');
// 机制模拟:Map + 容量上限 + LRU 驱逐,用字符串长度近似字节数。
class QuotaStore {
  constructor(limit) { this.limit = limit; this.map = new Map(); this.evicted = []; }
  get size() { let n = 0; for (const v of this.map.values()) n += v.length; return n; }
  get(key) {
    if (!this.map.has(key)) return null;
    const v = this.map.get(key);
    this.map.delete(key); this.map.set(key, v); // 命中即刷新为最近使用
    return v;
  }
  set(key, value) {
    if (value.length > this.limit) throw new RangeError('QuotaExceededError');
    if (this.map.has(key)) this.map.delete(key);
    while (this.size + value.length > this.limit) {
      const oldest = this.map.keys().next().value; // 迭代序队首 = 最久未用
      this.evicted.push(oldest);
      this.map.delete(oldest);
    }
    this.map.set(key, value);
  }
}
const store = new QuotaStore(10);
store.set('a', '12345'); // 占用 5
store.set('b', '12345'); // 占用 10,已满
store.get('a');          // a 被命中,刷新为最近使用
store.set('c', '1234');  // 需要 4,驱逐最久未用的 b 而不是 a
console.log('evicted:', store.evicted.join(','));
console.log('keys:', [...store.map.keys()].join(','));
store.set('d', '123456'); // 需要 6,先驱逐 a 才放得下
console.log('evicted:', store.evicted.join(','));
console.log('keys:', [...store.map.keys()].join(','));
let quotaError = '';
try { store.set('big', '12345678901'); } catch (e) { quotaError = e.message; }
assert.equal(quotaError, 'QuotaExceededError');
assert.deepEqual(store.evicted, ['b', 'a']);
assert.deepEqual([...store.map.keys()], ['c', 'd']);
console.log('oversize:', quotaError);
```

```text
evicted: b
keys: a,c
evicted: b,a
keys: c,d
oversize: QuotaExceededError
```

`get('a')` 让 a 逃过第一次驱逐，b 作为最久未用者先出局；单条超过总容量则直接抛错、一条不进——两条规则分别对应浏览器的源级驱逐与 QuotaExceededError。

**边界与常见误解**：5MB 不是规范承诺而是常见实现；隐身模式配额更小甚至写不进；Safari 等浏览器对脚本可写存储还有「若干天无交互即清理」的策略，本地数据不能当唯一事实源，关键数据要有服务端副本。模拟里用字符串长度当字节数是简化，真实 localStorage 按 UTF-16 编码计量；真实 IndexedDB 也不会替你按条 LRU——它的事务模型与浏览器的源级驱逐是两回事。`navigator.storage.persist()` 可申请持久标记以降低被驱逐概率，但是否批准由浏览器决定。

**对应基础知识**：四种存储的容量与生命周期对比见本章 2.1 表格；「数据可能消失」如何影响选型见原理深挖 5；Cookie 的过期机制见 2.1 的安全取舍段。

### 原理深挖 4 · Worker 消息时序与竞态

**问题**：主线程向 Worker 连发三个请求，为什么响应不保证按发送顺序回来？如果不做处理，搜索联想框为什么会被旧结果覆盖？postMessage 的「消息队列」到底保证了什么？

**机制推导**：Worker 是独立线程，有自己的事件循环。postMessage 只保证一件事：**同一方向的消息按发送顺序入队**。它不保证处理耗时相同——三个任务计算量不同，完成顺序就不同，响应自然乱序；主线程的 `onmessage` 按「响应到达顺序」触发，而不是「请求发送顺序」。所以「先发先回」是错觉，请求与响应之间必须靠**显式标识配对**：发送时生成自增 id，把对应的 resolve 函数存进 Map；收到响应时用 id 取回 resolve 并删除条目。这正是 RPC（远程过程调用）框架的最小骨架。竞态是同一问题的另一面：用户输入变化后，旧请求的响应仍会到达，如果无条件写入状态，旧结果就覆盖新结果。解法是在写入前校验代次——只接受「当前最新请求」的响应，迟到的直接丢弃；或者用协作取消通知 Worker 提前停止（W05 原理深挖 6 的 AbortController 思路）。

**对照实验**：用不同延时的 `setTimeout` 模拟 Worker 里耗时不同的任务，观察响应乱序到达；分别用「id 配对」与「先进先出假设」处理同一批响应，对比结果。这是机制模拟，浏览器 API 行为以 MDN 为准。

```javascript
const assert = require('node:assert/strict');
// 机制模拟: setTimeout 模拟 Worker 线程耗时不同的任务,回调模拟 postMessage 送达。
const arrivals = [];
const arrivedResults = [];
function fakeWorker(request, reply) {
  // 耗时取决于任务本身,与发送顺序无关 → 响应天然乱序
  setTimeout(() => reply({ id: request.id, result: request.n * 2 }), request.cost);
}
const pending = new Map();
let nextId = 1;
function rpc(n, cost) {
  const id = nextId++;
  return new Promise(resolve => {
    pending.set(id, resolve); // 发送时登记 id → resolve
    fakeWorker({ id, n, cost }, message => {
      arrivals.push(message.id);
      arrivedResults.push(message.result);
      const resolver = pending.get(message.id); // 按 id 配对,不按到达顺序
      pending.delete(message.id);
      resolver(message.result);
    });
  });
}
Promise.all([rpc(1, 40), rpc(2, 10), rpc(3, 25)]).then(results => {
  const naive = [1, 2, 3].map((n, i) => n + '->' + arrivedResults[i]); // 错误做法:假设先发先回
  assert.deepEqual(arrivals, [2, 3, 1]);        // 到达顺序:快的先回
  assert.deepEqual(results, [2, 4, 6]);         // id 配对:结果与请求一一对应
  assert.deepEqual(naive, ['1->4', '2->6', '3->2']); // FIFO 假设:全部错配
  console.log('arrival order:', arrivals.join(','));
  console.log('id-paired results:', results.join(','));
  console.log('naive FIFO pairing:', naive.join(' '));
});
```

```text
arrival order: 2,3,1
id-paired results: 2,4,6
naive FIFO pairing: 1->4 2->6 3->2
```

请求按 1、2、3 发出，响应却按 2、3、1 到达；id 配对让每个请求拿回自己的结果，而「先进先出」假设把三个结果全部错配——乱序不是缺陷，是并行的本性。

**边界与常见误解**：消息传递本身有成本——结构化克隆大对象可能比计算本身还贵，小任务丢进 Worker 反而更慢，Transferable 可缓解。Worker 里没有 `window`/`document`，不能操作 DOM，结果必须回传主线程渲染；但 fetch、IndexedDB、定时器在 Worker 里可用。`terminate()` 是强制终止，不保证 Worker 内的清理代码执行。也别把「按 id 配对」当成「取消旧请求」：配对只保证不错配，旧响应仍会到达并可能被写进状态，抗竞态还需要代次校验或协作取消。

**对应基础知识**：[W05 · 异步与事件循环](W05-异步与事件循环.md) 原理深挖 6「取消是协作信号」与 AbortController；Worker 的隔离与克隆见本章 2.4 与原理深挖 2；渲染为什么必须留在主线程见 [W06 · DOM 与事件](W06-DOM与事件.md)。

### 原理深挖 5 · 选型决策树：五个维度依次过滤

**问题**：四种存储都能「把数据留在浏览器」，到底怎么选？为什么会话凭证不该放 localStorage，而离线文章库不该放 Cookie？有没有一条能推导而不是背诵的决策路径？

**机制推导**：选型沿五个维度依次过滤。**第一维：服务端要不要读？**只有 Cookie 会随每个 HTTP 请求自动携带，会话凭证放这里后端才能识别身份；代价是自动携带带来 CSRF 风险，需要 SameSite 与 HttpOnly 兜底（见 2.1），其余三种存储服务端完全看不见。**第二维：数据量与结构？**超过几 MB、需要索引查询、含二进制，只有 IndexedDB 胜任，其余都是小键值。**第三维：生命周期要多长？**只在本标签页会话内有效（多步表单草稿）选 sessionStorage，关页即清；要跨会话持久选 localStorage 或 IndexedDB。**第四维：要不要跨标签页同步？**localStorage 配 storage 事件天然广播；sessionStorage 按标签页隔离，恰好适合「每页一份草稿」。**第五维：同步代价能否接受？**高频写入大对象必须离开同步 API（原理深挖 1）。把五维写成判定函数，就是一棵可执行的决策树——每个分支都能回答「为什么」。

**对照实验**：把决策树写成函数，用四个典型需求验证分支走向。这是机制模拟，真实选型还要结合团队与兼容性约束。

```javascript
const assert = require('node:assert/strict');
// 机制模拟:把选型维度写成可执行的决策函数,输入需求特征,输出存储方案。
function chooseStorage(need) {
  if (need.serverReads) return 'Cookie(HttpOnly + Secure + SameSite)'; // 服务端要读 → 只能自动携带
  if (need.largeOrStructured || need.offlineQuery) return 'IndexedDB'; // 大容量/结构化/索引查询
  if (need.perTab) return 'sessionStorage';                            // 只活在本标签页
  return 'localStorage';                                               // 小量键值、跨会话持久
}
const cases = [
  [{ serverReads: true }, 'Cookie(HttpOnly + Secure + SameSite)'], // 会话凭证
  [{ largeOrStructured: true }, 'IndexedDB'],                      // 离线文章库
  [{ perTab: true }, 'sessionStorage'],                            // 多步表单草稿
  [{}, 'localStorage'],                                            // 主题偏好
];
for (const [need, expected] of cases) {
  const got = chooseStorage(need);
  assert.equal(got, expected);
  console.log(JSON.stringify(need), '->', got);
}
```

```text
{"serverReads":true} -> Cookie(HttpOnly + Secure + SameSite)
{"largeOrStructured":true} -> IndexedDB
{"perTab":true} -> sessionStorage
{} -> localStorage
```

四个需求各走一个分支，顺序不可交换：先问服务端可见性，再问容量，最后才是生命周期——把顺序颠倒就会得出「凭证放 localStorage」这类危险结论。

**边界与常见误解**：决策树是简化模型，维度冲突时要回到业务权衡——「既要持久又要大容量还要服务端可见」应拆成 Cookie 存凭证 + IndexedDB 存数据，而不是寻找全能存储。localStorage 里的任何数据用户和同源脚本都能改，不能存权限判据；敏感数据优先 HttpOnly Cookie 或干脆不落地。跨标签页同步除了 storage 事件还有 BroadcastChannel / SharedWorker，storage 事件只覆盖「localStorage 变更」这一种消息。也别忽视「数据可能被驱逐」（原理深挖 3）：选 localStorage 存唯一副本，等于接受随时丢失。

**对应基础知识**：容量与作用域事实见本章 2.1 表格；跨页广播机制见 2.3 的存储事件模拟；同步代价见原理深挖 1，配额风险见原理深挖 3；React 侧的封装实践见 [W03 · 自定义 Hook 与 Context](../04-前端框架-React/W03-自定义Hook与Context.md) 的 useLocalStorage。

## 4. 动手练习

| # | 练习 | 操作 | 验收 |
|---|------|------|------|
| 1 | 配额感知的存储包装器 | 在原理深挖 3 的 QuotaStore 基础上加 `remove(key)` 与 `keys()`（按最近使用排序）；写入被驱逐时记录日志；单条超限时抛错且不破坏已有数据 | 命中后驱逐顺序改变；remove 后再 get 返回 null；超限时 evicted 列表不变 |
| 2 | 抗竞态的 Worker RPC | 在原理深挖 4 的 rpc 外加一层 `latestOnly`：维护当前代次，响应到达时若 id 不是最新请求则丢弃；模拟「输入变化后旧响应迟到」 | 旧响应不进入结果；pending Map 最终为空；乱序到达仍正确配对 |
| 3 | 跨标签页主题同步 | 扩展 2.3 的模拟：给每个 tab 加 `onStorage(handler)`，写入后其他 tab 的 handler 收到 `{key, oldValue, newValue}` 并更新本地状态；再模拟 `clear()`（key 为 null） | 写入者自身 handler 不触发；clear 时所有其他 tab 收到 key=null；事件顺序与写入顺序一致 |
| 4 | 选型答辩 | 为任务卡的五份数据（主题、草稿、笔记库、凭证、导出计算）各写一段选型说明，必须引用五个维度中的至少两个，并指出一个被排除方案的致命缺陷 | 每段都能回答「为什么不是另外三种」；凭证方案提到 HttpOnly/SameSite；导出计算说明为何用 Worker 而非异步存储 |

## 5. 验收与自测

**行为验收**：

- [ ] 能默写四种存储的容量/生命周期/作用域/同步性对比表，误差只在厂商可调的数值上。
- [ ] 跑通本章全部五个模拟实验，且能先预测输出再运行。
- [ ] 完成练习 1–3，断言全部通过。
- [ ] 能说出 Worker 不能做的三件事（访问 DOM、读主线程变量、共享对象引用）。

**原理验收 · 先预测，再查看解释**：

`localStorage.setItem('user', { name: 'a' })` 之后 `getItem('user')` 返回什么？

<details>
<summary>完成预测后查看解释</summary>

返回字符串 `"[object Object]"`。值槽位只接受字符串，对象被隐式 `String()` 转换。正确做法是 `JSON.stringify` 后存入、取出后 `JSON.parse`，并接受原理深挖 2 列出的类型损失。

</details>

主线程向 Worker 先发请求 A（耗时 100ms）再发请求 B（耗时 10ms），onmessage 先收到谁的响应？按发送顺序取结果对吗？

<details>
<summary>完成预测后查看解释</summary>

先收到 B。postMessage 只保证同方向消息按发送顺序入队，不保证处理耗时；响应按完成顺序到达。必须按 id 配对（原理深挖 4），「先进先出」假设会全部错配。

</details>

把 `localStorage.setItem` 包进 `async` 函数并 `await`，页面就不卡了吗？

<details>
<summary>完成预测后查看解释</summary>

不。await 只让出异步函数的后半段，setItem 本身是同步 API，仍在主线程原地等待写入完成（W05 原理深挖 4）。要消除阻塞只能换异步存储（IndexedDB）或减小写入量/频率。

</details>

`postMessage` 传一个含循环引用和函数的对象，会发生什么？

<details>
<summary>完成预测后查看解释</summary>

循环引用没问题——结构化克隆用「已见对象表」保留循环；但函数无法克隆，整个消息抛出 DataCloneError，对象不会送达。先剥离函数（改为传可序列化的指令），再发送。

</details>

## 6. 小结与参考

**本章主问题**：数据放在浏览器哪里、计算放在哪条线程，才能既不丢、不卡、不越权？

**一条主线**：

```text
五维选型(服务端可见 → 容量结构 → 生命周期 → 跨页 → 同步代价)
  → 序列化边界(JSON 丢类型 / 克隆拒函数)
  → 配额与驱逐(数据可能消失)
  → Worker 卸载 CPU 密集任务(id 配对 + 代次抗竞态)
```

**三个关键词**：同步阻塞、结构化克隆、乱序配对。存储 API 的同步性决定主线程代价；序列化算法决定数据过边界后还剩什么；消息的乱序本性决定通信必须显式配对。

**最容易错**：

- 直接往 localStorage 存对象，得到 `"[object Object]"`。
- 以为 async/await 能化解同步 API 的阻塞。
- 假设 Worker 响应先发先回，或把迟到响应无条件写进状态。
- 把本地存储当唯一事实源，忽视配额驱逐与厂商清理策略。
- 凭证放 localStorage（XSS 可读）或 Cookie 不加 HttpOnly/SameSite（CSRF/窃取）。

**与前后章**：W05 的事件循环与取消是本章所有时序推导的地基；W06 的渲染帧概念解释「卡」的代价；往后进入 04-React 的 useLocalStorage 与状态持久化时，本章的选型与序列化边界就是那些 Hook 的底层约束。

**参考（MDN）**：

- [Web Storage API（localStorage / sessionStorage）](https://developer.mozilla.org/zh-CN/docs/Web/API/Web_Storage_API)
- [Window: storage 事件](https://developer.mozilla.org/zh-CN/docs/Web/API/Window/storage_event)
- [IndexedDB API](https://developer.mozilla.org/zh-CN/docs/Web/API/IndexedDB_API)
- [Web Workers API](https://developer.mozilla.org/zh-CN/docs/Web/API/Web_Workers_API)
- [结构化克隆算法](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Structured_clone_algorithm)
- [存储配额与驱逐标准](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria)
- [HTTP Cookie](https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Cookies)
- [JSON.stringify](https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Global_Objects/JSON/stringify)