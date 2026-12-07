import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { learningPaths } from '../learning-paths.mjs'
import { courseAliases, courseLessons } from '../course-catalog.mjs'
import curriculum from '../curriculum.json' with { type: 'json' }

const steps = id => learningPaths.find(route => route.id === id).steps.map(step => step.link)
test('Python delivers a program before returning to interpreter internals', () => {
  assert.deepEqual(steps('python').slice(0, 9), courseLessons.filter(item => item.group === 'python').slice(0, 9)
    .map(item => '/' + item.source.replace(/\.md$/, '.html')))
  assert.match(steps('python').at(-2), /进阶12-/)
  assert.match(steps('python').at(-1), /W10-CPython/)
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
  for (const [id,count] of Object.entries({python:11, 'ai-foundations':6, go:8, architecture:14, product:14})) {
    assert.equal(steps(id).length,count,id)
  }
})
