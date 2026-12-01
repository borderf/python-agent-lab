import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { learningPaths } from '../learning-paths.mjs'

const steps = id => learningPaths.find(route => route.id === id).steps.map(step => step.link)

function chapters(id, book) {
  return steps(id).filter(link => link.startsWith(`/docs/${book}/`))
    .map(link => link.match(/\/(\d\d)-/)?.[1])
    .filter(Boolean)
    .map(Number)
}

test('application route pairs model theory with its first application and delivers before the defense', () => {
  const application = steps('application')
  assert.deepEqual(chapters('application', 'python-book'), [...Array.from({ length: 12 }, (_, i) => i + 12), 29, 30])
  assert.deepEqual(chapters('application', 'ai-foundations'), [1, 2, 3, 4, 5, 6, 7, 8, 9])
  assert.match(application[6], /karovia-roadmap\/.*W01-/)
  const fromModel = application.slice(7, -3).map(link => link.match(/\/([^/]+)\/(\d\d)-/).slice(1).join('/'))
  assert.deepEqual(fromModel, [
    'ai-foundations/01', 'ai-foundations/02', 'ai-foundations/03', 'ai-foundations/04', 'python-book/18',
    'ai-foundations/05', 'ai-foundations/06', 'python-book/19', 'python-book/20', 'ai-foundations/07',
    'python-book/21', 'ai-foundations/08', 'python-book/22', 'ai-foundations/09', 'python-book/23'
  ])
  assert.match(application.at(-3), /\/project-practice\/毕业项目与交付验收\.html$/)
})

test('agent route learns tool calling and persistent state before ProcureAgent', () => {
  assert.deepEqual(chapters('agent', 'python-book'), [...Array.from({ length: 15 }, (_, i) => i + 12), 29, 30])
  assert.deepEqual(chapters('agent', 'ai-foundations'), chapters('application', 'ai-foundations'))
})

test('fullstack route crosses from browser basics to DocPilot, TypeScript and the working search slice', () => {
  const fullstack = steps('fullstack')
  const indexOf = (part) => fullstack.findIndex(link => link.includes(part))
  assert.match(fullstack[6], /\/typescript-book\/附录D-/)
  assert.match(fullstack[7], /karovia-roadmap\/.*W01-/)
  assert.match(fullstack[indexOf('/python-book/23-') + 1], /\/typescript-book\/01-/)
  assert.deepEqual(chapters('fullstack', 'typescript-book'), [1, 2, 3, 4, 5, 7, 8, 9, 11])
  assert.match(fullstack[indexOf('/typescript-book/11-') + 1], /\/project-practice\/最小全栈切片\.html$/)
})

test('every route resolves unique chapters and project pages', () => {
  const expected = { comprehensive: 109, python: 21, application: 25, agent: 28, fullstack: 36, architecture: 14, product: 14, typescript: 19, 'ai-foundations': 10, go: 8 }
  for (const [id, count] of Object.entries(expected)) {
    const route = learningPaths.find(item => item.id === id)
    assert.equal(route.steps.length, count, id)
    assert.ok(route.steps.every(step => step && step.title && /^\/docs\/(?:[^/]+\/)+[^/]+\.html$/.test(step.link)), id)
    assert.ok(route.steps.every(step => existsSync(fileURLToPath(new URL(`../../${step.link.slice(1).replace(/\.html$/, '.md')}`, import.meta.url)))), `${id}: every chapter exists`)
    assert.equal(new Set(route.steps.map(step => step.link)).size, count, id)
  }
})

test('the comprehensive route covers every numbered chapter once across all six books', () => {
  const books = { 'python-book': 30, 'ai-foundations': 9, 'typescript-book': 18,
    'go-book': 8, 'architecture-book': 14, 'product-founder-book': 14 }
  for (const [book, count] of Object.entries(books)) {
    assert.deepEqual(chapters('comprehensive', book).sort((a, b) => a - b),
      Array.from({ length: count }, (_, i) => i + 1), book)
  }
  const route = steps('comprehensive')
  assert.match(route[0], /karovia-roadmap\/.*W01-/)
  assert.match(route.at(-1), /python-book\/30-/)
})
