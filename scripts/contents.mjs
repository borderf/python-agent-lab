import {readdirSync, readFileSync} from "node:fs"
import {resolve} from "node:path"

const root = resolve("docs")
const page = file => ({
  text: readFileSync(resolve(root, file), "utf8").split(/\r?\n/)[0]
    .replace(/^# /, "").replace(/[\p{Extended_Pictographic}\uFE0F]/gu, "").trim(),
  link: "/" + file.slice(0, -3)
})
const list = dir => readdirSync(resolve(root, dir)).filter(f => f.endsWith(".md") && f !== "index.md")
const byTopic = name => name.includes("总纲") ? 0 : name.includes("GitHub项目精选") ? 2 : 1
const group = (text, dir, files, collapsed = false) => ({
  text, dir, collapsed, items: files.map(f => page(dir + "/" + f))
})
const source = "karovia-roadmap"
const dirs = readdirSync(resolve(root, source), {withFileTypes: true})
  .filter(item => item.isDirectory()).map(item => item.name).sort()
const lessons = list("ai").sort()
export const masterRoadmap = page("roadmap.md")
export const foundationsIndex = page("foundations/index.md")
export const ai = page("ai/index.md")
export const roadmap = page(source + "/index.md")
export const practice = page("practice/index.md")
export const home = page("index.md")
export const chapters = [
  group("全栈与系统底座", "foundations", [
    "01-web-http-network.md", "02-python-object-async.md", "03-js-ts-runtime-types.md",
    "04-browser-react-state.md", "05-sql-index-mvcc.md", "06-cache-rate-limit-distributed.md"
  ], true),
  group("模型与 RAG 核心", "foundations", [
    "07-tokenizer-transformer-decoding.md", "08-context-kvcache-structured-output.md",
    "09-embedding-bm25-ann-rerank.md", "10-rag-chunking-version-acl.md"
  ], true),
  group("Agent、评测与安全", "foundations", [
    "11-tool-calling-auth-idempotency.md", "12-agent-loop-state-machine.md",
    "13-durable-execution-replay-outbox.md", "14-mcp-jsonrpc-lifecycle-auth.md",
    "15-eval-statistics-judge.md", "16-observability-capacity-kv.md",
    "17-threat-modeling-ai-security.md", "18-lora-sft-alignment.md"
  ], true),
  group("应用开发与 RAG", "ai", lessons.slice(0, 8)),
  group("Agent 与交付", "ai", lessons.slice(8)),
  group("工程基础", "practice", ["python.md", "web.md", "backend.md"]),
  ...dirs.map(name => {
    const dir = source + "/" + name
    return group(name.replace(/^_/, "").replace(/^(\d+)-/, "$1 · "), dir,
      list(dir).sort().sort((a,b) => byTopic(a) - byTopic(b)), true)
  }),
  group("原书导览", source, list(source).sort(), true)
]
export const sections = [
  {text: "学习入口", items: [home, masterRoadmap, roadmap, foundationsIndex, ai, practice]},
  ...chapters
]
