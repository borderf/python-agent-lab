import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { createMarkdownRenderer } from 'vitepress'
import { companionLinks, headingId, loadCompanions } from '../companion-links.mjs'

const root = fileURLToPath(new URL('../../', import.meta.url))
const companions = loadCompanions(root)

test('every companion heading matches a source section in its original order', async () => {
  const md = await createMarkdownRenderer(root, { anchor: { slugify: headingId } })
  let sections = 0
  for (const [source, headings] of companions) {
    const text = readFileSync(path.join(root, source), 'utf8')
    const tokens = md.parse(text, {})
    const sourceHeadings = tokens.filter((token, index) => token.type === 'inline'
      && tokens[index - 1]?.type === 'heading_open' && tokens[index - 1].tag === 'h2')
      .map(token => token.content)
    const paired = sourceHeadings.filter(title => headings.has(title))
    assert.deepEqual(paired, [...headings.keys()], source)
    sections += paired.length
  }
  assert.equal(companions.size, 17)
  assert.equal(sections, 219)
})

test('rendered lessons link to exact companion sections and keep code fences intact', async () => {
  const md = await createMarkdownRenderer(root, { anchor: { slugify: headingId } }, '/python-agent-lab/')
  companionLinks(md, root, companions)
  for (const [source, headings] of companions) {
    const text = readFileSync(path.join(root, source), 'utf8')
    const result = md.render(text, { path: path.join(root, source), relativePath: source })
    assert.equal(result.split('本站原理补充').length - 1, headings.size, source)
    assert.ok(result.includes('href="/docs/roadmap-notes/'), source)
  }
  const html = md.render('```md\n## A sample heading\n```', {
    path: path.join(root, [...companions.keys()][0]), relativePath: [...companions.keys()][0]
  })
  assert.ok(!html.includes('本站原理补充'))
})
