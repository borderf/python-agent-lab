/**
 * 前端与 Node 原理实验（Node 22 原生 ESM，无第三方依赖）。
 * 配套阅读：docs/foundations/03-js-ts-runtime-types.md 与 04-browser-react-state.md。
 * 运行演示：node examples/principles_web.mjs
 */

/**
 * 增量 SSE 解析器：支持跨 chunk UTF-8 多字节字符、CRLF/LF/CR 混合换行、多行 data、
 * `: comment` 心跳忽略、命名 event、字段解析与空行分发边界。
 * 用法：const p = createSseParser(); const events = p.feed(uint8Chunk); ... p.end();
 */
export function createSseParser() {
  const decoder = new TextDecoder("utf-8")
  let textBuffer = ""
  let dataLines = []
  let eventType = ""
  let lastEventId = ""

  function processLine(line, out) {
    if (line === "") {
      if (dataLines.length > 0) {
        const ev = { event: eventType || "message", data: dataLines.join("\n") }
        if (lastEventId !== "") ev.id = lastEventId
        out.push(ev)
      }
      dataLines = []
      eventType = ""
      return
    }
    if (line.startsWith(":")) return // 注释/心跳帧
    const colon = line.indexOf(":")
    const field = colon === -1 ? line : line.slice(0, colon)
    let value = colon === -1 ? "" : line.slice(colon + 1)
    if (value.startsWith(" ")) value = value.slice(1)
    if (field === "data") {
      dataLines.push(value)
    } else if (field === "event") {
      eventType = value
    } else if (field === "id" && !value.includes("\0")) {
      lastEventId = value
    }
  }

  return {
    feed(chunk) {
      const text = typeof chunk === "string" ? chunk : decoder.decode(chunk, { stream: true })
      textBuffer += text
      const out = []
      let start = 0
      for (let i = 0; i < textBuffer.length; i++) {
        const ch = textBuffer[i]
        if (ch === "\n") {
          let line = textBuffer.slice(start, i)
          if (line.endsWith("\r")) line = line.slice(0, -1)
          processLine(line, out)
          start = i + 1
        } else if (ch === "\r") {
          // 若 \r 恰好是 chunk 最后一个字符，等下一个 chunk 判断是否为 \r\n，防止拆成两行
          if (i === textBuffer.length - 1) break
          const line = textBuffer.slice(start, i)
          processLine(line, out)
          if (textBuffer[i + 1] === "\n") i++
          start = i + 1
        }
      }
      textBuffer = textBuffer.slice(start)
      return out
    },
    end() {
      const out = []
      // feed 为判断 CRLF 暂存的末尾 CR 现在可以确定是独立换行。
      // 若 CR 前没有内容，这就是一个真正的空行，须先派发完整事件。
      if (textBuffer.endsWith("\r")) processLine(textBuffer.slice(0, -1), out)
      decoder.decode() // 残留的不完整 UTF-8 字节不能构成换行
      // SSE 规范（WHATWG）：流结束时没有以空行终止的事件块必须丢弃，不能派发半截 JSON
      textBuffer = ""
      dataLines = []
      eventType = ""
      return out
    }
  }
}

/**
 * 竞态序号门：每次发新请求调 next() 拿递增 token；异步响应回来后只有 isCurrent(token) 为真才允许写 UI。
 */
export function createRequestGate() {
  let currentToken = 0
  return {
    next() {
      currentToken += 1
      return currentToken
    },
    isCurrent(token) {
      return token === currentToken
    },
    current() {
      return currentToken
    }
  }
}

const VALID_STATUS = ["quote", "unknown", "unavailable"]
const VALID_ERROR = ["rate_limited", "forbidden", "timeout", "invalid_output", "upstream_error", null]
const ALLOWED_KEYS = new Set(["status", "source", "text", "error_code", "retryable"])

/**
 * 运行时类型守卫：把 unknown 收窄为合法的 Answer/Reply 结构，拒绝脏数据（抛 TypeError）。
 * 与 examples/helpdesk.py 的 Answer 字段语义一致。
 */
