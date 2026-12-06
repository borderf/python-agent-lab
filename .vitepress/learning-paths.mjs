import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import locations from './lesson-locations.json' with { type: 'json' }

const root = fileURLToPath(new URL('../', import.meta.url))
const base = 'docs/karovia-roadmap'
export const curriculumGroups = readdirSync(path.join(root, base), { withFileTypes: true })
  .filter(entry => entry.isDirectory() && /^\d\d-/.test(entry.name)).map(entry => entry.name).sort()

function step(source) {
  const text = readFileSync(path.join(root, source), 'utf8')
  return { title: text.match(/^# (.+)$/m)[1], link: '/' + source.replace(/\.md$/, '.html') }
}
const unique = steps => [...new Map(steps.map(item => [item.link, item])).values()]
const relocated = old => step(locations.find(item => item.old === old).source)
function chapter(book, number) {
  return step(locations.find(item => item.old.startsWith(`docs/${book}/${String(number).padStart(2, '0')}-`)).source)
}
const range = (book, first, last) => Array.from({length: last - first + 1}, (_, i) => chapter(book, first + i))
export function groupFiles(group) {
  return readdirSync(path.join(root, base, group)).filter(name => name.endsWith('.md')).sort()
}
const groupName = number => curriculumGroups.find(name => name.startsWith(number + '-'))
const weekly = number => groupFiles(groupName(number)).filter(name => /^W\d\d-/.test(name))
  .map(name => step(`${base}/${groupName(number)}/${name}`))
const python = [...weekly('01'), chapter('python-book', 12)]
const ai = weekly('07')
const js = weekly('02')
const react = weekly('04')
const service = range('python-book', 12, 17)
const docpilot = [ai[0], ai[1], ...range('python-book', 18, 19), ai[3],
  ...range('python-book', 20, 21), ai[4], ...range('python-book', 22, 23)]
const project = name => relocated(`docs/project-practice/${name}.md`)
const browser = relocated('docs/typescript-book/附录D-JavaScript与浏览器基础.md')
const delivery = [project('毕业项目与交付验收'), ...range('python-book', 29, 30)]
const typescript = [browser, ...js, ...weekly('03'), ...react, ...range('typescript-book', 5, 18)]

// Follow the directory order; introduce prerequisites before engineering work.
const comprehensive = curriculumGroups.flatMap(group => {
  const files = groupFiles(group)
  const number = group.slice(0, 2)
  const pages = names => names.map(name => step(`${base}/${group}/${name}`))
  if (number === '00') return pages(files.filter(name => /^0[0-4]-/.test(name)))
  if (['10', '11', '12'].includes(number)) return pages(files.filter(name => /^(?!00-)\d\d-/.test(name)))
  const lessons = pages(files.filter(name => /^W\d\d-/.test(name)))
  const advanced = pages(files.filter(name => /^进阶\d\d-/.test(name)))
  if (number === '09') return [...advanced, project('最小全栈切片'), project('逐笔对账与试点评审'),
    project('源码阅读与改造'), project('毕业项目与交付验收')]
  return [...lessons, ...advanced]
})

export const learningPaths = [
  { id: 'comprehensive', label: '完整课程（按目录顺序）', steps: comprehensive },
  { id: 'python', label: 'Python 基础与原理', steps: python },
  { id: 'application', label: 'AI 应用交付', steps: [...service, ...docpilot, ...delivery] },
  { id: 'agent', label: 'Agent 开发', steps: [...service, ...docpilot, ai[2], ...range('python-book', 24, 26), ...delivery] },
  { id: 'fullstack', label: 'AI 全栈', steps: [...service, ...docpilot, ...typescript, project('最小全栈切片'), ...delivery] },
  { id: 'architecture', label: '软件架构', steps: range('architecture-book', 1, 14) },
  { id: 'product', label: '产品与创业', steps: range('product-founder-book', 1, 14) },
  { id: 'typescript', label: 'JavaScript、TypeScript 与全栈', steps: typescript },
  { id: 'ai-foundations', label: 'AI 基础原理', steps: ai },
  { id: 'go', label: 'Go 语言与后端原理', steps: range('go-book', 1, 8) }
].map(route => ({ ...route, steps: unique(route.steps) }))
