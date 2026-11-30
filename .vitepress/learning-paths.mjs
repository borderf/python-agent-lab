import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('../', import.meta.url))

function documentStep(directory, name) {
  const content = readFileSync(path.join(root, directory, name), 'utf8')
  const title = content.match(/^# (.+)$/m)[1]
  return { title, link: `/${directory}/${name.slice(0, -3)}.html` }
}

function bookChapters(book) {
  const directory = `docs/${book}`
  const names = readdirSync(path.join(root, directory)).filter(name => /^\d\d-.*\.md$/.test(name)).sort()
  return Object.fromEntries(names.map(name => [Number(name.slice(0, 2)), documentStep(directory, name)]))
}

const allChapters = chapters => Object.entries(chapters)
  .filter(([number]) => Number(number) > 0).map(([, step]) => step)
const chapterRange = (chapters, first, last) =>
  Array.from({ length: last - first + 1 }, (_, index) => chapters[first + index])

const python = bookChapters('python-book')
const ai = bookChapters('ai-foundations')
const typescript = bookChapters('typescript-book')
const service = chapterRange(python, 12, 17)
const docpilot = [...chapterRange(ai, 1, 4), ...chapterRange(python, 18, 23)]
const browser = documentStep('docs/typescript-book', '附录D-JavaScript与浏览器基础.md')
const consoleChapters = [1, 2, 3, 4, 5, 7, 8, 9, 11].map(number => typescript[number])
const searchSlice = documentStep('docs/project-practice', '最小全栈切片.md')
const capstone = documentStep('docs/project-practice', '毕业项目与交付验收.md')
const delivery = [python[29], python[30], capstone]

export const learningPaths = [
  { id: 'python', label: 'Python 原理与订单练习', steps: chapterRange(python, 1, 12) },
  { id: 'application', label: 'AI 应用交付', steps: [...service, ...docpilot, ...delivery] },
  { id: 'agent', label: 'Agent 开发', steps: [...service, ...docpilot, ...chapterRange(python, 24, 26), ...delivery] },
  { id: 'fullstack', label: 'AI 全栈', steps: [...service, browser, ...docpilot, ...consoleChapters, searchSlice, ...delivery] },
  { id: 'architecture', label: '软件架构', steps: allChapters(bookChapters('architecture-book')) },
  { id: 'product', label: '产品与创业', steps: allChapters(bookChapters('product-founder-book')) },
  { id: 'typescript', label: 'TypeScript 交付', steps: allChapters(typescript) },
  { id: 'ai-foundations', label: 'AI 基础', steps: allChapters(ai) }
]
