import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { learningPaths, lessonUnits } from '../learning-paths.mjs'
import { courseAliases } from '../course-catalog.mjs'
import { progressLabel } from '../theme/reading-store.mjs'
import curriculum from '../curriculum.json' with { type: 'json' }

const steps = id => learningPaths.find(route => route.id === id).steps.map(step => step.link)
test('a two-part day counts only after both lessons, independently of advanced reading', () => {
  const full = learningPaths.find(route => route.id === 'comprehensive')
  const [first, second] = full.steps.filter(step => step.day === 2)
  const advanced = full.steps.find(step => !step.day)
  assert.equal(progressLabel(full, [second.link]), '主线已读 0 / 100 天 · 进阶篇 0 / 28 节')
  assert.equal(progressLabel(full, [second.link, advanced.link, first.link]), '主线已读 1 / 100 天 · 进阶篇 1 / 28 节')
})
test('Python starts with expressions and finishes with a file project', () => {
  const route = steps('python')
  assert.match(route[0], /实作-数字与文字/)
  assert.match(route[1], /专题-表达式与运算符/)
  assert.match(route.at(-1), /进阶12-/)
  assert.ok(curriculum.find(stage => stage.id === 'python').extensions.some(entry => entry.path.includes('W10-CPython')))
})
test('application and Agent paths teach mechanisms before dependent project work', () => {
  const application = steps('application')
  const before = (route, a, b) => {
    const first = route.findIndex(link => link.includes(a))
    const second = route.findIndex(link => link.includes(b))
    assert.ok(first >= 0 && second > first, `${a} before ${b}`)
  }
  before(application, 'W01-LLM', '进阶18-')
  before(application, 'W04-RAG', '进阶20-')
  before(application, 'W05-评测', '进阶22-')
  before(application, '进阶22-', '进阶23-')
  const agent = steps('agent')
  before(agent, '进阶23-', 'W03-Function')
  before(agent, 'W03-Function', '进阶24-')
  before(agent, '进阶25-', '进阶26-')
  before(steps('typescript'), 'W05-异步', 'W09-TypeScript')
  before(steps('typescript'), 'W09-TypeScript', 'W01-React')
})
test('the authored course order satisfies cross-chapter prerequisites', () => {
  const route = steps('comprehensive')
  const before = (first, second) => {
    const a=route.findIndex(link => link.includes(first))
    const b=route.findIndex(link => link.includes(second))
    assert.ok(a >= 0 && b > a, `${first} must precede ${second}`)
  }
  before('专题-第一个程序', '04-VSCode')
  before('专题-分支循环实战', '专题-函数应用实战')
  before('专题-函数应用实战', '专题-CSV与统计')
  before('专题-网页的结构', 'W01-HTML5')
  before('专题-浏览器请求实战', 'W02-FastAPI')
  before('专题-SQL单表查询', 'W01-SQL')
  before('专题-样本与评估', '专题-训练分类器')
  before('专题-向量与矩阵', '基础-从误差')
  before('基础-从误差', '专题-训练分类器')
  before('专题-词元与嵌入', 'W06-从零实现GPT')
  before('专题-问答接口实战', '进阶23-')
  before('专题-工具循环实战', '进阶24-')
  before('实作-数字与文字', 'W01-语法基础')
  before('实作-字符串与切片', 'W02-数据结构')
  before('实作-数组对象与函数', 'W02-函数与this')
  before('W01-语法基础', '实作-循环与累计')
  before('实作-循环与累计', '实作-列表与记录')
  before('实作-列表与记录', 'W02-数据结构')
  before('实作-文件与报错', 'W05-装饰器')
  before('W03-函数', '实作-问题分类器')
  before('实作-问题分类器', 'W04-面向对象')
  before('W02-FastAPI', '实作-问题分流网页')
  before('实作-问题分流网页', '项目-阶段整合任务')
  before('项目-阶段整合任务', 'W01-React')
  before('基础-向量', '基础-概率')
  before('基础-概率', '基础-从误差')
  before('基础-从误差', 'W06-从零实现GPT')
  before('W06-从零实现GPT', 'W01-LLM')
  before('进阶22-', '进阶23-')
  before('进阶23-', '项目-最小全栈')
  before('项目-最小全栈', 'W03-Function')
  before('进阶25-', '进阶26-')
  before('进阶26-', 'W08-Docker')
  before('W01-HTML5', 'W06-DOM')
  before('W09-TypeScript', '工程案例-TS')
  before('W01-SQL', '进阶08-标准库')
  before('进阶16-', 'W03-认证')
  before('W04-RAG', 'W05-向量数据库')
  before('W06-从零实现GPT', 'W01-Agent')
  before('项目-毕业项目', '/11-软件架构/')
  before('/11-软件架构/14-', '/12-产品与创业/01-')
  assert.ok(route.every(link => !link.includes('/10-Go')))
  assert.ok(route.every(link => !link.includes('mini-react')))
})

test('the sidebar catalog and default next-lesson path share one sequence', () => {
  const expected = curriculum.filter(stage => !stage.optional).flatMap(stage => stage.steps)
    .map(entry => '/docs/karovia-roadmap/' + entry.path.replace(/\.md$/, '.html'))
  assert.deepEqual(steps('comprehensive'), expected)
  const catalog = readFileSync(new URL('../../docs/karovia-roadmap/index.md', import.meta.url), 'utf8')
  const byUnit = curriculum.flatMap(stage => lessonUnits(stage))
  assert.deepEqual(byUnit.flatMap(unit => unit.lessons), curriculum.flatMap(stage => stage.steps))
  const days = [...catalog.matchAll(/^### Day(\d+) · (.+)$/gm)]
  assert.deepEqual(days.map(m => Number(m[1])), Array.from({ length: 100 }, (_, i) => i + 1))
  const daily = curriculum.flatMap(stage => stage.steps).filter(entry => entry.day)
  assert.deepEqual(days.flatMap(m => [...m[2].matchAll(/\]\(([^)]+)\)/g)].map(link => link[1])),
    daily.map(entry => entry.path))
  const main = learningPaths.find(route => route.id === 'comprehensive').steps
  for (const [i, entry] of daily.entries()) {
    const markdown = readFileSync(new URL('../../docs/karovia-roadmap/' + entry.path, import.meta.url), 'utf8')
    assert.equal(markdown.match(/^# (.+)$/m)[1], main[i].title)
    assert.ok(days[entry.day - 1][2].includes(entry.path))
  }
  for (const group of Map.groupBy(daily, entry => entry.day).values()) {
    assert.deepEqual(group.map(entry => entry.part), group.length === 1 ? [undefined] : [1, 2])
  }
  const all = curriculum.flatMap(stage => [...stage.steps.map(e=>e.path), ...stage.extensions.map(e=>e.path), ...stage.references])
  assert.equal(new Set(all).size, all.length, 'every chapter has one role')
})
test('all routes use distinct existing canonical course pages', () => {
  for (const route of learningPaths) {
    assert.ok(route.steps.length)
    assert.equal(new Set(route.steps.map(item => item.link)).size, route.steps.length, route.id)
    for (const item of route.steps) {
      assert.ok(item.title && item.link.startsWith('/docs/karovia-roadmap/'), item.link)
      assert.ok(!courseAliases[item.link])
      assert.ok(existsSync(fileURLToPath(new URL('../../' + item.link.slice(1).replace(/\.html$/, '.md'), import.meta.url))), item.link)
    }
  }
  for (const [id,count] of Object.entries({python:28, 'ai-foundations':11, go:8, architecture:14, product:14})) {
    assert.equal(steps(id).length,count,id)
  }
})
