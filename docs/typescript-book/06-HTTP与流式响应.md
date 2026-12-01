# 第06章　HTTP、SSE 与流式 AI 响应

[上一章](05-异步并发与取消.md) · [全书目录](教材目录.md) · [下一章](07-模块构建与工程化.md)

## 1. 学习目标与前置知识

能区分请求没发成功、HTTP返回错误和响应内容不合格。读取模型的流式回答时，能把分批到达的字节正确拼成文字和SSE事件，处理中文字符与一行事件被切开的情况，并支持中止。前置：第1–5章。

**本章从这里开始：** 模型回答不是一次性返回，而是逐段到达。浏览器收到的是字节流，可能把一行 SSE 切成两半，也可能把中文字符切在 UTF-8 中间。类型和异步都正确，界面仍可能显示乱码或丢字。

## 2. 基础知识讲解

### 2.1 HTTP 响应不是“有 body 就成功”

```ts
async function requestJson(url: string, init?: RequestInit): Promise<unknown> {
  const response = await fetch(url, init);
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${text.slice(0, 200)}`);
  }
  return JSON.parse(text) as unknown;
}
```

网络失败或主动中止可以使 `fetch` 拒绝；收到 404/500 时 Promise 仍可能正常返回 Response，必须检查 `response.ok` 或 `status`。错误体可能是 JSON，也可能是 HTML；先读文本，再按 `Content-Type` 解析，避免 `response.json()` 在错误页上再抛一次。

### 2.2 SSE 的线格式

SSE（`text/event-stream`）按行传输：

```text
event: token
data: {"text":"预"}

event: token
data: {"text":"付款"}

