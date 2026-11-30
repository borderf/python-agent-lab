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

test('application route completes evaluation and DocPilot before career chapters', () => {
  const application = steps('application')
  assert.deepEqual(chapters('application', 'python-book'), [...Array.from({ length: 12 }, (_, i) => i + 12), 29, 30])
  assert.deepEqual(chapters('application', 'ai-foundations'), [1, 2, 3, 4])
  assert.match(application[6], /\/ai-foundations\/01-/)
  assert.match(application[9], /\/ai-foundations\/04-/)
  assert.match(application[10], /\/python-book\/18-/)
  assert.match(application.at(-1), /\/project-practice\/毕业项目与交付验收\.html$/)
})

test('agent route learns tool calling and persistent state before ProcureAgent', () => {
  assert.deepEqual(chapters('agent', 'python-book'), [...Array.from({ length: 15 }, (_, i) => i + 12), 29, 30])
  assert.deepEqual(chapters('agent', 'ai-foundations'), [1, 2, 3, 4])
})

test('fullstack route crosses from browser basics to DocPilot, TypeScript and the working search slice', () => {
  const fullstack = steps('fullstack')
  const indexOf = (part) => fullstack.findIndex(link => link.includes(part))
  assert.match(fullstack[6], /\/typescript-book\/附录D-/)
  assert.match(fullstack[7], /\/ai-foundations\/01-/)
  assert.match(fullstack[indexOf('/python-book/23-') + 1], /\/typescript-book\/01-/)
  assert.deepEqual(chapters('fullstack', 'typescript-book'), [1, 2, 3, 4, 5, 7, 8, 9, 11])
  assert.match(fullstack[indexOf('/typescript-book/11-') + 1], /\/project-practice\/最小全栈切片\.html$/)
})

test('every route resolves unique chapters and project pages', () => {
  const expected = { python: 12, application: 19, agent: 22, fullstack: 30, architecture: 14, product: 14, typescript: 18, 'ai-foundations': 9 }
  for (const [id, count] of Object.entries(expected)) {
    const route = learningPaths.find(item => item.id === id)
    assert.equal(route.steps.length, count, id)
    assert.ok(route.steps.every(step => step && step.title && /^\/docs\/[\w-]+\/[^/]+\.html$/.test(step.link)), id)
    assert.ok(route.steps.every(step => existsSync(fileURLToPath(new URL(`../../${step.link.slice(1).replace(/\.html$/, '.md')}`, import.meta.url)))), `${id}: every chapter exists`)
    assert.equal(new Set(route.steps.map(step => step.link)).size, count, id)
  }
})
