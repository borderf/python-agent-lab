import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { courseLessons, courseAliases, canonicalLessonTarget } from '../course-catalog.mjs'
import locations from '../lesson-locations.json' with { type: 'json' }

const root = fileURLToPath(new URL('../../', import.meta.url))

test('historical case fragments redirect without redirecting the original lesson', () => {
  for (const item of locations.filter(item => item.previousSources?.length)) {
    const canonical = '/' + item.source.replace(/\.md$/, '.html')
    for (const source of item.previousSources) {
      const previous = '/' + source.replace(/\.md$/, '.html')
      assert.deepEqual(canonicalLessonTarget(previous, '#' + encodeURIComponent(item.anchor)),
        { path: canonical, hash: '#' + item.anchor })
      assert.equal(canonicalLessonTarget(previous).path, previous)
      assert.equal(canonicalLessonTarget(previous, '#深入推导-python-07-31').path, previous)
    }
  }
})

test('integrated sections have one canonical body and no parallel companion explanation', () => {
  let sections = 0
  let theories = 0
  for (const lesson of courseLessons) {
    const source = readFileSync(path.join(root, lesson.source), 'utf8')
    const alias = readFileSync(path.join(root, lesson.alias), 'utf8')
    const starts = [...source.matchAll(/^<!-- course-supplement: (.+) -->$/gm)]
    const ends = [...source.matchAll(/^<!-- \/course-supplement -->$/gm)]
    assert.equal(starts.length, ends.length, lesson.source)
    assert.equal(new Set(starts.map(match => match[1])).size, starts.length)
    assert.ok(!alias.includes('course-supplement:'), lesson.alias)
    assert.ok(alias.includes('search: false'))
    assert.equal(courseAliases['/' + lesson.alias.replace(/\.md$/, '.html')],
      '/' + lesson.source.replace(/\.md$/, '.html'))
    sections += starts.length
    theories += [...source.matchAll(/^<!-- theory-begin: /gm)].length
  }
  assert.ok(sections >= 219)
  assert.equal(theories, 47)
})

test('every moved theory reference resolves exactly once at its canonical location', () => {
  let references = 0
  const sources = new Set(locations.filter(item => item.old.startsWith('docs/python-book/')).map(item => item.source))
  for (const source of sources) {
    const text = readFileSync(path.join(root, source), 'utf8')
    for (const match of text.matchAll(/<!-- theory-source: (docs\/[^#]+)#([\w-]+) -->/g)) {
      const canonical = readFileSync(path.join(root, match[1]), 'utf8')
      assert.equal(canonical.split('<!-- theory-begin: ' + match[2] + ' -->').length - 1, 1)
      references++
    }
  }
  assert.equal(references, 47)
})

test('relocated chapters have one body, compatibility links and readable nested headings', () => {
  for (const item of locations) {
    const alias = readFileSync(path.join(root, item.old), 'utf8')
    const source = readFileSync(path.join(root, item.source), 'utf8')
    for (const match of source.matchAll(/^<<<\s+(\S+)/gm)) {
      const snippet = path.resolve(root, path.dirname(item.source), match[1].split('#')[0])
      assert.doesNotThrow(() => readFileSync(snippet), `${item.source}: ${match[1]}`)
    }
    assert.ok(alias.includes('search: false'), item.old)
    assert.equal(courseAliases['/' + item.old.replace(/\.md$/, '.html')], '/' + item.source.replace(/\.md$/, '.html'))
    if (item.id) {
      assert.equal(source.split('<!-- lesson-begin: ' + item.id + ' -->').length - 1, 1)
      assert.ok(source.includes('#### ' + item.prefix + ' · 1.'), item.id)
      assert.ok(!alias.includes('lesson-begin:'))
      assert.ok(source.indexOf('<!-- course-capstones -->') < source.indexOf('<!-- lesson-begin: ' + item.id), item.id)
    } else assert.ok(source.includes('courseOwned: true'))
  }
})

test('classification form distinguishes manual review, invalid input and a failed request', async () => {
  const path = 'docs/karovia-roadmap/05-后端开发-FastAPI-Node/实作-问题分流网页.md'
  const page = readFileSync(new URL('../../' + path, import.meta.url), 'utf8')
  const script = page.match(/<script>([\s\S]*?)<\/script>/)[1]
  const button = {}
  const output = {}
  let submit, query, reply, requested
  const form = {
    querySelector: () => button,
    addEventListener(event, handler) {
      assert.equal(event, 'submit')
      submit = handler
    }
  }
  runInNewContext(script, {
    document: { querySelector: selector => selector === 'form' ? form : output },
    URLSearchParams,
    FormData: function () { return [['q', query]] },
    async fetch(url) {
      requested = new URL(url, 'http://localhost')
      if (!reply) throw Error('offline')
      return reply
    }
  })
  for (const [input, response, expected] of [
    ['看电影', {ok: true, json: async () => ({team: '电影'})}, '电影'],
    ['你好', {ok: true, json: async () => ({team: '不确定'})}, '不确定'],
    ['   ', {ok: false, status: 422}, '请填写问题'],
    ['电影&图书', null, '请求失败，请重试']
  ]) {
    query = input
    reply = response
    const pending = submit({preventDefault() {}})
    assert.equal(button.disabled, true)
    assert.equal(output.textContent, '查询中')
    await pending
    assert.equal(requested.pathname, '/route')
    assert.equal(requested.searchParams.get('q'), input)
    assert.equal(output.textContent, expected)
    assert.equal(button.disabled, false)
  }
})

test('the two JavaScript examples run in the same console', () => {
  const file = 'docs/karovia-roadmap/02-JavaScript-从零到源码/实作-数组对象与函数.md'
  const lesson = readFileSync(path.join(root, file), 'utf8').split('<!-- /course-reading -->')[0]
  const scripts = [...lesson.matchAll(/^```js\n(.*?)^```/gms)].map(match => match[1])
  const output = []
  runInNewContext(scripts.join('\n'), { console: { log: value => output.push(value) } })
  assert.deepEqual(output, ['音乐', '音乐', '电影'])
})
