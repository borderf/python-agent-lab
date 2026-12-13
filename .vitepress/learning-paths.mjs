import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import curriculum from './curriculum.json' with { type: 'json' }

const root = fileURLToPath(new URL('../', import.meta.url))
const base = 'docs/karovia-roadmap'
export const curriculumGroups = readdirSync(path.join(root, base), { withFileTypes: true })
  .filter(entry => entry.isDirectory() && /^\d\d-/.test(entry.name)).map(entry => entry.name).sort()

export function groupFiles(group) {
  return readdirSync(path.join(root, base, group)).filter(name => name.endsWith('.md')).sort()
}
export const curriculumStages = curriculum
const mainSteps = curriculum.filter(stage => !stage.optional).flatMap(stage => stage.steps)
export const dayLabel = day => 'Day' + String(day).padStart(2, '0')
export function stageTitle(stage) {
  if (stage.series) return (stage.optional ? '选修' : '进阶') + ' · ' + stage.title
  return dayLabel(stage.steps[0].day) + '–' + dayLabel(stage.steps.at(-1).day) + ' · ' + stage.title
}

const titles = new Map()
export function lessonTitle(entry) {
  if (titles.has(entry.path)) return titles.get(entry.path)
  const title = entry.label ?? readFileSync(path.join(root, base, entry.path), 'utf8')
    .match(/^# (.+)$/m)[1].replace(/^第\d+章\s*/, '')
  const section = entry.part ? '.' + entry.part : ''
  const label = entry.day ? dayLabel(entry.day) + section + ' · ' + title : title
  titles.set(entry.path, label)
  return label
}

export function lessonUnits(stage) {
  const units = []
  for (const entry of stage.steps) {
    if (entry.unit) units.push({ title: entry.unit, lessons: [] })
    units.at(-1).lessons.push(entry)
  }
  return units
}

const toStep = entry => ({
  title: lessonTitle(entry),
  link: '/' + base + '/' + entry.path.replace(/\.md$/, '.html'),
  day: entry.day
})
const stageSteps = ids => curriculum.filter(stage => ids.includes(stage.id)).flatMap(stage => stage.steps.map(toStep))
const foundations = lessonUnits(curriculum.find(stage => stage.id === 'ai'))
  .slice(0, 2).flatMap(unit => unit.lessons.map(toStep))
const service = ['api', 'data', 'delivery', 'ai']
const typescript = stageSteps(['web', 'javascript', 'api', 'data', 'react', 'delivery'])
const comprehensive = mainSteps.map(toStep)

export const learningPaths = [
  { id: 'comprehensive', label: '100 天主线与进阶篇', steps: comprehensive },
  { id: 'python', label: 'Python 基础与原理', steps: stageSteps(['python']) },
  { id: 'application', label: 'AI 应用交付', steps: stageSteps([...service, 'projects']) },
  { id: 'agent', label: 'Agent 开发', steps: stageSteps([...service, 'agent', 'projects']) },
  { id: 'fullstack', label: 'AI 全栈', steps: stageSteps(['web', 'javascript', 'api', 'data', 'react', 'delivery', 'ai', 'agent', 'projects']) },
  { id: 'architecture', label: '软件架构', steps: stageSteps(['architecture']) },
  { id: 'product', label: '产品与创业', steps: stageSteps(['product']) },
  { id: 'typescript', label: 'JavaScript、TypeScript 与全栈', steps: typescript },
  { id: 'ai-foundations', label: 'AI 基础原理', steps: foundations },
  { id: 'go', label: 'Go 语言与后端原理', steps: stageSteps(['go']) }
]
