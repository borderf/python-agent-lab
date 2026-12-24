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
export const masterRoadmap = page("mainline/index.md")
export const reference = page("roadmap.md")
// The Markdown index is also the order used by the site and the offline reader.
export const course = readFileSync(resolve(root, "mainline/index.md"), "utf8")
  .split(/^## /m).slice(1).map(section => {
    const title = section.split(/\r?\n/)[0]
    const files = [...section.matchAll(/^- \[.+?\]\(\.\/([^)]+\.md)\)/gm)].map(match => match[1])
    return group(title, "mainline", files, true)
  })
export const foundationsIndex = page("foundations/index.md")
export const ai = page("ai/index.md")
export const roadmap = page(source + "/index.md")
export const practice = page("practice/index.md")
export const aiCore = page("ai-core/index.md")
export const ragAdvanced = page("rag-advanced/index.md")
export const agentRuntime = page("agent-runtime/index.md")
export const javaAi = page("java-ai/index.md")
export const project = page("project/index.md")
export const interview = page("interview/index.md")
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
  group("进阶：AI 数学与大模型底层", "ai-core", [
    "01-math-foundations.md", "02-transformer-internals.md", "03-training-inference.md"
  ], true),
  group("进阶：企业级 RAG 实战", "rag-advanced", [
    "01-ingestion-chunking.md", "02-retrieval-rerank-query.md", "03-advanced-rag-update-acl-eval.md"
  ], true),
  group("进阶：Agent Runtime 与高级工程", "agent-runtime", [
    "01-memory.md", "02-planning.md", "03-harness-coding-agent.md"
  ], true),
  group("进阶：Java AI 与混合生产架构", "java-ai", [
    "01-spring-ai-langchain4j.md", "02-hybrid-production.md"
  ], true),
  group("进阶：企业项目演进", "project", [
    "01-v0.1-v0.6-foundation-rag.md", "02-v0.7-v1.5-agent-java-production.md"
  ], true),
  group("进阶：面试与求职专项", "interview", [
    "01-principles-engineering.md", "02-system-design-project-deepdive.md"
  ], true),
  ...dirs.map(name => {
    const dir = source + "/" + name
    return group(name.replace(/^_/, "").replace(/^(\d+)-/, "$1 · "), dir,
      list(dir).sort().sort((a,b) => byTopic(a) - byTopic(b)), true)
  }),
  group("原书导览", source, list(source).sort(), true)
]
export const sections = [
  {text: "学习入口", items: [home, masterRoadmap]},
  ...course,
  {text: "参考资料", items: [reference, roadmap, foundationsIndex, ai, practice]},
  {text: "进阶模块入口", items: [aiCore, ragAdvanced, agentRuntime, javaAi, project, interview]},
  ...chapters
]
