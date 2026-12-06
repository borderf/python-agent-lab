import { readFileSync, readdirSync, statSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitepress'
import { learningPaths, curriculumGroups, groupFiles } from './learning-paths.mjs'
import { tokenizeSearch } from './search-tokenizer.mjs'

const root = fileURLToPath(new URL('../', import.meta.url))
const directory = 'docs/karovia-roadmap'
const repository = 'https://github.com/borderf/python-agent-lab'
const courseRoute = { text: '完整课程', link: `/${directory}/` }
const learningRoute = { text: '学习路线', link: '/docs/学习导航' }
const projectRoute = { text: '项目实战', link: `/${directory}/09-综合实战-毕业项目/项目-index` }
const topicIndex = { text: '知识索引', link: '/docs/核心知识依赖图' }

function page(group, name) {
  const content = readFileSync(path.join(root, directory, group, name), 'utf8')
  return { text: (content.match(/^# (.+)$/m)?.[1] ?? name.slice(0, -3)).replace(/^第\d+章[　\s]*/, ''),
    link: `/${directory}/${group}/${name.slice(0, -3)}` }
}
function courseSidebar() {
  return [courseRoute, learningRoute, ...curriculumGroups.map(group => {
    const files = groupFiles(group)
    const isWeekly = files.some(name => /^W\d\d-/.test(name))
    const isNumbered = /^(10|11|12)-/.test(group)
    const primary = files.filter(name => isWeekly ? /^W\d\d-|^进阶\d\d-/.test(name)
      : isNumbered ? /^(?!00-)\d\d-/.test(name)
      : group.startsWith('09-') ? /^进阶\d\d-|^项目-(?!index)/.test(name) : /^\d\d-/.test(name))
    const references = files.filter(name => !primary.includes(name))
    return { text: group.replace(/^(\d\d)-/, '$1 · '), collapsed: true,
      items: [...primary.sort((a, b) => (group.startsWith('09-') ? Number(b.startsWith('进阶')) - Number(a.startsWith('进阶'))
        : Number(a.startsWith('进阶')) - Number(b.startsWith('进阶'))) || a.localeCompare(b, 'zh-CN', { numeric: true }))
        .map(name => page(group, name)),
        ...(references.length ? [{ text: '总纲与参考资料', collapsed: true, items: references.map(name => page(group, name)) }] : [])] }
  }), { text: '按需查阅', collapsed: true, items: [topicIndex,
    { text: '阅读与版本说明', link: `/${directory}/学习与版本说明` },
    { text: '开源资源库', link: `/${directory}/_资源库/资源总览` },
    { text: '面试与简历', link: `/${directory}/_附录-面试与简历/求职准备` },
    { text: '配套练习', link: '/practice/python_ai_course/练习说明' },
    { text: '网站使用说明', link: '/docs/文档网站使用说明' }] }]
}

export default defineConfig({
  lang: 'zh-CN',
  title: 'Python 与 AI 开发',
  description: '用一条课程主线学习 Python、TypeScript、AI、Agent、Go、软件架构与产品创业。',
  base: '/python-agent-lab/',
  srcExclude: ['node_modules/**', '.venv/**', '.pytest_cache/**'],
  rewrites: { 'docs/index.md': 'index.md' },
  lastUpdated: true,
  themeConfig: {
    learningPaths,
    siteTitle: 'Python 与 AI 开发',
    nav: [courseRoute, learningRoute, projectRoute, topicIndex],
    sidebar: { '/': courseSidebar() },
    outline: { level: [2, 3], label: '本页内容' },
    sidebarMenuLabel: '章节目录',
    outlineTitle: '本页内容',
    returnToTopLabel: '回到顶部',
    darkModeSwitchLabel: '切换深浅模式',
    darkModeSwitchTitle: '切换深色模式',
    lightModeSwitchTitle: '切换浅色模式',
    skipToContentLabel: '跳到正文',
    docFooter: { prev: false, next: false },
    lastUpdated: { text: '最后更新' },
    socialLinks: [{ icon: 'github', link: repository }],
    search: {
      provider: 'local',
      options: {
        miniSearch: {
          options: { tokenize: tokenizeSearch }
        },
        translations: {
          button: { buttonText: '搜索教程', buttonAriaLabel: '搜索教程' },
          modal: { noResultsText: '没有找到相关内容', resetButtonTitle: '清空搜索',
            backButtonTitle: '关闭搜索', displayDetails: '显示搜索摘要',
            footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' } }
        }
      }
    }
  },
  markdown: {
    anchor: {
      // Match the GitHub-style anchors already used by the textbooks.
      slugify: text => text.toLowerCase().replace(/[^\p{L}\p{N}_\- ]/gu, '').replace(/ /g, '-')
    },
    config(md) {
      const fence = md.renderer.rules.fence
      md.renderer.rules.fence = (tokens, index, options, env, renderer) => {
        if (tokens[index].info.trim() === 'mermaid') {
          return `<MermaidDiagram source="${encodeURIComponent(tokens[index].content)}" />`
        }
        return fence(tokens, index, options, env, renderer)
      }

      // Source files stay on GitHub; Markdown chapters stay inside the reading site.
      md.core.ruler.after('inline', 'repository-files', state => {
        const sourceFile = state.env.path
        if (!sourceFile) return
        for (const block of state.tokens) {
          for (const token of block.children ?? []) {
            if (token.type !== 'link_open') continue
            const href = token.attrGet('href')
            if (!href || /^(?:[a-z][a-z\d+.-]*:|\/|#)/i.test(href)) continue
            const [file, fragment] = href.split('#')
            if (!file || file.endsWith('.md')) continue
            const destination = path.resolve(path.dirname(sourceFile), decodeURIComponent(file))
            const relative = path.relative(root, destination).split(path.sep).join('/')
            if (relative.startsWith('../')) continue
            const kind = statSync(destination).isDirectory() ? 'tree' : 'blob'
            token.attrSet('href', `${repository}/${kind}/main/${relative}${fragment ? `#${fragment}` : ''}`)
          }
        }
      })
    }
  }
})
