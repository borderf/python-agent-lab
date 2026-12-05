import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { courseLessons, courseAliases } from '../course-catalog.mjs'

const root = fileURLToPath(new URL('../../', import.meta.url))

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
  assert.equal(sections, 219)
  assert.equal(theories, 47)
})

test('every moved theory reference resolves exactly once at its canonical location', () => {
  let references = 0
  const folder = path.join(root, 'docs/python-book')
  for (const name of readdirSync(folder).filter(name => /^\d\d-/.test(name))) {
    const text = readFileSync(path.join(folder, name), 'utf8')
    for (const match of text.matchAll(/<!-- theory-source: (docs\/[^#]+)#([\w-]+) -->/g)) {
      const canonical = readFileSync(path.join(root, match[1]), 'utf8')
      assert.equal(canonical.split('<!-- theory-begin: ' + match[2] + ' -->').length - 1, 1)
      references++
    }
  }
  assert.equal(references, 47)
})
