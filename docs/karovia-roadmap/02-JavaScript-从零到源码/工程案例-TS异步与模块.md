---
courseOwned: true
---

# Day44 · 异步请求的错误处理

<!-- course-reading -->

### 同时查两份资料，其中一个失败怎么办？

能查到制度，档案库却刚好离线。页面应该怎样保留可用的那一半？新建 `sources.ts`，让一个函数返回文字，另一个故意报错。

```ts
export async function policy(): Promise<string> { return "差旅制度" }
export async function archive(): Promise<string> { throw new Error("档案库离线") }
```

在 `main.ts` 中决定页面怎样处理失败。

```ts
import { policy, archive } from "./sources.js"

async function main() {
  const results = await Promise.allSettled([policy(), archive()])
  for (const r of results) {
    console.log(r.status === "fulfilled" ? r.value : "该来源不可用")
  }
}
main()
```

在装有 TypeScript 的环境里，新建一个空的练习目录放这两个文件。再在**练习目录**新建 `package.json`，写入 `{"type":"commonjs"}`。这让 Node 按编译器输出的模块格式加载文件，不受上级项目的配置影响。

```sh
npx tsc --strict --target es2020 --module commonjs main.ts sources.ts
node main.js
```

输出依次是“差旅制度”和“该来源不可用”。导入路径中的 `.js` 对应编译后的文件。

`allSettled` 等所有调用结束，逐个保留成败状态。`Promise.all` 在其中一个拒绝时就会拒绝，其他操作仍可能继续。模块负责提供能力，页面负责判断残缺的结果是否还有用。

### 换一种等待方式

保留 `sources.ts`，在 `main.ts` 里把原来的 `main` 函数替换成下面的版本。重新编译、运行。

```ts
async function main() {
  try {
    const [a, b] = await Promise.all([policy(), archive()])
    console.log(a, b)
  } catch (err) {
    console.log(err instanceof Error ? err.message : "读取失败")
  }
}
```

这次只能看见“档案库离线”。`policy()` 可以成功，但两份资料没有一起成功，程序跳到 `catch`。如果要把两个来源的数字相减，只有一个数就不能计算，整组失败很合理。如果页面上是两个互相独立的栏目，可以用原来的 `allSettled`，让读者先看已经拿到的资料。

把 `archive` 暂时改为 `return "档案目录"`。两种版本都应该展示两个来源。这样可以分清错误处理和正常显示是否各自正确。

### 等全部结束，保留每一份结果

```ts
async function collect() {
  const names = ["目录", "正文"]
  const results = await Promise.allSettled([
    Promise.resolve(["借阅"]),
    Promise.reject(new Error("超时"))
  ])
  results.forEach((result, index) => {
    if (result.status === "fulfilled") {
      console.log(names[index], result.value)
    } else {
      console.log(names[index], "不可用")
    }
  })
}
collect()
```

第一项可显示“借阅”，第二项要显示“不可用”。返回的数组按输入顺序排列。若两项缺一不可，用 `Promise.all` 可以更早知道整体失败，但其他任务不会因此自动停下。对耗时很长的请求还需要由调用方发出取消信号，并防止迟到的结果写回页面。

### 课后练习

**试一试**　如果档案库离线，把它显示成“共 0 条”有什么问题？

<details class="course-answer">
<summary>核对思路</summary>

0 条意味着查询成功且没有命中。离线意味着数量未知。若业务必须查全才能出报告，就应阻止生成完整报告。

</details>

**独立练习**

让一份资料正常返回、另一份失败。先保留能用的结果并标清缺失来源，再交换两者的完成顺序，结果归属不能改变。

<!-- /course-reading -->

<details class="course-reference">
<summary>项目详解 · 异步请求的错误处理</summary>

<!-- course-material -->

先读 JavaScript 的异步、模块与 TypeScript 类型课，再做下面两个案例。此时 Promise、类型收窄和模块导入都已有具体含义，可以集中推演超时、取消与工程边界，而不必在学习 JavaScript 异步时猜测类型语法。


<!-- course-capstones -->
## 综合案例：把本章知识连起来

先完成上面的用法与对应原理，再用下面的完整案例串起输入、执行过程和失败边界。各节原理保留在知识点旁；这里集中走查整段程序，便于连续推演。

### 深入精讲：异步、并发、取消与超时

<!-- lesson-begin: typescript-book-05 -->

#### TS05 · 1. 学习目标与前置知识

能区分顺序等待与并发执行，能用 `Promise.allSettled` 保留部分失败，用 `AbortController` 取消，用超时与有限重试避免无限等待，并知道哪些操作不能盲目重试。前置：第 1–4 章；Promise/事件循环不熟先读[附录D](TS-附录D-JavaScript与浏览器基础.md)。

**本章从这里开始：** 页面要同时加载文档、引用和模型状态；一个请求很慢，用户离开页面后请求还在跑。并发、取消、超时和重试如果混在一起，很容易留下未处理 Promise 或重复写入。

#### TS05 · 2. 基础知识讲解

##### TS05 · 2.1 Promise 表示“未来的一次结果”

```ts
async function fetchJson(url: string): Promise<unknown> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}
```

`async`函数返回Promise，用它表示将来成功得到的值或失败原因。执行`await`时，当前异步函数等待这个结果；如果Promise拒绝，`await`这一处会抛出错误。如果启动了Promise却没有等待或安排错误处理，失败可能无人处理；请求也可能在组件已卸载后才回来，继续尝试更新状态。