export function narrowReply(value) {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new TypeError("Reply 必须是对象")
  }
  for (const key of Object.keys(value)) {
    if (!ALLOWED_KEYS.has(key)) throw new TypeError(`未知字段: ${key}`)
  }
  if (!VALID_STATUS.includes(value.status)) {
    throw new TypeError(`非法 status: ${String(value.status)}`)
  }
  if ("source" in value && value.source !== null && typeof value.source !== "string") {
    throw new TypeError("source 必须是 string 或 null")
  }
  if ("text" in value && typeof value.text !== "string") {
    throw new TypeError("text 必须是 string")
  }
  if ("error_code" in value && !VALID_ERROR.includes(value.error_code)) {
    throw new TypeError(`非法 error_code: ${String(value.error_code)}`)
  }
  if ("retryable" in value && typeof value.retryable !== "boolean") {
    throw new TypeError("retryable 必须是 boolean")
  }
  if (value.status === "quote") {
    if (typeof value.source !== "string" || value.source.trim().length === 0) {
      throw new TypeError("quote 必须提供非空 source")
    }
    if (typeof value.text !== "string" || value.text.trim().length === 0) {
      throw new TypeError("quote 必须提供非空 text")
    }
  } else {
    if ("source" in value && value.source !== null) {
      throw new TypeError("非 quote 的 source 必须为 null")
    }
    if ("text" in value && value.text !== "") {
      throw new TypeError("非 quote 的 text 必须为空字符串")
    }
  }
  return {
    status: value.status,
    source: value.source ?? null,
    text: typeof value.text === "string" ? value.text : "",
    error_code: value.error_code ?? null,
    retryable: value.retryable ?? false
  }
}

/**
 * 纯函数模拟 React 同批次更新队列（快照语义）：
 * 直接值更新把队列写为同一个值；函数式更新依次递推前一个状态。
 */
export function simulateStateQueue(initial, updates) {
  let state = initial
  for (const update of updates) {
    state = typeof update === "function" ? update(state) : update
  }
  return state
}

/**
 * 带超时的任务包装：向任务函数传入 AbortSignal，超时后触发 abort 并拒绝 Promise。
 * 演示“Promise 本身不可取消，取消必须靠外部 AbortSignal 传递到底层 I/O”。
 */
export function runWithTimeout(taskFn, timeoutMs) {
  const controller = new AbortController()
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      controller.abort(new Error("deadline exceeded"))
      reject(new Error("deadline exceeded"))
    }, timeoutMs)
    Promise.resolve()
      .then(() => taskFn(controller.signal))
      .then(
        value => {
          clearTimeout(timer)
          resolve(value)
        },
        err => {
          clearTimeout(timer)
          reject(err)
        }
      )
  })
}

async function main() {
  console.log("== 1. SSE 跨字节汉字流式解析 ==")
  const sse = createSseParser()
  const payload = 'event: delta\ndata: {"text":"你好，世界"}\n\n: ping\n\ndata: 第一行\ndata: 第二行\n\n'
  const bytes = new TextEncoder().encode(payload)
  const events = []
  for (let i = 0; i < bytes.length; i += 2) {
    events.push(...sse.feed(bytes.slice(i, i + 2)))
  }
  events.push(...sse.end())
  console.log("共收到事件:", events)

  console.log("\n== 2. 竞态序号门（R1 慢 R2 快，R1 不得覆盖 R2） ==")
  const gate = createRequestGate()
  let ui = ""
  const t1 = gate.next()
  const t2 = gate.next()
  if (gate.isCurrent(t2)) ui = "R2 的新结果"
  if (gate.isCurrent(t1)) ui = "R1 的旧结果（错误覆盖！）"
  console.log("最终界面显示:", ui)

  console.log("\n== 3. 运行时类型收窄 ==")
  console.log(narrowReply({ status: "quote", source: "F2", text: "去服务门户", error_code: null, retryable: false }))
  try {
    narrowReply({ status: "ok" })
  } catch (err) {
    console.log("成功拦截非法 status ->", err.message)
  }

  console.log("\n== 4. React 批处理快照 ==")
  console.log("三次 c => c + 1:", simulateStateQueue(0, [c => c + 1, c => c + 1, c => c + 1]))
  let snapshot = 0
  console.log("三次读同一快照 count + 1:", simulateStateQueue(0, [snapshot + 1, snapshot + 1, snapshot + 1]))
}

import {pathToFileURL} from "node:url"

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(err => {
    console.error(err)
    process.exitCode = 1
  })
}
