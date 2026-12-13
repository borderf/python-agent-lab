---
courseOwned: true
---

# Day45 · 浏览器存储与 Worker

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 搜索条件刷新后还在，计算又不拖慢页面

刚翻到第二页，一刷新又回到第一页。变量会随页面一起重建，能把页码存到哪里？在同一个本地站点的控制台执行前三行，刷新，再执行第二、三行。

```js
localStorage.setItem("demo:filters", JSON.stringify({ page: 2 }))
const filters = JSON.parse(localStorage.getItem("demo:filters") ?? "{}")
console.log(filters.page)
localStorage.removeItem("demo:filters") // 试刷新时先略过这一行
```

`localStorage` 按来源保存字符串，读写是同步的。少量偏好很方便。大量文档要逐条检索时，可以用 IndexedDB 异步保存结构化记录。

若慢在给数万行算分，把计算移入 Web Worker。主线程通过 `worker.postMessage(rows)` 发出任务，Worker 计算后用 `postMessage(scores)` 回传。Worker 不能直接更新页面，主线程收到结果再改 DOM。消息复制也耗时，先测数据传输再决定是否拆分。

### 存下来的内容已经过期怎么办

早期版本可能把页码存成了字符串，甚至只写了一半。读取偏好时，可以给缺失、格式损坏和内容不合法的情况一个共同的起点。

```js
function readPage(raw) {
  try {
    const saved = JSON.parse(raw ?? "{}")
    const page = saved?.page
    return Number.isInteger(page) && page > 0 ? page : 1
  } catch {
    return 1
  }
}
for (const s of [null, "{", '{"page":0}', '{"page":3}']) {
  console.log(readPage(s))
}
```

输出为 1、1、1、3。`??` 在左边缺失时提供默认值，`?.` 在对象为空时停止继续取属性。捕获解析错误只能处理坏格式，页码是否合理还需要另一层判断。这里让函数接收字符串，因此清理规则可以脱离浏览器存储单独验证。

### 把一次计算发给 Worker

在通过本地 HTTP 服务打开的页面旁边放一个 `stats.js`，文件内容如下。

```js
self.onmessage = event => {
  const { id, scores } = event.data
  self.postMessage({ id, total: scores.reduce((a, b) => a + b, 0) })
}
```

在页面的脚本里运行下面的代码。不要直接双击本地文件来测试它，两份文件需要在同一个站点上提供。

```js
const worker = new Worker("./stats.js")
worker.onmessage = event => {
  console.log(event.data)
  worker.terminate()
}
worker.postMessage({ id: 7, scores: [80, 90] })
```

主页面发出消息后可以继续处理点击，稍后收到编号 7、总分 170。Worker 没有这个页面的 DOM，最终显示由页面负责。只有两个数时，启动线程和传递数据的开销通常超过求和本身。用大输入重复测量前，先把一次性关闭改成完成整批任务后再关闭。

### 课后练习

**试一试**　用户发起第二次查询时，第一次还在计算，如何避免旧结果覆盖页面？

<details class="course-answer">
<summary>核对思路</summary>

每次发送时分配递增编号，回复带回原编号。只渲染与当前编号相同的结果。把计算搬到另一个线程不会自动解决时序问题。

</details>

**阶段验收**　保存关键词后刷新，再删除对应存储项重新加载。前者恢复输入，后者回到空表单。遇到损坏的数据也应能重新搜索。

<!-- /course-reading -->

<details class="course-reference">
<summary>项目详解 · 浏览器存储与 Worker</summary>