```ts
const pending = fetchJson("/api/search");
// 这里没有 await；错误不会被当前 try/catch 捕获
```

##### TS05 · 2.2 顺序与并发

顺序等待适合“后一步依赖前一步”：

```ts
const me = await fetchJson("/api/me");
if (typeof me !== "object" || me === null || !("id" in me) || typeof me.id !== "string") {
  throw new Error("me 响应缺少字符串 id");
}
const documents = await fetchJson(`/api/users/${me.id}/documents`);
```

彼此独立的请求应并发，否则总耗时相加：

```ts
const [documents, citations] = await Promise.all([
  fetchJson("/api/documents"),
  fetchJson("/api/citations"),
]);
```

`Promise.all` 在任一失败时整体拒绝，其他 Promise 仍会继续执行（不会自动取消）。需要保留成功项时用 `Promise.allSettled`：

```ts
const results = await Promise.allSettled([
  fetchJson("/api/documents"),
  fetchJson("/api/citations"),
]);
for (const result of results) {
  if (result.status === "fulfilled") console.log(result.value);
  else console.error(result.reason);
}
```

##### TS05 · 2.3 取消：`AbortController`

```ts
async function loadWithSignal(url: string, signal: AbortSignal): Promise<unknown> {
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}

const controller = new AbortController();
const task = loadWithSignal("/api/search", controller.signal);
controller.abort();
await task.catch((error) => {
  if (error instanceof DOMException && error.name === "AbortError") return;
  throw error;
});
```

取消是协作请求：`fetch` 会中止，但你自己写的循环、`setTimeout` 或第三方库不一定响应。长任务要检查 `signal.aborted`，并在清理函数里释放定时器、监听器和流读取器。

`AbortSignal.timeout(ms)` 可以生成超时信号；需要同时响应外部取消时用 `AbortSignal.any([signal, AbortSignal.timeout(ms)])`（新运行时支持）。不支持时手写 `setTimeout` + `controller.abort()`。

##### TS05 · 2.4 超时与重试

```ts
async function withTimeout<T>(run: (signal: AbortSignal) => Promise<T>, ms: number): Promise<T> {
  if (!Number.isFinite(ms) || ms <= 0) throw new RangeError("ms 必须是正数");
  const controller = new AbortController();
  let timer: ReturnType<typeof setTimeout> | undefined;
  const timeout = new Promise<never>((_resolve, reject) => {
    timer = setTimeout(() => {
      const error = new DOMException(`操作超过 ${ms}ms`, "TimeoutError");
      controller.abort(error);
      reject(error);
    }, ms);
  });
  try {
    // race只决定调用方何时收到拒绝；底层run仍须自己响应signal。
    return await Promise.race([run(controller.signal), timeout]);
  } finally {
    if (timer !== undefined) clearTimeout(timer);
  }
}
```

重试只适合**可重试**且**幂等**的操作。GET 可以重试；POST 如果没有幂等键，超时后可能已经写入，重试会重复。重试要有上限、退避和抖动：

```ts
async function retry<T>(
  run: () => Promise<T>,
  shouldRetry: (error: unknown) => boolean,
  attempts = 3,
): Promise<T> {
  if (!Number.isInteger(attempts) || attempts < 1) throw new RangeError("attempts 必须是正整数");
  let last: unknown;
  for (let index = 0; index < attempts; index += 1) {
    try {
      return await run();
    } catch (error) {
      last = error;
      if (index === attempts - 1 || !shouldRetry(error)) throw error;
      const delay = 200 * 2 ** index + Math.random() * 100;
      await new Promise((resolve) => setTimeout(resolve, delay));
    }
  }
  throw last;
}
```

重试前要判断错误类型：认证失败、输入错误不应重试；网络抖动、429、5xx 才可能。`Retry-After` 要遵守。这个最小实现还没有把取消信号与总时限传入重试等待，接入项目前必须补上，避免用户取消后背避仍在继续。

##### TS05 · 2.5 Promise 并发、部分失败与取消对照

下面用本地 Promise 复现结果差异，不访问网络：

```ts
async function comparePromises(): Promise<void> {
  try {
    await Promise.all([Promise.resolve("文档"), Promise.reject(new Error("引用失败"))]);
  } catch (error) {
    console.log("all:", error instanceof Error ? error.message : String(error));
  }
  const settled = await Promise.allSettled([
    Promise.resolve("文档"),
    Promise.reject(new Error("引用失败")),
  ]);
  console.log("allSettled:", settled.map((item) => item.status).join(","));
}
void comparePromises();
```

**预期输出**：

```text
all: 引用失败
allSettled: fulfilled,rejected
```

| 写法 | 等待谁 | 失败时返回值 | 是否自动取消其他任务 |
| --- | --- | --- | --- |
| 顺序 `await a(); await b()` | 先 a 完成，再启动 b | 在失败处抛出 | 没有启动的任务不会启动 |
| `Promise.all([a, b])` | 全部成功；任一拒绝时提前结束等待 | 第一个拒绝原因 | 否 |
| `Promise.allSettled([a, b])` | 全部进入 fulfilled/rejected | 两个结果组成的数组 | 否 |
| `mapLimit(items, 2, run)` | 最多同时运行两个 worker | 数组或首个 worker 拒绝 | 否，本章版本没有 controller |

