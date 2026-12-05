import { readdirSync, readFileSync } from 'node:fs'
import path from 'node:path'

export const companionDirectory = 'docs/roadmap-notes'

export function headingId(title) {
  return title.toLowerCase().replace(/[^\p{L}\p{N}_\- ]/gu, '').replace(/ /g, '-')
}

export function loadCompanions(root) {
  const companions = new Map()
  for (const name of readdirSync(path.join(root, companionDirectory)).sort()) {
    if (!name.endsWith('.md')) continue
    const text = readFileSync(path.join(root, companionDirectory, name), 'utf8')
    const source = text.match(/^companionSource: (.+)$/m)?.[1]
    if (!source) continue
    const headings = new Map()
    let fence
    for (const line of text.split('\n')) {
      const marker = line.match(/^\s*(`{3,}|~{3,})/)
      if (marker) {
        if (!fence) fence = marker[1][0]
        else if (fence === marker[1][0]) fence = undefined
        continue
      }
      if (!fence && line.startsWith('## ')) {
        const title = line.slice(3).trim()
        headings.set(title, `/${companionDirectory}/${name.slice(0, -3)}#${headingId(title)}`)
      }
    }
    if (companions.has(source)) throw new Error(`Duplicate companion for ${source}`)
    companions.set(source, headings)
  }
  return companions
}

// Add navigation when rendering, so imported snapshots can be refreshed independently.
export function companionLinks(md, root, companions) {
  md.core.ruler.before('inline', 'companion-links', state => {
    if (!state.env.path) return
    const source = path.relative(root, state.env.path).split(path.sep).join('/')
    const headings = companions.get(source)
    if (!headings) return
    const tokens = []
    for (let index = 0; index < state.tokens.length; index++) {
      const token = state.tokens[index]
      tokens.push(token)
      if (token.type !== 'heading_close' || token.tag !== 'h2') continue
      const title = state.tokens[index - 1]?.content
      const link = headings.get(title)
      if (!link) continue
      tokens.push(new state.Token('paragraph_open', 'p', 1))
      const inline = new state.Token('inline', '', 0)
      inline.content = `[本站原理补充 · 对应本节](${link})`
      inline.children = []
      tokens.push(inline, new state.Token('paragraph_close', 'p', -1))
    }
    state.tokens = tokens
  })
}
