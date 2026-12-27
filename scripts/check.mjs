import assert from "node:assert/strict"
import {readFileSync, readdirSync} from "node:fs"
import {Script} from "node:vm"
import {sections, course} from "./contents.mjs"

const pages = sections.flatMap(g => g.items)
const routes = new Set(pages.map(p => p.link))
const files = readdirSync("docs", {recursive:true}).filter(p => p.endsWith(".md"))
assert.equal(files.length, routes.size)
assert.equal(pages.length, routes.size)
const book = readFileSync("从这里开始.html", "utf8")
const lessons = course.flatMap(group => group.items)
assert.equal(course.length, 8)
assert.equal(lessons.length, 81)
const milestones = []
for (const [index, entry] of lessons.entries()) {
  const body = readFileSync("docs" + entry.link + ".md", "utf8")
  assert.ok(entry.link.startsWith("/mainline/" + String(index + 1).padStart(2, "0") + "-"))
  assert.ok(body.includes("## 本课验收") && !body.includes("**主线下一步**"), entry.link)
  const lessonText = body.replace(/<details>[\s\S]*?<\/details>/g, "").split("## 本课验收")[0]
  const layers = [...lessonText.matchAll(/^## 第(?:([一二三四五六七八九])层| (\d+) 步)/gm)]
  assert.ok(lessonText.indexOf("## 引子") >= 0 && lessonText.indexOf("## 引子") < layers[0]?.index, entry.link)
  assert.ok(layers.length >= 3, entry.link)
  layers.forEach((match, i) => {
    const n = match[2] ? Number(match[2]) : "一二三四五六七八九".indexOf(match[1]) + 1
    assert.equal(n, i + 1, entry.link)
  })
  assert.doesNotMatch(lessonText, /^## 原理精讲对照|^@@PRINCIPLE:/m, entry.link)
  for (const [n, layer] of layers.entries()) {
    const part = lessonText.slice(layer.index, layers[n + 1]?.index)
    assert.doesNotMatch(part, /^[^\n]+\s+### 原理(?:精讲|推演)/, entry.link)
    if (index === 6) {
      const title = part.split("\n")[0]
      assert.ok(title.includes(["list", "set", "tuple", "dict", "复制", "文字"][n]), title)
      const sample = part.indexOf("```python")
      const explanation = part.indexOf("### 原理精讲")
      assert.ok(sample >= 0 && explanation > sample, title)
    }
  }
  assert.doesNotMatch(body, /^@(?:case|depth|guide|more |\d+\b)/m, entry.link)
  for (const [, version] of body.matchAll(/^## 项目练习 · (V\d\.\d) /gm))
    milestones.push([version, index + 1])
  const internal = [...body.matchAll(/\]\(((?!https?:)[^)]+\.md)\)/g)].map(m => m[1])
  const local = p => "." + p.link.slice("/mainline".length) + ".md"
  assert.deepEqual(internal, [
    ...(index ? [local(lessons[index - 1])] : []), "./index.md",
    ...(lessons[index + 1] ? [local(lessons[index + 1])] : [])
  ], entry.link)
}
const project = readFileSync("docs/project/index.md", "utf8")
const plan = [...project.matchAll(/^\| (V\d\.\d) \| [^|]+ \| 第 (\d+) 课 \|/gm)]
  .map(([, version, lesson]) => [version, Number(lesson)])
assert.deepEqual(milestones.map(([version]) => version),
  Array.from({length:15}, (_, i) => "V" + ((i + 1) / 10).toFixed(1)))
assert.deepEqual(milestones, plan, "项目目录与主线版本或课号不一致")
const ids = [...book.matchAll(/<section id="([^"]+)"/g)].map(m => m[1])
assert.equal(ids.length, pages.length)
assert.equal(new Set(ids).size, pages.length)
const nav = book.split("<nav>")[1].split("</nav>")[0]
assert.deepEqual([...nav.matchAll(/<a href="#([^"]+)"/g)].map(m => m[1]), ids,
  "离线书目录顺序必须和正文一致，以免进度与搜索错位")
const headings = [...book.matchAll(/<h[1-6] id="([^"]+)"/g)].map(m => m[1])
assert.equal(new Set(headings).size, headings.length, "离线书标题锚点冲突")
assert.equal(book.match(/ data-lesson>/g)?.length, lessons.length)
assert.doesNotMatch(book, /&lt;\/?details&gt;/)
const anchors = new Set([...book.matchAll(/ id="([^"]+)"/g)].map(m => m[1]))
for (const [, href] of book.matchAll(/<a href="#([^"]+)"/g))
  assert.ok(anchors.has(decodeURIComponent(href)), href)
assert.equal(book.match(/<script>/g).length, 1)
new Script(book.split("<script>")[1].split("</script>")[0])
const selfAuthored = ["/foundations/", "/ai-core/", "/rag-advanced/", "/agent-runtime/", "/java-ai/", "/project/", "/interview/"]
for (const page of pages) {
  const body = readFileSync("docs" + page.link + ".md", "utf8")
  assert.ok(body.startsWith("# "), page.link)
  if (page.link.startsWith("/mainline/")) continue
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
console.log(pages.length, "页，主线 81 课、项目 15 个版本、离线目录与 18 节 AI 原课配套已校验")
