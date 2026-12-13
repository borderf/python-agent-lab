import { readdirSync, readFileSync } from "node:fs"
import { resolve } from "node:path"

const root = resolve("docs")
const titles = [
  "Python 语言基础",
  "容器、函数与面向对象",
  "文件、算法与开发工具",
  "HTML、CSS、JavaScript 与 Vue",
  "关系数据库与 Web 接口",
  "后端工程、测试与交付",
  "数据处理、统计与机器学习",
  "机器学习与语言模型",
  "生成式 AI 应用开发",
  "产品设计与综合实战"
]
export const chapters = readdirSync(root).filter(d => /^Day\d{2}-\d{2,3}$/.test(d)).sort().map((dir, i) => ({
  text: dir.slice(3).replace("-", "–") + "　" + titles[i],
  collapsed: i !== 0,
  items: readdirSync(resolve(root, dir)).filter(f => f.endsWith(".md"))
    .sort((a, b) => parseInt(a, 10) - parseInt(b, 10)).map(file => {
      const title = readFileSync(resolve(root, dir, file), "utf8").split(/\r?\n/)[0]
      return { text: title.replace(/^# 第 (\d+) 课　/, "$1　"), link: "/" + dir + "/" + file.slice(0, -3) }
    })
}))
