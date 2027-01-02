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
// 只保留正文可见行：去掉代码围栏（含四反引号嵌套围栏）与 <details> 折叠块，防止模板文本干扰大纲断言。
function structureLines(md, label) {
  const out = []
  let fence = "", details = 0
  for (const raw of md.split("\n")) {
    const m = raw.match(/^ {0,3}(`{3,}|~{3,})(.*)$/)
    if (fence) {
      if (m && m[1].startsWith(fence) && !m[2].trim()) fence = ""
      continue
    }
    if (m) { fence = m[1]; continue }
    const opens = (raw.match(/<details\b[^>]*>/gi) || []).length
    const closes = (raw.match(/<\/details\s*>/gi) || []).length
    if (details > 0 || opens > 0) {
      details += opens - closes
      assert.ok(details >= 0 && details <= 1, label + " details 配对或嵌套错误")
      continue
    }
    assert.equal(closes, 0, label + " 多余的 </details>")
    out.push(raw)
  }
  assert.equal(fence, "", label + " 代码围栏未闭合")
  assert.equal(details, 0, label + " details 未闭合")
  return out
}

const milestones = []
const deliveries = new Set()
for (const [index, entry] of lessons.entries()) {
  const body = readFileSync("docs" + entry.link + ".md", "utf8")
  assert.ok(entry.link.startsWith("/mainline/" + String(index + 1).padStart(2, "0") + "-"))
  assert.ok(body.includes("## 本课验收") && !body.includes("**主线下一步**"), entry.link)
  const vis = structureLines(body, entry.link)
  const proseOnly = vis.join("\n")
  assert.doesNotMatch(proseOnly, /\{\{/, entry.link + " 非代码文本出现 Vue 插值")
  assert.doesNotMatch(body, /@@(?:PRINCIPLE|CASE|DEPTH)/, entry.link)
  assert.doesNotMatch(proseOnly, /^@(?:case|depth|guide|more |\d+\b)/m, entry.link)

  const h2s = vis.filter(l => l.startsWith("## "))
  assert.match(h2s[0], /^## 引子 · /, entry.link + " 首个 H2 必须是引子")
  const reviewAt = h2s.indexOf("## 闭卷复盘")
  const acceptAt = h2s.indexOf("## 本课验收")
  assert.ok(reviewAt > 0 && acceptAt > reviewAt, entry.link + " 必须依次有闭卷复盘与本课验收")
  const preH2 = h2s.slice(1, reviewAt)
  const postH2 = h2s.slice(reviewAt)

  const steps = []
  const ranks = []
  for (const h of preH2) {
    const m = h.match(/^## 第 (\d+) 步 · .+/)
    if (m) {
      steps.push(Number(m[1]))
      ranks.push(0)
      continue
    }
    if (h.startsWith("## 主线小结 · ")) ranks.push(1)
    else if (h === "## 专题深化与配套实验") ranks.push(2)
    else if (/^## 项目练习 · V\d\.\d /.test(h)) ranks.push(3)
    else assert.fail(entry.link + " 主线步骤之外出现非白名单 H2: " + h)
  }
  assert.ok(steps.length >= 3, entry.link + " 编号步骤至少 3 步")
  assert.deepEqual(steps, Array.from({length: steps.length}, (_, i) => i + 1), entry.link + " 步骤编号必须连续为阿拉伯数字 1..N")
  assert.deepEqual(ranks, [...ranks].sort((a, b) => a - b), entry.link + " 主线小结/专题深化/项目练习顺序错乱")

  // 引子中直接可见学习边界；闭卷复盘中有可见自测题
  const firstStepLine = vis.findIndex(l => /^## 第 1 步 · /.test(l))
  assert.ok(vis.slice(0, firstStepLine).some(l => l.startsWith("**学到什么程度**")), entry.link + " 引子缺少可见学习边界")
  const reviewLine = vis.indexOf("## 闭卷复盘")
  const acceptLine = vis.indexOf("## 本课验收")
  assert.ok(vis.slice(reviewLine, acceptLine).some(l => l.startsWith("**自测 1 · ")), entry.link + " 闭卷复盘缺少可见自测题")

  const isDeep = /^> .*　·　深入　·　/m.test(vis.slice(0, 5).join("\n"))
  const wantStage = postH2.includes("## 阶段交付")
  assert.deepEqual(postH2, ["## 闭卷复盘", "## 本课验收", ...(wantStage ? ["## 阶段交付"] : [])],
    entry.link + " 闭卷复盘之后的 H2 结构不符")
  if (wantStage) {
    deliveries.add(entry.link)
    assert.ok(!isDeep, entry.link + " 阶段交付不应放在深入选读课")
  }

  // 第 7 课保留 6 个容器/文字步骤，且每步先有代码示例再讲原理（用保留代码围栏的文本）
  if (index === 6) {
    assert.equal(steps.length, 6, entry.link)
    const lessonText = body.replace(/<details>[\s\S]*?<\/details>/g, "").split("## 本课验收")[0]
    const layers = [...lessonText.matchAll(/^## 第 \d+ 步 · /gm)]
    assert.equal(layers.length, 6, entry.link)
    for (let n = 0; n < 6; n++) {
      const part = lessonText.slice(layers[n].index, layers[n + 1]?.index ?? lessonText.length)
      assert.ok(part.split("\n")[0].includes(["list", "set", "tuple", "dict", "复制", "文字"][n]), part.split("\n")[0])
      const sample = part.indexOf("```python")
      const explanation = part.indexOf("### 原理精讲")
      assert.ok(sample >= 0 && explanation > sample, part.split("\n")[0])
    }
  }
  for (const [, version] of h2s.map(h => h.match(/^## 项目练习 · (V\d\.\d) /)).filter(Boolean))
    milestones.push([version, index + 1])
  const internal = [...body.matchAll(/\]\(((?!https?:)[^)]+\.md)\)/g)].map(m => m[1])
  const local = p => "." + p.link.slice("/mainline".length) + ".md"
  assert.deepEqual(internal, [
    ...(index ? [local(lessons[index - 1])] : []), "./index.md",
    ...(lessons[index + 1] ? [local(lessons[index + 1])] : [])
  ], entry.link)
}
const homepage = readFileSync("docs/index.md", "utf8")
const stageRows = homepage.split(/\r?\n/).filter(line => /^\| \d+–\d+ \|/.test(line))
assert.equal(stageRows.length, course.length, "首页应列出每个阶段")
for (const [i, group] of course.entries()) {
  const targets = group.items.filter(item => deliveries.has(item.link))
  assert.equal(targets.length, 1, group.text + " 应有且仅有一次阶段交付")
  const links = [...stageRows[i].matchAll(/\]\(\.(\/mainline\/[^)]+)\.md\)/g)].map(m => m[1])
  assert.deepEqual(links, [group.items[0].link, targets[0].link], group.text + " 首页入口与交付课不一致")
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
