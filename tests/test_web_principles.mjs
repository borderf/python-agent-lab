import test from "node:test"
import assert from "node:assert/strict"

import {
  createSseParser,
  createRequestGate,
  narrowReply,
  simulateStateQueue,
  runWithTimeout
} from "../examples/principles_web.mjs"

test("SSE: UTF-8 汉字 3 字节被拆到多个网络 chunk 也不乱码", () => {
  const parser = createSseParser()
  const text = 'data: {"text":"报销制度🚀"}\n\n'
  const bytes = new TextEncoder().encode(text)
  const got = []
  for (const byte of bytes) {
    got.push(...parser.feed(Uint8Array.of(byte)))
  }
  got.push(...parser.end())
  assert.deepEqual(got, [{ event: "message", data: '{"text":"报销制度🚀"}' }])
})

test("SSE: CRLF 跨包、命名事件、多行 data 与心跳注释", () => {
  const parser = createSseParser()
  const part1 = 'event: delta\r\ndata: 第一行\r'
  const part2 = '\ndata: 第二行\r\n\r\n: keep-alive\r\n\r\nid: 42\ndata: ok\n\n'
  const a = parser.feed(new TextEncoder().encode(part1))
  const b = parser.feed(new TextEncoder().encode(part2))
  assert.deepEqual(a, [])
  assert.deepEqual(b, [
    { event: "delta", data: "第一行\n第二行" },
    { event: "message", data: "ok", id: "42" }
  ])
})

test("SSE: 没有空行分隔的不完整尾事件绝不提前触发", () => {
  const parser = createSseParser()
  assert.deepEqual(parser.feed('data: {"part":1}'), [])
  assert.deepEqual(parser.end(), [])
})

test("SSE: 流末 CR 是换行，但单个行尾不等于空行", () => {
  for (const [text, complete] of [
    ["data: ok\r", false],
    ["data: ok\r\n", false],
    ["data: ok\r\r", true],
    ["data: ok\r\n\r", true],
    ["data: ok\r\n\r\n", true],
  ]) {
    for (let cut = 0; cut <= text.length; cut++) {
      const parser = createSseParser()
      const got = [
        ...parser.feed(text.slice(0, cut)),
        ...parser.feed(text.slice(cut)),
        ...parser.end(),
      ]
      assert.deepEqual(got, complete ? [{event: "message", data: "ok"}] : [])
    }
  }
})

test("RequestGate: R1 慢 R2 快时旧响应被忽略", () => {
  const gate = createRequestGate()
  let ui = ""
  const t1 = gate.next()
  // 稍后发出 R2
  const t2 = gate.next()
  if (gate.isCurrent(t2)) ui = "new"
  if (gate.isCurrent(t1)) ui = "stale"
  assert.equal(ui, "new")
  assert.equal(gate.isCurrent(t2), true)
  assert.equal(gate.current(), 2)
})

test("narrowReply: 收窄合法响应并拒绝脏字段/非法状态/多余字段", () => {
  const good = narrowReply({ status: "unavailable", error_code: "rate_limited", retryable: true })
  assert.deepEqual(good, { status: "unavailable", source: null, text: "", error_code: "rate_limited", retryable: true })
  assert.deepEqual(
    narrowReply({ status: "quote", source: "F2", text: "去服务门户" }),
    { status: "quote", source: "F2", text: "去服务门户", error_code: null, retryable: false }
  )
  assert.throws(() => narrowReply({ status: "ok" }), TypeError)
  assert.throws(() => narrowReply({ status: "quote", retryable: "yes" }), TypeError)
  assert.throws(() => narrowReply({ status: "quote", error_code: "bogus" }), TypeError)
  assert.throws(() => narrowReply({ status: "quote", extra: 1 }), TypeError)
  assert.throws(() => narrowReply(null), TypeError)
  assert.throws(() => narrowReply(["quote"]), TypeError)
})

test("narrowReply: quote 必须带非空 source 与 text，非 quote 不得夹带来源或正文", () => {
  assert.throws(() => narrowReply({ status: "quote" }), /source/)
  assert.throws(() => narrowReply({ status: "quote", source: "F2" }), /text/)
  assert.throws(() => narrowReply({ status: "quote", text: "去服务门户" }), /source/)
  assert.throws(() => narrowReply({ status: "quote", source: "   ", text: "去服务门户" }), /source/)
  assert.throws(() => narrowReply({ status: "quote", source: "F2", text: "   " }), /text/)
  assert.throws(() => narrowReply({ status: "quote", source: "", text: "去服务门户" }), /source/)
  assert.throws(() => narrowReply({ status: "quote", source: "F2", text: "" }), /text/)
  assert.throws(() => narrowReply({ status: "quote", source: 7, text: "x" }), TypeError)
  assert.throws(() => narrowReply({ status: "unknown", source: "F2" }), /source/)
  assert.throws(() => narrowReply({ status: "unknown", text: "x" }), /text/)
  assert.throws(() => narrowReply({ status: "unavailable", source: "F2", error_code: "timeout" }), /source/)
})

test("simulateStateQueue: 三次快照值加 1 结果为 1，三次函数式更新结果为 3", () => {
  const count = 0
  assert.equal(simulateStateQueue(0, [count + 1, count + 1, count + 1]), 1)
  assert.equal(simulateStateQueue(0, [c => c + 1, c => c + 1, c => c + 1]), 3)
  assert.equal(simulateStateQueue(10, [1, c => c + 5, c => c * 2]), 12)
})

test("runWithTimeout: AbortSignal 传播到任务并在超时后中止底层工作", async () => {
  let abortedSeen = false
  await assert.rejects(
    runWithTimeout(signal => new Promise((resolve, reject) => {
      signal.addEventListener("abort", () => {
        abortedSeen = true
        reject(new Error("aborted"))
      })
      setTimeout(() => resolve("too late"), 50)
    }), 10),
    /deadline exceeded/
  )
  assert.equal(abortedSeen, true)
})
