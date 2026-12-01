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
const foundation = (area, lesson) => documentStep(`docs/karovia-roadmap/${area}`, `${lesson}.md`)
const pythonBase = lesson => foundation('01-Python-从零到源码', lesson)
const pythonLessons = [
  pythonBase('W01-语法基础'), python[1], python[2],
  pythonBase('W02-数据结构'), python[3], pythonBase('W03-函数与模块'), python[4],
  pythonBase('W05-装饰器与上下文'), pythonBase('W06-迭代器与生成器'), python[5],
  pythonBase('W04-面向对象'), python[6], python[7], python[8],
  pythonBase('W08-类型系统与Pydantic'), python[9], pythonBase('W09-工程化与发布'), python[10],
  pythonBase('W07-并发与异步'), python[11], python[12]
]
const service = chapterRange(python, 12, 17)
const modelIntro = foundation('07-AI基础-Prompt与LLM', 'W01-LLM全景与API')
const docpilot = [
  modelIntro, ...chapterRange(ai, 1, 4), python[18], ai[5], ai[6],
  python[19], python[20], ai[7], python[21], ai[8], python[22], ai[9], python[23]
]
const browser = documentStep('docs/typescript-book', '附录D-JavaScript与浏览器基础.md')
const consoleChapters = [1, 2, 3, 4, 5, 7, 8, 9, 11].map(number => typescript[number])
const searchSlice = documentStep('docs/project-practice', '最小全栈切片.md')
const capstone = documentStep('docs/project-practice', '毕业项目与交付验收.md')
const delivery = [capstone, python[29], python[30]]
const architecture = bookChapters('architecture-book')
const product = bookChapters('product-founder-book')
const go = bookChapters('go-book')
const pilot = documentStep('docs/project-practice', '逐笔对账与试点评审.md')
const comprehensive = [
  ...pythonLessons, ...chapterRange(product, 1, 4), ...chapterRange(go, 1, 5),
  ...chapterRange(python, 13, 17), ...chapterRange(architecture, 1, 7),
  ...docpilot, browser, foundation('02-JavaScript-从零到源码', 'W09-TypeScript完全指南'),
  ...chapterRange(typescript, 1, 5), typescript[7], foundation('04-前端框架-React', 'W01-React入门与JSX'),
  typescript[8], typescript[9], typescript[11], searchSlice, ...chapterRange(product, 5, 9),
  typescript[6], typescript[10], typescript[12], typescript[13],
  ...chapterRange(python, 24, 28), ...chapterRange(typescript, 14, 18), ...chapterRange(go, 6, 8),
  ...chapterRange(architecture, 8, 14), ...chapterRange(product, 10, 13), pilot, product[14],
  ...delivery
]

export const learningPaths = [
  { id: 'comprehensive', label: '六册全科精读（含 Go）', steps: comprehensive },
  { id: 'python', label: 'Python 基础与原理', steps: pythonLessons },
  { id: 'application', label: 'AI 应用交付', steps: [...service, ...docpilot, ...delivery] },
  { id: 'agent', label: 'Agent 开发', steps: [...service, ...docpilot, ...chapterRange(python, 24, 26), ...delivery] },
  { id: 'fullstack', label: 'AI 全栈', steps: [...service, browser, ...docpilot, ...consoleChapters, searchSlice, ...delivery] },
  { id: 'architecture', label: '软件架构', steps: allChapters(architecture) },
  { id: 'product', label: '产品与创业', steps: allChapters(product) },
  { id: 'typescript', label: 'TypeScript 原理与交付', steps: [browser, ...allChapters(typescript)] },
  { id: 'ai-foundations', label: 'AI 基础原理', steps: [modelIntro, ...allChapters(ai)] },
  { id: 'go', label: 'Go 语言与后端原理', steps: allChapters(go) }
]
