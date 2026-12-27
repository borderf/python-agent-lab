# Web　让前端正确展示证据和失败

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 动手 · 建议 60 分钟 · 先修：[03　JavaScript 运行时与 TypeScript 类型边界](../foundations/03-js-ts-runtime-types.md) · [04　浏览器渲染、React 状态快照与流式交互](../foundations/04-browser-react-state.md) · [企业 IT 服务台实验](index.md)

**核心原理（先懂再写）**
- 前端在本项目里承担三件事：把证据（来源 id + 原文）展示清楚、把失败态（429/超时/输出不合法/unknown）区分清楚、把并发与流式（慢响应不覆盖新结果、SSE 正确拼接）处理正确。
- 网络返回在类型系统里是 `unknown`：必须用运行时类型守卫校验 `status`、`source`、`error_code` 等字段后才能进入业务逻辑，`as Reply` 不会生成任何检查代码。
- POST 流式问答不能用原生 `EventSource`（只支持 GET 且无法自定义请求头/体），要用 `fetch` + `ReadableStream` + `decoder.decode(chunk, {stream:true})` 手动处理跨 chunk 的 UTF-8 字节与 SSE 空行分帧。

**最小动手验收**
- 跑 `node --test tests/test_web_principles.mjs`，理解 `createSseParser`、`createRequestGate`、`narrowReply`、`simulateStateQueue` 的每条断言。
- 在对话页面接上 `examples/helpdesk.py` 的 `/ask` 或 SSE 接口，为 429/超时/unknown 分别渲染可读提示，并验证取消请求后旧响应不会写入界面。

**主线下一步**：[原课 04 W04](../karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W04-%E7%8A%B6%E6%80%81%E7%AE%A1%E7%90%86%E4%B8%8E%E6%95%B0%E6%8D%AE%E8%8E%B7%E5%8F%96.md) · [04　浏览器渲染、React 状态快照与流式交互](../foundations/04-browser-react-state.md) —— 对照原课 React 状态管理与数据获取章节完成前端
:::

跟读 [TypeScript](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md)、[HTML 与可访问性](../karovia-roadmap/03-HTML-CSS-现代Web/W01-HTML5与可访问性.md)、[React 状态与数据获取](../karovia-roadmap/04-前端框架-React/W04-状态管理与数据获取.md)。先启动 [本机服务](./index.md)，用同源开发代理把前端 `/ask` 转发到本机 8000 端口。

## 把协议错误和业务结果分开

```ts
type Reply =
  | {status: "quote", source: string, text: string}
  | {status: "unknown" | "unavailable"}

function parseReply(value: unknown): Reply {
  if (!value || typeof value !== "object" || !("status" in value))
    throw Error("响应缺少状态")
  if (value.status === "unknown" || value.status === "unavailable")
    return {status: value.status}
  if (value.status === "quote" &&
      "source" in value && typeof value.source === "string" && value.source.trim() &&
      "text" in value && typeof value.text === "string" && value.text.trim())
    return {status: "quote", source: value.source, text: value.text}
  throw Error("来源或原文缺失")
}
```

为什么 `as Reply` 不够？它不会检查实际字节。试传 `{status:"quote",source:null}`。如果误显示“无资料”，接口故障就被统计成知识缺口，运营会去补一份已经存在的文档。

## 慢响应实验

在 React 组件内用 `useRef(0)` 保存序号。每次提交先 `const mine = ++seq.current`，清空旧来源，发送 JSON 请求。检查 `response.ok` 后再把 `await response.json()` 交给解析器。成功、失败和 finally 更新状态前都检查 `mine === seq.current`。卸载时取消挂起请求，取消错误不显示成系统故障。

让 A 请求延迟 900 ms，B 只用 100 ms。用户先搜 VPN，再搜邮箱。如果把序号写成组件内普通局部变量，重新渲染会重置它。若只在成功分支判断，旧请求失败仍会覆盖新结果。给这两种情况各写一条测试。

## 交互验收

表单使用 label 关联输入框，用提交按钮和键盘触发同一处理函数。加载状态放在 `aria-live="polite"` 区域，窄屏允许来源编号换行。原文按文本渲染，不执行资料中的 HTML。未知时给出人工渠道，服务故障时允许重试，引用时展示编号与原文。写工单使用独立确认页，切换问题时废弃旧草稿。

**过关**　手动断网、返回 422、模拟缺字段、交错完成两次请求，确认界面和埋点能区分四种结果。扩展阅读 [SSE](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md)。