[读写存储为什么会卡住输入](#原理深挖-1--读写存储为什么会卡住输入) · [复制数据时日期会变成什么](#原理深挖-2--复制数据时日期会变成什么) · [浏览器保存过的数据会一直在吗](#原理深挖-3--浏览器保存过的数据会一直在吗) · [后返回的结果一定更新吗](#原理深挖-4--后返回的结果一定更新吗) · [浏览器里的数据存在哪里](#原理深挖-5--浏览器里的数据存在哪里)

<!-- course-material -->

试着在刷新后读回上次的搜索词，再观察一次耗时操作对页面的影响。下文标为 javascript 的实验用 Node 模拟时序、配额和序列化。标为 js 的片段使用浏览器接口，要在浏览器里试。

## 1. 学习目标与前置知识

> **任务卡 · 本周场景**
> 你在做一个离线笔记应用：主题偏好要跨会话记住；多步表单草稿只在本标签页有效，关页即弃；几千篇笔记要能离线全文检索；登录凭证要让服务端每次请求都能识别；导出大 JSON 时页面不能卡。
> **问题**：这五份数据分别放哪里？为什么？导出计算能不能丢给另一个线程，丢过去的数据还是原来那份吗？
> **本周产出**：一张四种存储的选型对比表 + 一棵可执行的选型决策树；一个带配额与 LRU 驱逐的存储模拟；一个按 id 配对、能抗乱序的 Worker RPC 模拟。

学完应能：

- 说清 Cookie / localStorage / sessionStorage / IndexedDB 在容量、生命周期、作用域、同步性上的差异，并沿维度推导选型，而不是背结论。
- 解释 localStorage 同步写入为什么阻塞渲染，什么量级下必须换异步方案。
- 解释 JSON 序列化与结构化克隆的信息损失差异：undefined、函数、Date、Map、循环引用各是什么下场。
- 解释存储配额的两层结构与 LRU 驱逐，把「数据可能消失」当正常分支处理。
- 用消息队列 + id 配对写出抗乱序、抗竞态的 Worker 通信骨架，知道 Worker 无 DOM 访问的边界。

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

<a id="原理深挖-1--同步存储阻塞主线程的代价"></a>

### 原理深挖 1 · 读写存储为什么会卡住输入

`localStorage` 的读写要等操作完成后才返回。若每次敲键都把整份文档转成 JSON 再写入，输入处理也会一起等待。小偏好可以直接保存，大批数据更适合分批写入异步存储。

用 busy 循环模拟同步写盘耗时，用 `setTimeout` 模拟排在主线程队列里的渲染任务，对比同步与异步两条路径下「第一帧」的等待时间。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

「放进 async 函数里调 localStorage 就不阻塞」是错的——await 只让出异步函数的后半段，同步 API 本身仍在主线程原地执行（W05 原理深挖 4 的结论）。也不要把模拟里的 busy 循环当成浏览器真实实现：真实耗时取决于存储后端、磁盘与数据量，这里只复现「同步调用占住主线程、后续任务排队」的时序结构。几 KB 的配置同步写入代价可忽略，不必一律逃向 IndexedDB。高频写入大对象才是危险区。sessionStorage 与 localStorage 共享同一套同步机制，换 API 不解决阻塞。


<a id="原理深挖-2--序列化边界结构化克隆-vs-json-的信息损失"></a>

### 原理深挖 2 · 复制数据时日期会变成什么

日期经过 JSON 编码再解析，通常得到字符串。结构化克隆能保留 Date、Map 等支持的类型，还能处理循环引用。函数等值则不能这样传给 Worker。选格式前先列出接收方必须保留的类型。

同一个对象分别走 JSON 与克隆两条路，逐项对比信息损失。克隆一侧用手写 miniClone 复现「已见对象表」，再与 Node 内置 `structuredClone`（与浏览器 postMessage 同一算法）交叉验证。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

直接 `localStorage.setItem('obj', obj)` 会先隐式 `String(obj)` 得到 `"[object Object]"`，这是新手第一大坑。`JSON.stringify(undefined)` 返回 undefined 而不是字符串，顶层值与属性值的丢弃规则要分开记。结构化克隆也不克隆原型链：类实例克隆后只剩自有属性，方法全部丢失。需要零拷贝传大缓冲区时用 **Transferable**（转移所有权而非复制），原线程的 ArrayBuffer 会被置空（detached），这是克隆之外的第三条路。


<a id="原理深挖-3--存储配额与驱逐策略"></a>

### 原理深挖 3 · 浏览器保存过的数据会一直在吗

浏览器对站点存储有容量限制。空间不足时写入可能失败，某些数据还可能被清理。写入前后处理错误，缓存丢失时允许重建，重要资料应另有可靠副本。

用 Map + 容量上限模拟配额与 LRU 驱逐，验证「命中刷新最近使用」与「超限先驱逐再写入」。这是机制模拟，真实浏览器配额与驱逐策略因厂商而异，以 MDN 为准。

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

5MB 不是规范承诺而是常见实现。隐身模式配额更小甚至写不进。Safari 等浏览器对脚本可写存储还有「若干天无交互即清理」的策略，本地数据不能当唯一事实源，关键数据要有服务端副本。模拟里用字符串长度当字节数是简化，真实 localStorage 按 UTF-16 编码计量。真实 IndexedDB 也不会替你按条 LRU——它的事务模型与浏览器的源级驱逐是两回事。`navigator.storage.persist()` 可申请持久标记以降低被驱逐概率，但是否批准由浏览器决定。


<a id="原理深挖-4--worker-消息时序与竞态"></a>

### 原理深挖 4 · 后返回的结果一定更新吗

主线程发出查询 1 和查询 2，若交给不同 Worker，查询 2 可能先返回。发出任务时带上编号，收到回复时和当前编号比较。这样即使旧任务最后完成，也不会改掉最新页面。

用不同延时的 `setTimeout` 模拟 Worker 里耗时不同的任务，观察响应乱序到达。分别用「id 配对」与「先进先出假设」处理同一批响应，对比结果。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

消息传递本身有成本——结构化克隆大对象可能比计算本身还贵，小任务丢进 Worker 反而更慢，Transferable 可缓解。Worker 里没有 `window`/`document`，不能操作 DOM，结果必须回传主线程渲染。但 fetch、IndexedDB、定时器在 Worker 里可用。`terminate()` 是强制终止，不保证 Worker 内的清理代码执行。也不要把「按 id 配对」当成「取消旧请求」：配对只保证不错配，旧响应仍会到达并可能被写进状态，抗竞态还需要代次校验或协作取消。


<a id="原理深挖-5--选型决策树五个维度依次过滤"></a>

### 原理深挖 5 · 浏览器里的数据存在哪里

只在当前页面使用就放内存。少量偏好要跨刷新保留，可以用本地存储。大量结构化资料需要索引和异步访问时，考虑 IndexedDB。再问一句，用户换了设备还能不能找回，若需要就要考虑服务端同步。

把决策树写成函数，用四个典型需求验证分支走向。这是机制模拟，真实选型还要结合团队与兼容性约束。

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

决策树是简化模型，维度冲突时要回到业务权衡——「既要持久又要大容量还要服务端可见」应拆成 Cookie 存凭证 + IndexedDB 存数据，而不是寻找全能存储。localStorage 里的任何数据用户和同源脚本都能改，不能存权限判据。敏感数据优先 HttpOnly Cookie 或干脆不落地。跨标签页同步除了 storage 事件还有 BroadcastChannel / SharedWorker，storage 事件只覆盖「localStorage 变更」这一种消息。也别忽视「数据可能被驱逐」（原理深挖 3）：选 localStorage 存唯一副本，等于接受随时丢失。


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

不。await 只让出异步函数的后半段，setItem 本身是同步 API，仍在主线程原地等待写入完成。要消除阻塞只能换异步存储（IndexedDB）或减小写入量/频率。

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


**参考（MDN）**：

- [Web Storage API（localStorage / sessionStorage）](https://developer.mozilla.org/zh-CN/docs/Web/API/Web_Storage_API)
- [Window: storage 事件](https://developer.mozilla.org/zh-CN/docs/Web/API/Window/storage_event)
- [IndexedDB API](https://developer.mozilla.org/zh-CN/docs/Web/API/IndexedDB_API)
- [Web Workers API](https://developer.mozilla.org/zh-CN/docs/Web/API/Web_Workers_API)
- [结构化克隆算法](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Structured_clone_algorithm)
- [存储配额与驱逐标准](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria)
- [HTTP Cookie](https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Cookies)
- [JSON.stringify](https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Global_Objects/JSON/stringify)

</details>
