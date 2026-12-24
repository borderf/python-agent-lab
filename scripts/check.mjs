import assert from "node:assert/strict"
import {readFileSync, readdirSync} from "node:fs"
import {sections} from "./contents.mjs"

const pages = sections.flatMap(g => g.items)
const routes = new Set(pages.map(p => p.link))
const files = readdirSync("docs", {recursive:true}).filter(p => p.endsWith(".md"))
assert.equal(files.length, routes.size)
assert.equal(pages.length, routes.size)
const book = readFileSync("从这里开始.html", "utf8")
const ids = [...book.matchAll(/<section id="([^"]+)"/g)].map(m => m[1])
assert.equal(ids.length, pages.length)
assert.equal(new Set(ids).size, pages.length)
assert.equal(book.match(/<script>/g).length, 1)
const selfAuthored = ["/foundations/", "/ai-core/", "/rag-advanced/", "/agent-runtime/", "/java-ai/", "/project/", "/interview/"]
for (const page of pages) {
  const body = readFileSync("docs" + page.link + ".md", "utf8")
  assert.ok(body.startsWith("# "), page.link)
  if (page.link.startsWith("/karovia-roadmap/") && page.link !== "/karovia-roadmap/index") {
    assert.ok(body.includes("CC BY-SA 4.0") && body.includes("本站配套"), page.link)
  }
  if (/^\/ai\/\d/.test(page.link)) assert.ok(body.includes("过关"), page.link)
  if (selfAuthored.some(prefix => page.link.startsWith(prefix))) {
    assert.ok(body.includes("自测") || body.includes("过关"), page.link)
  } else if (page.link !== "/index" && page.link !== "/roadmap") {
    assert.ok(body.includes("本站导学：定位、原理与勘误"), page.link)
  }
}
const weeks = pages.filter(p => /^\/karovia-roadmap\/0[78]-.*\/W\d+/.test(p.link))
assert.equal(weeks.length, 18)
for (const week of weeks) {
  const body = readFileSync("docs" + week.link + ".md", "utf8")
  const lesson = body.match(/本站配套.*?\(\.\.\/\.\.\/(ai\/[^)]+\.md)\)/)[1]
  assert.ok(readFileSync("docs/" + lesson, "utf8").includes(week.link + ".md"), week.link)
}
console.log(pages.length, "页，18 节 AI 原课与精讲双向可达")
