import {createMarkdownRenderer} from "vitepress"
import {readFileSync, writeFileSync} from "node:fs"
import {chapters} from "./contents.mjs"

const md = await createMarkdownRenderer(process.cwd(), {}, "/")
const escape = md.utils.escapeHtml
const read = path => readFileSync(path, "utf8").replaceAll("\r", "")
const fileName = "从这里开始.html"
const lessons = [{text: "开卷　学习指南", link: "/index"}, ...chapters.flatMap(g => g.items)]
const pages = []
md.renderer.rules.fence = (tokens, i) => {
  const {info, content} = tokens[i]
  return '<div class="sample"><div class="bar"><span>' + escape(info) +
    '</span><button type="button" class="copy">复制</button></div><pre><code>' +
    escape(content.trimEnd()) + '</code></pre></div>\n'
}

const key = i => "lesson-" + String(i).padStart(2, "0")
const link = (i, label) => '<a href="#' + key(i) + '">' + escape(label ?? lessons[i].text) + '</a>'

for (const [n, entry] of lessons.entries()) {
  const source = read("docs" + entry.link + ".md")
  let html = md.render(source)
    .replace(/ <a class="header-anchor".*?<\/a>/g, "")
    .replace(/<(h[1-6]) [^>]*>/g, "<$1>")
  if (!n) {
    lessons.slice(1).forEach(({link}, k) => {
      html = html.replaceAll('href=".' + link + '.html"', 'href="#' + key(k+1) + '"')
    })
    html = '<div class="intro">零基础自学课 &nbsp; / &nbsp; <a href="#reference">查看参考仓库逐章分析</a></div>' + html
  }
  let nav = '<footer>'
  if (n) nav += link(n-1, "← " + lessons[n-1].text)
  if (n+1 < lessons.length) nav += link(n+1, lessons[n+1].text + " →")
  else nav += link(0, "回到目录 ↑")
  nav += '</footer>'
  const done = n ? '<label class="done"><input type="checkbox" value="' + n + '"> 我能独立完成这课的练习</label>' : ""
  pages.push('<section id="' + key(n) + '">' + html + done + nav + '</section>')
}
const menu = chapters.map(group =>
  '<h3>' + escape(group.text) + '</h3>' + group.items.map(e => link(lessons.indexOf(e))).join("\n")
).join("\n")

const appendix = read("参考仓库逐章分析.md")
const routes = new Map(lessons.map(({link}, i) => ["docs" + link + ".md", "#" + key(i)]))
routes.set("README.md", "#" + key(0))
const report = md.render(appendix.replace(/\]\(((?:docs\/[^)]+|README)\.md)\)/g, (_, path) => {
  if (!routes.has(path)) throw Error("Missing lesson in analysis: " + path)
  return "](" + routes.get(path) + ")"
}))
  .replace(/ <a class="header-anchor".*?<\/a>/g, "")
  .replace(/<(h[1-6]) [^>]*>/g, "<$1>")
const toc = [...report.matchAll(/<h2>(.*?)<\/h2>/g)].map(([, title], i) =>
  '<a href="#part-' + i + '">' + title + '</a>').join(' · ')
let part = 0
const anchored = report.replace(/<h2>/g, () => '<h2 id="part-' + part++ + '">')
  .replace("</h1>", "</h1><p>" + toc + "</p>")
pages.push('<section id="reference">' + anchored + '<footer>' + link(0, "回到目录 ↑") + '</footer></section>')

const html = read("scripts/reader.html")
  .replace("%NAV%", () => link(0) + menu + '<h3>附录</h3><a href="#reference">参考仓库逐章分析</a>')
  .replace("%PAGES%", () => pages.join("\n"))

if (html.includes('href="./Day') || html.includes('href="/python-agent-lab/')) throw Error("Unexpected local link")
const ids = new Set([...html.matchAll(/ id="([^"]+)"/g)].map(m => m[1]))
for (const [, id] of html.matchAll(/ href="#([^"]+)"/g)) {
  if (!ids.has(id)) throw Error("Missing book target #" + id)
}
if (process.argv.includes("--check")) {
  if (read(fileName).trim() !== html.trim()) throw Error("请运行 npm run book 更新离线版")
} else {
  writeFileSync(fileName, html)
  console.log(fileName, lessons.length - 1, "课")
}
