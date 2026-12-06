import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { learningPaths } from '../learning-paths.mjs'
import { courseAliases, courseLessons } from '../course-catalog.mjs'

const steps = id => learningPaths.find(route => route.id === id).steps.map(step => step.link)
test('Python follows its ten integrated weeks before independent CLI delivery', () => {
  assert.deepEqual(steps('python').slice(0, 10), courseLessons.filter(item => item.group === 'python')
    .map(item => '/' + item.source.replace(/\.md$/, '.html')))
  assert.match(steps('python').at(-1), /进阶12-/)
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
test('default route and sidebar use increasing curriculum stages', () => {
  const stages = steps('comprehensive').map(link => Number(link.match(/karovia-roadmap\/(\d\d)-/)[1]))
  assert.deepEqual(stages, [...stages].sort((a,b) => a-b))
  assert.deepEqual([...new Set(stages)], Array.from({length:13},(_,i)=>i))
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
