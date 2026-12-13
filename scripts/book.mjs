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
    html = '<div class="intro">零基础自学课 &nbsp; / &nbsp; 全栈开发 · AI 应用 · 产品设计</div>' + html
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

const html = read("scripts/reader.html")
  .replace("%NAV%", () => link(0) + menu)
  .replace("%PAGES%", () => pages.join("\n"))

if (html.includes('href="./0') || html.includes('href="/python-agent-lab/')) throw Error("Unexpected local link")
if (process.argv.includes("--check")) {
  if (read(fileName).trim() !== html.trim()) throw Error("请运行 npm run book 更新离线版")
} else {
  writeFileSync(fileName, html)
  console.log(fileName, pages.length - 1, "课")
}
