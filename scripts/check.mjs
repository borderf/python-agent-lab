import assert from "node:assert/strict"
import {readFileSync} from "node:fs"
import {spawnSync} from "node:child_process"
import {Script, runInNewContext} from "node:vm"
import {chapters} from "./contents.mjs"

const read = name => readFileSync(name, "utf8").replaceAll("\r", "")
const lessons = chapters.flatMap(g => g.items)
assert.equal(chapters.length, 10)
assert.equal(lessons.length, 100)
const intro = read("docs/index.md"), readme = read("README.md")
assert.ok(chapters.every(ch => ch.items.length === 10))
const report = read("参考仓库逐章分析.md")
const sources = [...report.matchAll(/^\| \[.+?\]\((https:\/\/github\.com\/jackfrued\/Python-100-Days\/blob\/[a-f0-9]{40}\/[^)]+)\)/gm)]
assert.equal(sources.length, 125)
assert.equal(new Set(sources.map(m => m[1])).size, 125)
assert.equal(sources.filter(m => m[1].includes("/Day")).length, 102)
let count = 0, han = 0
for (const [i, entry] of lessons.entries()) {
  const n = String(i + 1).padStart(2, "0")
  const file = "docs" + entry.link + ".md"
  const body = read(file)
  assert.ok(entry.text.startsWith(n + "　") && entry.link.includes("/" + n + "-"), file)
  assert.ok(readme.includes("](" + file + ")") && intro.includes("](." + entry.link + ".md)"), file)
  assert.ok(body.trimEnd().endsWith("</details>") && body.includes("## 练习"), file)
  assert.equal(body.match(/<summary>参考解答<\/summary>/g)?.length, 1, file)
  const fences = body.split(/^```/m)
  assert.equal(fences.length % 2, 1, file)
  han += (body.match(/\p{Script=Han}/gu) || []).length
  for (let j = 1; j < fences.length; j += 2) {
    const [language, ...lines] = fences[j].split("\n")
    if (language === "js" && /^(import|export) /m.test(lines.join("\n"))) {
      const result = spawnSync(process.execPath, ["--check", "--input-type=module"], {
        input: lines.join("\n"), encoding: "utf8"
      })
      assert.equal(result.status, 0, file + "\n" + result.stderr)
    } else if (language === "js") new Script("(async () => {\n" + lines.join("\n") + "\n})", {filename: file})
    if (language === "json") JSON.parse(lines.join("\n"))
    if (language === "html") {
      for (const [, attr, source] of lines.join("\n").matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)) {
        if (attr.includes("module")) {
          const status = spawnSync(process.execPath, ["--check", "--input-type=module"], {
            input: source, encoding: "utf8"
          })
          assert.equal(status.status, 0, file + "\n" + status.stderr)
        } else {
          new Script(source, {filename: file})
        }
      }
    }
    count++
  }
}
console.log(lessons.length, "课", count, "段示例", han, "个汉字")

const catalog = JSON.parse(read("weekend/catalog.json"))
for (const name of ["basics", "web"]) {
  assert.deepEqual(JSON.parse(read("examples/" + name + "/events.json")), catalog)
}

// Exercise the two real page scripts with a small DOM and a controlled transport.
class Field {
  constructor() {
    this.children = []
    this.handlers = {}
    this.dataset = {}
    this.value = ""
    this.checked = false
  }
  addEventListener(name, fn) { this.handlers[name] = fn }
  replaceChildren() { this.children = [] }
  append(...parts) { this.children.push(...parts) }
  setAttribute(key, val) { this[key] = val }
  focus() { this.focused = true }
  async fire(name) {
    await this.handlers[name]({ preventDefault() {} })
    await new Promise(resolve => setImmediate(resolve))
  }
}
async function loadPage(dir, fetch) {
  const html = read(dir + "/index.html")
  const fields = {}
  const use = key => {
    if (key.startsWith("#")) assert.ok(html.includes('id="' + key.slice(1) + '"'), key)
    return fields[key] ??= new Field()
  }
  use("#budget").value = "999"
  const document = {querySelector: use, createElement: () => new Field(),
    querySelectorAll: () => [use("#inside"), use("#budget"), use("#refresh")]}
  runInNewContext(read(dir + "/app.js"), {document, fetch, console}, {filename: dir})
  await new Promise(resolve => setImmediate(resolve))
  return use
}

const ok = data => ({ok: true, json: async () => data})
const basic = await loadPage("examples/web", () => ok(catalog))
assert.equal(basic("#events").children.length, 3)
basic("#budget").value = "0"
basic("#inside").checked = true
await basic("#inside").fire("change")
assert.equal(basic("#events").children.length, 1)
assert.equal(basic("#events").children[0].children[0].textContent, "室内速写")

let mine = false, offline = false
const $ = await loadPage("weekend/static", async (path, options) => {
  if (offline) throw new Error("offline")
  if (path === "/api/ask") {
    assert.equal(JSON.parse(options.body).text, "材料")
    return ok({mode: "相关原文", text: "围裙", source: "F2"})
  }
  if (path === "/api/bookings/draw") {
    assert.equal(options.headers["X-Weekend"], "1")
    assert.equal(options.method, mine ? "DELETE" : "PUT")
    mine = !mine
    return ok({})
  }
  const budget = Number(path.split("=")[1])
  return ok(catalog.filter(r => r.price <= budget).map(r => ({
    ...r, mine: mine && r.id === "draw", seats: r.capacity - Number(mine && r.id === "draw")
  })))
})
const list = $("#events")
assert.equal(list.children.length, 3)
$("#budget").value = "0"
await $("#budget").fire("change")
assert.equal(list.children.length, 2)
$("#inside").checked = true
await $("#inside").fire("change")
assert.equal(list.children.length, 1)
const book = () => list.children[0].children.at(-1)
await book().fire("click")
assert.equal(book().textContent, "取消报名")
await book().fire("click")
assert.equal(book().textContent, "报名")
$("#question").value = " 材料 "
await $("form").fire("submit")
assert.match($("#answer").textContent, /F2.*围裙/)
offline = true
await $("#refresh").fire("click")
assert.equal(list.children.length, 0)
assert.match($("#notice").textContent, /无法读取/)
offline = false
await $("#refresh").fire("click")
assert.equal(list.children.length, 1)
console.log("两个页面脚本的筛选、报名、问答和重试检查通过")

// Run the bundled reader against its actual pages, navigation order and progress controls.
const offlineBook = read("从这里开始.html")
const sections = Array.from(offlineBook.matchAll(/<section id="([^"]+)">([\s\S]*?)<\/section>/g),
  ([, id, content]) => ({
    id, textContent: content.replace(/<[^>]+>/g, ""),
    querySelector: () => ({textContent: content.match(/<h1>(.*?)<\/h1>/)[1]})
  }))
const navigation = offlineBook.match(/<nav>([\s\S]*?)<\/nav>/)[1]
const links = Array.from(navigation.matchAll(/<a href="#([^"]+)"/g), ([, id]) => ({
  id, setAttribute() {}, removeAttribute() {}, scrollIntoView() {}
}))
assert.deepEqual(links.map(a => a.id), sections.map(s => s.id))
assert.equal(links.length, 102)
const progress = Array.from(offlineBook.matchAll(/type="checkbox" value="(\d+)"/g),
  ([, value]) => ({value}))
assert.equal(progress.length, 100)
const reader = offlineBook.match(/<script>([\s\S]*?)<\/script>/)[1]
const fields = { "#status": {}, "#toggle": new Field(), "#empty": {}, "#search": {}, nav: {} }
const controls = { "article section": sections, "nav a": links, ".done input": progress }
const memory = new Map()
let activeAnchor
const context = {
  document: {
    querySelectorAll: key => controls[key] ?? [], querySelector: key => fields[key],
    getElementById: id => offlineBook.includes('id="' + id + '"')
      ? {scrollIntoView() { activeAnchor = id }} : null,
    body: {classList: {toggle() {}, contains() {return false}}}, addEventListener() {}
  },
  window: {addEventListener() {}, scrollTo() {}}, location: {hash: "#part-3"},
  localStorage: {getItem: k => memory.get(k), setItem: (k, v) => memory.set(k, v)}
}
runInNewContext(reader, context)
assert.equal(activeAnchor, "part-3")
assert.deepEqual(sections.filter(p => !p.hidden).map(p => p.id), ["reference"])
context.location.hash = "#lesson-100"
context.show()
assert.deepEqual(sections.filter(p => !p.hidden).map(p => p.id), ["lesson-100"])
fields["#search"].value = "辗转相除"
fields["#search"].oninput()
assert.equal(links[6].hidden, false)
assert.equal(links[100].hidden, true)
progress[99].checked = true
progress[99].onchange()
assert.match(fields["#status"].textContent, /1 \/ 100/)
progress[99].checked = false
runInNewContext(reader, {...context})
assert.equal(progress[99].checked, true)
console.log("离线目录、附录定位、搜索和学习进度检查通过")
