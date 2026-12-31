# Web　让前端正确展示证据和失败

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 动手 · 建议 60 分钟 · 先修：[03　JavaScript 运行时与 TypeScript 类型边界](../foundations/03-js-ts-runtime-types.md) · [04　浏览器渲染、React 状态快照与流式交互](../foundations/04-browser-react-state.md) · [企业 IT 服务台实验](index.md)

**核心原理（先懂再写）**
- 前端在本项目里承担三件事：把证据（来源 id + 原文）展示清楚、把失败态（429/超时/输出不合法/unknown）区分清楚、把并发与流式（慢响应不覆盖新结果、SSE 正确拼接）处理正确。
- 网络返回在类型系统里是 `unknown`：必须用运行时类型守卫校验 `status`、`source`、`error_code` 等字段后才能进入业务逻辑，`as Reply` 不会生成任何检查代码。
- POST 流式问答不能用原生 `EventSource`（只支持 GET 且无法自定义请求头/体），要用 `fetch` + `ReadableStream` + `decoder.decode(chunk, {stream:true})` 手动处理跨 chunk 的 UTF-8 字节与 SSE 空行分帧。

**最小动手验收**
- 跑 `node --test tests/test_web_principles.mjs`，理解 `createSseParser`、`createRequestGate`、`narrowReply`、`simulateStateQueue` 的每条断言。
- 在对话页面接上 `examples/helpdesk.py` 的 `/ask`，为限流、超时和无资料分别显示提示。流式问答使用第 47 课的独立实验。

**主线下一步**：[原课 04 W04](../karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W04-%E7%8A%B6%E6%80%81%E7%AE%A1%E7%90%86%E4%B8%8E%E6%95%B0%E6%8D%AE%E8%8E%B7%E5%8F%96.md) · [04　浏览器渲染、React 状态快照与流式交互](../foundations/04-browser-react-state.md) —— 对照原课 React 状态管理与数据获取章节完成前端
:::

跟读 [TypeScript](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md)、[HTML 与可访问性](../karovia-roadmap/03-HTML-CSS-现代Web/W01-HTML5与可访问性.md)、[React 状态与数据获取](../karovia-roadmap/04-前端框架-React/W04-状态管理与数据获取.md)。先启动 [本机服务](./index.md)，用同源开发代理把前端 `/ask` 转发到本机 8000 端口。

## 把协议错误和业务结果分开

第 20 课的 `POST /ask` 返回普通 JSON。用 `question` 作为请求字段，先检查 HTTP 状态，再读响应体。用空白问题触发的 422 是入参错误。相反，模型供应方返回 429 时，本仓库的服务台会把故障转换成 HTTP 200 的 `unavailable`，并保留 `rate_limited`。只判断 `response.ok` 会漏掉第二种情况。

下面的解析器对应 `examples/helpdesk.py` 当前返回的完整 Answer 结构。先校验，再只把界面需要的字段交给显示层。可在单独的 TypeScript 文件中运行。

```ts
type ErrorCode = "rate_limited" | "forbidden" | "timeout" | "invalid_output" | "upstream_error"
type Reply =
  | {status: "quote", source: string, text: string}
  | {status: "unknown"}
  | {status: "unavailable", error_code: ErrorCode, retryable: boolean}

function isErrorCode(x: unknown): x is ErrorCode {
  return x === "rate_limited" || x === "forbidden" || x === "timeout" ||
         x === "invalid_output" || x === "upstream_error"
}

function parseReply(value: unknown): Reply {
  if (!value || typeof value !== "object" || Array.isArray(value) ||
      !("status" in value) || !("source" in value) || !("text" in value) ||
      !("error_code" in value) || !("retryable" in value))
    throw Error("响应字段不完整")

  const {status, source, text, error_code, retryable} = value
  if (status === "quote" && typeof source === "string" && source.trim() &&
      typeof text === "string" && text.trim() && error_code === null && retryable === false)
    return {status, source, text}
  if (source !== null || text !== "") throw Error("无效的引用数据")
  if (status === "unknown" && error_code === null && retryable === false)
    return {status}
  if (status === "unavailable" && isErrorCode(error_code) && typeof retryable === "boolean")
    return {status, error_code, retryable}
  throw Error("状态与错误字段不匹配")
}

const sample = {
  status: "unavailable", source: null, text: "",
  error_code: "rate_limited", retryable: true
}
const reply = parseReply(sample)
if (reply.status === "unavailable") console.log(reply.error_code, reply.retryable)
```

这次应输出 `rate_limited true`。保留其他字段，只把状态改为 `quote`，解析应抛错。再把状态设为 `unknown`、错误码设为 null、可重试设为 false，才是一次有效的“无资料”。可以重试表示允许用户稍后再试，不能让页面立即无限循环重发。

`examples/principles_web.mjs` 里的 narrowReply 演示了另一种边界，允许省略某些字段，并拒绝未知字段。这里为了检查完整后端响应，要求五个字段都出现，并对状态组合做更严格的检查。接入项目时要与后端共同决定是否允许新增字段。

## 慢响应实验

在 React 组件内用 `useRef(0)` 保存序号。每次提交先 `const mine = ++seq.current`，清空旧来源，发送 JSON 请求。检查 `response.ok` 后再把 `await response.json()` 交给解析器。成功、失败和 finally 更新状态前都检查 `mine === seq.current`。卸载时取消挂起请求，取消错误不显示成系统故障。

让 A 请求延迟 900 ms，B 只用 100 ms。用户先搜 VPN，再搜邮箱。如果把序号写成组件内普通局部变量，重新渲染会重置它。若只在成功分支判断，旧请求失败仍会覆盖新结果。给这两种情况各写一条测试。

## 交互验收

表单使用 label 关联输入框，用提交按钮和键盘触发同一处理函数。加载状态放在 `aria-live="polite"` 区域，窄屏允许来源编号换行。原文按文本渲染，不执行资料中的 HTML。未知时给出人工渠道，服务故障时依据 retryable 决定是否显示重试按钮，引用时展示编号与原文。写工单使用独立确认页，切换问题时废弃旧草稿。

**过关**　手动断网、返回 422、模拟缺字段、交错完成两次请求，确认界面和埋点能区分四种结果。扩展阅读 [SSE](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md)。
