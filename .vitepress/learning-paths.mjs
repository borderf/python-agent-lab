import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import locations from './lesson-locations.json' with { type: 'json' }
import curriculum from './curriculum.json' with { type: 'json' }

const root = fileURLToPath(new URL('../', import.meta.url))
const base = 'docs/karovia-roadmap'
export const curriculumGroups = readdirSync(path.join(root, base), { withFileTypes: true })
  .filter(entry => entry.isDirectory() && /^\d\d-/.test(entry.name)).map(entry => entry.name).sort()

function step(source, label) {
  const text = readFileSync(path.join(root, source), 'utf8')
  return { title: label ?? text.match(/^# (.+)$/m)[1], link: '/' + source.replace(/\.md$/, '.html') }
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
export const curriculumStages = curriculum
const stageSteps = ids => curriculum.filter(stage => ids.includes(stage.id))
  .flatMap(stage => stage.steps.map(entry => step(`${base}/${entry.path}`, entry.label)))
const groupName = number => curriculumGroups.find(name => name.startsWith(number + '-'))
const weekly = number => groupFiles(groupName(number)).filter(name => /^W\d\d-/.test(name))
  .map(name => step(`${base}/${groupName(number)}/${name}`))
const python = stageSteps(['python'])
const ai = weekly('07')
const foundations = [...stageSteps(['ai']).filter(item => item.link.includes('/基础-') || item.link.includes('W06-从零实现GPT')), ...ai]
const service = range('python-book', 12, 17)
const docpilot = [ai[0], ai[1], ...range('python-book', 18, 19), ai[3],
  ...range('python-book', 20, 21), ai[4], ...range('python-book', 22, 23)]
const project = name => relocated(`docs/project-practice/${name}.md`)
const delivery = [project('毕业项目与交付验收'), ...range('python-book', 29, 30)]
const typescript = [...stageSteps(['web', 'javascript', 'react']), ...range('typescript-book', 5, 18)]

// Directory, sidebar and default next-lesson navigation share this authored order.
const comprehensive = stageSteps(curriculum.filter(stage => !stage.optional).map(stage => stage.id))

export const learningPaths = [
  { id: 'comprehensive', label: '完整课程（先应用，再架构与产品）', steps: comprehensive },
  { id: 'python', label: 'Python 基础与原理', steps: python },
  { id: 'application', label: 'AI 应用交付', steps: [...service, ...docpilot, ...delivery] },
  { id: 'agent', label: 'Agent 开发', steps: [...service, ...docpilot, ai[2], ...range('python-book', 24, 26), ...delivery] },
  { id: 'fullstack', label: 'AI 全栈', steps: stageSteps(['web', 'javascript', 'api', 'data', 'react', 'delivery', 'ai', 'agent', 'projects']) },
  { id: 'architecture', label: '软件架构', steps: range('architecture-book', 1, 14) },
  { id: 'product', label: '产品与创业', steps: range('product-founder-book', 1, 14) },
  { id: 'typescript', label: 'JavaScript、TypeScript 与全栈', steps: typescript },
  { id: 'ai-foundations', label: 'AI 基础原理', steps: foundations },
  { id: 'go', label: 'Go 语言与后端原理', steps: range('go-book', 1, 8) }
].map(route => ({ ...route, steps: unique(route.steps) }))
