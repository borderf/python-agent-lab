import {createMarkdownRenderer} from "vitepress"
import {readFileSync, writeFileSync} from "node:fs"
import {posix} from "node:path"
import {sections, course} from "./contents.mjs"

const read = file => readFileSync(file, "utf8").replaceAll("\r", "")
const md = await createMarkdownRenderer(process.cwd(), {html: false}, "/")
md.set({html: false})
const escape = md.utils.escapeHtml
const pages = sections.flatMap(group => group.items)
const id = entry => "page-" + encodeURIComponent(entry.link).replaceAll("%", "_")
const routes = new Map(pages.map(e => [e.link, id(e)]))
const link = e => '<a href="#' + id(e) + '">' + escape(e.text) + '</a>'
const menuGroups = sections.map(s => "<h3>" + escape(s.text) + "</h3>" + s.items.map(link).join("\n"))
const split = 1 + course.length
const menu = menuGroups.slice(0, split).join("\n") +
  '<details id="library"><summary>查阅原课与专题</summary>' + menuGroups.slice(split).join("\n") + '</details>'

md.renderer.rules.fence = (tokens, i) => {
  const {info, content} = tokens[i]
  return '<div class="sample"><div class="bar"><span>' + escape(info) +
    '</span><button type="button" class="copy">复制</button></div><pre><code>' +
    escape(content.trimEnd()).replace(/^=======$/gm, "&#61;======") + '</code></pre></div>\n'
}
const renderLink = md.renderer.rules.link_open
md.renderer.rules.link_open = (tokens, i, opts, env, renderer) => {
  const token = tokens[i]
  const href = token.attrGet("href")
  if (/^(?:[a-z]+:|\/\/)/i.test(href)) return renderLink(tokens, i, opts, env, renderer)
  const [path, fragment] = href.split("#")
  const target = posix.resolve(posix.dirname(env.route), decodeURIComponent(path).replace(/\.(md|html)$/, ""))
  const dest = routes.get(path ? target : env.route)
  if (!dest) throw Error(env.route + " 链接未收录 " + href)
  token.attrSet("href", "#" + dest + (fragment ? "--" + fragment : ""))
  return renderer.renderToken(tokens, i, opts)
}

const html = pages.map((entry, i) => {
  const key = id(entry)
  // A closing tag directly after a list/paragraph must begin its own Markdown block.
  const source = read("docs" + entry.link + ".md").replace(/^<\/details>$/gm, "\n</details>")
  const body = md.render(source, {route: entry.link})
    .replace(/ <a class="header-anchor".*?<\/a>/g, "")
    .replace(/<(h[1-6]) id="([^"]+)"[^>]*>/g, '<$1 id="' + key + '--$2">')
    // Allow only the original lessons' answer disclosures, never raw HTML in code samples.
    .replace(/<p>&lt;details&gt;\s*&lt;summary&gt;([^<\n]+)&lt;\/summary&gt;<\/p>/g, "<details><summary>$1</summary>")
    .replace(/<p>&lt;\/details&gt;<\/p>/g, "</details>")
    .replace(/[ \t]+$/gm, "")
  if ((body.match(/<details>/g) || []).length !== (body.match(/<\/details>/g) || []).length)
    throw Error(entry.link + " 折叠答案未正确闭合")
  const lesson = /^\/mainline\/\d\d-/.test(entry.link)
  if (lesson || entry.link === "/mainline/index" || !i) {
    const done = lesson ? '<label class="done"><input type="checkbox" value="' + key + '"> 已完成本课验收</label>' : ""
    const resume = lesson ? "" : '<a class="resume" hidden></a>'
    return '<section id="' + key + '"' + (i ? ' hidden' : '') + (lesson ? ' data-lesson' : '') + '>' +
      resume + body + done + '</section>'
  }
  const neighbors = [pages[i-1], pages[i+1]].filter(p => p && !p.link.startsWith("/mainline/")).map(link).join(" ")
  return '<section id="' + key + '"' + (i ? ' hidden' : '') + '>' + body +
    '<label class="done"><input type="checkbox" value="' + key + '"> 已完成本节自测</label>' +
    '<footer>' + neighbors + '</footer></section>'
}).join("\n")
const output = read("scripts/reader.html").replace("%NAV%", () => menu).replace("%PAGES%", () => html)
const file = "从这里开始.html"
if (process.argv.includes("--check")) {
  if (read(file) !== output) throw Error("请运行 npm run book 更新离线版")
} else {
  writeFileSync(file, output)
}
console.log(pages.length, "页，已核对离线版内部链接")