编译时先运行 `pnpm exec tsc --noEmit`；运行转译产物时观察 `settled` 的判别字段。`Promise.allSettled` 的拒绝结果中 `reason` 是 `any`，记录日志前仍应按 `unknown` 处理。常见错误是看到 `allSettled` 就认为所有请求都成功，或看到 `all` 失败就以为 `b()` 被终止。

##### TS05 · 2.6 取消、超时与重试不是同一件事

| 机制 | 谁发起 | 对正在运行任务的影响 | 调用方拿到什么 |
| --- | --- | --- | --- |
| `controller.abort()` | 用户离开、查询切换 | 通知响应 signal 的操作；不强制终止 | 操作通常以 `AbortError` 拒绝 |
| `AbortSignal.timeout(ms)` 或 `withTimeout` | 计时器 | 到点通知取消；忽略 signal 的代码继续跑 | `TimeoutError` 或超时 Promise 拒绝 |
| `retry` | 捕获到错误后的策略 | 再调用一次 `run`，产生新操作 | 成功值或最终错误 |

```ts
const controller = new AbortController();
console.log(controller.signal.aborted); // false
controller.abort();
console.log(controller.signal.aborted); // true
```

**预期输出**为 `false`、`true`。`abort()` 的返回类型是 `void`，不会返回“Promise 已停止”的确认。`withTimeout` 的 `Promise.race` 只让调用方先收到拒绝；回调若忽略 `signal`，之后仍可能修改变量，所以必须用运行归属或代次标记丢弃迟到结果。重试则必须新建操作并重新检查幂等性，不能把超时和取消也当成普通失败再次执行。

#### TS05 · 3. 原理讲解与推导

##### TS05 · 3.1 事件循环与阻塞

JavaScript 主线程是单线程事件循环。`await` 让出执行权，但不是多线程；CPU 密集循环、同步解析大 JSON、同步加密仍会阻塞界面。CPU 工作要移到 Worker，Node 端可用 Worker Threads 或子进程；I/O 用异步 API。

用三处日志辨别同步与异步。在一个函数中先打印 `start`，安排 `Promise.resolve().then(...)` 打印 `then`，最后直接打印 `end`。预计先看到 `start`、`end`，再看到 `then`。即使 Promise 已完成，回调仍要等当前同步栈返回。用它解释为什么在同一段同步代码里读取状态可能仍是旧值。

##### TS05 · 3.2 并发不是越多越好

同时发 100 个请求会压垮后端、触发限流、增加内存。用并发上限：

```ts
async function mapLimit<T, R>(
  items: readonly T[],
  limit: number,
  run: (item: T) => Promise<R>,
): Promise<R[]> {
  if (!Number.isInteger(limit) || limit < 1) {
    throw new RangeError("limit 必须是正整数");
  }
  const results: R[] = new Array(items.length);
  let next = 0;
  async function worker(): Promise<void> {
    while (next < items.length) {
      const index = next++;
      // index 一定小于 items.length；T 本身可以是 undefined，
      // 所以不能按“值是否为 undefined”跳过，否则会漏掉合法元素。
      results[index] = await run(items[index] as T);
    }
  }
  const workers = Math.min(limit, items.length);
  await Promise.all(Array.from({ length: workers }, worker));
  return results;
}
```

`next++` 在单线程事件循环里是安全的；每个 worker 取一个索引，完成后继续取，形成有界并发。错误处理要明确：一个失败是否停止全部、是否保留已完成结果。`limit` 为零、负数或非整数应直接拒绝；`items` 里的 `undefined` 是合法值，不能当“没有元素”跳过。

`mapLimit` 的返回值按原索引写回，所以即使第二个任务先完成，结果顺序仍与输入一致。配套实现位于 `map-limit.ts`；用 `[1, undefined, 3]`、并发上限 `2`、异步回调 `String(value)` 调用时，**预期返回值**是 `["1", "undefined", "3"]`，调用次数为 3，观测到的最大并发数为 2。空输入不启动 worker，返回 `[]`；`limit` 为 `Infinity`、`0.5` 或 `-1` 时抛出 `RangeError`。常见错误是把结果写成 `push`，让完成顺序替换输入顺序。

`withTimeout` 会及时拒绝调用方并**通知**回调取消，但不能强制停止一个不响应 `signal` 的回调。回调若忽略信号，仍可能继续执行并在稍后修改外部状态；要让它真正可中止，必须把信号传到底层 I/O，或在边界做隔离/丢弃结果。`Promise.race` 也不会取消输掉的一方，因此超时后的迟到结果必须丢弃。

`retry` 能否安全执行，取决于接收方契约，而不只是“有网络错误”或“带幂等键”：要确认动作身份、载荷、当前授权、预算和重复执行的业务后果。没有幂等键的写操作、权限已变化、载荷已过期时，不应自动重试。

##### TS05 · 3.3 取消与资源清理

取消不是“把 Promise 丢掉”，而是让底层操作停止并清理。需要清理的包括：定时器、事件监听、流读取器、WebSocket、Worker。`finally` 是统一清理位置。

##### TS05 · 超时之后哪个工作还在继续

把 fetch 与一个定时拒绝的 Promise 交给 Promise.race，计时器可以先让调用方返回，但底层请求仍可能在运行。将 AbortSignal 传给实际读取网络的一层，才能通知它退出。即使客户端停止等待，服务端也可能已经提交动作，所以重试写入还需要动作键。

#### TS05 · 4. 示例与逐步走查

下面并发加载三个独立资源，允许部分失败，并接受外部取消信号（本例不包含整体超时，见下文第 4 点）：