event: done
data: {"answerId":"A1","needsReview":true}
```

一条事件由若干 `field: value` 行组成，空行分隔事件。`data:` 后可有一个可选空格，内容可能跨多行；`:` 开头是注释；`[DONE]` 是某些 API 的结束标记，不是 SSE 标准。解析器要按行缓冲，不能在任意 chunk 边界直接 `split("\n")` 后丢弃半行。

### 2.3 字节、行与事件分开处理

网络块不等于字符、行或事件。先用流式TextDecoder保留未完成的UTF-8字节，再缓冲完整行，最后由空行派发事件。LF、CRLF和CR都要识别；分隔完成前的EOF不能伪造成成功事件。

以下直接展示[同一份可执行源码](../../typescript-examples/src/sse.ts)，不是另写的参考答案：

<<< ../../typescript-examples/src/sse.ts

本客户端选择严格拒绝非法UTF-8，并给缓冲设置教学上限。协议这里只处理event、data和注释；没有实现id/retry重连。释放reader锁与取消剩余读取是两项操作；两者都不证明远端模型已停止计费。

写一个分块反例。让第一块结束在汉字的 UTF-8 字节中间，第二块才补齐，再让空行结束 SSE 事件。正确解码应只有完整汉字，且在空行出现后只交付一个事件。把同一事件换三种分块方式重跑，业务输出应一致。

### 2.4 线格式通过后，再校验业务事件

事件名来自event行；data不再额外要求type。token携带text，citation携带包含sourceId、version、quote的citation，done必须有answerId和needsReview，error必须有message和布尔retryable。未知事件名允许跳过，已知事件的坏载荷拒绝。

<<< ../../typescript-examples/src/stream-events.ts

### 2.5 供应商流式不是应用事件

浏览器最终消费的是本项目的应用协议：

```text
应用事件：token / citation / done / error
```

供应商协议可能完全不同：

| 供应商形态 | 线格式 | 适配器要做什么 |
| --- | --- | --- |
| Ollama `/api/chat` | NDJSON，每行一个 JSON | 按行拆包、UTF-8 增量解码、映射 message.content/done |
| OpenAI 兼容 | SSE，`data: {...}` + `[DONE]` | 解析 data 帧、识别结束哨兵、错误事件 |
| 工具调用流 | 参数 JSON 分片 | 先累积完整参数，再校验/执行；不能收到半段就调用 |

适配器要分开四层：**字节 → 行/帧 → 供应商事件 → 应用事件**。不要直接在 React 组件里解析供应商 JSON。

必须处理：

- 一个多字节汉字被拆到两次网络读取；用 `TextDecoder({stream:true})` 或增量解码器；
- 结束状态：`done`、`[DONE]`、连接关闭分别代表什么；
- 错误事件：可重试/不可重试；已输出部分不能简单重跑整次请求；
- 工具参数分片：完整组装并通过 Schema 后才执行；
- 用量：供应商不提供就留空，不用字符数编造精确 token；
- 超时/取消：连接、读取、总预算、用户取消分开；停止后保留已有内容。

**当前仓库已有 Ollama NDJSON 的离线适配器**（`provider-stream.ts` 与测试）：覆盖跨字节 UTF-8、done/用量、tool_calls 与错误行；**真实 Ollama 调用仍未验证**。应用 SSE 解析器（`sse.ts`/`stream-events.ts`）也已实现；第14章把 `tool/tool_result` 标为扩展目标。真实供应商联调前，不能把“离线夹具/应用 SSE 测试通过”当成“真实模型流式已打通”。

真实联调记录至少保存：

```text
OLLAMA_MODEL：
请求 URL / 方法：
首 token 时间、总耗时：
结束原因、usage：
错误/断流/取消各一次结果：
未验证项：
```

命令示例（不要写进默认 CI）：

```powershell
$env:OLLAMA_MODEL="你的本地模型"
node --input-type=module -e "const r=await fetch('http://localhost:11434/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({model:process.env.OLLAMA_MODEL,messages:[{role:'user',content:'用一句话解释预付款'}],stream:true})}); console.log(r.status, r.headers.get('content-type')); console.log(await r.text())"
```

这条命令用 response.text() 收集整包，只检查本机 Ollama 的响应，不测逐段到达。接进 BFF 时按[切片手册](../project-practice/最小全栈切片.md#5-已实现的模型流式协议演示)分别设置 OLLAMA_URL、OLLAMA_MODEL；DOCPILOT_URL 继续指向 Python 搜索服务，凭据也分别管理。

#### 先看一次正常流，再改变结束条件

一次流式回答依次经过三道门：

```text
Ollama 写 NDJSON 行
→ streamOllama 解析供应商事件，正常 stop 才算完整
→ BFF 编码 SSE，Node HTTP 入口逐块发送
→ 浏览器解析 token，控制器批量更新 React 状态
```

三个“流”要分别检查。供应商逐段返回，不代表 Node 入口也逐段发送：若入口调用 response.arrayBuffer()，它会等完整回答结束。现在 server.ts 将响应体按流转发，并在下游断开时通知请求取消。HTTP测试先让假供应商只发第一段，等待客户端确实收到，再允许供应商结束；这比检查最终文本中有 token/done 更能证明没有整包缓冲。

接着逐一改条件：没有终止行就断开应为错误；done_reason 为 length 表示达到上限，应保留部分文本并提示未完成；正常 stop 才进入完成态。reader 在正常、异常和取消时都要清理。宿主页直接复用第10章的 useStreamingAnswer，避免重新写一套容易出现旧请求覆盖新请求的状态逻辑。

当前 /api/answer 只是独立模型协议演示，问题没有经过 RAG，也没有已验证引用。工具事件只转发，客户端暂时忽略；参数分片组装和工具执行仍属于第14章扩展。

### 2.6 半行、空行与 EOF 的处理对照

`createSseParser` 接收的是已经解码好的完整行，不负责切字节；`readStream` 才负责增量解码和组行。把两者混用，容易出现重复解码或丢掉半行。

```ts
import { createSseParser, type SseEvent } from "../../typescript-examples/src/sse.js";

