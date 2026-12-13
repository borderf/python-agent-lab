import assert from 'node:assert/strict'
import test from 'node:test'
import { readProgress, saveProgress, storageKey } from '../theme/reading-store.mjs'
import { learningPaths } from '../learning-paths.mjs'
import { courseAliases } from '../course-catalog.mjs'

function storage(value) {
  return { value, getItem() { return this.value }, setItem(key, next) { assert.equal(key, storageKey); this.value = next } }
}

test('invalid or unavailable storage keeps the reading page usable', () => {
  assert.equal(readProgress(storage('{')).font, 17)
  assert.equal(readProgress({ getItem() { throw Error('denied') } }).last, null)
  assert.equal(saveProgress({ setItem() { throw Error('quota') } }, {}), false)
})

test('resume accepts a lesson in this site and validates its position', () => {
  const last = { path: '/docs/karovia-roadmap/01-Python-从零到源码/W01-语法基础.html', title: '第一章', scroll: 1200 }
  const local = storage(null)
  assert.ok(saveProgress(local, { version: 1, last, font: 19, pathId: 'agent', read: [last.path, last.path] }))
  assert.deepEqual(readProgress(local), { version: 1, last, font: 19, pathId: 'agent', read: [last.path] })
  for (const path of ['https://example.com', '//example.com', '/docs/../secret.html', '/docs/page.html?target=other']) {
    local.value = JSON.stringify({ version: 1, last: { ...last, path }, read: [path] })
    assert.equal(readProgress(local).last, null)
    assert.deepEqual(readProgress(local).read, [])
  }
})

test('resuming a long chapter remembers whether the reader expanded the reference', () => {
  const last = { path: '/docs/karovia-roadmap/01-Python-从零到源码/W01-语法基础.html', title: '变量', scroll: 5800 }
  for (const referenceOpen of [true, false, 'false', undefined]) {
    const local = storage(JSON.stringify({ version: 1, last: { ...last, referenceOpen } }))
    assert.equal(Boolean(readProgress(local).last.referenceOpen), referenceOpen === true)
  }
})

test('the project route goes from retrieval to evaluation and DocPilot', () => {
  const steps = learningPaths.find(item => item.id === 'application').steps.filter(step => step.link.includes('/进阶'))
  const index = steps.findIndex(step => step.link.includes('/进阶21-'))
  assert.ok(steps[index + 1].link.includes('/进阶22-'))
  assert.ok(steps[index + 2].link.includes('/进阶23-'))
  const agent = learningPaths.find(item => item.id === 'agent').steps
  const docpilot = agent.findIndex(step => step.link.includes('/进阶23-'))
  assert.ok(docpilot >= 0)
  const nextTopics = ['项目-最小全栈', 'W03-Function', 'W01-Agent', 'W02-手写Agent', '专题-工具循环实战', '/进阶24-']
  nextTopics.forEach((topic, offset) => assert.ok(agent[docpilot + offset + 1].link.includes(topic), topic))
  for (const id of ['architecture', 'product']) {
    const route = learningPaths.find(item => item.id === id)
    assert.equal(route.steps.length, 14)
    assert.ok(route.steps[0].link.includes('/01-'))
    assert.ok(route.steps.at(-1).link.includes('/14-'))
    assert.equal(readProgress(storage(JSON.stringify({version: 1, pathId: id}))).pathId, id)
  }
  for (const path of learningPaths) {
    assert.equal(readProgress(storage(JSON.stringify({ version: 1, pathId: path.id }))).pathId, path.id)
  }
})

test('merged lessons migrate saved reads and bookmarks without duplicating progress', () => {
  const [alias, canonical] = Object.entries(courseAliases)[0]
  const local = storage(JSON.stringify({ version: 1, pathId: 'python',
    read: [alias, canonical], last: { path: alias, title: 'Saved lesson', scroll: 900 } }))
  const progress = readProgress(local)
  assert.deepEqual(progress.read, [canonical])
  assert.equal(progress.last.path, canonical)
  assert.equal(progress.last.scroll, 0)
})

test('an old chapter bookmark opens its inserted section without marking the whole week read', () => {
  const alias = '/docs/python-book/01-认识执行过程、对象与控制流.html'
  const progress = readProgress(storage(JSON.stringify({version:1, read:[alias], last:{path:alias,title:'执行过程',scroll:700}})))
  assert.match(progress.last.path, /W01-语法基础.html$/)
  assert.match(progress.last.anchor, /^#深入精讲/)
  assert.equal(progress.last.scroll, 0)
  assert.ok(!progress.read.includes(progress.last.path))
})