```ts
type Loaded<T> = { ok: true; value: T } | { ok: false; error: string };

async function loadDashboard(signal: AbortSignal): Promise<{
  documents: Loaded<unknown>;
  citations: Loaded<unknown>;
  model: Loaded<unknown>;
}> {
  const tasks = [
    ["documents", "/api/documents"],
    ["citations", "/api/citations"],
    ["model", "/api/model/status"],
  ] as const;
  const settled = await Promise.allSettled(
    tasks.map(async ([key, url]) => {
      const response = await fetch(url, { signal });
      if (!response.ok) throw new Error(`${key}: HTTP ${response.status}`);
      return [key, (await response.json()) as unknown] as const;
    }),
  );
  const output = {
    documents: { ok: false, error: "未加载" } as Loaded<unknown>,
    citations: { ok: false, error: "未加载" } as Loaded<unknown>,
    model: { ok: false, error: "未加载" } as Loaded<unknown>,
  };
  settled.forEach((result, index) => {
    const key = tasks[index]![0];
    output[key] = result.status === "fulfilled"
      ? { ok: true, value: result.value[1] }
      : { ok: false, error: String(result.reason) };
  });
  return output;
}
```

逐步解释：

1. `allSettled` 不会因一个资源失败而丢弃其他成功结果；每个资源单独映射为 `Loaded`。
2. `tasks` 用 `as const` 保留键的字面量，`output[key]` 才能被正确索引；`allSettled` 保证结果数与输入数相同，因此 `tasks[index]!` 的不为空断言依据这一 API 不变式。
3. `signal` 传给每个 `fetch`；外部取消时所有请求一起中止。
4. 实际项目还要给整体加超时、对错误分类，并在组件卸载时 abort。

在离线测试中给三个 URL 注入可控 `fetch`：文档返回 `{"id":"D1"}`，引用返回 500，模型状态返回 `{"ready":true}`。调用 `loadDashboard(new AbortController().signal)` 的**预期结构**为：

```text
documents.ok = true，documents.value = { id: 'D1' }
citations.ok = false，citations.error = "citations: HTTP 500"
model.ok = true，model.value = { ready: true }
```

返回对象的键顺序可能受运行环境影响，应逐项断言，不比较整个 JSON 字符串。这里没有整体超时，所以“某个 fetch 永远 pending”会让 `allSettled` 永远等待；这正好说明 `allSettled` 解决部分失败，不解决总时限。

#### TS05 · 5. 练习

##### TS05 · 练习一：跟写

给 `retry` 增加可取消的退避等待与总时限：外部取消或预算到期时立即停止，清理定时器；用测试证明取消后不会发起下一次调用。

##### TS05 · 练习二：改造

把 `mapLimit` 改成“任一失败即停止并取消其他任务”，用 `AbortController` 传递取消；比较“保留部分结果”和“全有或全无”的适用场景。

##### TS05 · 练习三：独立

验证 `withTimeout`：超时错误名称为 `TimeoutError`，`finally` 清理定时器；回调响应 `signal` 时不再写外部状态。再写一个反例：回调忽略 `signal` 时仍会继续完成，说明超时只通知取消，调用方必须丢弃迟到结果，不能把它当强制终止。

#### TS05 · 6. 验收与自测

**行为验收：** 独立请求并发；部分失败保留成功项；取消后无后续状态写入；超时清理定时器；重试只发生在可重试错误上。

**原理验收：** 能解释事件循环、`Promise.all` 与 `allSettled` 的差异、取消的协作性；能说出一个“不能重试”的 POST 例子。

##### TS05 · 6.1 先预测，再查看解释

`await Promise.all([a(), b()])` 中 `a()` 失败后，`b()` 会立即停止吗？

<details>
<summary>完成预测后查看解释</summary>

不会。`Promise.all` 在第一个拒绝时让外层 Promise 拒绝，但已经启动的 `b()` 仍继续执行；它不会自动取消。需要取消时传同一个 `AbortSignal`，并让 `b()` 响应信号——共享 signal 只保证一起收到取消通知，不会自动终止已经开始的底层操作。

</details>

#### TS05 · 7. 面试问答与参考回答

**问：`Promise.all` 和 `Promise.allSettled` 怎么选？**

需要全部成功才继续时用 `all`；需要展示部分成功/部分失败时用 `allSettled`。`all` 失败不会取消其他任务，需要额外 `AbortController`。

**问：取消一个 Promise 会发生什么？**

Promise 本身不可取消；取消要传给底层操作（`fetch`、流、定时器）。被取消的操作通常以 `AbortError` 拒绝，调用方要识别并清理资源，不能只忽略 Promise。

**问：哪些请求可以重试？**

幂等且错误可重试的请求：GET、带幂等键的写操作、429/5xx/网络抖动。无幂等键的 POST 超时后可能已执行，重试会重复写入；应先查询或对账。

#### TS05 · 8. 本章小结与参考

##### TS05 · 8.1 一页知识地图

**本章主问题：** 页面同时加载文档、引用和模型状态，用户离开后请求还在跑——谁负责取消、超时和收尾？

**一条主线：**

```text
独立请求 → allSettled + 并发上限 → AbortSignal 传播取消 → 超时、退避与有限重试 → finally 清理
```

**三个关键词：** Promise、取消、并发上限。Promise 表示未来的一次结果，`AbortSignal` 把取消传到 I/O，并发上限和重试策略决定失败时的成本。

**最容易错：**

