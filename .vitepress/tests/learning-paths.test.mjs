import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { learningPaths } from '../learning-paths.mjs'
import { courseAliases, courseLessons } from '../course-catalog.mjs'

const steps = id => learningPaths.find(route => route.id === id).steps.map(step => step.link)
const chapters = (id, book) => steps(id).filter(link => link.startsWith('/docs/' + book + '/'))
  .map(link => Number(link.match(/\/(\d\d)-/)?.[1])).filter(Boolean)

test('Python follows the ten integrated lessons and then independent project delivery', () => {
  const python = steps('python')
  assert.deepEqual(python.slice(0, 10), courseLessons.filter(item => item.group === 'python')
    .map(item => '/' + item.source.replace(/\.md$/, '.html')))
  assert.deepEqual(chapters('python', 'python-book'), [12])
  assert.ok(python.every(link => !link.includes('/roadmap-notes/')))
})

test('DocPilot completes model, retrieval and evaluation before the migration exercise', () => {
  const route = steps('application')
  assert.deepEqual(chapters('application', 'python-book'),
    [...Array.from({ length: 12 }, (_, i) => i + 12), 29, 30])
  const indexOf = part => route.findIndex(link => link.includes(part))
  assert.ok(indexOf('W01-LLM') < indexOf('/18-'))
  assert.ok(indexOf('W04-RAG') < indexOf('/20-'))
  assert.ok(indexOf('W05-评测') < indexOf('/22-'))
  assert.match(route.at(-3), /毕业项目与交付验收/)
})

test('Agent and frontend routes build on their integrated foundations', () => {
  const agent = steps('agent')
  const indexOf = part => agent.findIndex(link => link.includes(part))
  assert.ok(indexOf('/23-') < indexOf('W03-Function'))
  assert.ok(indexOf('W03-Function') < indexOf('/24-'))
  assert.ok(indexOf('/25-') < indexOf('/26-'))
  assert.deepEqual(chapters('fullstack', 'typescript-book'), [5, 7, 8, 9, 11])
  const stack = steps('fullstack')
  assert.ok(stack.findIndex(link => link.includes('W09-TypeScript')) <
    stack.findIndex(link => link.includes('/typescript-book/05-')))
  assert.deepEqual(chapters('typescript', 'typescript-book'), Array.from({ length: 14 }, (_, i) => i + 5))
  assert.equal(steps('ai-foundations').length, 6)
})

test('routes resolve unique canonical pages, including the full curriculum', () => {
  const expected = { comprehensive: 90, python: 11, application: 19, agent: 23, fullstack: 27,
    architecture: 14, product: 14, typescript: 16, 'ai-foundations': 6, go: 8 }
  for (const [id, count] of Object.entries(expected)) {
    const route = learningPaths.find(item => item.id === id)
    assert.equal(route.steps.length, count, id)
    assert.equal(new Set(route.steps.map(item => item.link)).size, count, id)
    for (const step of route.steps) {
      assert.ok(step.title && step.link.startsWith('/docs/'), id)
      assert.ok(!courseAliases[step.link], id)
      assert.ok(existsSync(fileURLToPath(new URL('../../' + step.link.slice(1).replace(/\.html$/, '.md'),
        import.meta.url))), step.link)
    }
  }
  assert.deepEqual(chapters('comprehensive', 'python-book'), Array.from({ length: 19 }, (_, i) => i + 12))
  assert.deepEqual(chapters('comprehensive', 'typescript-book').sort((a, b) => a - b),
    Array.from({ length: 14 }, (_, i) => i + 5))
  assert.equal(steps('comprehensive').filter(link => link.includes('/01-Python-')).length, 10)
  assert.equal(steps('comprehensive').filter(link => link.includes('/07-AI基础-')).length, 6)
})
