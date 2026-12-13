import { readdirSync, readFileSync } from "node:fs"
import { resolve } from "node:path"

const root = resolve("docs")
const titles = [
  "起步与产品问题",
  "Python 编程",
  "浏览器与界面",
  "HTTP 与后端",
  "数据库与可靠性",
  "AI 原理与模型",
  "AI 应用与评测",
  "产品验证与交付"
]
export const chapters = readdirSync(root).filter(d => /^0\d-/.test(d)).sort().map((dir, i) => ({
  text: "一二三四五六七八"[i] + "　" + titles[i],
  collapsed: i !== 0,
  items: readdirSync(resolve(root, dir)).filter(f => f.endsWith(".md")).sort().map(file => {
    const title = readFileSync(resolve(root, dir, file), "utf8").split(/\r?\n/)[0]
    return { text: title.replace(/^# /, ""), link: "/" + dir + "/" + file.slice(0, -3) }
  })
}))