const events: SseEvent[] = [];
const parseLine = createSseParser((event) => events.push(event));
parseLine(": ping");       // 注释
parseLine("data: first");
parseLine("data:  second"); // 只去掉冒号后的一个空格
parseLine("");             // 空行派发
console.log(events);
```

**预期输出**为 `[ { event: 'message', data: 'first\n second' } ]`。没有 `event:` 行时使用默认事件名 `message`；两行 `data` 用换行连接。相对导入路径以本章 Markdown 所在目录为基准，实际放进配套源码树时应按项目位置调整，不要照抄到无关目录。

边界对照：

| 输入结尾 | `readStream` 的行为 | 应用层应如何判断 |
| --- | --- | --- |
| 最后是完整空行 | 已派发事件 | 还需检查 done/error 终止语义 |
| 最后只有 `data: x\n` | EOF 不伪造空行，未派发该事件 | `streamAnswer` 会因没有终止事件拒绝 |
| 最后以 `\r` 结束 | EOF 最终刷新时按完整换行处理 | 不能提前把末尾 CR 当作半行丢弃 |
| UTF-8 字节不完整 | `fatal: true` 解码失败 | 保留原始失败，不输出替换字符冒充成功 |

编译/运行过程：先对导入的源码做类型检查，再运行转译后的模块。常见错误是每个网络 chunk 单独 `split("\n")` 并把最后一段当完整行；或自己再 `TextDecoder.decode` 一次，把 `readStream` 已解码的字符串传给解码器。

### 2.7 三种响应读取形式对照

| 调用 | 返回类型 | 适用场景 | 边界 |
| --- | --- | --- | --- |
| `await response.json()` | `Promise<any>` | 已知是 JSON 的 2xx 响应 | 空体、HTML、非法 JSON 会拒绝 |
| `await response.text()` | `Promise<string>` | 先读错误体或需要原始文本 | 大响应会整段驻留内存 |
| `response.body?.getReader()` | `ReadableStreamDefaultReader<Uint8Array> \| null` | SSE、文件下载等增量读取 | `null` 表示没有可读 body，需要显式处理 |

```ts
async function inspectResponses(): Promise<void> {
  const ok = new Response('{"items":[]}', { status: 200 });
  const bad = new Response("<html>missing</html>", { status: 404 });
  console.log(ok.ok, await ok.json());
  console.log(bad.ok, (await bad.text()).slice(0, 4));
}
void inspectResponses();
```

**预期输出**：

```text
true { items: [] }
false <htm
```

执行过程：`Response` 可由浏览器或 Node 的全局 API 构造；先 `pnpm exec tsc --noEmit` 检查 DOM 库，再运行转译代码。这个例子只验证读取形式，没有发网络请求。常见错误是先 `json()` 再检查 `ok`，把 HTTP 404 错报成 JSON 解析错；或对一个 `Response` 连续调用两次 `json()`/`text()`，第二次会因 body 已使用而失败。

## 3. 原理讲解与推导

### 3.1 流式响应的失败边界

普通JSON请求也要按操作幂等性、授权和预算判断是否重试。流式请求还需处理已显示文本与已发生费用：

- 用请求 ID/消息 ID 关联同一次生成；
- 续传需要生成开始时已取得的稳定任务ID，以及服务端定义的游标；字符数不自动等于游标；
- 不支持续传时，明确“重新生成”而不是“自动重试”；
- 浏览器取消本地等待后，由服务端继续传播取消并核对上游状态，不能由abort直接推断远端已停止。

### 3.2 背压与渲染

读取流比渲染快时，事件会堆积；每来一个 token 就触发一次 React 状态更新，可能造成大量重渲染。实际界面应批量合并（例如每 50ms 或每 N 个字符刷新一次），并保留最终完整文本。背压不是“读慢一点”这么简单，要考虑取消和内存上限。

### 3.3 类型边界

SSE 的 `data` 是字符串；`JSON.parse` 后是 `unknown`；必须用第 4 章的校验器。不要因为“这是模型输出”就信任它。`event` 名称是协议字段，可用字面量联合；未知事件应忽略但记录，不能崩溃。

### 一次网络读取能对应几个文本事件

“采”的 UTF-8 编码占三个字节，若第一段只有前两个字节，解码器必须保留未完成序列。即使字符解码成功，SSE 事件还要等空行才完整。一份读取缓冲负责拼字节，另一份按协议拼行和事件。网络任意改变分段，同一条逻辑消息都应还原为相同事件。

## 4. 示例与逐步走查

先用测试构造的Response跑通，不请求并不存在的端点。当前Python两份教学服务仍返回一次性JSON；真实SSE是后续集成任务，不能把这里的客户端通过当作后端已经支持流式。

<<< ../../typescript-examples/src/stream-client.ts

按顺序走查：检查HTTP与媒体类型→解码并组装事件→校验载荷→通知调用方→检查终止。done结束时取消剩余读取；error先通知界面，再以StreamFailure拒绝Promise；无终止事件的EOF也拒绝。坏事件错误包含事件序号，不把敏感data原文放进提示。

调用方不重复把error记录成两次失败：reducer进入error终态后忽略后续错误动作。身份与来源语义仍由服务端验证，客户端校验不承担授权。

下面的调用使用本地 `Response`，不依赖不存在的端点：

```ts
import { streamAnswer, StreamFailure } from "../../typescript-examples/src/stream-client.js";