- 忘记 `await`，留下未处理拒绝，或卸载后继续写状态。
- 以为 `Promise.all` 一失败就会取消其他请求：需要在失败处理里主动调用 abort，并让底层操作响应共享的 signal；仅传同一个 signal 不会自动触发取消。
- 把 `withTimeout` 当强制终止：回调不响应 signal 时仍会跑完并改外部状态。
- 对无幂等键的 POST 超时后直接重试，或让 `mapLimit` 把合法的 `undefined` 元素跳过。

**与前后章：** 前置案例的错误分类告诉哪些失败可重试；后续相关课程需要把 signal 和断流处理接到 SSE reader 上，边收边渲染。

**学完应能：**

- 用 `Promise.allSettled` 让三个资源独立成败，并给整体超时；
- 取消后确认没有后续状态写入，定时器和监听器都清掉；
- 写 `mapLimit` 并拒绝零、负数和非整数 `limit`；
- 说出一个不能自动重试的写操作，以及重试前要核对哪些条件。

##### TS05 · 8.2 参考与后续学习

参考：[Promise](https://developer.mozilla.org/docs/Web/JavaScript/Reference/Global_Objects/Promise)、[AbortController](https://developer.mozilla.org/docs/Web/API/AbortController)、[Fetch](https://developer.mozilla.org/docs/Web/API/Fetch_API)。

<!-- lesson-end -->

### 深入精讲：模块、包、构建与工程化

<!-- lesson-begin: typescript-book-07 -->

#### TS07 · 1. 学习目标与前置知识

能解释 ESM 与 CommonJS 的差异，能配置 `package.json`/`tsconfig`，能用 pnpm 管理依赖与 workspace，能区分 `tsc` 类型检查与打包器构建，能让 CI 在干净环境复现。搜索路线的前置是第 1–5 章。先看模块解析、构建入口和类型导入；涉及 SSE 客户端的例子在读完第 6 章后回看。

**本章从这里开始：** 代码在本机能跑，换一台机器就报 `Cannot find module`；`tsc` 通过，`vite build` 却失败；本地装了依赖，CI 因 lockfile 不一致挂掉。Java 的 classpath、Maven 多模块和编译插件，在 TypeScript 里分别对应什么？

#### TS07 · 2. 基础知识讲解

##### TS07 · 2.1 ESM 与 CommonJS

Node 有两套模块系统：

- **CommonJS（CJS）**：`require()` / `module.exports`，同步加载，历史上是 Node 默认。
- **ES Modules（ESM）**：`import` / `export`，静态分析，浏览器原生支持。

新项目优先 ESM。`package.json` 写 `"type": "module"`，`.ts` 编译成 `.js` 后按 ESM 解释；需要 CJS 的文件用 `.cjs`，需要 ESM 的用 `.mjs`。

```ts
// src/money.ts
export type Cents = number;

export function formatCents(cents: Cents): string {
  return `¥${(cents / 100).toFixed(2)}`;
}
```

```ts
// src/index.ts
import { formatCents } from "./money.js";

console.log(formatCents(1990));
```

注意导入路径写 `./money.js`，不是 `./money.ts`：TypeScript 编译后运行时找的是 `.js`。`moduleResolution: "NodeNext"` 会按 Node 的 ESM 规则解析，允许源码里写 `.js` 并映射到 `.ts`。Vite 项目常用 `"Bundler"` 解析，可以省略扩展名，但库/Node 项目不要依赖打包器的宽松规则。

`import type` 只导入类型，编译后消失：

```ts
import type { Cents } from "./money.js";
import { formatCents } from "./money.js";

const amount: Cents = 1990;
console.log(formatCents(amount));
```

打开 `verbatimModuleSyntax` 后，类型导入必须写 `import type`，避免运行时残留一个不存在的导出。Java 的 `import` 只影响编译期名称解析；TypeScript 的 `import` 可能产生运行时副作用，两者不能直接类比。

##### TS07 · 2.2 `package.json` 是契约，不只是依赖清单

一个可交付的包至少说明：

```json
{
  "name": "@docpilot/console",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "packageManager": "pnpm@10.11.0",
  "engines": { "node": ">=22" },
  "scripts": {
    "typecheck": "tsc --noEmit",
    "build": "vite build",
    "test": "vitest run"
  },
  "dependencies": {},
  "devDependencies": {}
}
```

- `private: true` 防止误发布；
- `packageManager` 固定 pnpm 版本，CI 用 Corepack；
- `engines` 说明 Node 下限；
- `dependencies` 是运行时依赖，`devDependencies` 只用于开发/构建/测试；
- `scripts` 是团队和 CI 的入口，不要求每个人记住长命令。

库还要写 `exports`，明确哪些路径是公开 API：

```json
{
  "exports": {
    ".": {
      "types": "./dist/index.d.ts",
      "import": "./dist/index.js"
    }
  },
  "files": ["dist"]
}
```

`exports` 是包边界：未列出的内部文件不能被外部 import。Java 的 `module-info.java`/包可见性也表达边界，但 npm 包的边界默认更松，必须显式收。

##### TS07 · 2.3 `tsconfig`：类型检查的编译契约

应用和库的配置不同。应用常用：

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "verbatimModuleSyntax": true,
    "noEmit": true,
    "skipLibCheck": true
  },
  "include": ["src"]
}
```

库/Node 项目把 `module`/`moduleResolution` 改成 `NodeNext`，并设置 `noEmit: false`、`declaration: true`、`outDir: "dist"`、`rootDir: "src"`，由 `tsc` 产出 `.js` 与 `.d.ts`。若沿用上面的应用配置，必须显式覆盖 `noEmit: true`，否则即使设置了 `outDir` 也不会有文件输出。

几个容易混淆的选项：

- `noEmit`：只检查，不产出；应用交给 Vite/Rollup 打包时常这样。
- `skipLibCheck`：跳过依赖声明文件的类型检查，能加速，但不能掩盖自己代码的错误。
- `paths` 别名：`@/*` 只在类型检查/打包器配置一致时才有效；Node 运行时不会自动认识，库不要依赖别名。
- `isolatedModules`：保证每个文件可独立转译；Vite/esbuild 需要，避免 `const enum` 等跨文件假设。

`tsc --noEmit` 是类型检查，不是打包；`vite build` 是打包，不负责完整类型检查（Vite 用 esbuild 转译，类型错误可能不阻塞）。CI 要两条都跑。

##### TS07 · 2.4 构建：类型检查与打包分开

```text
源码 .ts/.tsx
  ├─ tsc --noEmit        只做类型检查，不产出
  └─ tsc（库配置）        生成 .js 与 .d.ts
  └─ Vite/Rollup/esbuild 转译、打包、压缩、source map
```

应用构建通常输出 `dist/`，由静态服务器托管；库构建输出 ESM（必要时 CJS）和 `.d.ts`，并写 `exports`。source map 用于线上定位，但不要把含密钥的源码映射公开。

Java 的 `javac` 同时编译和产出 class；TypeScript 把“类型检查”和“打包”拆成两条工具链，这是常见困惑来源。不要指望 `vite build` 失败来发现所有类型错误。

确认打包命令是否同时检查类型。很多转译步骤能去除类型后产出 JavaScript，即使存在明显的参数类型错误。实验里先改错一个函数入参，再分别执行仓库的类型检查与构建。记录哪个命令在拒绝错误，CI 再把相应检查接到发布门禁。

##### TS07 · 2.5 pnpm、lockfile 与 workspace

```powershell
corepack enable
pnpm install
pnpm add -D typescript vite vitest
pnpm typecheck
pnpm build
```

`pnpm-lock.yaml` 必须提交；CI 用 `pnpm install --frozen-lockfile`，锁文件与 `package.json` 不一致时直接失败。Java 的 `pom.xml`/`build.gradle` 锁版本，npm 生态需要 lockfile 才能复现。

多包仓库用 workspace：

```yaml
# pnpm-workspace.yaml
packages:
  - "apps/*"
  - "packages/*"
```

```json
{
  "dependencies": {
    "@docpilot/contracts": "workspace:*"
  }
}
```

`workspace:*` 表示使用本地包，不发布也能联调。包之间通过 `exports` 暴露公共 API，不互相深入 `src`。小项目不要为了“看起来像大厂”上 monorepo；一个包能解决就先一个包。

##### TS07 · 2.6 环境变量与配置

Node 读 `process.env`，Vite 浏览器侧只暴露 `import.meta.env.VITE_*`。**只有 `VITE_` 前缀的变量会进入浏览器包**，不要把模型密钥写成 `VITE_OPENAI_KEY`。

```ts
/// <reference types="vite/client" />
// src/config.ts

function required(name: string): string {
  const value = import.meta.env[name as keyof ImportMetaEnv];
  if (typeof value !== "string" || value.length === 0) {
    throw new Error(`缺少环境变量 ${name}`);
  }
  return value;
}

export const config = {
  apiBaseUrl: required("VITE_API_BASE_URL"),
};
```

配置在启动时校验，失败就明确报错，不要等到第一次请求才出现 `undefined/api`。Node BFF 的密钥只放服务端环境变量，前端永远不接触。

##### TS07 · 2.7 模块格式与解析方式对照

模块格式（ESM/CJS）说明运行时怎样加载文件；解析方式（NodeNext/Bundler）说明 TypeScript 怎样找到导入目标。它们相关，但不是同一个开关。

| 场景 | `module` / `moduleResolution` | 源码导入写法 | 产物与运行方式 |
| --- | --- | --- | --- |
| Node ESM 库 | `NodeNext` / `NodeNext` | `./money.js` | `tsc` 生成 `.js`/`.d.ts`，Node 直接加载 |
| Vite 浏览器应用 | `ESNext` / `Bundler` | `./money` 或 `./money.js` 都可 | `tsc --noEmit` 检查，Vite 打包后浏览器加载 |
| 独立 ESM 脚本 | Node 对 `.mjs` 使用 ESM | `./money.mjs` | 不经 TypeScript，由 Node 运行 |
| 独立 CJS 脚本 | Node 对 `.cjs` 使用 CJS | `require("./money.cjs")` | 不经 TypeScript，由 Node 运行 |

```ts
// 在 ESM Node 项目中，money.ts 与 index.ts 都需要被 include。
import { formatCents } from "./money.js";
import type { Cents } from "./money.js";

const amount: Cents = 1990;
console.log(formatCents(amount)); // ¥19.90
```

**预期输出**为 `¥19.90`。执行过程：`pnpm exec tsc` 生成同目录或 `outDir` 下的 `money.js`、`index.js`，再用 Node 运行 `index.js`；若配置 `noEmit: true`，则没有 `.js` 可运行。不要为了“让它跑”把源码导入直接改成 `.ts`，那会绕过 Node 的实际文件布局。

常见错误：在 Node ESM 中写无扩展名的 `./money`；把需要运行时的值写成 `import type`；或认为 `"type": "module"` 会把 `.ts` 自动转成 `.js`。当前 `exports` 示例只有 `import` 条件，不能用 `require()` 导入这个 ESM 入口。

##### TS07 · 2.8 类型检查、转译与打包的输出对照

| 命令 | 是否检查完整类型 | 是否产出可运行文件 | 成功时通常输出 |
| --- | --- | --- | --- |
| `pnpm exec tsc --noEmit` | 是 | 否 | 无 |
| `pnpm exec tsc`（库配置） | 是 | 是，`.js` 与 `.d.ts` | 无 |
| `pnpm exec vite build`（应用） | 默认否，只做 esbuild 转译 | 是，`dist/` 静态产物 | 文件清单与构建统计 |

```text
src/money.ts(3,12): error TS2307: Cannot find module './missing.js' or its corresponding type declarations.
```

看到这行错误时，先查文件是否存在、扩展名是否符合 `moduleResolution`、路径大小写是否一致，再查 `include` 是否遗漏文件。Windows 常能打开大小写不同的路径，Linux 构建则会失败；这不是把 `strict` 关掉能解决的问题。

`pnpm install --frozen-lockfile` 成功时通常只输出依赖安装进度；锁文件与 `package.json` 不一致时会直接非零退出。不要用删除 lockfile 的方式让 CI 通过，应更新依赖后重新生成并提交锁文件。`skipLibCheck: true` 也只跳过 `.d.ts` 检查，自己的 `src` 有类型错误仍会失败。

#### TS07 · 3. 原理讲解与推导

##### TS07 · 3.1 模块解析是“按规则找文件”

Node ESM 解析 `import "./money.js"` 时按相对路径找文件；裸导入 `import "zod"` 先查 `node_modules`，再看包的 `exports`。缺 `exports` 时可能落到 `main`，行为随包版本变化。**库的公开入口要写 `exports`，应用不要依赖内部路径。**

##### TS07 · 3.2 类型导入与运行时导入是两件事

`import type` 完全擦除；普通 `import` 可能保留副作用。一个只被类型使用的导入如果写成普通导入，打包器可能保留它，造成循环依赖或运行时错误。`verbatimModuleSyntax` 让这类问题在编译期暴露。

##### TS07 · 3.3 依赖方向与包边界

Java 多模块用 Maven 依赖表达方向；TypeScript workspace 也用依赖方向。区别是 npm 包默认可以深层导入，必须靠 `exports`、lint 规则和 code review 约束。不要让 `apps/web` 直接 import `packages/core/src/internal.ts`；只走包入口。

##### TS07 · 一个类型导入为何不会注册运行时行为

如果模块顶层还注册了某个适配器，调用方只写 import type，编译后的 JS 可以没有这一条导入，注册也就没有发生。对运行必需的初始化，写显式的值导入和调用。排查时先看生成的 JS 中有没有这条依赖，再查 Node 或打包器从哪里解析它。

#### TS07 · 4. 示例与逐步走查

下面是一个最小应用的文件结构：

```text
docpilot-console/
  package.json
  tsconfig.json
  index.html
  src/
    main.ts
    config.ts
    api/client.ts
```

`SearchHit` 与运行时校验器沿用配套工程的 [search-contract.ts](../../../typescript-examples/src/search-contract.ts)。浏览器即使调用自己的 BFF，也不能把响应当成可信值：

```ts
import { parseSearchHits, type SearchHit } from "../search-contract.js";

export async function search(
  baseUrl: string,
  question: string,
  asOf: string,
  signal: AbortSignal,
): Promise<SearchHit[]> {
  const response = await fetch(`${baseUrl}/api/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, as_of: asOf }),
    signal,
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const payload: unknown = await response.json();
  return parseSearchHits(payload); // 校验外层items及每项的location/偏移，不返回原unknown引用
}
```

`parseSearchHits` 校验 BFF 的 camelCase 契约；若浏览器直连 Python，应改用 `parseSearchResponse(value, mode)` 适配 snake_case，不能混用两份形状。

`src/main.ts`：

```ts
import { config } from "./config.js";
import { search } from "./api/client.js";

const controller = new AbortController();
const hits = await search(config.apiBaseUrl, "预付款", "2026-07-01", controller.signal);
console.log(hits.length);
```

命令：

```powershell
pnpm install
pnpm typecheck
pnpm build
```

逐步解释：

1. `package.json` 的 `type: module` 让 `.js` 按 ESM 解释；导入路径写 `.js`。
2. `tsconfig` 的 `moduleResolution: "Bundler"` 适合 Vite；如果这是 Node 库，改成 `NodeNext` 并产出 `dist`。
3. `tsc --noEmit` 先过类型；`vite build` 再过打包。两条都绿才算构建成功。
4. 环境变量在 `config.ts` 启动时校验；浏览器只拿 `VITE_API_BASE_URL`，不拿密钥。
5. `fetch` 的 `signal` 从中断控制器传入；取消会以 `AbortError` 结束。

`src/main.ts` 的 `console.log(hits.length)` 没有固定数字：真实请求结果取决于服务。离线复现时给 `search` 的 fetch 注入 `{ "items": [] }`，**预期输出**为 `0`；返回两个合法命中时为 `2`。若响应是 `{ "items": null }`，`parseSearchHits` 会抛出 `search.items必须为数组`，此时不应打印 `0` 把结构错误伪装成“没有搜索结果”。

构建与运行的检查顺序是：

```text
pnpm install --frozen-lockfile  # 依赖可复现
pnpm typecheck                  # 类型通过，无输出
pnpm build                      # 生成 dist
在目标环境启动 dist 的入口          # 验证真实模块路径与运行时 API
```

前三步都通过仍不代表启动一定成功；`import.meta.env` 在 Node 直接执行时也不是 Vite 开发服务器提供的对象，浏览器应用必须使用构建后的入口和正确的静态服务器配置。

#### TS07 · 5. 练习

##### TS07 · 练习一：跟写

用 pnpm 初始化一个 ESM 项目，写 `src/money.ts` 与 `src/index.ts`，配置 `strict`、`verbatimModuleSyntax`、`noEmit`；运行 `pnpm typecheck`。

##### TS07 · 练习二：改造

把上面的 `api/client.ts` 改成库：设置 `noEmit: false`，增加 `declaration: true`、`outDir: "dist"`、`rootDir: "src"`、`exports`，运行 `pnpm build` 后从一个独立目录 import 它，确认 `.js` 与 `.d.ts` 已生成且只暴露公共入口。

##### TS07 · 练习三：独立

建两个 workspace 包：`contracts` 只放类型与校验器，`web` 依赖它。要求 `web` 不能直接 import `contracts/src/internal.ts`；用 `exports` 和一次故意违规验证边界。

#### TS07 · 6. 验收与自测

**行为验收：** 干净环境 `pnpm install --frozen-lockfile` 成功；`typecheck` 与 `build` 都通过；库的 `exports` 只暴露公共入口；缺失环境变量在启动时报错。

**原理验收：** 能解释 ESM/CJS、`import type`、`moduleResolution`、`tsc` 与打包器分工；能说出 lockfile 和 `exports` 各自解决什么。

##### TS07 · 6.1 先预测，再查看解释

`tsc --noEmit` 通过，`vite build` 也通过，为什么运行时仍可能 `Cannot find module "./money.js"`？

<details>
<summary>完成预测后查看解释</summary>

类型检查按 `moduleResolution` 找到源码，打包器也可能按自己的规则解析；但运行时 Node 只按真实文件系统找 `./money.js`。如果 `tsc` 只检查不产出、构建产物没有复制该文件，或路径大小写不一致（Windows 不敏感、Linux 敏感），运行时就会找不到。要在目标环境实际启动验证。

</details>

#### TS07 · 7. 面试问答与参考回答

**问：ESM 和 CommonJS 的核心区别？**

ESM 是静态模块系统，导入导出在编译期可分析，浏览器原生支持；CJS 用 `require` 同步加载，运行时解析。新项目优先 ESM，混用时注意 `.mjs/.cjs`、默认导出互操作和 `exports` 条件。

**问：`tsc` 和 Vite 各自做什么？**

`tsc` 做类型检查，库项目还生成 `.js`/`.d.ts`；Vite 负责转译、打包、开发服务器和静态资源。Vite 用 esbuild 转译，不等同完整类型检查，CI 要两条都跑。

**问：lockfile 为什么必须提交？**

它固定整棵依赖树的精确版本与解析结果，保证本机、CI、部署环境安装出同一套依赖。只写 `^1.2.3` 不能复现；CI 用 `--frozen-lockfile` 防止锁文件漂移。

#### TS07 · 8. 本章小结与参考

##### TS07 · 8.1 一页知识地图

**本章主问题：** 代码在本机能跑、换机器就 `Cannot find module`，`tsc` 通过而 `vite build` 失败——模块究竟按什么规则被找到？

**一条主线：**

```text
源码 import → package.json（type/exports）→ tsconfig 解析规则 → tsc 检查 + 打包器产出 → 目标环境按真实文件系统加载
```

**三个关键词：** exports、解析、构建。`exports` 收住包的公开边界，解析规则保证源码和运行时指向同一路径，构建把类型检查与产物分开。

**最容易错：**

- 只在 `paths` 别名或打包器的宽松解析下跑通，发布后没有 `exports`，或路径大小写在 Linux 上不匹配。
- 类型导入写成普通 `import`，留下不存在的运行时导出或循环依赖。
- 把 `tsc --noEmit` 当打包、把 `vite build` 当完整类型检查，CI 只跑其中一条。
- 不提交 `pnpm-lock.yaml`、不用 `--frozen-lockfile`，或把密钥写成 `VITE_` 前缀送进浏览器。

**与前后章：** 前置案例的 SSE 解析器要作为一个模块被引用；后续相关课程需要在包边界内导入 React 组件与 hooks，并保持构建可复现。

**学完应能：**

- 用 `exports` 和 `files` 发布只暴露入口的库，再从独立目录 import 验证边界；
- 让 `pnpm typecheck` 与 `pnpm build` 在干净环境都通过；
- 解释 `import type`、`verbatimModuleSyntax`、NodeNext 与 Bundler 的差别；
- 在启动时校验 `VITE_API_BASE_URL`，缺配置就明确报错。

##### TS07 · 8.2 参考与后续学习

参考：[Node ESM](https://nodejs.org/api/esm.html)、[TypeScript Module Resolution](https://www.typescriptlang.org/docs/handbook/modules/theory.html)、[pnpm workspaces](https://pnpm.io/workspaces)。

<!-- lesson-end -->

<!-- /course-capstones -->

</details>
