import assert from "node:assert/strict"
import {readFileSync} from "node:fs"
import {Script, runInNewContext} from "node:vm"
import {chapters} from "./contents.mjs"

const read = name => readFileSync(name, "utf8").replaceAll("\r", "")
const lessons = chapters.flatMap(g => g.items)
assert.equal(chapters.length, 8)
assert.equal(lessons.length, 40)
const intro = read("docs/index.md"), readme = read("README.md")
let count = 0, han = 0
for (const [i, entry] of lessons.entries()) {
  const n = String(i + 1).padStart(2, "0")
  const file = "docs" + entry.link + ".md"
  const body = read(file)
  assert.ok(entry.text.startsWith(n + "　") && entry.link.includes("/" + n + "-"), file)
  assert.ok(readme.includes("](" + file + ")") && intro.includes("](." + entry.link + ".md)"), file)
  assert.ok(body.trimEnd().endsWith("</details>") && body.includes("## 练习"), file)
  const fences = body.split(/^```/m)
  assert.equal(fences.length % 2, 1, file)
  han += (body.match(/\p{Script=Han}/gu) || []).length
  for (let j = 1; j < fences.length; j += 2) {
    const [language, ...lines] = fences[j].split("\n")
    if (language === "js") new Script("(async () => {\n" + lines.join("\n") + "\n})", {filename: file})
    if (language === "json") JSON.parse(lines.join("\n"))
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