async function inspectStream(): Promise<void> {
  const response = new Response(
    'event: token\ndata: {"text":"预付款"}\n\n' +
    'event: done\ndata: {"answerId":"A1","needsReview":true}\n\n',
    { headers: { "Content-Type": "text/event-stream" } },
  );
  try {
    await streamAnswer("fixture", {}, (event) => console.log(event.type), new AbortController().signal,
      async () => response);
  } catch (error) {
    if (error instanceof StreamFailure) console.log(error.message, error.retryable);
    else throw error;
  }
}
void inspectStream();
```

**预期输出**为 `token`、`done` 两行。注入的 fetcher 仍使用 `typeof fetch` 的调用形式，只是忽略 URL 并返回夹具。若删除末尾 done 事件，Promise 会以 `流在done/error之前结束` 拒绝，且 `retryable` 为 `true`；但“可重试”只是协议标记，不代表浏览器应无条件自动重跑，仍需结合已显示内容和费用决定。

## 5. 练习

### 练习一：跟写

用 `readStream` 和 `createSseParser` 解析一段被拆成多个 chunk 的 SSE 文本，其中包含中文、`\r\n`、注释行和多行 `data:`；断言最终事件数与内容。

### 练习二：改造

给 `streamAnswer` 增加“每 50ms 批量回调”的包装，避免每个 token 都触发 UI 更新；保留 `done` 和 `error` 的即时性。

### 练习三：独立

设计断线恢复：先问任务ID何时取得、游标由谁产生。仅在done才收到answerId时，不能用它恢复中途断线；服务不支持续传就明确提供重新生成，并说明费用与重复风险。

## 6. 验收与自测

运行 `pnpm --dir typescript-examples test`，测试对同一字节流按1/2/3/5/7字节切块，也检查本章和附录的事件样本。

**行为验收：** 非 2xx 不进入流解析；错误 content-type 被拒绝；跨 chunk 行与中文不乱码；中止后不再回调；坏事件带序号/内容定位。

**原理验收：** 能解释 `TextDecoder` 的 `stream` 选项、SSE 空行分隔、流式重试的风险和背压。

### 6.1 先预测，再查看解释

一个 UTF-8 中文字符被拆到两个 chunk，`decoder.decode(chunk1)` 不加 `{stream:true}` 会怎样？

<details>
<summary>完成预测后查看解释</summary>

默认解码器可能产生替换字符U+FFFD；fatal模式会拒绝非法编码。stream:true等待后续字节，最终decode冲刷；若仍不完整，按所选策略替换或报错。

</details>

## 7. 面试问答与参考回答

**问：`fetch` 什么时候会 reject？**

通常只在网络层失败或请求被中止时；404/500 是已完成的 HTTP 响应，`fetch` 不会自动 reject，必须检查 `response.ok`。

**问：SSE 和 WebSocket 怎么选？**

SSE在HTTP响应上单向推送，WebSocket支持双向消息。原生EventSource不能任意设置Authorization头；fetch流可用POST和请求头，但需自行解析与恢复。代理缓冲、超时、认证与CORS均需按实际环境验证。

**问：流式响应为什么不能直接重试？**

已经渲染/计费的部分无法撤回，重试可能重复文本或重复调用模型。需要请求 ID、游标续传或明确“重新生成”，并处理取消与服务端清理。

## 8. 本章小结与参考

### 8.1 一页知识地图

**本章主问题：** 模型回答逐段到达，一行 SSE 可能被切成两半，中文字符也可能被切在 UTF-8 中间——到哪一步才算一条完整事件？

**一条主线：**

```text
HTTP 状态与 content-type → 字节流 → TextDecoder(stream) → 行缓冲/空行分派 → 业务事件校验 → 渲染或中止
```

**三个关键词：** SSE、增量解析、失败边界。SSE 以空行分隔事件，增量解析要跨 chunk 保住字节和半行，失败边界决定续传、重新生成还是放弃。

**最容易错：**

- 200 就当成功，不读错误体，也忽略 error 事件、错误的 content-type 和没有 done 的断流。
- 直接 `split("\n")` 丢半行，或 `TextDecoder` 不加 `{stream:true}` 让中文变 U+FFFD。
- 只认 LF，漏掉 CRLF 和 CR；未知事件名直接崩溃，或 EOF 前没有终止事件却当成正常完成。
- 把流式请求当普通请求自动重试，重复渲染、重复计费。

**与前后章：** 上一章的 signal 用于取消 reader，超时与重试边界继续沿用；下一章需要把解析器和事件类型打包成可发布的 ESM 模块。

**学完应能：**

- 用 1/2/3/5/7 字节切块喂同一个解析器，事件数与内容不变；
- 在 error 事件后先通知界面，再以 `StreamFailure` 拒绝并取消剩余读取；
- 解释为什么客户端 abort 不等于远端模型停止计费；
- 给 token 渲染加 50ms 批量，同时保住 done 和 error 的即时性。

### 8.2 参考与后续学习

参考：[Fetch API](https://developer.mozilla.org/docs/Web/API/Fetch_API)、[Server-sent events](https://developer.mozilla.org/docs/Web/API/Server-sent_events)、[TextDecoder](https://developer.mozilla.org/docs/Web/API/TextDecoder)。

[上一章](05-异步并发与取消.md) · [全书目录](教材目录.md) · [第 7 章](07-模块构建与工程化.md)
